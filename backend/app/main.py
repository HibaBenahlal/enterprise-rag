"""FastAPI application entrypoint. Business logic lives in services/rag/retrieval."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.routes import ask, auth, conversations, dashboard, documents, evaluation, search
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.database.base import Base
from app.database.session import engine

logger = logging.getLogger(__name__)
settings = get_settings()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Dev convenience (SQLite/local): create tables if absent.
    # Production: use Alembic migrations (alembic upgrade head).
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    lifespan=lifespan,
    title="Enterprise RAG — Intelligent Document Search & QA",
    description=(
        "Assistant documentaire Atlas Technologies : ingestion PDF/DOCX/TXT, "
        "embeddings multilingues, recherche sémantique / BM25 / hybride + reranking, "
        "génération grounded avec citations (Groq ou Ollama)."
    ),
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(AppError)
async def app_error_handler(request, exc: AppError):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


@app.get("/health")
def health():
    return {"status": "ok", "service": "enterprise-rag-backend"}


@app.get("/ready")
def ready():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ready", "database": "ok"}
    except Exception as exc:
        return JSONResponse(status_code=503, content={"status": "not_ready", "detail": str(exc)})


@app.get("/")
def root():
    return {"name": "Enterprise RAG", "docs": "/docs", "health": "/health"}


app.include_router(auth.router, prefix="/api/v1")
app.include_router(documents.router, prefix="/api/v1")
app.include_router(search.router, prefix="/api/v1")
app.include_router(ask.router, prefix="/api/v1")
app.include_router(conversations.router, prefix="/api/v1")
app.include_router(dashboard.router, prefix="/api/v1")
app.include_router(evaluation.router, prefix="/api/v1")
