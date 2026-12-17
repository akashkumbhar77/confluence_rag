# Confluence RAG

Answers employees' questions from Confluence, with citations, and keeps itself up to date
as pages change. Built for production: incremental sync, permission-aware search,
safe re-indexing, freshness metrics and an evaluation harness.

```
                 ┌── webhook (Confluence Automation / Forge) ──┐
Confluence ──────┼── poll: CQL lastmodified every 5 min ───────┼─► sync_jobs (debounced queue, Postgres)
                 └── nightly reconcile: every page id+version ─┘            │
                                                                            ▼
                                                     worker: fetch → convert → chunk by heading
                                                     → embed ONLY changed chunks → atomic swap
                                                                            │
                                         Postgres: pages + chunks_<index> (pgvector HNSW + full-text)
                                                                            │
Slack / Teams / web ──► POST /ask ──► spaces allowed for user ──► hybrid search (vector + keyword, RRF)
                                                                  ──► LLM answer with [n] citations
```

## What makes it production-grade

| Concern | How it's handled |
|---|---|
| Pages change often | Three change detectors (webhook, 5-minute poll, nightly reconcile) feed one idempotent queue |
| Cost of re-indexing | Version check skips unchanged pages; per-chunk hashes mean an edit to one section re-embeds one chunk |
| Burst of saves | Debounce (default 2 min, capped at 15 min) collapses many saves into one job |
| Lost updates | Job generation counter: an edit that arrives mid-indexing is processed again |
| Half-updated pages | New chunks inserted and old ones deleted in one transaction |
| Deleted / moved / renamed pages | 404 → removed; reconcile catches deletes, moves and renames that events missed |
| Permissions | Only configured spaces; pages with read restrictions (on the page or any ancestor) are never indexed; per-user space policy at query time |
| Changing models or chunking | Blue-green indexes: build `v2` while `v1` serves, compare with eval, switch in one step |
| Outdated or conflicting pages | Every source carries its last-updated date; the prompt prefers newer pages and says so |
| "I don't know" | Low-similarity + no keyword match → abstain without calling the LLM; model must start with `NOT_FOUND` when sources don't answer |
| Prompt injection in pages | Sources are wrapped and the model is told to ignore instructions inside them |
| Observability | `/status`: pages, chunks, queue depth, dead jobs, freshness lag p50/p95, what reconcile had to fix |
| Quality | `rag eval` runs a question set: retrieval hit rate, abstention accuracy, LLM-judged answer accuracy, latency |

## Quick start (your PC, everything local)

