from datetime import datetime, timezone

import httpx
import pytest
import respx

from rag.config import Settings
from rag.confluence.client import ConfluenceClient

BASE = "https://acme.atlassian.net/wiki"


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setattr("rag.confluence.client.time.sleep", lambda *_: None)
    s = Settings(confluence_base_url=BASE + "/", confluence_email="a@b.c", confluence_api_token="t",
                 confluence_spaces=["HR"], confluence_timezone="Asia/Kolkata")
    return ConfluenceClient(s)


@respx.mock
def test_spaces_pages_and_pagination(client):
    respx.get(f"{BASE}/api/v2/spaces").respond(json={"results": [{"id": 557058, "key": "HR", "name": "People & HR"}]})
    respx.get(f"{BASE}/api/v2/spaces/557058/pages", params={"cursor": "abc"}).respond(
        json={"results": [{"id": "3", "title": "C", "version": {"number": 1}}]})
    respx.get(f"{BASE}/api/v2/spaces/557058/pages").respond(json={
        "results": [{"id": "1", "title": "A", "version": {"number": 4}, "parentId": "9"}],
        "_links": {"next": "/wiki/api/v2/spaces/557058/pages?cursor=abc"}})
    spaces = client.list_spaces(["HR"])
    assert spaces["HR"].name == "People & HR"
    pages = list(client.iter_space_pages(spaces["HR"]))
    assert [(p.id, p.version, p.parent_id) for p in pages] == [("1", 4, "9"), ("3", 1, None)]


@respx.mock
def test_get_page_parses_and_handles_missing(client):
    respx.get(f"{BASE}/api/v2/spaces").respond(json={"results": [{"id": "557058", "key": "HR", "name": "People & HR"}]})
    client.list_spaces(["HR"])
    respx.get(f"{BASE}/api/v2/pages/786433").respond(json={
        "id": "786433", "status": "current", "title": "Leave Policy", "spaceId": "557058", "parentId": "557228",
        "version": {"number": 3, "createdAt": "2026-12-14T09:17:39.059Z"},
        "body": {"storage": {"value": "<p>24 days</p>"}},
        "labels": {"results": [{"name": "policy"}]},
        "_links": {"webui": "/spaces/HR/pages/786433/Leave+Policy"}})
    respx.get(f"{BASE}/api/v2/pages/404404").respond(404)
    respx.get(f"{BASE}/api/v2/pages/777").respond(json={"id": "777", "status": "trashed", "title": "x"})
    p = client.get_page("786433")
    assert (p.title, p.space_key, p.version, p.labels) == ("Leave Policy", "HR", 3, ["policy"])
    assert p.url == f"{BASE}/spaces/HR/pages/786433/Leave+Policy"
    assert p.last_modified == datetime(2026, 12, 14, 9, 17, 39, 59000, tzinfo=timezone.utc)
    assert client.get_page("404404") is None
    assert client.get_page("777") is None


@respx.mock
def test_retries_on_429_then_succeeds(client):
    route = respx.get(f"{BASE}/api/v2/spaces").mock(side_effect=[
        httpx.Response(429, headers={"Retry-After": "1"}), httpx.Response(503),
        httpx.Response(200, json={"results": []})])
    assert client.list_spaces(["HR"]) == {}
    assert route.call_count == 3


@respx.mock
def test_restrictions_and_cql(client):
    respx.get(f"{BASE}/rest/api/content/1/restriction/byOperation/read").respond(
        json={"restrictions": {"user": {"results": [], "size": 0}, "group": {"results": [{"name": "hr"}], "size": 1}}})
    respx.get(f"{BASE}/rest/api/content/2/restriction/byOperation/read").respond(
        json={"restrictions": {"user": {"results": [], "size": 0}, "group": {"results": [], "size": 0}}})
    respx.get(f"{BASE}/rest/api/content/3/restriction/byOperation/read").respond(500)
    assert client.is_read_restricted("1") is True
    assert client.is_read_restricted("2") is False
    client.max_retries = 0
    assert client.is_read_restricted("3") is True  # fail closed

    route = respx.get(f"{BASE}/rest/api/search").respond(json={"results": [{"content": {"id": "5"}}, {"content": {}}]})
    ids = client.search_modified_since(["HR", "IT"], datetime(2026, 12, 14, 9, 0, tzinfo=timezone.utc))
    assert ids == ["5"]
    cql = route.calls[0].request.url.params["cql"]
    assert cql == 'type=page AND space in ("HR","IT") AND lastmodified >= "2026-12-14 14:30" ORDER BY lastmodified ASC'
