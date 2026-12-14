"""Embeddings provider.

Production: SentenceTransformers `intfloat/multilingual-e5-base` with the
mandatory `query:` / `passage:` prefixes, L2-normalised, batched, model cached
in-process (loaded once). Lightweight mode (`hashing`): deterministic lexical
embedding (token + char-ngram hashing) so the app runs without GPU/torch —
explicitly a fallback, changing models requires re-indexing everything.
"""
from __future__ import annotations

import hashlib
import math
import re

_TOKEN = re.compile(r"[a-zà-ÿ0-9]+")


def tokenize(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


class HashEmbedder:
    """Deterministic lightweight embedder (no external model)."""

    def __init__(self, dim: int = 384):
        self.dim = dim
        self.name = "hashing-lightweight"

    def _vec(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        tokens = tokenize(text)
        for tok in tokens:
            h = hashlib.md5(tok.encode()).hexdigest()
            idx = int(h[:6], 16) % self.dim
            vec[idx] += 1.0 if int(h[6], 16) % 2 == 0 else 0.7
            for n in (3, 4):
                for i in range(len(tok) - n + 1):
                    g = tok[i:i + n]
                    gh = hashlib.md5(g.encode()).hexdigest()
                    vec[int(gh[:6], 16) % self.dim] += 0.3
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def embed_query(self, text: str) -> list[float]:
        return self._vec(text)

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        return [self._vec(t) for t in texts]


class SentenceTransformerEmbedder:
    # E5 models accept max 512 tokens incl. prefix; truncate by chars safely.
    _MAX_CHARS = 1800

    def __init__(self, model_name: str, batch_size: int = 32):
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(model_name)
        self._batch = batch_size
        self.name = model_name

    def _encode(self, texts: list[str]):
        return self._model.encode(
            texts, batch_size=self._batch, normalize_embeddings=True, show_progress_bar=False
        )

    def embed_query(self, text: str) -> list[float]:
        return self._encode([f"query: {text[: self._MAX_CHARS]}"])[0].tolist()

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        prefixed = [f"passage: {t[: self._MAX_CHARS]}" for t in texts]
        return [v.tolist() for v in self._encode(prefixed)]


_embedder = None


def get_embedder():
    global _embedder
    if _embedder is not None:
        return _embedder
    from app.core.config import get_settings

    s = get_settings()
    if s.lightweight_mode or s.embedding_backend == "hashing":
        _embedder = HashEmbedder(s.embedding_dim)
    else:
        _embedder = SentenceTransformerEmbedder(s.embedding_model, s.embedding_batch_size)
    return _embedder


def reset_embedder():
    global _embedder
    _embedder = None
