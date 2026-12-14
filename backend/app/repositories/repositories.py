"""Thin repository helpers over SQLAlchemy sessions."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.models import Document, DocumentChunk, User


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == email.lower()).first()


def get_user_by_id(db: Session, user_id: str) -> User | None:
    return db.get(User, user_id)


def get_document(db: Session, document_id: str) -> Document | None:
    return db.get(Document, document_id)


def list_chunks(db: Session, document_id: str) -> list[DocumentChunk]:
    return (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index)
        .all()
    )


def indexed_chunks(db: Session) -> list[DocumentChunk]:
    return (
        db.query(DocumentChunk)
        .join(Document, DocumentChunk.document_id == Document.id)
        .filter(Document.status == "indexed")
        .all()
    )
