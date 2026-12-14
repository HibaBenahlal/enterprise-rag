"""Reciprocal Rank Fusion (RRF) for hybrid search."""
from __future__ import annotations


def reciprocal_rank_fusion(ranked_lists: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    """ranked_lists: lists of chunk_ids ordered best-first. Returns [(chunk_id, rrf_score)]."""
    scores: dict[str, float] = {}
    for ranked in ranked_lists:
        seen = set()
        for rank, cid in enumerate(ranked):
            if cid in seen:  # dedupe within a list
                continue
            seen.add(cid)
            scores[cid] = scores.get(cid, 0.0) + 1.0 / (k + rank + 1)
    return sorted(scores.items(), key=lambda x: x[1], reverse=True)
