"""BM25 (Okapi) lexical search — pure-Python implementation (same scoring as
rank_bm25), so it works everywhere without native deps. Interface mirrors rank-bm25."""
from __future__ import annotations

import math
from collections import Counter

from app.retrieval.embeddings import tokenize

STOPWORDS = {
    "le", "la", "les", "de", "des", "du", "un", "une", "et", "à", "au", "aux", "en", "dans",
    "pour", "sur", "avec", "est", "sont", "être", "il", "elle", "ils", "elles", "nous", "vous",
    "ce", "cette", "ces", "qui", "quoi", "quel", "quelle", "quels", "quelles", "comment",
    "the", "a", "an", "and", "of", "to", "in", "for", "is", "are", "what", "how", "which",
}


def _terms(text: str) -> list[str]:
    return [t for t in tokenize(text) if t not in STOPWORDS]


class BM25Index:
    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.docs: list[str] = []
        self.doc_len: list[int] = []
        self.avgdl = 0.0
        self.idf: dict[str, float] = {}
        self.tf: list[Counter] = []

    def build(self, texts: list[str]):
        self.docs = list(texts)
        tokenized = [_terms(t) for t in texts]
        self.doc_len = [len(t) for t in tokenized]
        self.avgdl = (sum(self.doc_len) / len(self.doc_len)) if self.doc_len else 0.0
        self.tf = [Counter(t) for t in tokenized]
        df: Counter = Counter()
        for counts in self.tf:
            df.update(counts.keys())
        n = len(texts)
        self.idf = {
            term: math.log(1 + (n - freq + 0.5) / (freq + 0.5)) for term, freq in df.items()
        }

    def search(self, query: str, top_k: int = 20) -> list[tuple[int, float]]:
        q_terms = _terms(query)
        scored = []
        for i, counts in enumerate(self.tf):
            score = 0.0
            dl = self.doc_len[i]
            for term in q_terms:
                if term not in counts:
                    continue
                tf = counts[term]
                denom = tf + self.k1 * (1 - self.b + self.b * dl / (self.avgdl or 1.0))
                score += self.idf.get(term, 0.0) * (tf * (self.k1 + 1)) / denom
            if score > 0:
                scored.append((i, score))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]
