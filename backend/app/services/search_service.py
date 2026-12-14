"""Retrieval strategies: semantic | hybrid (BM25+vector, RRF) | hybrid_rerank.

Permissions are applied to the candidate chunk set BEFORE reranking/LLM.
Cached BM25 index is invalidated whenever the chunk count changes.
"""
from __future__ import annotations

from app.core.config import get_settings
from app.core.permissions import can_access
from app.models.models import Document, DocumentChunk
from app.repositories.repositories import indexed_chunks
from app.retrieval.bm25 import BM25Index
from app.retrieval.embeddings import get_embedder
from app.retrieval.hybrid import reciprocal_rank_fusion
from app.retrieval.reranker import get_reranker
from app.retrieval.vectorstore import get_vector_store

_bm25: BM25Index | None = None
_bm25_fingerprint: tuple = ()


def _accessible_chunks(db, role: str) -> tuple[list[DocumentChunk], dict[str, DocumentChunk]]:
    chunks = indexed_chunks(db)
    docs = {d.id: d for d in db.query(Document).all()}
    accessible = []
    for c in chunks:
        doc = docs.get(c.document_id)
        if doc and can_access(role, doc.department, doc.confidentiality_level):
            accessible.append(c)
    return accessible, {c.chunk_id: c for c in accessible}


def _bm25_index(db, all_chunks: list[DocumentChunk]) -> BM25Index:
    global _bm25, _bm25_fingerprint
    fingerprint = (len(all_chunks), all_chunks[-1].chunk_id if all_chunks else "")
    if _bm25 is None or _bm25_fingerprint != fingerprint:
        _bm25 = BM25Index()
        _bm25.build([c.content for c in all_chunks])
        _bm25_fingerprint = fingerprint
    return _bm25


def invalidate_bm25():
    global _bm25, _bm25_fingerprint
    _bm25, _bm25_fingerprint = None, ()


def _hit(chunk: DocumentChunk, score: float, method: str) -> dict:
    return {
        "chunk_id": chunk.chunk_id,
        "document_id": chunk.document_id,
        "document_name": chunk.document_name,
        "content": chunk.content,
        "excerpt": chunk.content[:300],
        "page_number": chunk.page_number,
        "section_title": chunk.section_title,
        "paragraph_index": chunk.paragraph_index,
        "department": chunk.department,
        "confidentiality_level": chunk.confidentiality_level,
        "document_version": chunk.document_version,
        "chunk_index": chunk.chunk_index,
        "score": float(score),
        "retrieval_method": method,
    }


def retrieve(db, role: str, query: str, strategy: str = "hybrid_rerank", final_top_k: int | None = None) -> list[dict]:
    settings = get_settings()
    final_top_k = final_top_k or settings.final_top_k
    accessible, by_id = _accessible_chunks(db, role)
    if not accessible:
        return []
    allowed_ids = set(by_id.keys())

    embedder = get_embedder()
    store = get_vector_store()

    def semantic_ids() -> list[tuple[str, float]]:
        qemb = embedder.embed_query(query)
        try:
            results = store.search(qemb, settings.semantic_top_k, allowed_chunk_ids=allowed_ids)
        except Exception:
            results = []
        out = [(r["chunk_id"], r["score"]) for r in results if r["chunk_id"] in by_id]
        if not out:  # store empty (e.g. fresh restart): score directly over accessible chunks
            from app.retrieval.vectorstore import cosine

            vectors = embedder.embed_passages([c.content for c in accessible])
            scored = sorted(
                ((c.chunk_id, cosine(qemb, v)) for c, v in zip(accessible, vectors)),
                key=lambda x: x[1], reverse=True,
            )
            out = scored[: settings.semantic_top_k]
        return out

    def bm25_ids() -> list[tuple[str, float]]:
        all_chunks = indexed_chunks(db)
        index = _bm25_index(db, all_chunks)
        hits = index.search(query, settings.bm25_top_k * 2)
        return [
            (all_chunks[i].chunk_id, s) for i, s in hits
            if all_chunks[i].chunk_id in allowed_ids
        ][: settings.bm25_top_k]

    if strategy == "semantic":
        ranked = semantic_ids()
        return [_hit(by_id[cid], score, "semantic") for cid, score in ranked[:final_top_k] if cid in by_id]

    sem = semantic_ids()
    if strategy == "hybrid":
        fused = reciprocal_rank_fusion([[cid for cid, _ in sem], [cid for cid, _ in bm25_ids()]], k=settings.rrf_k)
        return [_hit(by_id[cid], score, "hybrid") for cid, score in fused[:final_top_k] if cid in by_id]

    # hybrid_rerank
    fused = reciprocal_rank_fusion([[cid for cid, _ in sem], [cid for cid, _ in bm25_ids()]], k=settings.rrf_k)
    candidates = [
        _hit(by_id[cid], score, "hybrid_rerank")
        for cid, score in fused[: settings.rerank_candidates]
        if cid in by_id
    ]
    reranked = get_reranker().rerank(query, candidates)
    return reranked[:final_top_k]
