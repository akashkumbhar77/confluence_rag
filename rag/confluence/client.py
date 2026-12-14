"""Confluence Cloud REST client (API v2 for pages/spaces, v1 for CQL search and restrictions)."""
from __future__ import annotations

import logging
import random
import time
from datetime import datetime
from typing import Any, Iterable, Iterator
from zoneinfo import ZoneInfo

import httpx

from ..config import Settings
from .models import Page, PageSummary, Space

log = logging.getLogger(__name__)

RETRY_STATUSES = {429, 500, 502, 503, 504}


class ConfluenceError(RuntimeError):
    pass


class ConfluenceClient:
    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None):
        if not settings.confluence_base_url:
            raise ConfluenceError("CONFLUENCE_BASE_URL is not set")
        self.base = settings.confluence_base_url  # .../wiki
        self.tz = ZoneInfo(settings.confluence_timezone)
        self._http = httpx.Client(
            base_url=self.base,
            auth=(settings.confluence_email, settings.confluence_api_token),
            headers={"Accept": "application/json"},
            timeout=httpx.Timeout(30.0, connect=10.0),
            transport=transport,
        )
        self._spaces_by_id: dict[str, Space] = {}
        self.max_retries = 5

    # ------------------------------------------------------------ HTTP plumbing

    def _request(self, method: str, url: str, **kw) -> httpx.Response:
        for attempt in range(self.max_retries + 1):
            try:
                resp = self._http.request(method, url, **kw)
            except httpx.TransportError as e:
                if attempt == self.max_retries:
                    raise ConfluenceError(f"{method} {url}: {e}") from e
                self._sleep(attempt, None)
                continue
            if resp.status_code in RETRY_STATUSES and attempt < self.max_retries:
                self._sleep(attempt, resp.headers.get("Retry-After"))
                continue
            return resp
        raise ConfluenceError(f"{method} {url}: retries exhausted")  # pragma: no cover

    @staticmethod
    def _sleep(attempt: int, retry_after: str | None) -> None:
        if retry_after:
            try:
                time.sleep(min(float(retry_after), 60.0))
                return
            except ValueError:
                pass
        time.sleep(min(2**attempt, 30) + random.random())

    def _get_json(self, url: str, params: dict | None = None) -> dict[str, Any]:
        resp = self._request("GET", url, params=params)
        if resp.status_code >= 400:
            raise ConfluenceError(f"GET {url} -> {resp.status_code}: {resp.text[:300]}")
        return resp.json()

    def _paginate(self, url: str, params: dict | None = None) -> Iterator[dict]:
        """Follow `_links.next` cursors (v1 and v2 both use them)."""
        data = self._get_json(url, params)
        while True:
            yield from data.get("results", [])
            nxt = (data.get("_links") or {}).get("next")
            if not nxt:
                return
            # next links are relative to the site root (/wiki/...); strip the /wiki prefix.
            if nxt.startswith("/wiki/"):
                nxt = nxt[len("/wiki"):]
            data = self._get_json(nxt)

    # ------------------------------------------------------------ spaces & pages

    def list_spaces(self, keys: list[str]) -> dict[str, Space]:
        out: dict[str, Space] = {}
        for item in self._paginate("/api/v2/spaces", {"keys": ",".join(keys), "limit": 250}):
            sp = Space(id=str(item["id"]), key=item["key"], name=item.get("name") or item["key"])
            out[sp.key] = sp
            self._spaces_by_id[sp.id] = sp
        return out

    def iter_space_pages(self, space: Space) -> Iterable[PageSummary]:
        for item in self._paginate(
            f"/api/v2/spaces/{space.id}/pages", {"limit": 250, "status": "current"}
        ):
            yield PageSummary(
                id=str(item["id"]),
                title=item.get("title") or "",
                version=int((item.get("version") or {}).get("number") or 0),
                parent_id=str(item["parentId"]) if item.get("parentId") else None,
                space_key=space.key,
            )

    def get_page(self, page_id: str) -> Page | None:
        resp = self._request(
            "GET",
            f"/api/v2/pages/{page_id}",
            params={"body-format": "storage", "include-labels": "true"},
        )
        if resp.status_code in (403, 404):
            return None
        if resp.status_code >= 400:
            raise ConfluenceError(f"get_page {page_id} -> {resp.status_code}: {resp.text[:300]}")
        d = resp.json()
        if d.get("status") != "current":
            return None
        space = self._spaces_by_id.get(str(d.get("spaceId")))
        version = d.get("version") or {}
        created = version.get("createdAt")
        labels = [l.get("name", "") for l in ((d.get("labels") or {}).get("results") or [])]
        webui = (d.get("_links") or {}).get("webui", "")
        return Page(
            id=str(d["id"]),
            title=d.get("title") or "",
            space_key=space.key if space else "",
            space_name=space.name if space else "",
            version=int(version.get("number") or 0),
            last_modified=datetime.fromisoformat(created.replace("Z", "+00:00")) if created else None,
            parent_id=str(d["parentId"]) if d.get("parentId") else None,
            body_storage=((d.get("body") or {}).get("storage") or {}).get("value", ""),
            url=f"{self.base}{webui}" if webui else "",
            labels=[l for l in labels if l],
        )

    def is_read_restricted(self, page_id: str) -> bool:
        resp = self._request("GET", f"/rest/api/content/{page_id}/restriction/byOperation/read")
        if resp.status_code == 404:
            return False
        if resp.status_code >= 400:
            # Fail closed: if we can't tell, treat as restricted.
            log.warning("restriction check failed for %s: %s", page_id, resp.status_code)
            return True
        r = resp.json().get("restrictions") or {}
        users = (r.get("user") or {}).get("size", 0) or len((r.get("user") or {}).get("results", []))
        groups = (r.get("group") or {}).get("size", 0) or len((r.get("group") or {}).get("results", []))
        return bool(users or groups)

    def search_modified_since(self, space_keys: list[str], since: datetime) -> list[str]:
        # CQL compares dates in the API user's profile timezone, minute precision.
        local = since.astimezone(self.tz).strftime("%Y-%m-%d %H:%M")
        spaces = ",".join(f'"{k}"' for k in space_keys)
        cql = f'type=page AND space in ({spaces}) AND lastmodified >= "{local}" ORDER BY lastmodified ASC'
        ids: list[str] = []
        for item in self._paginate("/rest/api/search", {"cql": cql, "limit": 100}):
            content = item.get("content") or {}
            if content.get("id"):
                ids.append(str(content["id"]))
        return ids

    def close(self) -> None:
        self._http.close()