Requirements: Docker, and [Ollama](https://ollama.com) if you want local models.

```bash
cp .env.example .env                        # fill in CONFLUENCE_* and keys
cp access_policy.example.json access_policy.json
ollama pull bge-m3                          # embeddings (1024 dims)
ollama pull qwen2.5:7b-instruct             # optional: local answer model instead of Claude

docker compose up -d --build                # postgres, api, worker
docker compose run --rm worker rag full-sync    # first full index
docker compose run --rm worker rag ask "How many days of annual leave do I get?"
```

In `.env`, point `EMBED_BASE_URL` / `LLM_BASE_URL` at `http://host.docker.internal:11434` if Ollama
runs on the host, or use `docker compose --profile local-ai up -d` to run Ollama in Compose
(NVIDIA GPU) and set them to `http://ollama:11434`.

Without Docker:

```bash
pip install -e ".[anthropic,dev]"
rag init-db && rag full-sync
uvicorn rag.api:app --port 8000      # API
rag run                              # sync worker (separate terminal)
```

## Commands

| Command | What it does |
|---|---|
| `rag init-db` | Create tables and the default index |
| `rag full-sync` | Index every page in `CONFLUENCE_SPACES` |
| `rag run` | Long-running worker: drains the queue, polls every `POLL_INTERVAL_SECONDS`, reconciles nightly at `RECONCILE_HOUR_UTC` |
| `rag poll` / `rag reconcile` | Run one poll or reconcile now (handy as cron jobs) |
| `rag ask "question" --user someone` | Ask from the terminal (`--debug` shows retrieval scores; `--index v2` searches a non-active index) |
| `rag eval eval/eval_questions.csv --judge [--index v2]` | Score a question set |
| `rag rebuild-index v2 --model <m> --dim <d> [--query-prefix ..] [--doc-prefix ..]` | Build a new index next to the live one; prefixes are stored with the index |
| `rag activate-index v2 [--drop-old]` | Switch searches to it |
| `rag drop-index v2` | Delete a non-active index (e.g. a rebuild that lost the comparison) |
| `rag status` | Health and freshness numbers |

## Slack bot

Answers @mentions (in a thread) and direct messages, with linked sources. It runs in Socket Mode,
so it needs no public URL, and calls the API, which must be running.

1. https://api.slack.com/apps → **Create New App** → **From a manifest** → paste `slack/manifest.yaml`.
2. **Install to Workspace**, then copy the **Bot User OAuth Token** (`xoxb-…`) into `SLACK_BOT_TOKEN`.
3. **Basic Information → App-Level Tokens → Generate** with scope `connections:write`; put the
   `xapp-…` token in `SLACK_APP_TOKEN`.
4. `pip install -e ".[slack]"`, start the API (`uvicorn rag.api:app --port 8000`), then `rag slack`.
5. Invite the bot to a channel (`/invite @Confluence Assistant`) or DM it.

What it searches depends on who can see the answer:

* **Direct messages** use the asker's own access. The bot sends their Slack email (lower-cased) as
  `user_id`, so `access_policy.json` lists people by email, matched case-insensitively. Without the
  `users:read.email` scope it falls back to the Slack user ID.
* **Channels, private ones included,** use only the policy's `default` spaces, whoever asks, because
  everyone in the channel can read the answer. If nothing is found, the bot suggests a direct message.

**Follow-up questions** work in direct messages: "and for iOS?" is completed from the conversation (the
thread, or the last 30 minutes) before searching, and the bot shows how it understood it. The conversation
is read from Slack each time and stored nowhere. Channel questions are always taken on their own.

So `default` must only list spaces that everyone in the Slack workspace may read, guests included.

## API

| Endpoint | Auth | Purpose |
|---|---|---|
| `POST /ask` `{"question", "user_id", "groups", "history", "debug"}` | `X-API-Key` | Answer + citations + searched spaces |
| `POST /webhooks/confluence` | `X-Webhook-Secret` header or `?secret=` | Queue a changed page |
| `POST /admin/reindex` `{"page_id" \| "space_key" \| "all": true}` | `Authorization: Bearer ADMIN_TOKEN` | Force re-index |
| `GET /status` | Bearer admin token | Metrics |
| `GET /health` | none | Liveness |

`user_id` and `groups` are trusted from the caller (your Slack/Teams bot), which authenticates with an API key.
Map Slack user IDs or emails to spaces in `access_policy.json`.

```bash
curl -s localhost:8000/ask -H "X-API-Key: $KEY" -H "Content-Type: application/json" \
  -d '{"question":"Can I deploy on Friday?","user_id":"akash@example.com"}'
```

## Real-time updates with webhooks (optional)

Polling already keeps the index within ~5–7 minutes of Confluence. For near-instant updates
you need a public HTTPS URL for `/webhooks/confluence` (Cloudflare Tunnel works for a PC), then either:

* **Confluence Automation** (if your plan includes it): rule with triggers *Page published*,
  *Page updated*, *Page moved*, *Page trashed* → action *Send web request* to
  `https://<host>/webhooks/confluence?secret=<WEBHOOK_SECRET>`, method POST, custom body
  `{"page": {"id": "{{page.id}}"}}`.
* A small **Forge** app subscribing to the Confluence page created / updated / moved / trashed
  events that POSTs the same body.

Every event only queues the page ID; the worker always fetches the current page itself,
so a forged or replayed webhook can't inject content.

## Choosing models

| Setup | Embeddings | Answers | Data leaves your network? |
|---|---|---|---|
| Fully local (PC with GPU) | Ollama `bge-m3` (1024) | Ollama `qwen2.5:7b-instruct` | No |
| Best quality | Ollama `bge-m3` or OpenAI `text-embedding-3-small` (1536) | Claude via Anthropic API | Question + retrieved excerpts go to the LLM provider |
| Inside a company AWS account | Any OpenAI-compatible endpoint you host | Claude on Bedrock (add a provider) | Stays in the account |

`EMBED_DIM` must match the model. Changing the embedding model = `rag rebuild-index` + `rag activate-index`.

**Keyword search** is BM25, computed in SQL from the stored `tsvector` (no extension needed): rare words
such as "broker" count for more than common ones such as "service".

**Second search.** When the first search doesn't answer a question, the answer model rewords it and
searches once more before the bot says "not found". The second search uses the same allowed spaces,
and its answer is used only if it cites a source. Only those questions get slower (two more model
calls); turn it off with `RETRY_NOT_FOUND=false`. `/ask` returns the reworded query as `retry_query`
when the second search supplied the answer.

**Whole pages.** Search often finds the right page through the wrong section, so the remaining sections
of the best `EXPAND_PAGES` (3) pages are sent too, if the page is under `EXPAND_MAX_CHARS` (4000).

**Calculations.** The model writes formulas such as `{{2999 * 10 * 1.18}}` and code computes them
(`compute_formulas` in `rag/answer.py`), because small models get arithmetic wrong.

**Reranker.** `RERANK_MODEL` turns on a cross-encoder that re-scores the fused candidates (up to
`RERANK_CANDIDATES`) before the top-k cut. On our eval set `cross-encoder/ms-marco-MiniLM-L12-v2`
raised retrieval hit rate from 95.5% to 98.5% for about 4s per question on CPU; the larger
`BAAI/bge-reranker-v2-m3` was no more accurate and about 4x slower. MiniLM is English-only,
so questions mostly in another script (Hindi, Tamil...) skip it; set `RERANK_LATIN_ONLY=false` with a
multilingual reranker. The best `RERANK_KEEP_TOP` (2) results of each search are always passed to the
answer model in addition to the top-k, so the reranker can't drop a strong match. On the hard question
set (`eval/eval_questions_hard.csv`: different wording, Hindi) these changes and `CANDIDATE_K=100`
raised retrieval hit rate from 69% to 100%, with no change on the other sets.
Install with `pip install -e ".[rerank]" --extra-index-url https://download.pytorch.org/whl/cpu`.

## Testing

Tests run against a real Postgres with pgvector, using an in-memory Confluence built from
the seed pages in `tests/fixtures/seed` and a deterministic test embedder.

```bash
createdb rag_test   # or set TEST_DATABASE_URL
pytest -q           # 57 tests: converter, chunking, client (mocked HTTP), sync end-to-end, API
```

## Operating it

Watch `/status`:
* `freshness_lag_seconds_24h.p95`: time from a Confluence edit to being searchable. Alert above 15 minutes.
* `queue.dead`: pages that failed 10 times. Check `sync_jobs.last_error`.
* `last_reconcile.found`: should be ~0 on a normal day once webhooks are on. If it's high, events are being missed.

## Known limits (next steps)

* Attachments (PDF, Office files), blog posts and comments are not indexed yet.
* Pages with read restrictions are skipped entirely rather than filtered per user (`INDEX_RESTRICTED_PAGES=false`).
  Per-user page permissions would need Confluence user mapping.
* A parent rename updates child breadcrumbs only when the children are next re-indexed.
* No reranker yet; a cross-encoder (e.g. bge-reranker) after RRF is the next quality step.
* Bedrock and Azure OpenAI providers are not included (the provider interface is small to add).
