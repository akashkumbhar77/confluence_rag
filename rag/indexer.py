"""Index one page: fetch, check scope and restrictions, chunk, re-embed only changed chunks,
and swap the page's chunks atomically in every write index."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone

import psycopg

from . import db
from .chunking import PageContext, chunk_page
from .config import Settings
from .confluence.convert import storage_to_sections
from .confluence.models import ConfluenceSource, Page
from .providers import Embedder, make_embedder

log = logging.getLogger(__name__)

_ANCESTORS_SQL = """
WITH RECURSIVE chain AS (
    SELECT page_id, parent_id, title, own_restricted, 1 AS depth
    FROM pages WHERE page_id = %s
    UNION ALL
    SELECT p.page_id, p.parent_id, p.title, p.own_restricted, c.depth + 1
    FROM pages p JOIN chain c ON p.page_id = c.parent_id
    WHERE c.depth < 50
)
SELECT page_id, title, own_restricted, depth FROM chain ORDER BY depth DESC
"""


@dataclass
class IndexResult:
    page_id: str
    outcome: str  # indexed | unchanged | deleted | restricted
    embedded: int = 0
    kept: int = 0
    removed: int = 0


def ancestors(conn: psycopg.Connection, parent_id: str | None) -> list[dict]:
    """Ancestor rows root-first (excluding the page itself)."""
    if not parent_id:
        return []
    return conn.execute(_ANCESTORS_SQL, (parent_id,)).fetchall()


def all_index_names(conn: psycopg.Connection) -> list[str]:
    rows = conn.execute("SELECT key FROM sync_state WHERE key LIKE 'index:%%:model'").fetchall()
    return [r["key"].split(":")[1] for r in rows]


class Indexer:
    def __init__(self, settings: Settings, source: ConfluenceSource, space_names: dict[str, str]):
        self.s = settings
        self.source = source
        self.space_names = space_names  # key -> display name, configured spaces only
        self._embedders: dict[tuple[str, int], Embedder] = {}

    # ------------------------------------------------------------ helpers

    def embedder_for(self, conn: psycopg.Connection, index_name: str) -> Embedder:
        model = db.get_state(conn, f"index:{index_name}:model") or self.s.embed_model
        dim = int(db.get_state(conn, f"index:{index_name}:dim") or self.s.embed_dim)
        key = (model, dim)
        if key not in self._embedders:
            self._embedders[key] = make_embedder(self.s.model_copy(update={"embed_model": model, "embed_dim": dim}))
        return self._embedders[key]

    def _drop_chunks(self, conn: psycopg.Connection, page_id: str) -> int:
        removed = 0
        for name in all_index_names(conn):
            removed += conn.execute(f"DELETE FROM {db.chunk_table(name)} WHERE page_id = %s", (page_id,)).rowcount
        return removed

    def _upsert_page_meta(self, conn: psycopg.Connection, page: Page, own_restricted: bool, status: str | None) -> None:
        conn.execute(
            """
            INSERT INTO pages (page_id, space_key, space_name, parent_id, title, version, status, own_restricted,
                               url, labels, body_storage, last_modified)
            VALUES (%(id)s, %(sk)s, %(sn)s, %(parent)s, %(title)s, %(v)s, COALESCE(%(status)s, 'pending'), %(r)s,
                    %(url)s, %(labels)s, %(body)s, %(lm)s)
            ON CONFLICT (page_id) DO UPDATE SET
                space_key = EXCLUDED.space_key, space_name = EXCLUDED.space_name, parent_id = EXCLUDED.parent_id,
                title = EXCLUDED.title, own_restricted = EXCLUDED.own_restricted, url = EXCLUDED.url,
                labels = EXCLUDED.labels, body_storage = EXCLUDED.body_storage,
                last_modified = EXCLUDED.last_modified,
                status = COALESCE(%(status)s, pages.status)
            """,
            {"id": page.id, "sk": page.space_key, "sn": page.space_name or self.space_names.get(page.space_key),
             "parent": page.parent_id, "title": page.title, "v": page.version, "status": status,
             "r": own_restricted, "url": page.url, "labels": page.labels, "body": page.body_storage,
             "lm": page.last_modified},
        )

    def _descendants(self, conn: psycopg.Connection, page_id: str) -> list[dict]:
        return conn.execute(
            """WITH RECURSIVE d AS (
                   SELECT page_id, own_restricted, status, 1 AS depth FROM pages WHERE parent_id = %s
                   UNION ALL
                   SELECT p.page_id, p.own_restricted, p.status, d.depth + 1
                   FROM pages p JOIN d ON p.parent_id = d.page_id WHERE d.depth < 50
               ) SELECT page_id, own_restricted, status FROM d""",
            (page_id,),
        ).fetchall()

    def _restrict_descendants(self, conn: psycopg.Connection, page_id: str) -> int:
        """A restricted page hides its whole subtree immediately."""
        removed = 0
        for d in self._descendants(conn, page_id):
            if d["status"] in ("current", "pending"):
                removed += self._drop_chunks(conn, d["page_id"])
                conn.execute("UPDATE pages SET status = 'restricted' WHERE page_id = %s", (d["page_id"],))
                db.record_event(conn, "restricted", d["page_id"], detail={"inherited_from": page_id})
        return removed

    def _release_descendants(self, conn: psycopg.Connection, page_id: str) -> None:
        """When a page is no longer restricted, re-check children that were hidden only because of it."""
        from .sync import queue  # local import: queue has no dependency on the indexer

        for d in self._descendants(conn, page_id):
            if d["status"] == "restricted" and not d["own_restricted"]:
                queue.enqueue(conn, d["page_id"], "restriction_lifted", 0, self.s.max_debounce_seconds)

    def mark_deleted(self, conn: psycopg.Connection, page_id: str) -> IndexResult:
        removed = self._drop_chunks(conn, page_id)
        conn.execute(
            "UPDATE pages SET status = 'deleted', last_indexed = now(), index_error = NULL WHERE page_id = %s",
            (page_id,),
        )
        db.record_event(conn, "deleted", page_id, detail={"removed": removed})
        return IndexResult(page_id, "deleted", removed=removed)

    # ------------------------------------------------------------ main entry

    def index_page(self, page_id: str, *, force: bool = False, reason: str = "") -> IndexResult:
        page = self.source.get_page(page_id)  # network call outside any transaction
        if page is None or page.space_key not in self.space_names:
            with db.connect() as conn:
                return self.mark_deleted(conn, page_id)

        own_restricted = False
        if not self.s.index_restricted_pages:
            own_restricted = self.source.is_read_restricted(page_id)

        with db.connect() as conn:
            prev = conn.execute(
                "SELECT version, status, title, parent_id FROM pages WHERE page_id = %s", (page_id,)
            ).fetchone()
            chain = ancestors(conn, page.parent_id)
            inherited = any(a["own_restricted"] for a in chain)

            if own_restricted or (inherited and not self.s.index_restricted_pages):
                self._upsert_page_meta(conn, page, own_restricted, "restricted")
                conn.execute("UPDATE pages SET version = %s, last_indexed = now() WHERE page_id = %s",
                             (page.version, page_id))
                removed = self._drop_chunks(conn, page_id)
                removed += self._restrict_descendants(conn, page_id)
                db.record_event(conn, "restricted", page_id, detail={"removed": removed, "inherited": inherited})
                return IndexResult(page_id, "restricted", removed=removed)

            unchanged = (
                not force and prev is not None and prev["status"] == "current"
                and prev["version"] == page.version and prev["title"] == page.title
                and prev["parent_id"] == page.parent_id
            )
            if unchanged:
                db.record_event(conn, "unchanged", page_id)
                return IndexResult(page_id, "unchanged")

            self._upsert_page_meta(conn, page, own_restricted, None)
            ctx = PageContext(
                page_id=page.id, title=page.title,
                space_name=page.space_name or self.space_names.get(page.space_key, page.space_key),
                breadcrumb=tuple(a["title"] for a in chain), labels=tuple(page.labels),
            )
            targets = db.write_indexes(conn)
            existing = {
                name: {
                    r["chunk_id"]: r["content_hash"]
                    for r in conn.execute(
                        f"SELECT chunk_id, content_hash FROM {db.chunk_table(name)} WHERE page_id = %s", (page_id,)
                    ).fetchall()
                }
                for name in targets
            }
            embedders = {name: self.embedder_for(conn, name) for name in targets}
            conn.commit()  # release locks while we call the embedding model

        sections = storage_to_sections(page.body_storage)
        plan = {}
        for name in targets:
            emb = embedders[name]
            chunks = chunk_page(ctx, sections, target_chars=self.s.chunk_target_chars,
                                max_chars=self.s.chunk_max_chars, embed_model=emb.model)
            todo = [c for c in chunks if existing[name].get(c.chunk_id) != c.content_hash]
            vectors = emb.embed_documents([c.search_text for c in todo]) if todo else []
            plan[name] = (chunks, todo, vectors)

        embedded = kept = removed = 0
        with db.connect() as conn:
            # Re-check the version: if a newer edit landed while we embedded, the job is re-queued anyway.
            for name, (chunks, todo, vectors) in plan.items():
                t = db.chunk_table(name)
                ids = [c.chunk_id for c in chunks]
                removed += conn.execute(
                    f"DELETE FROM {t} WHERE page_id = %s AND NOT (chunk_id = ANY(%s))", (page_id, ids)
                ).rowcount
                for c, vec in zip(todo, vectors):
                    conn.execute(
                        f"""INSERT INTO {t} (chunk_id, page_id, space_key, heading_path, ordinal, content,
                                             search_text, content_hash, page_version, embedding)
                            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                            ON CONFLICT (chunk_id) DO UPDATE SET
                              heading_path = EXCLUDED.heading_path, ordinal = EXCLUDED.ordinal,
                              content = EXCLUDED.content, search_text = EXCLUDED.search_text,
                              content_hash = EXCLUDED.content_hash, page_version = EXCLUDED.page_version,
                              embedding = EXCLUDED.embedding, updated_at = now()""",
                        (c.chunk_id, page_id, page.space_key, c.heading_path, c.ordinal, c.content,
                         c.search_text, c.content_hash, page.version, vec),
                    )
                conn.execute(f"UPDATE {t} SET page_version = %s WHERE page_id = %s", (page.version, page_id))
                embedded += len(todo)
                kept += len(chunks) - len(todo)
            conn.execute(
                """UPDATE pages SET version = %s, status = 'current', last_indexed = now(), index_error = NULL,
                       breadcrumb = %s WHERE page_id = %s""",
                (page.version, list(ctx.breadcrumb), page_id),
            )
            if prev is not None and prev["status"] == "restricted":
                self._release_descendants(conn, page_id)
            # Freshness lag only means something for edit-driven jobs (not full syncs or rebuilds).
            lag = None
            if page.last_modified and reason.split(":")[0] in ("webhook", "poll"):
                lag = (datetime.now(timezone.utc) - page.last_modified).total_seconds()
            db.record_event(conn, "indexed", page_id, lag_seconds=lag,
                            detail={"version": page.version, "embedded": embedded, "kept": kept, "removed": removed})
        return IndexResult(page_id, "indexed", embedded=embedded, kept=kept, removed=removed)
