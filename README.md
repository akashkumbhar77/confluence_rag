# Confluence RAG

**A question-answering assistant for your company's Confluence.** Ask in plain language from Slack, the
terminal or an HTTP API, and get a short answer with links to the pages it came from. If the pages don't have
the answer, it says so instead of guessing.

**Contents:** [What it does](#what-it-does) · [Why it was made](#why-it-was-made) · [How it works](#how-it-works) ·
[Results](#results) · [Milestones](#milestones) · [How the results were obtained](#how-the-results-were-obtained) ·
[Quick start](#quick-start) · [Reference](#commands) · [Known limits](#known-limits)

## What it does

Here is a real exchange with the demo site, shortened. Two HR pages disagree: a 2023 guideline says ₹15,000, and
the policy that replaced it says ₹25,000.

> **How much is the home office allowance?**
>
> The home office allowance is a one-time setup allowance of ₹25,000 [1].
> - **Items:** Chair, desk, or monitor [1].
> - **Claim process:** Through the expense process within your first 90 days [1].
> - **Note:** This replaces the older 2023 guideline of ₹15,000 [2].
>
> [1] Work From Home Policy · [2] Remote Work Guidelines (2023)

It used the newer page, mentioned the older one, and cited both so you can check. When the answer isn't there, it
says that and points to someone who can help:

> **What is the office Wi-Fi password?**
>
> I couldn't find this in the Confluence pages you have access to. […] you can contact IT on #it-help [1].

It also:

- **understands questions that don't use the page's words.** "My computer got stolen. What now?" finds the
  laptop replacement page;
- **answers in the language of the question,** for example a Hindi question about English pages;
- **handles follow-ups** such as "and for iOS?" in Slack direct messages;
- **keeps up with edits,** usually within about 5–7 minutes, without re-indexing everything;
- **searches only the spaces the asker may read.**

## Why it was made

Most companies already have the answers written down. The trouble is getting to them. Someone who wants to know
whether they can deploy on a Friday has to guess the right search words, open several pages, work out which one is
current, and often ends up asking a colleague anyway.

A language model that reads the pages for you is the obvious fix, and a basic version is quick to build: split the
pages, index them, and pass the best matches to a model. But that version isn't safe to rely on at work:

| What goes wrong | Why it matters | What this project does |
|---|---|---|
| The index is a snapshot | Yesterday's policy is presented as today's | Follows Confluence continuously and re-indexes only what changed |
| Old and new pages conflict | A replaced rule is quoted with confidence | Gives the model each page's date, prefers the newer one and says so |
| Access rules are ignored | The bot reveals what search would have hidden | Filters by space before searching and never indexes restricted pages |
| The model fills gaps | A made-up HR or on-call answer is worse than none | Answers only from the pages, cites them, or says it found nothing |
| Nobody knows how good it is | Changes are judged by feel | Scores model and search changes on fixed question sets |

**The motive is to close that gap:** to build an assistant whose answers people can check and trust, not just one
that demos well. It's also built to run entirely on your own machines if you want, because internal documentation is
often the last thing a company wants to send to someone else's servers.

### Does it work?

| Right page found | Answers judged correct | Unanswerable questions declined | Tests |
|:---:|:---:|:---:|:---:|
| **100 / 101** (99.0%) | **96 / 101** (95.0%) | **4 / 4** | **57 / 57** pass |

<sub>Measured on 17 December 2026 at commit `baec261`, with local models only, on a 205-page demo site.
See [how these were measured](#how-the-results-were-obtained) and [what they don't show](#what-these-numbers-dont-show).</sub>

## How it works

Two things happen independently, and they meet in one Postgres database.

**Keeping the index fresh.** Webhooks, a poll every 5 minutes and a nightly full comparison all report changed pages
to one queue. A worker fetches each page, splits it at its headings, and creates embeddings (numeric representations
of meaning) only for the sections that changed.

**Answering a question.**
1. Work out which spaces this person may read.
2. Search those spaces two ways: by meaning, and by keyword. Merge the two lists.
3. Optionally, let a second model (the reranker) re-order the best matches by reading them against the question.
4. Give the answer model the best sections, plus the rest of the top pages if they are short.
5. Return the answer with citations. If nothing was found, reword the question and search once more before saying so.

```mermaid
flowchart LR
    subgraph Sync["Keeping the index fresh"]
        W[Webhook] --> Q[(Debounced queue)]
        P[Poll every 5 min] --> Q
        R[Nightly reconcile] --> Q
        Q --> X[Fetch, convert,<br/>chunk by heading]
        X --> E[Embed only<br/>changed chunks]
    end
    E --> DB[(Postgres<br/>pgvector + full text)]
    subgraph Ask["Answering a question"]
        U[Slack / CLI / API] --> A[Spaces this<br/>user may read]
        A --> H[Vector + BM25<br/>merged with RRF]
        H --> RR[Reranker +<br/>whole-page context]
        RR --> L[Answer with<br/>citations]
        L -. not found: reword, search once more .-> H
    end
    DB --> H
```

### Design decisions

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

## Results

### Current version

| Question set | What it tests | Right page found | Answer judged correct | Declined correctly | Median / p95 time |
|---|---|---:|---:|---:|---:|
| [Base](eval/eval_questions.csv) (30) | HR, IT, sales and engineering basics | 27/28 | 27/28 | 2/2 | 25.8 s / 42.5 s |
| [Hard](eval/eval_questions_hard.csv) (16) | Different wording from the page, and Hindi | 16/16 | 15/16 | – | 29.3 s / 46.9 s |
| [Product](eval/eval_questions_product.csv) (41) | Detailed mobile product and developer docs | 40/40 | 38/40 | 1/1 | 24.2 s / 30.0 s |
| [History](eval/eval_questions_history.csv) (18) | Releases, incidents and decisions | 17/17 | 16/17 | 1/1 | 24.6 s / 47.1 s |
| **Total (105)** | | **100/101 (99.0%)** | **96/101 (95.0%)** | **4/4** | **25.8 s / 38.3 s** |

The one page it fails to find is for "What message queue do we use?": it answers "Kafka" from a different page
than the expected one, without naming Amazon MSK.

### How search improved

Each version's search code was replayed on the same 205 pages and 101 answerable questions, so only the code differs.

| Version | Base | Hard | Product | History | **Right page found** | MRR |
|---|---:|---:|---:|---:|---:|---:|
| First version: vector + keyword search | 27/28 | 13/16 | 38/40 | 15/17 | **93/101 (92.1%)** | 0.717 |
| + reranker | 27/28 | 11/16 | 40/40 | 17/17 | **95/101 (94.1%)** | 0.786 |
| + reranker safeguards, wider candidate pool | 27/28 | 16/16 | 40/40 | 17/17 | **100/101 (99.0%)** | 0.819 |
| Current: + whole pages, BM25 | 27/28 | 16/16 | 40/40 | 17/17 | **100/101 (99.0%)** | 0.818 |
| *Current with the reranker off* | 27/28 | 14/16 | 38/40 | 16/17 | *95/101 (94.1%)* | 0.766 |

MRR (mean reciprocal rank) is higher when the right page is nearer the top; 1.0 means always first.

**The main lesson:** the reranker helped overall but made the hard set *worse* (13 → 11 of 16). It ranks
Hindi questions badly, and it pushed down good matches for some reworded English ones. Skipping it for non-Latin scripts, always keeping the top
two results of each search, and taking 100 candidates instead of 40 brought the hard set from 69% to 100%.

### How answers improved

Saved full runs on 16–17 December, over the same 101 answerable questions:

| Run | Judged correct |
|---|---:|
| After the reranker safeguards and second search | 89/101 (88.1%) |
| After whole-page context, computed arithmetic and a stricter prompt | 100/101 (99.0%) |
| After BM25 keyword search | 95/101 (94.1%) |
| Current version, run again on 17 December | 96/101 (95.0%) |

Search found the right page 100 times out of 101 in all four runs, so the jump from 89 to 100 came from what
the model was given and told. The later, lower scores may be judge variation or a small regression; one run
each can't tell them apart. **Use 95%, not 99%, as the current figure.**

### Options that were tested and rejected

| Option | Compared with | Result | Decision |
|---|---|---|---|
| `embeddinggemma-2` embeddings | `bge-m3` | Pages found 65/67 vs 64/67; answers 60/67 for both | Kept `bge-m3`: no real gain |
| `bge-reranker-v2-m3`, `bge-reranker-base` | `ms-marco-MiniLM-L12-v2` | No more accurate, 2–4× slower on CPU (recorded in commit `536917c`) | Kept MiniLM |

## Milestones

| Date (2026) | Commit | What was added | Effect |
|---|---|---|---|
| 14 Dec | `d58521c` | Incremental sync, hybrid search, cited answers, access policy, API, tests | Baseline: 93/101 pages found |
| 14 Dec | `d6d6305` | One citation number per page; thinking models kept from returning empty answers | Cleaner citations |
| 15 Dec | `536917c` | Optional reranker; each index stores its own embedding settings | 95/101 pages found; on the first two sets, answers went from 60/67 to 65/67 |
| 15 Dec | `51000a8` | Slack bot for mentions and direct messages | Usable where people already ask |
| 16 Dec | `b29aad2` | 80 pages of release, product and engineering history, plus 18 questions | A larger, more realistic test |
| 16 Dec | `053dac0` | Hard question set, reranker safeguards, second search | 100/101 pages found; hard set 11 → 16 of 16 |
| 16 Dec | `10c2a89` | Whole-page context, computed arithmetic, channel answers limited to shared spaces | Answers 89 → 100 of 101 in saved runs |
| 17 Dec | `baec261` | BM25 keyword search, follow-up questions in direct messages | Pages found unchanged; answers 96/101 |

## How the results were obtained

**Test content.** A demo Confluence site for a fictional company, Ledgerly: 205 pages in five spaces (PRODUCT 159,
ENG 30, HR 7, IT 5, SALES 4), stored as 850 chunks. It includes outdated and conflicting pages on purpose.

**Questions.** 105 questions, each with an expected answer and the page or pages that contain it. 101 can be
answered from the site; 4 can't, and the correct response is to say so.

**What is scored**

| Measure | Meaning |
|---|---|
| Right page found | An expected page is among those sent to the answer model, in any position |
| Answer judged correct | A model compares the answer with the expected one and replies PASS or FAIL |
| Declined correctly | For an unanswerable question, the bot says it found nothing |
| Time | From question to finished answer, including any second search, without judging |

**Setup.** `bge-m3` embeddings and `qwen3.8` answers through Ollama on a Mac; Postgres with pgvector and the
`ms-marco-MiniLM-L12-v2` reranker on CPU in a Linux VM on the same Mac. `TOP_K=8`, `CANDIDATE_K=100`,
second search on.

**Run it yourself**

```bash
for set in eval_questions eval_questions_hard eval_questions_product eval_questions_history; do
  rag eval eval/$set.csv --judge --out eval/results_$set.csv
done
```

Each run writes every question, answer and verdict to a CSV plus a summary JSON. These files are gitignored. The
questions match the demo site, so for your own Confluence, write a CSV with the same columns:
`id,question,expected_answer,source_page,type`.

The search comparison ran the `rag/` code from each commit against the same live index, without the answer
model. Sync and permission behaviour is checked separately by the [test suite](#testing).

### What these numbers don't show

- **The search was tuned on these same questions.** There is no held-out set, so expect lower scores on new ones.
- **The judge is the same model that writes the answers,** and some verdicts are debatable. Check the CSV by hand.
- **The sets are small.** One question is about 1 point overall and 6 points on the hard set. Four unanswerable
  questions are too few to claim a rate.
- **The content is synthetic,** and cleaner than most real Confluence sites.
- **Times depend on the hardware and its load.** The median was 11–15 s per set in the last runs of 16 December and
  24–29 s on the 17th on the same setup; the cause wasn't investigated.

## Quick start

Requirements: Docker, and [Ollama](https://ollama.com) if you want local models.

```bash
cp .env.example .env                        # fill in CONFLUENCE_* and keys
cp access_policy.example.json access_policy.json
ollama pull bge-m3                          # embeddings (1024 dims)
ollama pull qwen2.5:7b-instruct             # optional: local answer model instead of Claude

docker compose up -d --build                # postgres, api, worker
docker compose run --rm worker rag full-sync    # first full index
docker compose exec api rag ask "How many days of annual leave do I get?"
```

In `.env`, point `EMBED_BASE_URL` / `LLM_BASE_URL` at `http://host.docker.internal:11434` if Ollama
runs on the host, or use `docker compose --profile local-ai up -d` to run Ollama in Compose
(NVIDIA GPU) and set them to `http://ollama:11434`.

The Docker image doesn't include the reranker. To use it, install without Docker and see
[Choosing models](#choosing-models).

Without Docker (Python 3.11+, and Postgres with pgvector 0.8+):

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
`RERANK_CANDIDATES`) before the top-k cut. `cross-encoder/ms-marco-MiniLM-L12-v2` gave the best [results](#results)
for about 4s per question on CPU. MiniLM is English-only,
so questions mostly in another script (Hindi, Tamil...) skip it; set `RERANK_LATIN_ONLY=false` with a
multilingual reranker. The best `RERANK_KEEP_TOP` (2) results of each search are always passed to the
answer model in addition to the top-k, so the reranker can't drop a strong match.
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

## Known limits

* Attachments (PDF, Office files), blog posts and comments are not indexed yet.
* Pages with read restrictions are skipped entirely rather than filtered per user (`INDEX_RESTRICTED_PAGES=false`).
  Per-user page permissions would need Confluence user mapping.
* A parent rename updates child breadcrumbs only when the children are next re-indexed.
* The default reranker understands only English; other scripts skip it.
* The evaluation needs a held-out question set and an independent judge.
* Bedrock and Azure OpenAI providers are not included (the provider interface is small to add).

## License

[MIT](LICENSE)
