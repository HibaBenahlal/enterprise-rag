"""Index (or reindex) every document under data/sample_documents/ into the DB,
vectors and BM25. Idempotent: existing SHA-256 uploads by the seed admin are
reindexed in place without duplicates."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
os.environ.setdefault("VECTOR_STORE_BACKEND", "memory")
os.environ.setdefault("EMBEDDING_BACKEND", "hashing")
os.environ.setdefault("DATABASE_URL", f"sqlite:///{ROOT}/enterprise_rag.db")

import hashlib

from app.database.base import Base
from app.database.session import SessionLocal, engine
from app.ingestion.pipeline import ingest_document
from app.models.models import Document, User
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
    seed_users(db)
    admin = db.query(User).filter_by(email="admin@atlas.ma").first()
    sample_dir = ROOT / "data" / "sample_documents"
    seen = 0
    for path in sorted(sample_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in (".pdf", ".docx", ".txt"):
            continue
        data = path.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        doc = db.query(Document).filter(
            Document.sha256 == sha, Document.uploaded_by_id == admin.id
        ).first()
        if not doc:
            dept, conf = CORPUS_META.get(path.name, DEPT_BY_FOLDER[path.parent.name])
            doc = Document(
                filename=path.name, original_filename=path.name, file_path=str(path),
                file_type=path.suffix.lower().lstrip("."), file_size=len(data), sha256=sha,
                department=dept, confidentiality_level=conf, document_version="1.0",
                status="pending", uploaded_by_id=admin.id,
            )
            db.add(doc)
            db.commit()
            db.refresh(doc)
        # If file bytes changed, update the stored path/hash before reindexing
        doc.file_path = str(path)
        doc.sha256 = sha
        db.commit()
        ingest_document(db, doc)
        print(f"  {path.name}: {doc.status} ({doc.chunk_count} chunks)")
        seen += 1
    print(f"Indexed/reindexed {seen} document(s).")


if __name__ == "__main__":
    main()
