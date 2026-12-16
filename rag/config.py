"""All configuration comes from environment variables (or a .env file)."""
from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- Database ---
    database_url: str = "postgresql://rag:rag@localhost:5432/rag"

    # --- Confluence ---
    confluence_base_url: str = ""  # e.g. https://your-site.atlassian.net/wiki
    confluence_email: str = ""
    confluence_api_token: str = ""
    # Space keys to index, comma separated. Pages outside these spaces are never indexed.
    confluence_spaces: Annotated[list[str], NoDecode] = Field(default_factory=list)
    # CQL date comparisons use the timezone of the API user's profile.
    confluence_timezone: str = "Asia/Kolkata"
    # Pages with read restrictions (on the page or an ancestor) are skipped unless enabled.
    index_restricted_pages: bool = False

    # --- Embeddings ---
    embed_provider: str = "ollama"  # ollama | openai | hash (tests only)
    embed_model: str = "bge-m3"
    embed_dim: int = 1024
    embed_base_url: str = "http://localhost:11434"
    embed_api_key: str = ""
    embed_batch_size: int = 32
    embed_query_prefix: str = ""  # e.g. "search_query: " for nomic models
    embed_doc_prefix: str = ""

    # --- Answer generation ---
    llm_provider: str = "anthropic"  # anthropic | ollama | openai | extractive
    llm_model: str = "claude-sonnet-5-5"
    llm_base_url: str = ""
    llm_api_key: str = ""
    anthropic_api_key: str = ""
    llm_max_tokens: int = 900
    llm_timeout_seconds: float = 60.0
    # Ollama thinking models (qwen3, glm...) reason before answering; that spends num_predict
    # tokens and time. Off by default; set LLM_THINK=true to allow it.
    llm_think: bool = False

    # --- Retrieval ---
    top_k: int = 8
    candidate_k: int = 100  # results taken from each search (vector, keyword) before fusion
    max_chunks_per_page: int = 3
    min_vector_similarity: float = 0.35  # below this, with no keyword hit, we abstain
    hnsw_ef_search: int = 80
    # Also send the remaining sections of the best N pages, if the page is at most this long. Search often
    # finds the right page through a neighbouring section. 0 = off.
    expand_pages: int = 3
    expand_max_chars: int = 4000
    # Cross-encoder reranker (Hugging Face id, e.g. BAAI/bge-reranker-v2-m3). Empty = off.
    # Needs the [rerank] extra. Re-scores the fused vector+keyword pool before the top_k cut.
    rerank_model: str = ""
    rerank_candidates: int = 80
    # The best N results of each search always reach the model, added after the top_k if the
    # reranker left them out.
    rerank_keep_top: int = 2
    # Skip the reranker when the question is mostly in a non-Latin script (Hindi, Tamil...). English
    # rerankers rank those badly. Set to false with a multilingual reranker.
    rerank_latin_only: bool = True
    rerank_max_length: int = 512
    # When the first search doesn't answer the question, let the LLM reword it and search once more
    # (same spaces). Costs two extra LLM calls, only on questions that would end in "not found".
    retry_not_found: bool = True

    # --- Chunking (characters; ~4 chars per token) ---
    chunk_target_chars: int = 1400
    chunk_max_chars: int = 2200

    # --- Sync ---
    poll_interval_seconds: int = 300
    poll_overlap_minutes: int = 30
    reconcile_hour_utc: int = 21  # 21:00 UTC = 02:30 IST
    debounce_seconds: int = 120
    max_debounce_seconds: int = 900
    worker_batch_size: int = 10
    max_job_attempts: int = 10
    # Restriction changes don't bump a page's version, so the nightly reconcile re-checks them.
    # Costs one API call per page; turn off for very large sites and rely on webhooks instead.
    reconcile_check_restrictions: bool = True

    # --- Slack bot (rag slack) ---
    slack_bot_token: str = ""  # xoxb-...
    slack_app_token: str = ""  # xapp-... (Socket Mode)
    rag_api_url: str = "http://localhost:8000"
    rag_api_key: str = ""  # X-API-Key the bot sends; defaults to the first of API_KEYS

    # --- API security ---
    api_keys: Annotated[list[str], NoDecode] = Field(default_factory=list)  # X-API-Key values allowed to call /ask
    admin_token: str = ""
    webhook_secret: str = ""
    access_policy_file: str = ""  # JSON file mapping users/groups to spaces; empty = all spaces

    @field_validator("confluence_spaces", "api_keys", mode="before")
    @classmethod
    def _split_csv(cls, v):
        if isinstance(v, str):
            return [s.strip() for s in v.split(",") if s.strip()]
        return v

    @field_validator("confluence_base_url")
    @classmethod
    def _strip_slash(cls, v: str) -> str:
        return v.rstrip("/")


@lru_cache
def get_settings() -> Settings:
    return Settings()
