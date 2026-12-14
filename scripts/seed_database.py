"""Seed demo users/roles and index the sample corpus.

Usage (from repo root, backend installed or light deps):
    python scripts/seed_database.py
Honours DATABASE_URL / EMBEDDING_BACKEND etc. from the environment / .env.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT))

# Default to the lightweight local mode unless explicitly configured
os.environ.setdefault("VECTOR_STORE_BACKEND", "memory")
os.environ.setdefault("EMBEDDING_BACKEND", "hashing")
os.environ.setdefault("DATABASE_URL", f"sqlite:///{ROOT}/enterprise_rag.db")

import hashlib

from app.database.base import Base
from app.database.session import SessionLocal, engine
from app.ingestion.pipeline import ingest_document
from app.models.models import Document
from app.services.seed_service import seed_users

sys.path.insert(0, str(ROOT / "scripts"))
from corpus_data import DOCUMENTS as _CORPUS_DOCS  # noqa: E402

CORPUS_META = {d["filename"]: (d["folder"], d["confidentiality"]) for d in _CORPUS_DOCS}
DEPT_BY_FOLDER = {
    "hr": ("hr", "INTERNAL"), "finance": ("finance", "INTERNAL"), "it": ("it", "INTERNAL"),
    "legal": ("legal", "CONFIDENTIAL"), "administration": ("administration", "INTERNAL"),
    "project_management": ("project_management", "INTERNAL"),
}


def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    info = seed_users(db)
    print("Seeded:", info)
    admin = db.query(__import__("app.models.models", fromlist=["User"]).User).filter_by(email="admin@atlas.ma").first()

    sample_dir = ROOT / "data" / "sample_documents"
    indexed = skipped = 0
    for path in sorted(sample_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in (".pdf", ".docx", ".txt"):
            continue
        data = path.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        if db.query(Document).filter(Document.sha256 == sha, Document.uploaded_by_id == admin.id).first():
            skipped += 1
            continue
        dept, conf = CORPUS_META.get(path.name, DEPT_BY_FOLDER[path.parent.name])
        doc = Document(
            filename=path.name, original_filename=path.name, file_path=str(path),
            file_type=path.suffix.lower().lstrip("."), file_size=len(data), sha256=sha,
            department=dept, confidentiality_level=conf, document_version="1.0",
            status="pending", uploaded_by_id=admin.id, language="fr",
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)
        ingest_document(db, doc)
        print(f"  {path.name}: status={doc.status} chunks={doc.chunk_count}")
        indexed += 1
    print(f"Done. Indexed {indexed} document(s), skipped {skipped} duplicate(s).")


if __name__ == "__main__":
    main()
