"""Retrieval metrics. Level: DOCUMENT level unless stated (a retrieved chunk
matches if its document_id is relevant). Latency in ms."""
from __future__ import annotations

import math


def recall_at_k(ranked_doc_ids: list[str], relevant: set[str], k: int) -> float:
    if not relevant:
        return 0.0
    hits = len(set(ranked_doc_ids[:k]) & relevant)
    return hits / len(relevant)


def precision_at_k(ranked_doc_ids: list[str], relevant: set[str], k: int = 5) -> float:
    # Document-level, duplicates counted once per position (standard P@k on ranked docs)
    top = ranked_doc_ids[:k]
    if not top:
        return 0.0
    return len([d for d in top if d in relevant]) / k


def reciprocal_rank(ranked_doc_ids: list[str], relevant: set[str]) -> float:
    for i, d in enumerate(ranked_doc_ids, start=1):
        if d in relevant:
            return 1.0 / i
    return 0.0


def ndcg_at_k(ranked_doc_ids: list[str], relevant: set[str], k: int = 5) -> float:
    dcg = sum(
        (1.0 / math.log2(i + 2)) if d in relevant else 0.0
        for i, d in enumerate(ranked_doc_ids[:k])
    )
    ideal = sum(1.0 / math.log2(i + 2) for i in range(min(k, len(relevant))))
    return dcg / ideal if ideal else 0.0


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    idx = min(len(s) - 1, max(0, int(math.ceil(pct / 100 * len(s))) - 1))
    return s[idx]


def evaluate_rankings(cases: list[dict]) -> dict:
    """cases: [{ranked_doc_ids, relevant_doc_ids, latency_ms, answerable}]"""
    answerable = [c for c in cases if c.get("answerable", True)]
    unanswerable = [c for c in cases if not c.get("answerable", True)]
    lat = [c.get("latency_ms", 0.0) for c in cases]
    metrics = {
        "level": "document",
        "n_questions": len(cases),
        "n_answerable": len(answerable),
        "n_unanswerable": len(unanswerable),
        "recall_at_1": _mean([recall_at_k(c["ranked_doc_ids"], set(c["relevant_doc_ids"]), 1) for c in answerable]),
        "recall_at_3": _mean([recall_at_k(c["ranked_doc_ids"], set(c["relevant_doc_ids"]), 3) for c in answerable]),
        "recall_at_5": _mean([recall_at_k(c["ranked_doc_ids"], set(c["relevant_doc_ids"]), 5) for c in answerable]),
        "precision_at_5": _mean([precision_at_k(c["ranked_doc_ids"], set(c["relevant_doc_ids"]), 5) for c in answerable]),
        "mrr": _mean([reciprocal_rank(c["ranked_doc_ids"], set(c["relevant_doc_ids"])) for c in answerable]),
        "ndcg_at_5": _mean([ndcg_at_k(c["ranked_doc_ids"], set(c["relevant_doc_ids"]), 5) for c in answerable]),
        "latency_ms_mean": _mean(lat),
        "latency_ms_p50": percentile(lat, 50),
        "latency_ms_p95": percentile(lat, 95),
        # Unanswerable: fraction where system correctly returns no/low-confidence result
        "unanswerable_correct_refusal_rate": _mean(
            [1.0 if c.get("correctly_refused") else 0.0 for c in unanswerable]
        ) if unanswerable else None,
    }
    return metrics


def _mean(xs: list[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0
