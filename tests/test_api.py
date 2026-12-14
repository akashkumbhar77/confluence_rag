import json

import pytest
from fastapi.testclient import TestClient

from rag import db
from rag.api import create_app
from rag.config import get_settings
from rag.sync.engine import SyncEngine
from tests.fakes import FakeConfluence


@pytest.fixture()
def setup(clean_db, tmp_path):
    fc = FakeConfluence.from_seed()
    eng = SyncEngine(get_settings(), fc)
    eng.full_sync()
    policy = tmp_path / "policy.json"
    policy.write_text(json.dumps({"default": ["HR", "IT"], "users": {"eng-lead": ["*"]}}))
    s = get_settings().model_copy(update={"access_policy_file": str(policy)})
    with TestClient(create_app(s)) as client:
        yield client, fc, eng


def test_ask_requires_key_and_respects_policy(setup):
    client, fc, eng = setup
    assert client.post("/ask", json={"question": "leave days"}).status_code == 401
    r = client.post("/ask", headers={"X-API-Key": "test-key"},
                    json={"question": "Can I deploy on Friday?", "user_id": "someone", "debug": True})
    body = r.json()
    assert r.status_code == 200 and body["searched_spaces"] == ["HR", "IT"]
    assert all(c["space"] in ("People & HR", "IT Help") for c in body["citations"])
    r = client.post("/ask", headers={"X-API-Key": "test-key"},
                    json={"question": "Can I deploy on Friday?", "user_id": "eng-lead"})
    assert r.json()["citations"][0]["title"] == "Deployment Process"


def test_webhook_queues_and_worker_indexes(setup):
    client, fc, eng = setup
    page = fc.by_title("Expense Reimbursement")
    fc.edit(page.id, page.body.replace("₹3,000 per person", "₹3,500 per person"))
    assert client.post("/webhooks/confluence", json={"page": {"id": page.id}}).status_code == 401
    r = client.post("/webhooks/confluence?secret=hook-secret", json={"eventType": "page_updated", "page": {"id": page.id}})
    assert r.json() == {"queued": True, "page_id": page.id}
    assert eng.drain() == 1
    r = client.post("/ask", headers={"X-API-Key": "test-key"}, json={"question": "client meals limit per person"})
    assert "3,500" in r.json()["answer"]


def test_status_and_reindex_are_admin_only(setup):
    client, fc, eng = setup
    assert client.get("/status").status_code == 401
    st = client.get("/status", headers={"Authorization": "Bearer admin-token"}).json()
    assert st["pages"]["current"] == 19 and st["chunks"] > 40 and st["queue"]["pending"] == 0
    r = client.post("/admin/reindex", headers={"Authorization": "Bearer admin-token"}, json={"space_key": "IT"})
    assert r.json() == {"queued": 4}
    assert eng.drain() == 4
    assert client.get("/health").json() == {"ok": True}
