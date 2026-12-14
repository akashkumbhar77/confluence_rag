"""Health and freshness numbers for /status and `rag status`."""
from __future__ import annotations

from . import db
from .sync import queue


def collect() -> dict:
    with db.connect() as conn:
        idx = db.active_index(conn)
        t = db.chunk_table(idx)
        pages = conn.execute("SELECT status, count(*) AS n FROM pages GROUP BY status").fetchall()
        chunks = conn.execute(f"SELECT count(*) AS n FROM {t}").fetchone()["n"]
        lag = conn.execute(
            """SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY lag_seconds) AS p50,
                      percentile_cont(0.95) WITHIN GROUP (ORDER BY lag_seconds) AS p95,
                      count(*) AS n
               FROM sync_events WHERE kind = 'indexed' AND lag_seconds IS NOT NULL
                 AND at > now() - interval '24 hours'"""
        ).fetchone()
        events = conn.execute(
            """SELECT kind, count(*) AS n FROM sync_events
               WHERE at > now() - interval '24 hours' GROUP BY kind"""
        ).fetchall()
        last_rec = conn.execute(
            """SELECT detail, at FROM sync_events WHERE kind = 'reconcile_found' ORDER BY at DESC LIMIT 1"""
        ).fetchone()
        return {
            "active_index": idx,
            "write_indexes": db.write_indexes(conn),
            "embed_model": db.get_state(conn, f"index:{idx}:model"),
            "pages": {r["status"]: r["n"] for r in pages},
            "chunks": chunks,
            "queue": queue.depth(conn),
            "freshness_lag_seconds_24h": {
                "p50": round(lag["p50"], 1) if lag["p50"] is not None else None,
                "p95": round(lag["p95"], 1) if lag["p95"] is not None else None,
                "samples": lag["n"],
            },
            "events_24h": {r["kind"]: r["n"] for r in events},
            "last_poll_cursor": db.get_state(conn, "poll_cursor"),
            "last_reconcile": {
                "at": last_rec["at"].isoformat() if last_rec else None,
                # Non-zero here on a normal day means webhooks/polling missed changes.
                "found": (last_rec["detail"] or {}).get("total") if last_rec else None,
            },
        }
