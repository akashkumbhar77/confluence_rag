"""Embedding and LLM providers behind small interfaces, so models can be swapped by config.

Embeddings: ollama (local, e.g. bge-m3), openai (any OpenAI-compatible /embeddings API:
OpenAI, Azure via gateway, vLLM, TEI), hash (deterministic, tests only).
LLMs: anthropic (Claude), ollama, openai (OpenAI-compatible /chat/completions), extractive
(no model: returns the best passages; used for tests and as an outage fallback).
"""
from __future__ import annotations

import hashlib
import logging
import re
import time
from typing import Protocol

import httpx
import numpy as np

from .config import Settings

log = logging.getLogger(__name__)


# ================================================================ embeddings

class Embedder(Protocol):
    model: str
    dim: int
    query_prefix: str
    doc_prefix: str

    def embed_documents(self, texts: list[str]) -> list[np.ndarray]: ...

    def embed_query(self, text: str) -> np.ndarray: ...


def _normalize(v: list[float] | np.ndarray) -> np.ndarray:
    a = np.asarray(v, dtype=np.float32)
    n = float(np.linalg.norm(a))
    return a / n if n else a


def _post_with_retry(client: httpx.Client, url: str, payload: dict, headers: dict | None = None) -> dict:
    for attempt in range(5):
        try:
            r = client.post(url, json=payload, headers=headers)
            if r.status_code in (429, 500, 502, 503, 504) and attempt < 4:
                time.sleep(min(2**attempt, 20))
                continue
            r.raise_for_status()
            return r.json()
        except httpx.TransportError:
            if attempt == 4:
                raise
            time.sleep(min(2**attempt, 20))
    raise RuntimeError("unreachable")


class _BaseEmbedder:
    def __init__(self, s: Settings):
        self.model = s.embed_model
        self.dim = s.embed_dim
        self.batch = s.embed_batch_size
        self.query_prefix = s.embed_query_prefix
        self.doc_prefix = s.embed_doc_prefix

    def _embed(self, texts: list[str]) -> list[list[float]]:  # pragma: no cover - abstract
        raise NotImplementedError

    def _checked(self, vecs: list[list[float]]) -> list[np.ndarray]:
        out = [_normalize(v) for v in vecs]
        for v in out:
            if v.shape[0] != self.dim:
                raise ValueError(
                    f"embedding model {self.model} returned dim {v.shape[0]}, EMBED_DIM is {self.dim}"
                )
        return out

    def embed_documents(self, texts: list[str]) -> list[np.ndarray]:
        out: list[np.ndarray] = []
        for i in range(0, len(texts), self.batch):
            out += self._checked(self._embed([self.doc_prefix + t for t in texts[i:i + self.batch]]))
        return out

    def embed_query(self, text: str) -> np.ndarray:
        return self._checked(self._embed([self.query_prefix + text]))[0]


class OllamaEmbedder(_BaseEmbedder):
    def __init__(self, s: Settings):
        super().__init__(s)
        self.http = httpx.Client(base_url=s.embed_base_url.rstrip("/"), timeout=120)

    def _embed(self, texts: list[str]) -> list[list[float]]:
        return _post_with_retry(self.http, "/api/embed", {"model": self.model, "input": texts})["embeddings"]


class OpenAIEmbedder(_BaseEmbedder):
    def __init__(self, s: Settings):
        super().__init__(s)
        base = s.embed_base_url.rstrip("/") or "https://api.openai.com/v1"
        self.http = httpx.Client(base_url=base, timeout=120)
        self.headers = {"Authorization": f"Bearer {s.embed_api_key}"} if s.embed_api_key else {}

    def _embed(self, texts: list[str]) -> list[list[float]]:
        data = _post_with_retry(self.http, "/embeddings", {"model": self.model, "input": texts}, self.headers)
        return [d["embedding"] for d in sorted(data["data"], key=lambda d: d["index"])]


class HashEmbedder(_BaseEmbedder):
    """Deterministic bag-of-words hashing. No semantic power; only for tests and offline demos."""

    _TOKEN = re.compile(r"[a-z0-9]+")

    def _embed(self, texts: list[str]) -> list[list[float]]:
        out = []
        for t in texts:
            v = np.zeros(self.dim, dtype=np.float32)
            toks = self._TOKEN.findall(t.lower())
            for tok in toks + [a + "_" + b for a, b in zip(toks, toks[1:])]:
                h = int(hashlib.md5(tok.encode()).hexdigest(), 16)
                v[h % self.dim] += 1.0 if (h >> 64) & 1 else -1.0
            out.append(v.tolist())
        return out


def make_embedder(s: Settings) -> Embedder:
    return {"ollama": OllamaEmbedder, "openai": OpenAIEmbedder, "hash": HashEmbedder}[s.embed_provider](s)


# ================================================================ LLMs

class LLM(Protocol):
    def complete(self, system: str, user: str) -> str: ...


class AnthropicLLM:
    def __init__(self, s: Settings):
        import anthropic  # optional dependency

        self.client = anthropic.Anthropic(api_key=s.anthropic_api_key or s.llm_api_key or None,
                                          timeout=s.llm_timeout_seconds, max_retries=3)
        self.model = s.llm_model
        self.max_tokens = s.llm_max_tokens

    def complete(self, system: str, user: str) -> str:
        msg = self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")


class OllamaLLM:
    def __init__(self, s: Settings):
        self.http = httpx.Client(base_url=(s.llm_base_url or "http://localhost:11434").rstrip("/"),
                                 timeout=s.llm_timeout_seconds)
        self.model = s.llm_model
        self.max_tokens = s.llm_max_tokens
        self.think = s.llm_think

    def complete(self, system: str, user: str) -> str:
        data = _post_with_retry(self.http, "/api/chat", {
            "model": self.model, "stream": False, "think": self.think,
            "options": {"temperature": 0.1, "num_predict": self.max_tokens},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        })
        return data["message"]["content"]


class OpenAILLM:
    def __init__(self, s: Settings):
        self.http = httpx.Client(base_url=(s.llm_base_url or "https://api.openai.com/v1").rstrip("/"),
                                 timeout=s.llm_timeout_seconds)
        self.headers = {"Authorization": f"Bearer {s.llm_api_key}"} if s.llm_api_key else {}
        self.model = s.llm_model
        self.max_tokens = s.llm_max_tokens

    def complete(self, system: str, user: str) -> str:
        data = _post_with_retry(self.http, "/chat/completions", {
            "model": self.model, "temperature": 0.1, "max_tokens": self.max_tokens,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        }, self.headers)
        return data["choices"][0]["message"]["content"]


class ExtractiveLLM:
    """No generation: quote the top source. Marks itself so callers can tell."""

    def complete(self, system: str, user: str) -> str:
        m = re.search(r"<source id=\"1\"[^>]*>\n(.*?)\n</source>", user, re.S)
        if not m:
            return "I couldn't find this in the documentation."
        return f"From the most relevant page [1]:\n\n{m.group(1).strip()[:800]}"


def make_llm(s: Settings) -> LLM:
    return {"anthropic": AnthropicLLM, "ollama": OllamaLLM, "openai": OpenAILLM,
            "extractive": lambda _s: ExtractiveLLM()}[s.llm_provider](s)
