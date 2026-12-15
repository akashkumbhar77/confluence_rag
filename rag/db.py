"""Database access: connection pool, migrations and chunk-index tables.

Chunks live in one table per *index* (chunks_v1, chunks_v2, ...). Retrieval reads the
"active" index; the indexer writes to every index in "write_indexes". This lets us build a
new index (new embedding model or chunking) next to the live one and switch in one step.
"""
from __future__ import annotations

import atexit
import re
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import psycopg
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from .config import get_settings

MIGRATIONS_DIR = Path(__file__).resolve().parent.parent / "migrations"
_INDEX_NAME_RE = re.compile(r"^[a-z][a-z0-9_]{0,30}$")
_pool: ConnectionPool | None = None


def _configure(conn: psycopg.Connection) -> None:
    register_vector(conn)


def pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        s = get_settings()
        _pool = ConnectionPool(
            s.database_url,
            min_size=1,
            max_size=10,
            kwargs={"row_factory": dict_row, "autocommit": False},
            configure=_configure,
            open=True,
        )
        atexit.register(close_pool)
    return _pool


def close_pool() -> None:
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None


@contextmanager
def connect() -> Iterator[psycopg.Connection]:
    """A pooled connection; commits on success, rolls back on error."""
    with pool().connection() as conn:
        yield conn


def migrate() -> None:
    """Apply SQL migrations in order, then make sure the default index exists."""
    # The vector extension must exist before register_vector runs on pooled connections.
    with psycopg.connect(get_settings().database_url, autocommit=True) as raw:
        raw.execute("CREATE EXTENSION IF NOT EXISTS vector")
        raw.execute("CREATE TABLE IF NOT EXISTS schema_migrations (version text PRIMARY KEY)")
        done = {r[0] for r in raw.execute("SELECT version FROM schema_migrations").fetchall()}
        for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
            if path.name in done:
                continue
            with raw.transaction():
                raw.execute(path.read_text())
                raw.execute("INSERT INTO schema_migrations (version) VALUES (%s)", (path.name,))
    with connect() as conn:
        if get_state(conn, "active_index") is None:
            s = get_settings()
            ensure_index_table(conn, "v1", s.embed_dim)
            set_index_meta(conn, "v1", s.embed_model, s.embed_dim)
            set_state(conn, "active_index", "v1")
            set_state(conn, "write_indexes", "v1")


# ---------------------------------------------------------------- state helpers

def get_state(conn: psycopg.Connection, key: str) -> str | None:
    row = conn.execute("SELECT value FROM sync_state WHERE key = %s", (key,)).fetchone()
    return row["value"] if row else None


def set_state(conn: psycopg.Connection, key: str, value: str) -> None:
    conn.execute(
        """INSERT INTO sync_state (key, value) VALUES (%s, %s)
           ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value, updated_at = now()""",
        (key, value),
    )


# ---------------------------------------------------------------- index tables

def chunk_table(index_name: str) -> str:
    if not _INDEX_NAME_RE.match(index_name):
        raise ValueError(f"invalid index name: {index_name!r}")
    return f"chunks_{index_name}"


def ensure_index_table(conn: psycopg.Connection, index_name: str, dim: int) -> None:
    t = chunk_table(index_name)
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {t} (
            chunk_id      text PRIMARY KEY,
            page_id       text NOT NULL REFERENCES pages(page_id) ON DELETE CASCADE,
            space_key     text NOT NULL,
            heading_path  text NOT NULL DEFAULT '',
            ordinal       integer NOT NULL,
            content       text NOT NULL,
            search_text   text NOT NULL,
            content_hash  text NOT NULL,
            page_version  integer NOT NULL,
            embedding     vector({int(dim)}) NOT NULL,
            tsv           tsvector GENERATED ALWAYS AS (to_tsvector('english', search_text)) STORED,
            updated_at    timestamptz NOT NULL DEFAULT now()
        )"""
    )
    conn.execute(f"CREATE INDEX IF NOT EXISTS {t}_page_idx ON {t} (page_id)")
    conn.execute(f"CREATE INDEX IF NOT EXISTS {t}_space_idx ON {t} (space_key)")
    conn.execute(f"CREATE INDEX IF NOT EXISTS {t}_tsv_idx ON {t} USING gin (tsv)")
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS {t}_emb_idx ON {t} USING hnsw (embedding vector_cosine_ops)"
    )


def set_index_meta(conn: psycopg.Connection, index_name: str, model: str, dim: int,
                   query_prefix: str | None = None, doc_prefix: str | None = None) -> None:
    set_state(conn, f"index:{index_name}:model", model)
    set_state(conn, f"index:{index_name}:dim", str(dim))
    if query_prefix is not None:
        set_state(conn, f"index:{index_name}:query_prefix", query_prefix)
    if doc_prefix is not None:
        set_state(conn, f"index:{index_name}:doc_prefix", doc_prefix)


def index_embed_settings(conn: psycopg.Connection, index_name: str, s):
    """Settings for embedding into / searching `index_name`: its stored model, dim and prefixes,
    falling back to the global settings for anything the index doesn't record."""
    def get(field: str, default):
        v = get_state(conn, f"index:{index_name}:{field}")
        return default if v is None else v

    return s.model_copy(update={
        "embed_model": get("model", s.embed_model),
        "embed_dim": int(get("dim", s.embed_dim)),
        "embed_query_prefix": get("query_prefix", s.embed_query_prefix),
        "embed_doc_prefix": get("doc_prefix", s.embed_doc_prefix),
    })


def active_index(conn: psycopg.Connection) -> str:
    return get_state(conn, "active_index") or "v1"


def write_indexes(conn: psycopg.Connection) -> list[str]:
    raw = get_state(conn, "write_indexes") or active_index(conn)
    return [x for x in raw.split(",") if x]


def record_event(
    conn: psycopg.Connection,
    kind: str,
    page_id: str | None = None,
    lag_seconds: float | None = None,
    detail: dict | None = None,
) -> None:
    from psycopg.types.json import Jsonb

    conn.execute(
        "INSERT INTO sync_events (kind, page_id, lag_seconds, detail) VALUES (%s, %s, %s, %s)",
        (kind, page_id, lag_seconds, Jsonb(detail) if detail is not None else None),
    )
