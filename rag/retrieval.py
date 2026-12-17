"""Hybrid retrieval: pgvector similarity + BM25 keyword search, fused with Reciprocal Rank Fusion,
optionally re-scored by a cross-encoder reranker.

Filtering by space happens inside both queries, so a user never retrieves (and the LLM never
sees) content from spaces they are not allowed to read.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime

from . import db
from .config import Settings
from .providers import Embedder, make_embedder
from .rerank import Reranker

RRF_K = 60
BM25_K1, BM25_B = 1.2, 0.75  # the usual defaults: word-repeat saturation, length normalisation


def mostly_latin(text: str) -> bool:
    """True if at least half of the letters are Latin (Hinglish counts, Devanagari doesn't)."""
    letters = [c for c in text if c.isalpha()]
    return not letters or 2 * sum(c < "\u0250" for c in letters) >= len(letters)


@dataclass
class Hit:
    chunk_id: str
    page_id: str
    title: str
    space_key: str
    space_name: str
    url: str
    heading_path: str
    content: str
    last_modified: datetime | None
    breadcrumb: list[str]
    score: float
    vector_sim: float | None
    keyword_rank: float | None
    rerank_score: float | None = None


@dataclass
class RetrievalResult:
    hits: list[Hit]
    best_similarity: float
    keyword_matches: int

    @property
    def confident(self) -> bool:
        return bool(self.hits)


class Retriever:
    """index: search this index instead of the active one (to evaluate a new index before
    switching). embedder: force one embedder; by default each index gets the model and prefixes
    it was built with, so activating a new index needs no restart."""

    def __init__(self, settings: Settings, embedder: Embedder | None = None, *,
                 index: str | None = None, reranker: Reranker | None = None):
        self.s = settings
        self.embedder = embedder
        self.index = index
        self.reranker = reranker
        self._embedders: dict[tuple, Embedder] = {}

    def _embedder_for(self, conn, index: str) -> Embedder:
        if self.embedder is not None:
            return self.embedder
        es = db.index_embed_settings(conn, index, self.s)
        key = (es.embed_model, es.embed_dim, es.embed_query_prefix)
        if key not in self._embedders:
            self._embedders[key] = make_embedder(es)
        return self._embedders[key]

    def _keyword(self, conn, table: str, question: str, spaces: list[str], limit: int) -> list[dict]:
        """BM25 over the stored tsvector. Postgres' own ts_rank gives a common word ("service") as much
        weight as a rare one ("broker"); BM25 weights words by how few chunks contain them.

        Any matching word counts (OR). Statistics come only from the allowed spaces, so scores reveal
        nothing about other spaces. Chunk length is measured in characters.
        """
        return conn.execute(
            f"""WITH terms AS MATERIALIZED (
                    SELECT unnest(tsvector_to_array(to_tsvector('english', %(q)s))) AS term
                ), query AS MATERIALIZED (
                    SELECT string_agg(quote_literal(term), ' | ')::tsquery AS q FROM terms
                ), stats AS MATERIALIZED (
                    SELECT count(*)::float8 AS n, avg(length(search_text))::float8 AS avg_len
                    FROM {table} WHERE space_key = ANY(%(spaces)s)
                ), matches AS MATERIALIZED (
                    SELECT c.chunk_id, length(c.search_text)::float8 AS len, u.lexeme AS term,
                           cardinality(u.positions)::float8 AS tf
                    FROM {table} c, query, unnest(c.tsv) AS u
                    WHERE c.tsv @@ query.q AND c.space_key = ANY(%(spaces)s)
                      AND u.lexeme IN (SELECT term FROM terms)
                ), idf AS (
                    SELECT term, ln(1 + (stats.n - count(*) + 0.5) / (count(*) + 0.5)) AS w
                    FROM matches, stats GROUP BY term, stats.n
                )
                SELECT chunk_id, sum(w * tf * (%(k1)s + 1)
                                     / (tf + %(k1)s * (1 - %(b)s + %(b)s * len / avg_len)))::float8 AS rank
                FROM matches JOIN idf USING (term), stats
                GROUP BY chunk_id ORDER BY rank DESC, chunk_id LIMIT %(limit)s""",
            {"q": question, "spaces": spaces, "limit": limit, "k1": BM25_K1, "b": BM25_B},
        ).fetchall()

    def search(self, question: str, spaces: list[str], top_k: int | None = None) -> RetrievalResult:
        top_k = top_k or self.s.top_k
        if not spaces or not question.strip():
            return RetrievalResult([], 0.0, 0)
        n = self.s.candidate_k
        with db.connect() as conn:
            index = self.index or db.active_index(conn)
            t = db.chunk_table(index)
            qvec = self._embedder_for(conn, index).embed_query(question)
            # HNSW returns at most ef_search rows and filters by space afterwards: look at enough
            # rows, and keep scanning (pgvector 0.8+) until the allowed spaces fill the limit.
            conn.execute(f"SET LOCAL hnsw.ef_search = {min(max(int(self.s.hnsw_ef_search), n), 1000)}")
            conn.execute("SET LOCAL hnsw.iterative_scan = strict_order")
            vec_rows = conn.execute(
                f"""SELECT chunk_id, 1 - (embedding <=> %s) AS sim FROM {t}
                    WHERE space_key = ANY(%s) ORDER BY embedding <=> %s LIMIT %s""",
                (qvec, spaces, qvec, n),
            ).fetchall()
            kw_rows = self._keyword(conn, t, question, spaces, n)

            fused: dict[str, float] = {}
            sims = {r["chunk_id"]: float(r["sim"]) for r in vec_rows}
            ranks = {r["chunk_id"]: float(r["rank"]) for r in kw_rows}
            for i, r in enumerate(vec_rows):
                fused[r["chunk_id"]] = fused.get(r["chunk_id"], 0) + 1 / (RRF_K + i + 1)
            for i, r in enumerate(kw_rows):
                fused[r["chunk_id"]] = fused.get(r["chunk_id"], 0) + 1 / (RRF_K + i + 1)
            if not fused:
                return RetrievalResult([], 0.0, 0)

            use_reranker = self.reranker is not None and (
                not self.s.rerank_latin_only or mostly_latin(question))
            pool = self.s.rerank_candidates if use_reranker else top_k * 4
            ordered = sorted(fused, key=fused.get, reverse=True)[: max(pool, top_k)]
            keep: list[str] = []
            if use_reranker:
                k = self.s.rerank_keep_top
                keep = list(dict.fromkeys(r["chunk_id"] for r in [*vec_rows[:k], *kw_rows[:k]]))
                ordered += [cid for cid in keep if cid not in ordered]
            rows = conn.execute(
                f"""SELECT c.chunk_id, c.page_id, c.heading_path, c.content, c.search_text, c.space_key,
                           p.title, p.space_name, p.url, p.last_modified, p.breadcrumb
                    FROM {t} c JOIN pages p USING (page_id)
                    WHERE c.chunk_id = ANY(%s) AND p.status = 'current'""",
                (ordered,),
            ).fetchall()

        by_id = {r["chunk_id"]: r for r in rows}
        rerank: dict[str, float] = {}
        if use_reranker:
            # The cross-encoder sees title, breadcrumb and heading too (they're in search_text).
            cand = [cid for cid in ordered if cid in by_id]
            rerank = dict(zip(cand, self.reranker.score(question, [by_id[c]["search_text"] for c in cand])))
            ordered = sorted(cand, key=rerank.get, reverse=True)
        # The top_k in rank order, plus any protected result that missed the cut (so at most
        # 2 * rerank_keep_top extra). Extra slots, because taking them from the top_k lost good pages.
        per_page: dict[str, int] = {}
        chosen: set[str] = set()

        def choose(cids: list[str], limit: int) -> None:
            for cid in cids:
                if len(chosen) >= limit:
                    return
                r = by_id.get(cid)
                if r is None or cid in chosen or per_page.get(r["page_id"], 0) >= self.s.max_chunks_per_page:
                    continue
                per_page[r["page_id"]] = per_page.get(r["page_id"], 0) + 1
                chosen.add(cid)

        choose(ordered, top_k)
        choose(keep, top_k + len(keep))
        hits: list[Hit] = []
        for cid in ordered:
            if cid not in chosen:
                continue
            r = by_id[cid]
            hits.append(Hit(
                chunk_id=cid, page_id=r["page_id"], title=r["title"], space_key=r["space_key"],
                space_name=r["space_name"] or r["space_key"], url=r["url"] or "",
                heading_path=r["heading_path"], content=r["content"], last_modified=r["last_modified"],
                breadcrumb=list(r["breadcrumb"] or []), score=fused[cid],
                vector_sim=sims.get(cid), keyword_rank=ranks.get(cid), rerank_score=rerank.get(cid),
            ))

        best = max(sims.values(), default=0.0)
        if best < self.s.min_vector_similarity and not kw_rows:
            return RetrievalResult([], best, 0)
        return RetrievalResult(self._expand(hits, spaces, t), best, len(kw_rows))

    def _expand(self, hits: list[Hit], spaces: list[str], table: str) -> list[Hit]:
        """Add the missing sections of the best few pages, each right after its page's own hits."""
        pages = list(dict.fromkeys(h.page_id for h in hits))[: max(self.s.expand_pages, 0)]
        if not pages:
            return hits
        with db.connect() as conn:
            rows = conn.execute(
                f"""SELECT * FROM (
                        SELECT c.chunk_id, c.page_id, c.heading_path, c.content, c.ordinal,
                               sum(length(c.content)) OVER (PARTITION BY c.page_id) AS page_chars
                        FROM {table} c JOIN pages p USING (page_id)
                        WHERE c.page_id = ANY(%s) AND c.space_key = ANY(%s) AND p.status = 'current') x
                    WHERE page_chars <= %s ORDER BY heading_path, ordinal""",
                (pages, spaces, self.s.expand_max_chars),
            ).fetchall()
        have = {h.chunk_id for h in hits}
        out: list[Hit] = []
        for pid in dict.fromkeys(h.page_id for h in hits):
            own = [h for h in hits if h.page_id == pid]
            out += own
            out += [replace(own[0], chunk_id=r["chunk_id"], heading_path=r["heading_path"], content=r["content"],
                            score=0.0, vector_sim=None, keyword_rank=None, rerank_score=None)
                    for r in rows if r["page_id"] == pid and r["chunk_id"] not in have]
        return out
