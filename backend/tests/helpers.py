"""Helpers shared by tests: build tiny real documents and ingest them."""
import hashlib
from pathlib import Path

from app.ingestion.pipeline import ingest_document
from app.models.models import Document, User


def make_txt_document(db, tmp_path, filename, text, department="hr",
                      confidentiality="INTERNAL", uploader_email="admin@atlas.ma"):
    path = Path(tmp_path) / filename
    path.write_text(text, encoding="utf-8")
    user = db.query(User).filter_by(email=uploader_email).first()
    doc = Document(
        filename=filename, original_filename=filename, file_path=str(path),
        file_type="txt", file_size=path.stat().st_size,
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        department=department, confidentiality_level=confidentiality,
        document_version="1.0", status="pending", uploaded_by_id=user.id,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    ingest_document(db, doc)
    db.refresh(doc)
    return doc
