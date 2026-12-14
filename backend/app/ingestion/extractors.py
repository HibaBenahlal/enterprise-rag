"""Extraction PDF (PyMuPDF), DOCX (python-docx), TXT UTF-8.

Returns structured sections: [{title, page_number|None, paragraphs:[str]}].
DOCX never invents page numbers. Scanned PDFs (no text) raise ScannedPdfError.
"""
from __future__ import annotations

from pathlib import Path

from app.core.exceptions import InvalidDocumentError, ScannedPdfError
from app.ingestion.cleaner import clean_text

_MIN_CHARS_PER_PAGE = 40


def extract_pdf(path: str | Path) -> dict:
    import fitz  # PyMuPDF

    doc = fitz.open(path)
    sections: list[dict] = []
    current: dict | None = None
    total_chars = 0
    for page_no, page in enumerate(doc, start=1):
        text = page.get_text("text")
        total_chars += len(text.strip())
        page_text = clean_text(text)
        for block in page_text.split("\n"):
            line = block.strip()
            if not line:
                continue
            is_heading = _looks_like_heading(line)
            if is_heading:
                if current:
                    sections.append(current)
                current = {"title": line, "page_number": page_no, "paragraphs": []}
            else:
                if current is None:
                    current = {"title": "", "page_number": page_no, "paragraphs": []}
                current["paragraphs"].append(line)
    if current:
        sections.append(current)
    if total_chars < _MIN_CHARS_PER_PAGE * max(len(doc), 1):
        raise ScannedPdfError(
            "Ce PDF ne contient pas de texte exploitable (probablement un document scanné). "
            "Un OCR est nécessaire avant l'indexation."
        )
    return {"sections": sections, "page_count": len(doc), "format": "pdf"}


def extract_docx(path: str | Path) -> dict:
    from docx import Document as DocxDocument

    doc = DocxDocument(str(path))
    sections: list[dict] = []
    current: dict | None = None
    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue
        style = (para.style.name or "") if para.style else ""
        if style.startswith("Heading") or style.lower().startswith("title"):
            if current:
                sections.append(current)
            current = {"title": text, "page_number": None, "paragraphs": []}
        else:
            if current is None:
                current = {"title": "", "page_number": None, "paragraphs": []}
            current["paragraphs"].append(text)
    # Tables: append cell text to the last section
    for table in doc.tables:
        rows = []
        for row in table.rows:
            rows.append(" | ".join(c.text.strip() for c in row.cells))
        if rows:
            if current is None:
                current = {"title": "", "page_number": None, "paragraphs": []}
            current["paragraphs"].append("\n".join(rows))
    if current:
        sections.append(current)
    if not sections or sum(len(p) for s in sections for p in s["paragraphs"]) == 0:
        raise InvalidDocumentError("Document DOCX vide ou sans texte exploitable.")
    return {"sections": sections, "page_count": 0, "format": "docx"}


def extract_txt(path: str | Path) -> dict:
    raw = Path(path).read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise InvalidDocumentError("Fichier TXT invalide : encodage UTF-8 requis.") from exc
    text = clean_text(text)
    sections: list[dict] = []
    current = {"title": "", "page_number": None, "paragraphs": []}
    for line in text.split("\n"):
        s = line.strip()
        if s.startswith("#"):
            if current["paragraphs"]:
                sections.append(current)
            current = {"title": s.lstrip("# ").strip(), "page_number": None, "paragraphs": []}
        elif s:
            current["paragraphs"].append(s)
    if current["paragraphs"] or current["title"]:
        sections.append(current)
    if not sections:
        raise InvalidDocumentError("Fichier TXT vide.")
    return {"sections": sections, "page_count": 0, "format": "txt"}


def _looks_like_heading(line: str) -> bool:
    import re

    if len(line) > 120:
        return False
    patterns = [
        r"^(Article|Chapitre|Section|Partie)\s+[\dIVX]+",
        r"^\d+(\.\d+)*\s+\S+",
        r"^[A-ZÀ-Þ][A-ZÀ-Þ0-9 /&'\-]{3,}$",
    ]
    return any(re.match(p, line) for p in patterns)


EXTRACTORS = {"pdf": extract_pdf, "docx": extract_docx, "txt": extract_txt}


def extract(path: str | Path, file_type: str) -> dict:
    fn = EXTRACTORS.get(file_type.lower().lstrip("."))
    if fn is None:
        raise InvalidDocumentError(f"Format non supporté : {file_type}. Formats acceptés : PDF, DOCX, TXT.")
    return fn(path)
