"""HTTP API.

POST /ask                   answer a question (X-API-Key)
POST /webhooks/confluence   Confluence page events -> sync queue (X-Webhook-Secret or ?secret=)
POST /admin/reindex         queue a page, a space or everything (Authorization: Bearer ADMIN_TOKEN)
GET  /status                index size, queue depth, freshness lag (Bearer ADMIN_TOKEN)
GET  /health                liveness + database check

Run: uvicorn rag.api:app --host 0.0.0.0 --port 8000
"""
from __future__ import annotations

import hmac
import logging
from contextlib import asynccontextmanager
from typing import Any, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from . import db, status
from .access import AccessPolicy
from .answer import Answerer
from .config import Settings, get_settings
from .providers import make_llm
from .rerank import make_reranker
from .retrieval import Retriever
from .sync import queue

log = logging.getLogger(__name__)


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(max_length=4000)


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    user_id: str | None = None
    groups: list[str] = Field(default_factory=list)
    history: list[Turn] = Field(default_factory=list, max_length=10)  # earlier turns, oldest first
    debug: bool = False


class ReindexRequest(BaseModel):
    page_id: str | None = None
    space_key: str | None = None
    all: bool = False


def _eq(a: str, b: str) -> bool:
    return bool(a) and bool(b) and hmac.compare_digest(a.encode(), b.encode())


def create_app(settings: Settings | None = None, answerer: Answerer | None = None) -> FastAPI:
    s = settings or get_settings()
    state: dict[str, Any] = {}

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        db.migrate()
        if answerer is None:
            state["answerer"] = Answerer(Retriever(s, reranker=make_reranker(s)), make_llm(s),
                                         retry_not_found=s.retry_not_found)
        else:
            state["answerer"] = answerer
        state["policy"] = AccessPolicy.load(s.confluence_spaces, s.access_policy_file)
        yield
        db.close_pool()

    app = FastAPI(title="Confluence RAG", version="0.1.0", lifespan=lifespan)

    def require_api_key(x_api_key: str = Header(default="")) -> None:
        if not any(_eq(x_api_key, k) for k in s.api_keys):
            raise HTTPException(401, "invalid API key")

    def require_admin(authorization: str = Header(default="")) -> None:
        token = authorization.removeprefix("Bearer ").strip()
        if not _eq(token, s.admin_token):
            raise HTTPException(401, "invalid admin token")

    @app.get("/health")
    def health() -> dict:
        with db.connect() as conn:
            conn.execute("SELECT 1")
        return {"ok": True}

    @app.post("/ask", dependencies=[Depends(require_api_key)])
    async def ask(req: AskRequest) -> dict:
        spaces = state["policy"].spaces_for(req.user_id, req.groups)
        ans = await run_in_threadpool(state["answerer"].ask, req.question, spaces, req.debug,
                                      [t.model_dump() for t in req.history])
        out = ans.to_dict()
        out["searched_spaces"] = spaces
        return out

    @app.post("/webhooks/confluence")
    async def webhook(request: Request, x_webhook_secret: str = Header(default=""),
                      secret: str = Query(default="")) -> dict:
        if not (_eq(x_webhook_secret, s.webhook_secret) or _eq(secret, s.webhook_secret)):
            raise HTTPException(401, "bad secret")
        payload = await request.json()
        page_id = _extract_page_id(payload)
        if not page_id:
            return {"queued": False, "reason": "no page id in payload"}
        event = str(payload.get("eventType") or payload.get("event") or payload.get("webhookEvent") or "event")
        with db.connect() as conn:
            queue.enqueue(conn, page_id, f"webhook:{event}", s.debounce_seconds, s.max_debounce_seconds)
        return {"queued": True, "page_id": page_id}

    @app.post("/admin/reindex", dependencies=[Depends(require_admin)])
    def reindex(req: ReindexRequest) -> dict:
        with db.connect() as conn:
            if req.page_id:
                ids = [req.page_id]
            elif req.space_key:
                ids = [r["page_id"] for r in conn.execute(
                    "SELECT page_id FROM pages WHERE space_key = %s AND status <> 'deleted'", (req.space_key,))]
            elif req.all:
                ids = [r["page_id"] for r in conn.execute("SELECT page_id FROM pages WHERE status <> 'deleted'")]
            else:
                raise HTTPException(400, "give page_id, space_key or all=true")
            for pid in ids:
                queue.enqueue(conn, pid, "force:admin", 0, s.max_debounce_seconds)
        return {"queued": len(ids)}

    @app.get("/status", dependencies=[Depends(require_admin)])
    def get_status() -> dict:
        return status.collect()

    return app


def _extract_page_id(payload: dict) -> str | None:
    """Accept Forge/Connect/Automation payload shapes: page.id, content.id, or a top-level id."""
    for key in ("page", "content"):
        obj = payload.get(key)
        if isinstance(obj, dict) and obj.get("id"):
            if key == "content" and obj.get("type") not in (None, "page"):
                return None
            return str(obj["id"])
    for key in ("pageId", "contentId", "id"):
        if payload.get(key):
            return str(payload[key])
    return None


def __getattr__(name: str):  # lazily build `app` so importing this module has no side effects
    if name == "app":
        return create_app()
    raise AttributeError(name)
