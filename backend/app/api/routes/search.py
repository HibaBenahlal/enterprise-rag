"""POST /search — retrieval only, no LLM generation."""
import time

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, role_name
from app.database.session import get_db
from app.models.models import User
from app.schemas.schemas import SearchHit, SearchRequest, SearchResponse
from app.services.search_service import retrieve

router = APIRouter(tags=["Search"])


@router.post("/search", response_model=SearchResponse)
def search(payload: SearchRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    start = time.perf_counter()
    hits = retrieve(db, role_name(user), payload.query, strategy=payload.strategy, final_top_k=payload.top_k)
    elapsed = (time.perf_counter() - start) * 1000
    return SearchResponse(
        query=payload.query,
        strategy=payload.strategy,
        results=[SearchHit(**h) for h in hits],
        response_time_ms=round(elapsed, 1),
    )
