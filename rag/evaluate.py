"""Run a question set and score retrieval, abstention and (optionally) answer correctness.

CSV columns: id, question, expected_answer, source_page, type
  source_page: one or more page titles separated by ';', or "(none)" for unanswerable questions.
"""
from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass
from pathlib import Path

from .answer import Answerer
from .providers import LLM

JUDGE_SYSTEM = ("You grade answers from a documentation assistant. Compare the ANSWER with the EXPECTED "
                "answer. Reply with exactly PASS if the answer states the expected facts without "
                "contradicting them (extra correct detail is fine), otherwise FAIL.")


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


@dataclass
class Row:
    id: str
    question: str
    expected: str
    sources: list[str]
    qtype: str


def load(path: str) -> list[Row]:
    with open(path, newline="", encoding="utf-8") as f:
        return [
            Row(r["id"], r["question"], r["expected_answer"],
                [s.strip() for s in r["source_page"].split(";") if s.strip()], r.get("type", ""))
            for r in csv.DictReader(f)
        ]


def run(answerer: Answerer, rows: list[Row], spaces: list[str], judge: LLM | None, out_path: str) -> dict:
    results = []
    for row in rows:
        ans = answerer.ask(row.question, spaces, debug=True)
        retrieved = [_norm(r["title"]) for r in ans.retrieval]
        unanswerable = row.sources == ["(none)"]
        if unanswerable:
            retrieval_hit = None
            abstained_ok = not ans.found
        else:
            retrieval_hit = any(_norm(s) in retrieved for s in row.sources)
            abstained_ok = None
        judged = None
        if judge is not None and not unanswerable:
            verdict = judge.complete(JUDGE_SYSTEM, f"QUESTION: {row.question}\nEXPECTED: {row.expected}\nANSWER: {ans.answer}")
            judged = verdict.strip().upper().startswith("PASS")
        results.append({
            "id": row.id, "type": row.qtype, "question": row.question, "expected": row.expected,
            "answer": ans.answer, "cited": "; ".join(c.title for c in ans.citations),
            "retrieval_hit": retrieval_hit, "abstained_correctly": abstained_ok, "judge_pass": judged,
            "latency_ms": ans.latency_ms,
        })

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        w.writeheader()
        w.writerows(results)

    def rate(key: str) -> float | None:
        vals = [r[key] for r in results if r[key] is not None]
        return round(sum(vals) / len(vals), 3) if vals else None

    lat = sorted(r["latency_ms"] for r in results)
    summary = {
        "questions": len(results),
        "retrieval_hit_rate": rate("retrieval_hit"),
        "abstention_accuracy": rate("abstained_correctly"),
        "answer_accuracy": rate("judge_pass"),
        "latency_ms_p50": lat[len(lat) // 2],
        "latency_ms_p95": lat[min(len(lat) - 1, int(len(lat) * 0.95))],
        "misses": [r["id"] for r in results if r["retrieval_hit"] is False],
        "results_file": out_path,
    }
    Path(out_path).with_suffix(".summary.json").write_text(json.dumps(summary, indent=2))
    return summary
