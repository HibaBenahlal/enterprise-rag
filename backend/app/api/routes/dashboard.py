from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, role_name
from app.core.config import get_settings
from app.core.permissions import can_access
from app.database.session import get_db
from app.models.models import Document, DocumentChunk, Message, User
from app.schemas.schemas import DashboardStats

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats", response_model=DashboardStats)
def stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    settings = get_settings()
    docs = db.query(Document).all()
    if role_name(user) != "Admin":
        docs = [d for d in docs if can_access(role_name(user), d.department, d.confidentiality_level)]
    doc_ids = {d.id for d in docs}
    chunks = [c for c in db.query(DocumentChunk).filter(DocumentChunk.document_id.in_(doc_ids)).all()] if doc_ids else []
    messages = db.query(Message).filter(Message.role == "assistant").all()
    avg_ms = (sum(m.response_time_ms for m in messages) / len(messages)) if messages else 0.0
    recent = sorted(docs, key=lambda d: d.created_at, reverse=True)[:8]
    return DashboardStats(
        document_count=len(docs),
        chunk_count=len(chunks),
        question_count=len(messages),
        avg_response_time_ms=round(avg_ms, 1),
        by_department=dict(Counter(d.department for d in docs)),
        by_status=dict(Counter(d.status for d in docs)),
        recent_activity=[
            {"type": "document", "label": d.original_filename, "status": d.status,
             "created_at": d.created_at.isoformat() if d.created_at else ""}
            for d in recent
        ],
        embedding_model=settings.embedding_model,
        embedding_backend=settings.embedding_backend,
        llm_provider=settings.llm_provider,
        vector_store_backend=settings.vector_store_backend,
    )
