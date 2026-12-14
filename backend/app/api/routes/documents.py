"""Document endpoints: upload (validate/hash/dedupe/ingest), list, get,
download, delete, reindex, chunks — all permission-checked server-side."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import document_out, get_current_user, require_document_access, role_name
from app.core.config import get_settings
from app.core.exceptions import DuplicateDocumentError, ForbiddenError, InvalidDocumentError
from app.core.permissions import can_access
from app.database.session import get_db
from app.ingestion.pipeline import ingest_document
from app.models.models import Document, User
from app.repositories.repositories import list_chunks
from app.retrieval.vectorstore import get_vector_store
from app.schemas.schemas import ChunkOut, DocumentOut
from app.services.search_service import invalidate_bm25

router = APIRouter(prefix="/documents", tags=["Documents"])
_ALLOWED_EXT = {"pdf", "docx", "txt"}


def _ext(filename: str) -> str:
    return Path(filename).suffix.lower().lstrip(".")


@router.post("/upload", response_model=DocumentOut, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    department: str = Form("administration"),
    confidentiality_level: str = Form("INTERNAL"),
    document_version: str = Form("1.0"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    ext = _ext(file.filename or "")
    if ext not in _ALLOWED_EXT:
        raise InvalidDocumentError("Format non supporté. Formats acceptés : PDF, DOCX, TXT.")
    data = await file.read()
    if len(data) > settings.max_upload_bytes:
        raise InvalidDocumentError(f"Fichier trop volumineux (max {settings.max_upload_mb} Mo).")
    if not data:
        raise InvalidDocumentError("Fichier vide.")
    if confidentiality_level not in ("PUBLIC", "INTERNAL", "CONFIDENTIAL", "RESTRICTED"):
        raise InvalidDocumentError("Niveau de confidentialité invalide.")

    sha = hashlib.sha256(data).hexdigest()
    # Duplicate detection within the caller's authorised perimeter
    existing = (
        db.query(Document)
        .filter(Document.sha256 == sha)
        .all()
    )
    for ex in existing:
        if can_access(role_name(user), ex.department, ex.confidentiality_level) or ex.uploaded_by_id == user.id:
            raise DuplicateDocumentError(
                "Ce document existe déjà dans votre périmètre autorisé (doublon SHA-256).",
                existing_id=ex.id,
            )

    doc = Document(
        filename=re.sub(r"[^A-Za-z0-9._\-]", "_", file.filename or f"upload.{ext}"),
        original_filename=file.filename or f"upload.{ext}",
        file_type=ext,
        file_size=len(data),
        sha256=sha,
        department=department,
        confidentiality_level=confidentiality_level,
        document_version=document_version,
        status="pending",
        uploaded_by_id=user.id,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    dest_dir = Path(settings.upload_dir) / doc.id
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / doc.filename
    dest.write_bytes(data)
    doc.file_path = str(dest)
    db.commit()

    ingest_document(db, doc)
    db.refresh(doc)
    return document_out(doc)


@router.get("", response_model=list[DocumentOut])
def list_documents(
    department: str | None = Query(default=None),
    status: str | None = Query(default=None),
    q: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    docs = db.query(Document).order_by(Document.created_at.desc()).all()
    docs = [
        d for d in docs
        if can_access(role_name(user), d.department, d.confidentiality_level) or d.uploaded_by_id == user.id
    ]
    if department:
        docs = [d for d in docs if d.department == department]
    if status:
        docs = [d for d in docs if d.status == status]
    if q:
        docs = [d for d in docs if q.lower() in d.original_filename.lower()]
    return [document_out(d) for d in docs]


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(document_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return document_out(require_document_access(db, user, document_id))


@router.get("/{document_id}/download")
def download_document(document_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = require_document_access(db, user, document_id)
    if not Path(doc.file_path).exists():
        raise InvalidDocumentError("Fichier source introuvable sur le serveur.")
    return FileResponse(doc.file_path, filename=doc.original_filename, media_type="application/octet-stream")


@router.delete("/{document_id}")
def delete_document(document_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = require_document_access(db, user, document_id)
    if doc.uploaded_by_id != user.id and role_name(user) != "Admin":
        raise ForbiddenError("Seul le propriétaire ou un Admin peut supprimer ce document.")
    get_vector_store().delete_by_document(doc.id)
    file_path = Path(doc.file_path)
    db.delete(doc)  # cascades chunks + jobs
    db.commit()
    invalidate_bm25()
    if file_path.exists():
        file_path.unlink(missing_ok=True)
    return {"deleted": True, "id": document_id}


@router.post("/{document_id}/reindex", response_model=DocumentOut)
def reindex_document(document_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = require_document_access(db, user, document_id)
    ingest_document(db, doc)
    db.refresh(doc)
    return document_out(doc)


@router.get("/{document_id}/chunks", response_model=list[ChunkOut])
def get_chunks(document_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_document_access(db, user, document_id)
    return [
        ChunkOut(
            chunk_id=c.chunk_id, document_id=c.document_id, document_name=c.document_name,
            content=c.content, page_number=c.page_number, section_title=c.section_title,
            paragraph_index=c.paragraph_index, department=c.department,
            confidentiality_level=c.confidentiality_level, document_version=c.document_version,
            chunk_index=c.chunk_index,
        )
        for c in list_chunks(db, document_id)
    ]
