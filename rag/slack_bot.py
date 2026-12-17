"""Slack bot: answers @mentions (in a thread) and direct messages by calling the RAG API.

Runs in Socket Mode (an outbound websocket), so it needs no public URL.

Who sees the answer decides what may be searched:
* Direct message: only the asker sees it, so their own access applies. They are identified by Slack
  email (falling back to their Slack user ID), which the API's access policy maps to spaces.
* Channel: everyone there sees it, so only the policy's "default" spaces are searched, whoever asks.

Run: rag slack   (needs SLACK_BOT_TOKEN, SLACK_APP_TOKEN, RAG_API_URL and an API key; the API
must be running). Create the Slack app from slack/manifest.yaml.
"""
from __future__ import annotations

import logging
import re
import threading
import time
from typing import Any, Callable

import httpx

from .config import Settings

log = logging.getLogger(__name__)

THINKING = ":mag: Searching Confluence…"
API_DOWN = ":warning: I can't reach the knowledge base right now. Please try again in a few minutes."
NOT_A_QUESTION = "Ask me a question about our Confluence docs, e.g. _How many days of annual leave do I get?_"
CHANNEL_HINT = ("In channels I only search pages that everyone can read. "
                "Send me a direct message to search everything you have access to.")
HISTORY_TURNS = 6  # earlier messages sent along with a DM question
HISTORY_SECONDS = 30 * 60  # outside a thread, older messages are another conversation
MAX_TEXT = 2900  # Slack section blocks hold 3000 characters

_MENTION = re.compile(r"<@[A-Z0-9]+>")


# ------------------------------------------------------------------ formatting (pure)

def clean_question(text: str) -> str:
    """Drop bot mentions and surrounding whitespace."""
    return _MENTION.sub("", text or "").strip()


