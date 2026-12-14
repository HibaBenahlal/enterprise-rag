"""Evaluation endpoints: run retrieval benchmark over questions.json."""
from __future__ import annotations

import json
import time
from pathlib import Path

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.exceptions import InvalidDocumentError
from app.database.session import get_db
from app.evaluation.metrics import evaluate_rankings
from app.models.models import Document, EvaluationRun, User
from app.schemas.schemas import EvaluationRunOut, EvaluationRunRequest
from app.services.search_service import retrieve

router = APIRouter(prefix="/evaluation", tags=["Evaluation"])


def run_benchmark(db: Session, dataset_path: str, strategies: list[str]) -> dict:
    path = Path(dataset_path)
    if not path.exists():
        raise InvalidDocumentError(
            f"Dataset introuvable : {dataset_path}. Générez-le avec scripts/generate_evaluation_dataset.py."
        )
    questions = json.loads(path.read_text(encoding="utf-8"))
    filename_to_id = {d.original_filename: d.id for d in db.query(Document).all()}

    results: dict[str, dict] = {}
    for strategy in strategies:
        cases = []
        for q in questions:
            role = q.get("user_role", "Employee")
            start = time.perf_counter()
            hits = retrieve(db, role, q["question"], strategy=strategy, final_top_k=5)
            latency = (time.perf_counter() - start) * 1000
            ranked_ids: list[str] = []
            for h in hits:
                if h["document_id"] not in ranked_ids:
                    ranked_ids.append(h["document_id"])
            relevant = {
                filename_to_id[fn] for fn in q.get("relevant_document_ids", [])
                if fn in filename_to_id
            }
            # Same insufficiency guard as /ask (single source of truth)
            from app.rag.service import is_insufficient_context

            correctly_refused = is_insufficient_context(hits, q["question"])
            cases.append({
                "ranked_doc_ids": ranked_ids,
                "relevant_doc_ids": sorted(relevant),
                "latency_ms": latency,
                "answerable": q.get("answerable", True),
                "correctly_refused": correctly_refused,
            })
        results[strategy] = evaluate_rankings(cases)
    return results


@router.post("/run", response_model=EvaluationRunOut)
def run_evaluation(payload: EvaluationRunRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    metrics = run_benchmark(db, payload.dataset_path, payload.strategies)
    run_rec = EvaluationRun(
        dataset_path=payload.dataset_path,
        strategies={"strategies": payload.strategies},
        metrics=metrics,
        created_by_id=user.id,
    )
    db.add(run_rec)
    db.commit()
    db.refresh(run_rec)
    return EvaluationRunOut(
        id=run_rec.id, metrics=metrics,
        created_at=run_rec.created_at.isoformat() if run_rec.created_at else "",
    )


@router.get("/results")
def list_results(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    runs = db.query(EvaluationRun).order_by(EvaluationRun.created_at.desc()).limit(10).all()
    return [
        {
            "id": r.id, "dataset_path": r.dataset_path, "metrics": r.metrics,
            "created_at": r.created_at.isoformat() if r.created_at else "",
        }
        for r in runs
    ]
