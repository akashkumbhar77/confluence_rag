"""End-to-end against real Postgres + pgvector, with an in-memory Confluence."""
from datetime import datetime, timedelta, timezone

import pytest

from rag import db
from rag.answer import Answerer
from rag.config import get_settings
from rag.providers import ExtractiveLLM, make_embedder
from rag.retrieval import Retriever
from rag.sync import queue
from rag.sync.engine import SyncEngine
from tests.fakes import FakeConfluence

ALL = ["HR", "ENG", "IT", "SALES"]


@pytest.fixture()
def env(clean_db):
    fc = FakeConfluence.from_seed()
    s = get_settings()
    eng = SyncEngine(s, fc)
    retr = Retriever(s, make_embedder(s))
    return fc, eng, retr, Answerer(retr, ExtractiveLLM())


def chunk_rows(page_id):
    with db.connect() as conn:
        return conn.execute("SELECT chunk_id, content, content_hash FROM chunks_v1 WHERE page_id = %s ORDER BY chunk_id",
                            (page_id,)).fetchall()


def page_status(page_id):
    with db.connect() as conn:
        r = conn.execute("SELECT status, version FROM pages WHERE page_id = %s", (page_id,)).fetchone()
        return (r["status"], r["version"]) if r else None


def top_titles(retr, q, spaces=ALL, k=3):
    return [h.title for h in retr.search(q, spaces, top_k=k).hits]


def test_full_sync_indexes_everything_and_answers(env):
    fc, eng, retr, ans = env
    out = eng.full_sync()
    assert out["queued"] == 19 and out["processed"] == 19
    with db.connect() as conn:
        assert conn.execute("SELECT count(*) AS n FROM pages WHERE status='current'").fetchone()["n"] == 19
        assert conn.execute("SELECT count(*) AS n FROM chunks_v1").fetchone()["n"] > 40
    assert top_titles(retr, "How many days of annual leave do I get?")[0] == "Leave Policy"
    assert "Deployment Process" in top_titles(retr, "Can I deploy to production on Friday?")
    a = ans.ask("Which VPN do we use?", ALL)
    assert a.found and a.citations[0].title == "VPN Setup Guide" and "tailscale" in a.answer.lower()
    # Second full sync: nothing changed, nothing re-indexed.
    assert eng.full_sync() == {"queued": 0, "processed": 0}


def test_edit_one_section_reembeds_only_that_chunk(env):
    fc, eng, retr, _ = env
    eng.full_sync()
    page = fc.by_title("Leave Policy")
    before = {r["chunk_id"]: r["content_hash"] for r in chunk_rows(page.id)}
    fc.edit(page.id, page.body.replace("24 days of paid annual leave", "26 days of paid annual leave"))
    eng.enqueue(page.id, "webhook:page_updated", delay=0)
    eng.drain()
    after = {r["chunk_id"]: r["content_hash"] for r in chunk_rows(page.id)}
    assert set(before) == set(after)
    changed = [cid for cid in after if after[cid] != before[cid]]
    assert len(changed) == 1
    assert page_status(page.id) == ("current", 2)
    hit = retr.search("annual leave days", ALL, top_k=1).hits[0]
    assert "26 days" in hit.content
    with db.connect() as conn:
        ev = conn.execute("SELECT detail, lag_seconds FROM sync_events WHERE kind='indexed' ORDER BY id DESC LIMIT 1").fetchone()
    assert ev["detail"]["embedded"] == 1 and ev["lag_seconds"] is not None and ev["lag_seconds"] < 60


def test_poll_finds_recent_edits(env):
    fc, eng, retr, _ = env
    eng.full_sync()
    page = fc.by_title("VPN Setup Guide")
    fc.edit(page.id, page.body.replace("Tailscale", "WireGuard"))
    assert eng.poll_once() == 1
    eng.drain()
    assert "WireGuard" in retr.search("which VPN", ["IT"], top_k=1).hits[0].content


