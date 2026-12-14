"""Pytest setup: force lightweight, offline mode BEFORE importing the app."""
import os
import sys

_backend = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.abspath(_backend))

os.environ.setdefault("DATABASE_URL", "sqlite:///./enterprise_rag_test.db")
os.environ.setdefault("EMBEDDING_BACKEND", "hashing")
os.environ.setdefault("VECTOR_STORE_BACKEND", "memory")
os.environ.setdefault("LLM_PROVIDER", "none")
os.environ.setdefault("RERANKER_BACKEND", "lexical")
os.environ.setdefault("LIGHTWEIGHT_MODE", "true")

import pytest  # noqa: E402
from app.database.base import Base  # noqa: E402
from app.database.session import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.retrieval.embeddings import reset_embedder  # noqa: E402
from app.retrieval.reranker import reset_reranker  # noqa: E402
from app.retrieval.vectorstore import reset_vector_store  # noqa: E402
from app.services.search_service import invalidate_bm25  # noqa: E402
from app.services.seed_service import seed_users  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    reset_embedder()
    reset_reranker()
    reset_vector_store()
    invalidate_bm25()
    db = SessionLocal()
    seed_users(db)
    db.close()
    yield


@pytest.fixture()
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def admin_headers(client):
    r = client.post("/api/v1/auth/login", json={"email": "admin@atlas.ma", "password": "Admin123!"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture()
def employee_headers(client):
    r = client.post("/api/v1/auth/login", json={"email": "employee@atlas.ma", "password": "Employee123!"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture()
def hr_headers(client):
    r = client.post("/api/v1/auth/login", json={"email": "hr@atlas.ma", "password": "HrManager123!"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
