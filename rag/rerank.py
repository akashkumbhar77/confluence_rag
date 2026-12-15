"""Cross-encoder reranking: score (question, passage) pairs jointly, which ranks far better than
comparing embeddings. Optional: needs the [rerank] extra (sentence-transformers + torch)."""
from __future__ import annotations

import logging
import threading
from typing import Protocol

from .config import Settings

log = logging.getLogger(__name__)


class Reranker(Protocol):
    def score(self, question: str, passages: list[str]) -> list[float]: ...


class CrossEncoderReranker:
    def __init__(self, model: str, max_length: int = 512):
        from sentence_transformers import CrossEncoder  # optional dependency

        log.info("loading reranker %s", model)
        self.model = CrossEncoder(model, max_length=max_length, device="cpu")
        self._lock = threading.Lock()  # torch models aren't safe to call from several threads at once

    def score(self, question: str, passages: list[str]) -> list[float]:
        if not passages:
            return []
        with self._lock:
            return [float(x) for x in self.model.predict([(question, p) for p in passages], batch_size=16,
                                                                       show_progress_bar=False)]


def make_reranker(s: Settings) -> Reranker | None:
    return CrossEncoderReranker(s.rerank_model, s.rerank_max_length) if s.rerank_model else None