def test_deleted_page_disappears_via_webhook_and_reconcile(env):
    fc, eng, retr, _ = env
    eng.full_sync()
    old = fc.by_title("Remote Work Guidelines (2023)")
    fc.delete(old.id)
    eng.enqueue(old.id, "webhook:page_trashed", delay=0)
    eng.drain()
    assert page_status(old.id)[0] == "deleted" and chunk_rows(old.id) == []
    # A delete we never heard about is caught by reconcile.
    other = fc.by_title("Pricing Tiers") if any(p.title == "Pricing Tiers" for p in fc.pages.values()) else fc.by_title("Ledgerly Pricing Tiers")
    fc.delete(other.id)
    found = eng.reconcile()
    assert found == {"missing": 1}
    eng.drain()
    assert page_status(other.id)[0] == "deleted"
    assert "Remote Work Guidelines (2023)" not in top_titles(retr, "remote work days internet reimbursement", k=8)


def test_restricted_pages_and_their_children_are_never_searchable(env):
    fc, eng, retr, ans = env
    secret = fc.add_page("HR", "Salary Bands 2027", "<p>Engineer L3 band is 40 to 55 lakh rupees.</p>", restricted=True)
    child = fc.add_page("HR", "Salary Band Exceptions", "<p>Exceptions to salary bands need CFO approval.</p>",
                        parent_id=secret.id)
    eng.full_sync()
    assert page_status(secret.id)[0] == "restricted"
    assert page_status(child.id)[0] == "restricted"
    assert chunk_rows(secret.id) == [] and chunk_rows(child.id) == []
    assert "Salary Bands 2027" not in top_titles(retr, "salary band lakh", k=8)
    # Restriction lifted (no version change): nightly reconcile notices and indexes it.
    fc.pages[secret.id].restricted = False
    found = eng.reconcile()
    assert found.get("restriction_changed") == 1
    eng.drain()
    assert page_status(secret.id)[0] == "current"


def test_restricting_a_parent_later_hides_existing_children(env):
    fc, eng, retr, _ = env
    parent = fc.add_page("ENG", "Security Incidents", "<p>Index of incidents.</p>")
    child = fc.add_page("ENG", "Incident 42", "<p>Leaked token rotated on 3 Dec.</p>", parent_id=parent.id)
    eng.full_sync()
    assert page_status(child.id)[0] == "current"
    fc.pages[parent.id].restricted = True
    eng.reconcile()
    eng.drain()
    assert page_status(parent.id)[0] == "restricted"
    assert page_status(child.id)[0] == "restricted" and chunk_rows(child.id) == []
    # Lifting the restriction brings the child back without waiting for another reconcile.
    fc.pages[parent.id].restricted = False
    eng.enqueue(parent.id, "webhook:permissions_updated", delay=0)
    eng.drain()
    assert page_status(parent.id)[0] == "current" and page_status(child.id)[0] == "current"
    assert chunk_rows(child.id) != []


def test_space_filter_and_abstain(env):
    fc, eng, retr, ans = env
    eng.full_sync()
    assert all(h.space_key == "IT" for h in retr.search("annual leave", ["IT"]).hits)
    assert ans.ask("annual leave", []).found is False


def test_debounce_and_generation_protect_against_lost_updates(env):
    fc, eng, retr, _ = env
    s = get_settings()
    with db.connect() as conn:
        for _ in range(5):  # five quick saves -> one job, pushed back each time
            queue.enqueue(conn, "p1", "webhook:x", 120, 900)
        row = conn.execute("SELECT generation, not_before > now() + interval '100 seconds' AS later FROM sync_jobs").fetchone()
        assert row["generation"] == 5 and row["later"]
        # Never later than first_seen + max debounce.
        conn.execute("UPDATE sync_jobs SET first_seen = now() - interval '901 seconds'")
        queue.enqueue(conn, "p1", "webhook:x", 120, 900)
        assert conn.execute("SELECT not_before <= now() + interval '2 seconds' AS soon FROM sync_jobs").fetchone()["soon"]
    with db.connect() as conn:
        (job,) = queue.claim(conn, 10)
        queue.enqueue(conn, "p1", "webhook:y", 0, 900)  # a new edit arrives while we work
        queue.complete(conn, job)
        left = conn.execute("SELECT locked_until, attempts FROM sync_jobs WHERE page_id='p1'").fetchone()
        assert left is not None and left["locked_until"] is None  # will run again
    with db.connect() as conn:
        (job,) = queue.claim(conn, 10)
        queue.complete(conn, job)
        assert conn.execute("SELECT count(*) AS n FROM sync_jobs").fetchone()["n"] == 0


