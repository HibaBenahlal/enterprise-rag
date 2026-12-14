"""FastAPI dependencies: current user (JWT), serializers."""
from __future__ import annotations

import jwt
from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, NotFoundError
from app.core.permissions import can_access
from app.core.security import decode_access_token
from app.database.session import get_db
from app.models.models import Document, User
from app.repositories.repositories import get_user_by_id


def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise ForbiddenError("Token d'authentification manquant.")
    token = authorization.split(" ", 1)[1]
    try:
        payload = decode_access_token(token)
    except jwt.ExpiredSignatureError:
        raise ForbiddenError("Token expiré.")
    except jwt.InvalidTokenError:
        raise ForbiddenError("Token invalide.")
    user = get_user_by_id(db, payload.get("sub", ""))
    if not user or not user.is_active:
        raise ForbiddenError("Utilisateur introuvable ou inactif.")
    return user


def role_name(user: User) -> str:
    return user.role.name if user.role else "Employee"


def require_document_access(db: Session, user: User, document_id: str) -> Document:
    doc = db.get(Document, document_id)
    if not doc:
        raise NotFoundError("Document introuvable.")
    if not can_access(role_name(user), doc.department, doc.confidentiality_level) and doc.uploaded_by_id != user.id and role_name(user) != "Admin":
        raise ForbiddenError("Accès à ce document interdit pour votre rôle.")
    return doc


def document_out(doc: Document) -> dict:
    return {
        "id": doc.id,
        "filename": doc.filename,
        "original_filename": doc.original_filename,
        "file_type": doc.file_type,
        "file_size": doc.file_size,
        "department": doc.department,
        "confidentiality_level": doc.confidentiality_level,
        "document_version": doc.document_version,
        "status": doc.status,
        "error_message": doc.error_message or "",
        "chunk_count": doc.chunk_count,
        "page_count": doc.page_count,
        "language": doc.language,
        "created_at": doc.created_at.isoformat() if doc.created_at else "",
    }
