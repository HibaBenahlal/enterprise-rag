"""Ingestion pipeline: extract -> clean -> chunk -> embed -> Chroma/memory
vector store -> BM25 invalidation -> PostgreSQL/SQLite metadata.

Idempotent: re-indexing deletes previous chunks/vectors for the document first.
"""
from __future__ import annotations

import logging
from pathlib import Path

from app.core.config import get_settings
from app.ingestion.chunker import chunk_sections
from app.ingestion.extractors import extract
from app.models.models import Document, DocumentChunk, IngestionJob
from app.retrieval.embeddings import get_embedder
from app.retrieval.vectorstore import get_vector_store
from app.services.search_service import invalidate_bm25

logger = logging.getLogger(__name__)


def ingest_document(db, document: Document) -> Document:
    settings = get_settings()
    job = IngestionJob(document_id=document.id, status="processing", step="extraction")
    db.add(job)
    document.status = "processing"
    document.error_message = ""
    db.commit()

    path = Path(document.file_path)
    try:
        extracted = extract(path, document.file_type)
        chunks = chunk_sections(
            extracted["sections"],
            chunk_size_tokens=settings.chunk_size_tokens,
            chunk_overlap_tokens=settings.chunk_overlap_tokens,
            document_id=document.id,
            document_name=document.original_filename or document.filename,
            department=document.department,
            confidentiality_level=document.confidentiality_level,
            document_version=document.document_version,
        )
        if not chunks:
            raise ValueError("Aucun chunk généré : document sans contenu exploitable.")

        # Idempotency: drop previous chunks + vectors
        store = get_vector_store()
        store.delete_by_document(document.id)
        db.query(DocumentChunk).filter(DocumentChunk.document_id == document.id).delete()
        db.commit()

        job.step = "embeddings+indexation"
        db.commit()
        embedder = get_embedder()
        texts = [c["content"] for c in chunks]
        vectors = embedder.embed_passages(texts)
        metadatas = [
            {
                "document_id": c["document_id"],
                "document_name": c["document_name"],
                "department": c["department"],
                "confidentiality_level": c["confidentiality_level"],
                "section_title": c["section_title"][:200],
                "chunk_index": c["chunk_index"],
                "page_number": c["page_number"] if c["page_number"] is not None else -1,
            }
            for c in chunks
        ]
        store.upsert([c["chunk_id"] for c in chunks], vectors, metadatas)

        for c in chunks:
            db.add(DocumentChunk(**c))
        document.chunk_count = len(chunks)
        document.page_count = extracted.get("page_count", 0) or 0
        document.status = "indexed"
        job.status = "indexed"
        job.step = "terminé"
        db.commit()
        invalidate_bm25()
        return document
    except Exception as exc:  # centralised failure handling -> status failed + message
        db.rollback()
        document.status = "failed"
        document.error_message = str(exc)
        job.status = "failed"
        job.error_message = str(exc)
        db.commit()
        logger.exception("Ingestion failed for document %s: %s", document.id, exc)
        return document