def test_failures_back_off_and_go_dead(env, monkeypatch):
    fc, eng, retr, _ = env
    eng.s = eng.s.model_copy(update={"max_job_attempts": 2})

    def boom(_):
        raise RuntimeError("confluence down")

    monkeypatch.setattr(fc, "get_page", boom)
    eng.enqueue("123", "webhook:x", delay=0)
    eng.work_once()
    with db.connect() as conn:
        r = conn.execute("SELECT attempts, dead, not_before > now() AS later FROM sync_jobs").fetchone()
        assert r["attempts"] == 1 and not r["dead"] and r["later"]
        conn.execute("UPDATE sync_jobs SET not_before = now()")
    eng.work_once()
    with db.connect() as conn:
        assert conn.execute("SELECT dead FROM sync_jobs").fetchone()["dead"] is True
        assert queue.depth(conn)["dead"] == 1


def test_blue_green_rebuild(env):
    fc, eng, retr, _ = env
    eng.full_sync()
    n = eng.rebuild_index("v2", model="hash-test-2", dim=256)
    assert n == 19
    with db.connect() as conn:
        assert db.write_indexes(conn) == ["v1", "v2"]
        assert conn.execute("SELECT count(*) AS n FROM chunks_v2").fetchone()["n"] == \
               conn.execute("SELECT count(*) AS n FROM chunks_v1").fetchone()["n"]
        # v1 hashes unchanged, so nothing in v1 was re-embedded
        ev = conn.execute("SELECT sum((detail->>'embedded')::int) AS e FROM sync_events "
                          "WHERE kind='indexed' AND at > now() - interval '1 minute'").fetchone()
    SyncEngine.activate_index("v2", drop_old=True)
    with db.connect() as conn:
        assert db.active_index(conn) == "v2" and db.write_indexes(conn) == ["v2"]
        assert conn.execute("SELECT to_regclass('chunks_v1') AS t").fetchone()["t"] is None
    s2 = get_settings().model_copy(update={"embed_model": "hash-test-2", "embed_dim": 256})
    r2 = Retriever(s2, make_embedder(s2))
    assert r2.search("annual leave days", ALL, top_k=1).hits[0].title == "Leave Policy"


def test_rebuild_stores_prefixes_and_search_uses_them(env):
    fc, eng, retr, _ = env
    eng.full_sync()
    eng.rebuild_index("v2", model="hash-test", dim=512, query_prefix="q: ", doc_prefix="d: ")
    with db.connect() as conn:
        es = db.index_embed_settings(conn, "v2", get_settings())
        v1 = db.index_embed_settings(conn, "v1", get_settings())
        h1 = {r["chunk_id"]: r["content_hash"] for r in conn.execute("SELECT chunk_id, content_hash FROM chunks_v1")}
        h2 = {r["chunk_id"]: r["content_hash"] for r in conn.execute("SELECT chunk_id, content_hash FROM chunks_v2")}
    assert (es.embed_query_prefix, es.embed_doc_prefix) == ("q: ", "d: ")
    assert (v1.embed_query_prefix, v1.embed_doc_prefix) == ("", "")  # v1 untouched
    assert h1.keys() == h2.keys() and all(h1[k] != h2[k] for k in h1)  # prefix is part of the hash
    r2 = Retriever(get_settings(), index="v2")  # no embedder given: built from v2's stored settings
    with db.connect() as conn:
        assert r2._embedder_for(conn, "v2").query_prefix == "q: "
    assert r2.search("annual leave days", ALL, top_k=1).hits[0].title == "Leave Policy"


def test_reranker_reorders_whole_pool(env):
    fc, eng, _, _ = env
    eng.full_sync()

    class PreferVPN:
        calls = []

        def score(self, question, passages):
            self.calls.append(len(passages))
            return [1.0 if "Tailscale" in p else 0.0 for p in passages]

    rr = PreferVPN()
    r = Retriever(get_settings(), reranker=rr)
    hits = r.search("annual leave days", ALL, top_k=3).hits
    assert hits[0].title == "VPN Setup Guide" and hits[0].rerank_score == 1.0
    assert rr.calls[0] > 12  # scored the fused pool, not just the top_k*4 slice
    assert len({h.page_id for h in hits if h.title == "VPN Setup Guide"}) == 1


