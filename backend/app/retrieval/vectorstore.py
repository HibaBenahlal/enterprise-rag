"""Vector stores: ChromaDB persistent (cosine) in production, plus an
in-memory/JSON fallback with the identical interface for lightweight/dev use."""
from __future__ import annotations

import json
import math
from pathlib import Path


def cosine(a: list[float], b: list[float]) -> float:
    if not a or not b:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


class MemoryVectorStore:
    """Persistent JSON store (fallback). Vectors saved to disk on upsert."""

    def __init__(self, path: str = "data/vectorstore_memory.json"):
        self.path = Path(path)
        self.items: dict[str, dict] = {}
        if self.path.exists():
            try:
                self.items = json.loads(self.path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                self.items = {}

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.items), encoding="utf-8")

    def upsert(self, chunk_ids, embeddings, metadatas):
        for cid, emb, meta in zip(chunk_ids, embeddings, metadatas):
            self.items[cid] = {"embedding": emb, "metadata": meta}
        self._save()

    def delete_by_document(self, document_id: str):
        self.items = {k: v for k, v in self.items.items() if v["metadata"].get("document_id") != document_id}
        self._save()

    def search(self, query_embedding, top_k: int, allowed_chunk_ids: set[str] | None = None):
        scored = []
        for cid, item in self.items.items():
            if allowed_chunk_ids is not None and cid not in allowed_chunk_ids:
                continue
            scored.append((cid, cosine(query_embedding, item["embedding"]), item["metadata"]))
        scored.sort(key=lambda x: x[1], reverse=True)
        return [{"chunk_id": cid, "score": s, "metadata": m} for cid, s, m in scored[:top_k]]

    def count(self) -> int:
        return len(self.items)


class ChromaVectorStore:
    def __init__(self, persist_dir: str, collection: str = "enterprise_rag"):
        import chromadb

        client = chromadb.PersistentClient(path=persist_dir)
        self._col = client.get_or_create_collection(collection, metadata={"hnsw:space": "cosine"})

    def upsert(self, chunk_ids, embeddings, metadatas):
        self._col.upsert(
            ids=list(chunk_ids),
            embeddings=[list(e) for e in embeddings],
            metadatas=list(metadatas),
        )

    def delete_by_document(self, document_id: str):
        try:
            self._col.delete(where={"document_id": document_id})
        except Exception:
            pass

    def search(self, query_embedding, top_k: int, allowed_chunk_ids: set[str] | None = None):
        n = min(top_k * 4, self._col.count()) if allowed_chunk_ids is not None else min(top_k, self._col.count())
        if self._col.count() == 0:
            return []
        res = self._col.query(query_embeddings=[list(query_embedding)], n_results=max(n, 1))
        out = []
        for cid, dist, meta in zip(res["ids"][0], res["distances"][0], res["metadatas"][0]):
            if allowed_chunk_ids is not None and cid not in allowed_chunk_ids:
                continue
            out.append({"chunk_id": cid, "score": 1.0 - float(dist), "metadata": meta})
            if len(out) >= top_k:
                break
        return out

    def count(self) -> int:
        return self._col.count()


_store = None


def get_vector_store():
    global _store
    if _store is not None:
        return _store
    from app.core.config import get_settings

    s = get_settings()
    if s.vector_store_backend == "chroma":
        _store = ChromaVectorStore(s.chroma_persist_dir)
    elif s.vector_store_backend == "memory":
        _store = MemoryVectorStore()
    else:  # auto: ChromaDB if importable, else memory fallback
        try:
            _store = ChromaVectorStore(s.chroma_persist_dir)
        except Exception:
            _store = MemoryVectorStore()
    return _store


def reset_vector_store():
    global _store
    _store = None
