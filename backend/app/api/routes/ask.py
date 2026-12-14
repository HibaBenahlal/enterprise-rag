"""POST /ask — grounded RAG answer with validated, backend-built citations."""
import time

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, role_name
from app.core.exceptions import NotFoundError
from app.database.session import get_db
from app.models.models import Citation, Conversation, Feedback, Message, User
from app.rag.service import answer_question
from app.schemas.schemas import AskRequest, AskResponse, FeedbackRequest, SourceOut

router = APIRouter(tags=["Assistant"])


def _get_or_create_conversation(db, user: User, conversation_id: str | None, question: str) -> Conversation:
    if conversation_id:
        conv = db.get(Conversation, conversation_id)
        if not conv or (conv.user_id != user.id and role_name(user) != "Admin"):
            raise NotFoundError("Conversation introuvable.")
        return conv
    conv = Conversation(
        user_id=user.id,
        title=question[:80] or "New conversation",
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return conv


@router.post("/ask", response_model=AskResponse)
def ask(payload: AskRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    start = time.perf_counter()
    conv = _get_or_create_conversation(db, user, payload.conversation_id, payload.question)

    history = [
        {"role": m.role, "content": m.content}
        for m in db.query(Message).filter(Message.conversation_id == conv.id).order_by(Message.created_at).all()
    ]
    result = answer_question(
        db, role_name(user), payload.question,
        strategy=payload.strategy, top_k=payload.top_k, history=history,
    )
    elapsed = (time.perf_counter() - start) * 1000

    user_msg = Message(conversation_id=conv.id, role="user", content=payload.question)
    db.add(user_msg)
    db.commit()
    assistant_msg = Message(
        conversation_id=conv.id, role="assistant", content=result["answer"],
        retrieval_method=payload.strategy, response_time_ms=elapsed,
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    sources = []
    for i, src in enumerate(result["sources"], start=1):
        db.add(Citation(
            message_id=assistant_msg.id, chunk_id=src.get("chunk_id", ""),
            document_id=src.get("document_id", ""), document_name=src.get("document_name", ""),
            page_number=src.get("page"), section_title=src.get("section", ""),
            excerpt=src.get("excerpt", ""),
        ))
        sources.append(SourceOut(citation_id=i, **src))
    db.commit()
    conv.title = conv.title or payload.question[:80]
    db.commit()

    return AskResponse(
        answer=result["answer"], sources=sources,
        retrieval_method=payload.strategy, response_time_ms=round(elapsed, 1),
        conversation_id=conv.id, generation_mode=result.get("generation_mode", ""),
        message_id=assistant_msg.id,
    )


@router.post("/feedback")
def feedback(payload: FeedbackRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    msg = db.get(Message, payload.message_id)
    if not msg:
        raise NotFoundError("Message introuvable.")
    fb = Feedback(message_id=payload.message_id, user_id=user.id, rating=payload.rating, comment=payload.comment)
    db.add(fb)
    db.commit()
    return {"ok": True, "feedback_id": fb.id}
