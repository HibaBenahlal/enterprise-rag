"""Reranking: Cross-Encoder `BAAI/bge-reranker-v2-m3` in production.

Lightweight fallback: lexical overlap scoring (used when the cross-encoder is
disabled/unavailable) — clearly labelled, real candidates are simply re-scored.
"""
from __future__ import annotations

from app.retrieval.embeddings import tokenize


class LexicalReranker:
    backend = "lexical"

    def rerank(self, query: str, candidates: list[dict]) -> list[dict]:
        q = set(tokenize(query))
        scored = []
        for c in candidates:
            toks = tokenize(c.get("content", ""))
            if not toks:
                continue
            overlap = len(q.intersection(toks)) / max(len(q), 1)
            c2 = dict(c)
            c2["score"] = float(c2.get("score", 0.0)) + overlap
            scored.append(c2)
        return sorted(scored, key=lambda x: x["score"], reverse=True)


class CrossEncoderReranker:
    backend = "cross_encoder"

    def __init__(self, model_name: str):
        from sentence_transformers import CrossEncoder

        self._model = CrossEncoder(model_name)

    def rerank(self, query: str, candidates: list[dict]) -> list[dict]:
        if not candidates:
            return []
        pairs = [(query, c.get("content", "")[:2000]) for c in candidates]
        scores = self._model.predict(pairs)
        out = []
        for c, s in zip(candidates, scores):
            c2 = dict(c)
            c2["score"] = float(s)
            out.append(c2)
        return sorted(out, key=lambda x: x["score"], reverse=True)


_reranker = None


def get_reranker():
    global _reranker
    if _reranker is not None:
        return _reranker
    from app.core.config import get_settings

    s = get_settings()
    if not s.reranker_enabled or s.lightweight_mode or s.reranker_backend != "cross_encoder":
        _reranker = LexicalReranker()
    else:
        try:
            _reranker = CrossEncoderReranker(s.reranker_model)
        except Exception:
            _reranker = LexicalReranker()
    return _reranker


def reset_reranker():
    global _reranker
    _reranker = None
