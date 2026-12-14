"""Debounced job queue in Postgres (one row per page, FOR UPDATE SKIP LOCKED).

* Many events for the same page collapse into one job.
* Each new event pushes the job back by DEBOUNCE_SECONDS, but never past
  first_seen + MAX_DEBOUNCE_SECONDS, so a page edited all day still gets indexed.
* `generation` changes on every event. A worker only deletes the job if the generation it
  processed is still current; otherwise the newer event is processed again. No lost updates.
"""
from __future__ import annotations

from dataclasses import dataclass

import psycopg


@dataclass(frozen=True)
class Job:
    page_id: str
    generation: int
    attempts: int
    reason: str


def enqueue(conn: psycopg.Connection, page_id: str, reason: str, delay_seconds: int, max_delay_seconds: int) -> None:
    conn.execute(
        """
        INSERT INTO sync_jobs (page_id, reason, not_before)
        VALUES (%(p)s, %(r)s, now() + make_interval(secs => %(d)s))
        ON CONFLICT (page_id) DO UPDATE SET
            reason     = EXCLUDED.reason,
            generation = sync_jobs.generation + 1,
            not_before = LEAST(now() + make_interval(secs => %(d)s),
                               sync_jobs.first_seen + make_interval(secs => %(m)s)),
            attempts   = CASE WHEN sync_jobs.dead THEN 0 ELSE sync_jobs.attempts END,
            dead       = false
        """,
        {"p": page_id, "r": reason, "d": delay_seconds, "m": max_delay_seconds},
    )


def claim(conn: psycopg.Connection, limit: int, lease_seconds: int = 600) -> list[Job]:
    rows = conn.execute(
        """
        WITH c AS (
            SELECT page_id FROM sync_jobs
            WHERE NOT dead AND not_before <= now()
              AND (locked_until IS NULL OR locked_until < now())
            ORDER BY not_before
            LIMIT %s
            FOR UPDATE SKIP LOCKED
        )
        UPDATE sync_jobs j
        SET locked_until = now() + make_interval(secs => %s), attempts = j.attempts + 1
        FROM c WHERE j.page_id = c.page_id
        RETURNING j.page_id, j.generation, j.attempts, j.reason
        """,
        (limit, lease_seconds),
    ).fetchall()
    return [Job(r["page_id"], r["generation"], r["attempts"], r["reason"]) for r in rows]


def complete(conn: psycopg.Connection, job: Job) -> None:
    cur = conn.execute(
        "DELETE FROM sync_jobs WHERE page_id = %s AND generation = %s", (job.page_id, job.generation)
    )
    if cur.rowcount == 0:
        # A newer event arrived while we worked: release it so it runs again.
        conn.execute(
            "UPDATE sync_jobs SET locked_until = NULL, attempts = 0 WHERE page_id = %s", (job.page_id,)
        )


def fail(conn: psycopg.Connection, job: Job, error: str, max_attempts: int) -> None:
    backoff = min(60 * 2 ** (job.attempts - 1), 3600)
    conn.execute(
        """
        UPDATE sync_jobs
        SET locked_until = NULL, last_error = %s,
            not_before = now() + make_interval(secs => %s),
            dead = attempts >= %s
        WHERE page_id = %s
        """,
        (error[:2000], backoff, max_attempts, job.page_id),
    )


def depth(conn: psycopg.Connection) -> dict[str, int]:
    r = conn.execute(
        """SELECT count(*) FILTER (WHERE NOT dead) AS pending,
                  count(*) FILTER (WHERE NOT dead AND not_before <= now()) AS ready,
                  count(*) FILTER (WHERE dead) AS dead
           FROM sync_jobs"""
    ).fetchone()
    return dict(r)