def to_mrkdwn(md: str) -> str:
    """The answer model writes Markdown; Slack wants mrkdwn."""
    out = []
    for line in md.splitlines():
        m = re.match(r"^(\s*)[*-]\s+(.*)$", line)  # "*   item" / "- item" -> "• item"
        if m:
            indent = "    " * (len(m.group(1)) // 2)
            line = f"{indent}• {m.group(2)}"
        m = re.match(r"^#{1,6}\s+(.*)$", line)  # headings -> bold line
        if m:
            line = f"**{m.group(1)}**"
        out.append(line)
    text = "\n".join(out)
    text = re.sub(r"\*\*(.+?)\*\*", r"*\1*", text)  # **bold** -> *bold*
    text = re.sub(r"\[([^\]\[]+)\]\((https?://[^)\s]+)\)", r"<\2|\1>", text)  # [t](url) -> <url|t>
    return text


def _date(iso: str | None) -> str:
    return iso[:10] if iso else "unknown date"


def answer_blocks(ans: dict) -> tuple[str, list[dict]]:
    """Slack fallback text + blocks for an /ask response."""
    body = to_mrkdwn(ans.get("answer") or "")
    if len(body) > MAX_TEXT:
        body = body[:MAX_TEXT].rsplit("\n", 1)[0] + "\n…"
    blocks: list[dict] = [{"type": "section", "text": {"type": "mrkdwn", "text": body}}]
    cites = ans.get("citations") or []
    if cites:
        # A "not found" answer can still point at pages the model judged related: show them, labelled.
        label = "" if ans.get("found") else "Related: "
        lines = [f"{label}[{c['n']}] <{c['url']}|{c['title']}> · {c['space']} · updated {_date(c.get('last_modified'))}"
                 if c.get("url") else f"{label}[{c['n']}] {c['title']} · {c['space']}"
                 for c in cites]
        # Context blocks take at most 10 elements; one element per source keeps links readable.
        blocks.append({"type": "context", "elements": [{"type": "mrkdwn", "text": t} for t in lines[:10]]})
    return body, blocks


# ------------------------------------------------------------------ identity

class Identity:
    """Slack user -> policy user_id (lower-case email, else the Slack user ID). Cached."""

    def __init__(self, client: Any, ttl_seconds: int = 3600):
        self.client = client
        self.ttl = ttl_seconds
        self._cache: dict[str, tuple[float, str]] = {}
        self._lock = threading.Lock()

    def user_id(self, slack_user: str) -> str:
        with self._lock:
            hit = self._cache.get(slack_user)
            if hit and time.monotonic() - hit[0] < self.ttl:
                return hit[1]
        uid = slack_user
        try:
            profile = self.client.users_info(user=slack_user)["user"]["profile"]
            if profile.get("email"):
                uid = profile["email"].lower()
        except Exception:  # noqa: BLE001 - missing scope or API hiccup: fall back to the ID
            log.warning("could not look up email for %s; using the Slack ID", slack_user, exc_info=True)
        with self._lock:
            self._cache[slack_user] = (time.monotonic(), uid)
        return uid


# ------------------------------------------------------------------ RAG API client

class RagClient:
    def __init__(self, base_url: str, api_key: str, timeout: float = 180):
        self.http = httpx.Client(base_url=base_url.rstrip("/"), timeout=timeout,
                                 headers={"X-API-Key": api_key})

    def ask(self, question: str, user_id: str | None, history: list[dict] | None = None) -> dict:
        """user_id None: the API searches only the policy's default spaces."""
        r = self.http.post("/ask", json={"question": question, "user_id": user_id, "history": history or []})
        r.raise_for_status()
        return r.json()


# ------------------------------------------------------------------ conversation

def dm_history(client: Any, channel: str, ts: str, thread_ts: str | None) -> list[dict]:
    """Earlier messages of this DM, oldest first, so "and for iOS?" can be understood.

    In a thread: that thread. Otherwise: the last half hour. Read from Slack each time, stored nowhere.
    Only for DMs: people in a channel must not get answers shaped by what others can't see.
    """
    try:
        if thread_ts:
            msgs = client.conversations_replies(channel=channel, ts=thread_ts, latest=ts, limit=200)["messages"]
        else:
            msgs = client.conversations_history(channel=channel, latest=ts, limit=3 * HISTORY_TURNS,
                                                oldest=f"{float(ts) - HISTORY_SECONDS:.6f}")["messages"]
    except Exception:  # noqa: BLE001 - answer without the history
        log.warning("could not read the conversation; answering without it", exc_info=True)
        return []
    turns = []
    for m in sorted(msgs, key=lambda m: float(m["ts"])):
        text = clean_question(m.get("text", ""))
        if float(m["ts"]) >= float(ts) or m.get("subtype") not in (None, "bot_message") or not text:
            continue
        if text in (THINKING, API_DOWN, NOT_A_QUESTION):
            continue
        turns.append({"role": "assistant" if m.get("bot_id") else "user", "text": text[:MAX_TEXT]})
    return turns[-HISTORY_TURNS:]


# ------------------------------------------------------------------ one question, end to end

def answer_in_slack(client: Any, ask: Callable[..., dict], identity: Identity, *,
                    channel: str, thread_ts: str | None, slack_user: str, text: str,
                    private: bool = False, ts: str | None = None) -> None:
    """Post a placeholder, ask the RAG API, then replace the placeholder with the answer.

    private: only the asker can see the reply, so it may use their personal access. Leave it False
    anywhere other people can read along. With ts (the message's own timestamp), a private question
    can also be a follow-up to earlier messages.
    """
    question = clean_question(text)
    if len(question) < 2:
        client.chat_postMessage(channel=channel, thread_ts=thread_ts, text=NOT_A_QUESTION)
        return
    placeholder = client.chat_postMessage(channel=channel, thread_ts=thread_ts, text=THINKING)
    try:
        if private:
            history = dm_history(client, channel, ts, thread_ts) if ts else []
            ans = ask(question, identity.user_id(slack_user), history)
        else:
            ans = ask(question, None)
        fallback, blocks = answer_blocks(ans)
        if ans.get("asked_as"):  # show how a follow-up was understood, so a wrong guess is visible
            asked = re.sub(r"[<>&*_~`]", "", ans["asked_as"])
            blocks.append({"type": "context", "elements": [{"type": "mrkdwn", "text": f"Understood as: {asked}"}]})
        if not private and not ans.get("found"):
            blocks.append({"type": "context", "elements": [{"type": "mrkdwn", "text": CHANNEL_HINT}]})
        log.info("answered %s (found=%s, %s ms)", slack_user, ans.get("found"), ans.get("latency_ms"))
    except Exception:  # noqa: BLE001 - always tell the user something
        log.exception("ask failed for %s", slack_user)
        fallback, blocks = API_DOWN, [{"type": "section", "text": {"type": "mrkdwn", "text": API_DOWN}}]
    client.chat_update(channel=channel, ts=placeholder["ts"], text=fallback, blocks=blocks)


# ------------------------------------------------------------------ Bolt app

def build_app(s: Settings, rag: RagClient | None = None):
    from slack_bolt import App  # optional dependency: pip install -e ".[slack]"

    app = App(token=s.slack_bot_token)
    identity = Identity(app.client)
    rag = rag or RagClient(s.rag_api_url, s.rag_api_key or (s.api_keys[0] if s.api_keys else ""))

    @app.event("app_mention")
    def on_mention(event, client):
        # Reply in the question's thread (or start one under it).
        answer_in_slack(client, rag.ask, identity, channel=event["channel"],
                        thread_ts=event.get("thread_ts") or event["ts"],
                        slack_user=event["user"], text=event.get("text", ""))

    @app.event("message")
    def on_message(event, client):
        # Only plain messages from people in the bot's DMs: skip edits, joins, bots (incl. ourselves).
        if event.get("channel_type") != "im" or event.get("subtype") or event.get("bot_id"):
            return
        answer_in_slack(client, rag.ask, identity, channel=event["channel"],
                        thread_ts=event.get("thread_ts"), slack_user=event["user"],
                        text=event.get("text", ""), private=True, ts=event["ts"])

    return app


def run(s: Settings) -> None:
    from slack_bolt.adapter.socket_mode import SocketModeHandler

    missing = [n for n, v in (("SLACK_BOT_TOKEN", s.slack_bot_token), ("SLACK_APP_TOKEN", s.slack_app_token),
                              ("RAG_API_KEY or API_KEYS", s.rag_api_key or s.api_keys)) if not v]
    if missing:
        raise SystemExit(f"missing settings: {', '.join(missing)}")
    try:
        httpx.get(s.rag_api_url.rstrip("/") + "/health", timeout=5).raise_for_status()
    except Exception as e:  # noqa: BLE001
        log.warning("RAG API at %s is not healthy yet (%s); questions will fail until it is", s.rag_api_url, e)
    SocketModeHandler(build_app(s), s.slack_app_token).start()
