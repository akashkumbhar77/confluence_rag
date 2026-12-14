-- Core schema. Chunk tables are created per index by rag.db.ensure_index_table().
CREATE EXTENSION IF NOT EXISTS vector;

-- One row per Confluence page we know about.
CREATE TABLE IF NOT EXISTS pages (
    page_id        text PRIMARY KEY,
    space_key      text NOT NULL,
    space_name     text,
    parent_id      text,
    title          text NOT NULL,
    version        integer NOT NULL,
    status         text NOT NULL DEFAULT 'pending',   -- pending | current | deleted | restricted
    own_restricted boolean NOT NULL DEFAULT false,    -- page itself has read restrictions
    url            text,
    breadcrumb     text[] NOT NULL DEFAULT '{}',      -- ancestor titles, root first
    labels         text[] NOT NULL DEFAULT '{}',
    body_storage   text,                              -- raw storage XHTML, kept so index rebuilds need no refetch
    last_modified  timestamptz,                       -- Confluence version.createdAt
    last_indexed   timestamptz,
    index_error    text
);
CREATE INDEX IF NOT EXISTS pages_space_idx ON pages (space_key);
CREATE INDEX IF NOT EXISTS pages_parent_idx ON pages (parent_id);

-- Debounced work queue: one row per page that needs (re)indexing.
CREATE TABLE IF NOT EXISTS sync_jobs (
    page_id       text PRIMARY KEY,
    reason        text NOT NULL,
    generation    bigint NOT NULL DEFAULT 1,     -- bumped on every new event; protects against lost updates
    first_seen    timestamptz NOT NULL DEFAULT now(),
    not_before    timestamptz NOT NULL,
    locked_until  timestamptz,
    attempts      integer NOT NULL DEFAULT 0,
    dead          boolean NOT NULL DEFAULT false,
    last_error    text
);
CREATE INDEX IF NOT EXISTS sync_jobs_ready_idx ON sync_jobs (not_before) WHERE NOT dead;

-- Small key/value store: poll cursor, active index, last reconcile time, ...
CREATE TABLE IF NOT EXISTS sync_state (
    key         text PRIMARY KEY,
    value       text NOT NULL,
    updated_at  timestamptz NOT NULL DEFAULT now()
);

-- Audit trail used for freshness metrics and alerting.
CREATE TABLE IF NOT EXISTS sync_events (
    id        bigserial PRIMARY KEY,
    kind      text NOT NULL,          -- indexed | unchanged | deleted | restricted | failed | reconcile_found | polled
    page_id   text,
    lag_seconds double precision,     -- for 'indexed': now() - page last_modified
    detail    jsonb,
    at        timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS sync_events_at_idx ON sync_events (at);
CREATE INDEX IF NOT EXISTS sync_events_kind_at_idx ON sync_events (kind, at);