def test_drop_index(env):
    fc, eng, _, _ = env
    eng.full_sync()
    eng.rebuild_index("v2", model="hash-test-2", dim=256)
    with pytest.raises(ValueError):
        SyncEngine.drop_index("v1")  # active
    SyncEngine.drop_index("v2")
    with db.connect() as conn:
        assert db.write_indexes(conn) == ["v1"]
        assert conn.execute("SELECT to_regclass('chunks_v2') AS t").fetchone()["t"] is None
        assert db.get_state(conn, "index:v2:model") is None


class _Backwards:
    """A reranker that dislikes whatever mentions leave."""

    def __init__(self):
        self.calls = 0

    def score(self, question, passages):
        self.calls += 1
        return [-1.0 if "leave" in p.lower() else 1.0 for p in passages]


def test_best_match_of_each_search_survives_a_bad_reranker(env):
    fc, eng, _, _ = env
    eng.full_sync()
    s, q = get_settings().model_copy(update={"expand_pages": 0}), "How many days of annual leave do I get?"
    keep = Retriever(s, reranker=_Backwards())
    off = Retriever(s.model_copy(update={"rerank_keep_top": 0}), reranker=_Backwards())
    assert "Leave Policy" not in [h.title for h in off.search(q, ALL, top_k=3).hits]
    hits = keep.search(q, ALL, top_k=3).hits
    assert "Leave Policy" in [h.title for h in hits]
    assert 3 < len(hits) <= 3 + 2 * s.rerank_keep_top and len({h.chunk_id for h in hits}) == len(hits)
    assert {h.space_key for h in keep.search(q, ["IT"]).hits} <= {"IT"}


def test_reranker_is_skipped_for_non_latin_questions(env):
    fc, eng, _, _ = env
    eng.full_sync()
    s, rr = get_settings(), _Backwards()
    Retriever(s, reranker=rr).search("मुझे leave policy में कितनी छुट्टियाँ मिलती हैं?", ALL)
    assert rr.calls == 0
    Retriever(s, reranker=rr).search("mujhe kitni leave milti hai?", ALL)
    assert rr.calls == 1
    Retriever(s.model_copy(update={"rerank_latin_only": False}), reranker=rr).search("कितनी छुट्टियाँ?", ALL)
    assert rr.calls == 2


def test_best_pages_are_sent_whole_within_the_allowed_spaces(env):
    fc, eng, _, _ = env
    eng.full_sync()
    s, q = get_settings(), "annual leave days"
    leave = {r["chunk_id"] for r in chunk_rows(fc.by_title("Leave Policy").id)}
    got = lambda **kw: Retriever(s.model_copy(update=kw)).search(q, ["HR"], top_k=1).hits
    assert len(got(expand_pages=0)) == 1
    assert {h.chunk_id for h in got()} == leave and len(got()) == len(leave) > 1
    assert len(got(expand_max_chars=100)) == 1  # long pages are not expanded
    assert {h.space_key for h in got()} == {"HR"}


def test_keyword_search_weights_rare_words_and_respects_spaces(env):
    fc, eng, retr, _ = env
    rare = fc.add_page("ENG", "Zebra", "<p>The zebra service runs here.</p>")
    for i in range(6):
        fc.add_page("ENG", f"Common {i}", "<p>The service is a service, a service and again a service.</p>")
    eng.full_sync()
    with db.connect() as conn:
        rows = retr._keyword(conn, "chunks_v1", "zebra service", ["ENG"], 10)
        assert rows[0]["chunk_id"].startswith(rare.id + ":") and len(rows) > 3
        assert [r["rank"] for r in rows] == sorted((r["rank"] for r in rows), reverse=True)
        assert retr._keyword(conn, "chunks_v1", "zebra", ["HR"], 10) == []
        for odd in ("the of", "", "a' & | ! :* \\\\ ( ) -- ;", "<->"):
            assert isinstance(retr._keyword(conn, "chunks_v1", odd, ["ENG"], 10), list)
