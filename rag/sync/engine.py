"""Sync engine: webhook/poll/reconcile all feed the queue; the worker drains it.

    webhook ──┐
    poll ─────┼─► sync_jobs (debounced) ─► worker ─► Indexer.index_page()
    reconcile ┘
"""
from __future__ import annotations

import logging
import time
from collections import Counter
from datetime import datetime, timedelta, timezone

from .. import db
from ..config import Settings
from ..confluence.models import ConfluenceSource, Space
from ..indexer import Indexer, all_index_names
from . import queue

log = logging.getLogger(__name__)


def _now() -> datetime:
    return datetime.now(timezone.utc)


class SyncEngine:
    def __init__(self, settings: Settings, source: ConfluenceSource | None = None):
        self.s = settings
        if source is None:
            from ..confluence.client import ConfluenceClient

            source = ConfluenceClient(settings)
        self.source = source
        if not settings.confluence_spaces:
            raise ValueError("CONFLUENCE_SPACES is empty: list the space keys to index")
        self.spaces: dict[str, Space] = source.list_spaces(settings.confluence_spaces)
        missing = set(settings.confluence_spaces) - set(self.spaces)
        if missing:
            log.warning("spaces not found or not visible to the API user: %s", sorted(missing))
        self.indexer = Indexer(settings, source, {k: v.name for k, v in self.spaces.items()})

    # ------------------------------------------------------------ queue input

    def enqueue(self, page_id: str, reason: str, delay: int | None = None) -> None:
        with db.connect() as conn:
            queue.enqueue(conn, page_id, reason,
                          self.s.debounce_seconds if delay is None else delay, self.s.max_debounce_seconds)

    # ------------------------------------------------------------ worker

    def work_once(self) -> int:
        """Process one batch of ready jobs. Returns how many jobs were handled."""
        with db.connect() as conn:
            jobs = queue.claim(conn, self.s.worker_batch_size)
        for job in jobs:
            try:
                res = self.indexer.index_page(job.page_id, force=job.reason.startswith("force"), reason=job.reason)
                with db.connect() as conn:
                    queue.complete(conn, job)
                log.info("page %s: %s (+%d embedded, %d kept, %d removed) [%s]", job.page_id, res.outcome,
                         res.embedded, res.kept, res.removed, job.reason)
            except Exception as e:  # noqa: BLE001 - one bad page must not stop the worker
                log.exception("indexing %s failed", job.page_id)
                with db.connect() as conn:
                    queue.fail(conn, job, f"{type(e).__name__}: {e}", self.s.max_job_attempts)
                    conn.execute("UPDATE pages SET index_error = %s WHERE page_id = %s", (str(e)[:500], job.page_id))
                    db.record_event(conn, "failed", job.page_id, detail={"error": str(e)[:500]})
        return len(jobs)

    def drain(self, max_seconds: float = 3600) -> int:
        """Work until no job is ready (used by full sync and tests)."""
        total, deadline = 0, time.monotonic() + max_seconds
        while time.monotonic() < deadline:
            n = self.work_once()
            total += n
            if n == 0:
                break
        return total

    # ------------------------------------------------------------ poll

    def poll_once(self) -> int:
        started = _now()
        with db.connect() as conn:
            cursor = db.get_state(conn, "poll_cursor")
        since = datetime.fromisoformat(cursor) if cursor else started - timedelta(days=1)
        since -= timedelta(minutes=self.s.poll_overlap_minutes)
        ids = self.source.search_modified_since(list(self.spaces), since)
        with db.connect() as conn:
            for pid in ids:
                queue.enqueue(conn, pid, "poll", self.s.debounce_seconds, self.s.max_debounce_seconds)
            db.set_state(conn, "poll_cursor", started.isoformat())
            db.record_event(conn, "polled", detail={"found": len(ids), "since": since.isoformat()})
        return len(ids)

    # ------------------------------------------------------------ reconcile

    def reconcile(self) -> dict[str, int]:
        """Compare every page in every configured space with the index; queue what differs."""
        found: Counter[str] = Counter()
        listed: dict[str, object] = {}
        for space in self.spaces.values():
            for p in self.source.iter_space_pages(space):
                listed[p.id] = p

        restriction_changes: set[str] = set()
        if self.s.reconcile_check_restrictions and not self.s.index_restricted_pages:
            with db.connect() as conn:
                known = {r["page_id"]: r["own_restricted"] for r in conn.execute(
                    "SELECT page_id, own_restricted FROM pages WHERE status <> 'deleted'").fetchall()}
            for pid in listed:
                if pid in known and self.source.is_read_restricted(pid) != known[pid]:
                    restriction_changes.add(pid)

        with db.connect() as conn:
            rows = conn.execute(
                "SELECT page_id, space_key, version, status, parent_id, title FROM pages"
            ).fetchall()
            in_db = {r["page_id"]: r for r in rows}

            def q(pid: str, reason: str) -> None:
                found[reason] += 1
                queue.enqueue(conn, pid, f"reconcile:{reason}", 0, self.s.max_debounce_seconds)

            for pid, p in listed.items():
                row = in_db.get(pid)
                if row is None:
                    # Stub row so breadcrumbs and restriction inheritance work before the page is indexed.
                    conn.execute(
                        """INSERT INTO pages (page_id, space_key, space_name, parent_id, title, version, status)
                           VALUES (%s,%s,%s,%s,%s,0,'pending') ON CONFLICT DO NOTHING""",
                        (pid, p.space_key, self.spaces[p.space_key].name, p.parent_id, p.title),
                    )
                    q(pid, "new")
                elif row["status"] in ("pending", "deleted"):
                    q(pid, "not_indexed")
                elif row["version"] != p.version:
                    q(pid, "version")
                elif row["parent_id"] != p.parent_id or row["title"] != p.title:
                    q(pid, "moved_or_renamed")
                elif pid in restriction_changes:
                    q(pid, "restriction_changed")

            for pid, row in in_db.items():
                if row["status"] == "deleted":
                    continue
                if row["space_key"] not in self.spaces:
                    self.indexer.mark_deleted(conn, pid)
                    found["space_removed"] += 1
                elif pid not in listed:
                    q(pid, "missing")

            db.set_state(conn, "last_reconcile", _now().isoformat())
            db.record_event(conn, "reconcile_found", detail={"total": sum(found.values()), **found})
        self.enforce_inherited_restrictions()
        log.info("reconcile queued %s", dict(found))
        return dict(found)

    def enforce_inherited_restrictions(self) -> int:
        """Pages under a restricted ancestor must not be searchable."""
        if self.s.index_restricted_pages:
            return 0
        with db.connect() as conn:
            rows = conn.execute(
                """
                WITH RECURSIVE tainted AS (
                    SELECT page_id FROM pages WHERE own_restricted
                    UNION
                    SELECT p.page_id FROM pages p JOIN tainted t ON p.parent_id = t.page_id
                )
                SELECT p.page_id FROM pages p JOIN tainted t USING (page_id) WHERE p.status = 'current'
                """
            ).fetchall()
            for r in rows:
                for name in all_index_names(conn):
                    conn.execute(f"DELETE FROM {db.chunk_table(name)} WHERE page_id = %s", (r["page_id"],))
                conn.execute("UPDATE pages SET status = 'restricted' WHERE page_id = %s", (r["page_id"],))
                db.record_event(conn, "restricted", r["page_id"], detail={"inherited": True})
        return len(rows)

    # ------------------------------------------------------------ full sync & long-running loop

    def full_sync(self) -> dict[str, int]:
        found = self.reconcile()
        handled = self.drain(max_seconds=6 * 3600)
        self.enforce_inherited_restrictions()
        with db.connect() as conn:
            db.set_state(conn, "poll_cursor", _now().isoformat())
        return {"queued": sum(found.values()), "processed": handled}

    def run_forever(self, stop_after: float | None = None) -> None:
        """Worker + scheduler in one process. Run one replica (or more: the queue is safe to share)."""
        start = time.monotonic()
        last_poll = 0.0
        while stop_after is None or time.monotonic() - start < stop_after:
            try:
                now = time.monotonic()
                if now - last_poll >= self.s.poll_interval_seconds:
                    self.poll_once()
                    last_poll = now
                if self._reconcile_due():
                    self.reconcile()
                if self.work_once() == 0:
                    time.sleep(2)
            except Exception:  # noqa: BLE001
                log.exception("sync loop error; continuing")
                time.sleep(10)

    def _reconcile_due(self) -> bool:
        now = _now()
        if now.hour != self.s.reconcile_hour_utc:
            return False
        with db.connect() as conn:
            last = db.get_state(conn, "last_reconcile")
        return not last or datetime.fromisoformat(last).date() != now.date()

    # ------------------------------------------------------------ blue/green index rebuild

    def rebuild_index(self, name: str, model: str | None = None, dim: int | None = None,
                      query_prefix: str | None = None, doc_prefix: str | None = None) -> int:
        """Build index `name` (e.g. a new embedding model or chunking) while the live index keeps
        serving. Live updates are written to both indexes during the build. Then call activate_index.
        Pages are re-fetched; chunks whose hash is unchanged in the live index are not re-embedded."""
        model = model or self.s.embed_model
        dim = dim or self.s.embed_dim
        with db.connect() as conn:
            db.ensure_index_table(conn, name, dim)
            db.set_index_meta(conn, name, model, dim,
                              self.s.embed_query_prefix if query_prefix is None else query_prefix,
                              self.s.embed_doc_prefix if doc_prefix is None else doc_prefix)
            writes = db.write_indexes(conn)
            if name not in writes:
                db.set_state(conn, "write_indexes", ",".join(writes + [name]))
            pids = [r["page_id"] for r in conn.execute(
                "SELECT page_id FROM pages WHERE status = 'current' ORDER BY page_id").fetchall()]
        for pid in pids:
            self.enqueue(pid, "force:rebuild", delay=0)
        return self.drain(max_seconds=24 * 3600)

    @staticmethod
    def drop_index(name: str) -> None:
        """Delete an index that isn't serving (e.g. a rebuild that lost its comparison)."""
        with db.connect() as conn:
            t = db.chunk_table(name)  # validates
            if name == db.active_index(conn):
                raise ValueError(f"{name} is the active index; activate another one first")
            db.set_state(conn, "write_indexes", ",".join(x for x in db.write_indexes(conn) if x != name))
            conn.execute(f"DROP TABLE IF EXISTS {t}")
            conn.execute("DELETE FROM sync_state WHERE key LIKE %s", (f"index:{name}:%",))

    @staticmethod
    def activate_index(name: str, drop_old: bool = False) -> None:
        with db.connect() as conn:
            old = db.active_index(conn)
            db.chunk_table(name)  # validates
            db.set_state(conn, "active_index", name)
            db.set_state(conn, "write_indexes", name)
            if drop_old and old != name:
                conn.execute(f"DROP TABLE IF EXISTS {db.chunk_table(old)}")
                conn.execute("DELETE FROM sync_state WHERE key LIKE %s", (f"index:{old}:%",))
