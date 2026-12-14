"""Hybrid retrieval: pgvector similarity + Postgres full-text, fused with Reciprocal Rank Fusion.

Filtering by space happens inside both queries, so a user never retrieves (and the LLM never
sees) content from spaces they are not allowed to read.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from . import db
from .config import Settings
from .providers import Embedder

RRF_K = 60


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


@dataclass
class RetrievalResult:
    hits: list[Hit]
    best_similarity: float
    keyword_matches: int

    @property
    def confident(self) -> bool:
        return bool(self.hits)


class Retriever:
    def __init__(self, settings: Settings, embedder: Embedder):
        self.s = settings
        self.embedder = embedder

    def search(self, question: str, spaces: list[str], top_k: int | None = None) -> RetrievalResult:
        top_k = top_k or self.s.top_k
        if not spaces or not question.strip():
            return RetrievalResult([], 0.0, 0)
        qvec = self.embedder.embed_query(question)
        n = self.s.candidate_k
        with db.connect() as conn:
            t = db.chunk_table(db.active_index(conn))
            conn.execute(f"SET LOCAL hnsw.ef_search = {int(self.s.hnsw_ef_search)}")
            vec_rows = conn.execute(
                f"""SELECT chunk_id, 1 - (embedding <=> %s) AS sim FROM {t}
                    WHERE space_key = ANY(%s) ORDER BY embedding <=> %s LIMIT %s""",
                (qvec, spaces, qvec, n),
            ).fetchall()
            # OR the terms (plainto_tsquery ANDs them, which rarely matches a natural question).
            kw_rows = conn.execute(
                f"""WITH q AS (
                        SELECT to_tsquery('english', replace(plainto_tsquery('english', %s)::text, '&', '|')) AS query
                    )
                    SELECT chunk_id, ts_rank_cd(tsv, q.query, 32) AS rank FROM {t}, q
                    WHERE q.query::text <> '' AND tsv @@ q.query AND space_key = ANY(%s)
                    ORDER BY rank DESC LIMIT %s""",
                (question, spaces, n),
            ).fetchall()

            fused: dict[str, float] = {}
            sims = {r["chunk_id"]: float(r["sim"]) for r in vec_rows}
            ranks = {r["chunk_id"]: float(r["rank"]) for r in kw_rows}
            for i, r in enumerate(vec_rows):
                fused[r["chunk_id"]] = fused.get(r["chunk_id"], 0) + 1 / (RRF_K + i + 1)
            for i, r in enumerate(kw_rows):
                fused[r["chunk_id"]] = fused.get(r["chunk_id"], 0) + 1 / (RRF_K + i + 1)
            if not fused:
                return RetrievalResult([], 0.0, 0)

            ordered = sorted(fused, key=fused.get, reverse=True)[: top_k * 4]
            rows = conn.execute(
                f"""SELECT c.chunk_id, c.page_id, c.heading_path, c.content, c.space_key,
                           p.title, p.space_name, p.url, p.last_modified, p.breadcrumb
                    FROM {t} c JOIN pages p USING (page_id)
                    WHERE c.chunk_id = ANY(%s) AND p.status = 'current'""",
                (ordered,),
            ).fetchall()

        by_id = {r["chunk_id"]: r for r in rows}
        per_page: dict[str, int] = {}
        hits: list[Hit] = []
        for cid in ordered:
            r = by_id.get(cid)
            if r is None:
                continue
            if per_page.get(r["page_id"], 0) >= self.s.max_chunks_per_page:
                continue
            per_page[r["page_id"]] = per_page.get(r["page_id"], 0) + 1
            hits.append(Hit(
                chunk_id=cid, page_id=r["page_id"], title=r["title"], space_key=r["space_key"],
                space_name=r["space_name"] or r["space_key"], url=r["url"] or "",
                heading_path=r["heading_path"], content=r["content"], last_modified=r["last_modified"],
                breadcrumb=list(r["breadcrumb"] or []), score=fused[cid],
                vector_sim=sims.get(cid), keyword_rank=ranks.get(cid),
            ))
            if len(hits) >= top_k:
                break

        best = max(sims.values(), default=0.0)
        if best < self.s.min_vector_similarity and not kw_rows:
            return RetrievalResult([], best, 0)
        return RetrievalResult(hits, best, len(kw_rows))
