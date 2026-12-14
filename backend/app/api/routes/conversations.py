from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, role_name
from app.core.exceptions import NotFoundError
from app.database.session import get_db
from app.models.models import Conversation, User
from app.schemas.schemas import ConversationCreate, ConversationOut, ConversationSummary, MessageOut, SourceOut

router = APIRouter(prefix="/conversations", tags=["Conversations"])


def _owned(db, user: User, conversation_id: str) -> Conversation:
    conv = db.get(Conversation, conversation_id)
    if not conv or (conv.user_id != user.id and role_name(user) != "Admin"):
        raise NotFoundError("Conversation introuvable.")
    return conv


@router.post("", response_model=ConversationOut, status_code=201)
def create_conversation(payload: ConversationCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = Conversation(user_id=user.id, title=payload.title)
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return ConversationOut(id=conv.id, title=conv.title, messages=[])


@router.get("", response_model=list[ConversationSummary])
def list_conversations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = db.query(Conversation)
    if role_name(user) != "Admin":
        query = query.filter(Conversation.user_id == user.id)
    convs = query.order_by(Conversation.updated_at.desc()).all()
    return [
        ConversationSummary(
            id=c.id, title=c.title, message_count=len(c.messages),
            created_at=c.created_at.isoformat() if c.created_at else "",
        )
        for c in convs
    ]


@router.get("/{conversation_id}", response_model=ConversationOut)
def get_conversation(conversation_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = _owned(db, user, conversation_id)
    messages = []
    for m in conv.messages:
        citations = [
            SourceOut(
                citation_id=c.id, document_name=c.document_name, page=c.page_number,
                section=c.section_title, excerpt=c.excerpt, chunk_id=c.chunk_id,
                document_id=c.document_id,
            )
            for c in m.citations
        ]
        messages.append(MessageOut(
            id=m.id, role=m.role, content=m.content,
            retrieval_method=m.retrieval_method, response_time_ms=m.response_time_ms,
            citations=citations,
        ))
    return ConversationOut(id=conv.id, title=conv.title, messages=messages)


@router.delete("/{conversation_id}")
def delete_conversation(conversation_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = _owned(db, user, conversation_id)
    db.delete(conv)
    db.commit()
    return {"deleted": True, "id": conversation_id}
