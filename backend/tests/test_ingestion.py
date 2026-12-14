"""Extraction, cleaning, chunking, dedup, ingestion lifecycle."""
import pytest
from app.core.exceptions import InvalidDocumentError, ScannedPdfError
from app.ingestion.chunker import chunk_sections
from app.ingestion.cleaner import clean_text
from app.ingestion.extractors import extract_docx, extract_pdf, extract_txt
from app.models.models import DocumentChunk
from docx import Document as DocxDocument
from reportlab.pdfgen import canvas

from tests.helpers import make_txt_document

HR_TEXT = """# Politique des congés
Les employés disposent de 22 jours de congé annuel. La demande se fait quinze jours avant le départ.
Le solde est consultable dans AtlasTime.

# Télétravail
Le télétravail est autorisé deux jours par semaine après six mois d'ancienneté.
La convention est signée avec le manager.
"""


def test_clean_text_removes_footers_and_extra_spaces():
    raw = "Texte  propre\nPage 3 sur 12\n\n\nSuite"
    assert clean_text(raw) == "Texte propre\n\nSuite"


def test_extract_txt(tmp_path):
    p = tmp_path / "doc.txt"
    p.write_text(HR_TEXT, encoding="utf-8")
    out = extract_txt(p)
    titles = [s["title"] for s in out["sections"]]
    assert "Politique des congés" in titles
    assert all(s["page_number"] is None for s in out["sections"])


def test_extract_txt_invalid_encoding(tmp_path):
    p = tmp_path / "bad.txt"
    p.write_bytes(b"\xff\xfe invalid \x80")
    with pytest.raises(InvalidDocumentError):
        extract_txt(p)


def test_extract_pdf_text_and_scanned(tmp_path):
    p = tmp_path / "doc.pdf"
    c = canvas.Canvas(str(p))
    c.drawString(70, 800, "Article 1 Conges annuels 22 jours")
    c.drawString(70, 780, "Les salaries disposent de vingt deux jours de conge annuel minimum.")
    c.save()
    out = extract_pdf(p)
    assert out["page_count"] == 1
    assert out["sections"]

    blank = tmp_path / "blank.pdf"
    c2 = canvas.Canvas(str(blank))
    c2.showPage()
    c2.save()
    with pytest.raises(ScannedPdfError):
        extract_pdf(blank)


def test_extract_docx_no_invented_pages(tmp_path):
    p = tmp_path / "doc.docx"
    d = DocxDocument()
    d.add_heading("Politique de remboursement", level=1)
    d.add_paragraph("Les frais de repas en deplacement sont rembourses a hauteur de 120 MAD par jour.")
    d.add_heading("Hebergement", level=1)
    d.add_paragraph("Le plafond hotelier est de 650 MAD par nuit sur facture detaillee.")
    d.save(str(p))
    out = extract_docx(p)
    assert out["sections"][0]["title"] == "Politique de remboursement"
    assert all(s["page_number"] is None for s in out["sections"])


def test_chunking_preserves_metadata_and_overlap():
    sections = [{
        "title": "Article 4", "page_number": 3,
        "paragraphs": [" ".join(["mot"] * 900) + ". " + " ".join(["autre"] * 300) + "."],
    }]
    chunks = chunk_sections(
        sections, chunk_size_tokens=400, chunk_overlap_tokens=60,
        document_id="doc-1", document_name="conges.pdf", department="hr",
        confidentiality_level="INTERNAL", document_version="2.0",
    )
    assert len(chunks) >= 2
    for ch in chunks:
        assert ch["document_id"] == "doc-1"
        assert ch["page_number"] == 3
        assert ch["section_title"] == "Article 4"
        assert ch["department"] == "hr"
        assert len(ch["content"].split()) <= 330  # ~400 tokens bound
    assert [c["chunk_index"] for c in chunks] == list(range(len(chunks)))


def test_ingestion_indexed_and_idempotent_reindex(db, tmp_path):
    doc = make_txt_document(db, tmp_path, "politique_conges.txt", HR_TEXT)
    assert doc.status == "indexed"
    assert doc.chunk_count >= 1
    n1 = db.query(DocumentChunk).filter_by(document_id=doc.id).count()
    from app.ingestion.pipeline import ingest_document

    ingest_document(db, doc)
    n2 = db.query(DocumentChunk).filter_by(document_id=doc.id).count()
    assert n1 == n2 == doc.chunk_count  # no duplicates on reindex


def test_duplicate_upload_rejected(client, tmp_path, admin_headers):
    data = {"file": ("conges.txt", HR_TEXT.encode("utf-8"), "text/plain")}
    r1 = client.post("/api/v1/documents/upload", files=data, headers=admin_headers,
                     data={"department": "hr", "confidentiality_level": "INTERNAL"})
    assert r1.status_code == 201, r1.text
    assert r1.json()["status"] == "indexed"
    data2 = {"file": ("conges-copie.txt", HR_TEXT.encode("utf-8"), "text/plain")}
    r2 = client.post("/api/v1/documents/upload", files=data2, headers=admin_headers,
                     data={"department": "hr", "confidentiality_level": "INTERNAL"})
    assert r2.status_code == 409


def test_invalid_extension_rejected(client, admin_headers):
    data = {"file": ("virus.exe", b"MZ fake", "application/octet-stream")}
    r = client.post("/api/v1/documents/upload", files=data, headers=admin_headers)
    assert r.status_code == 422
