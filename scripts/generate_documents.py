"""Generate the fictional Atlas Technologies corpus (12 PDF, 8 DOCX, 5 TXT).

Reproducible, no API key needed:
    python scripts/generate_documents.py
Outputs under data/sample_documents/<department>/.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from corpus_data import DEPT_LABELS, DOCUMENTS, FICTIONAL_NOTICE

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "sample_documents"


def _header_lines(doc) -> list[str]:
    return [
        doc["title"],
        "Atlas Technologies — société fictive (projet de démonstration Enterprise RAG)",
        f"Département propriétaire : {doc['owner']} ({DEPT_LABELS[doc['folder']]})",
        f"Niveau de confidentialité : {doc['confidentiality']}  |  Version : {doc['version']}  |  "
        f"Langue : {doc['language']}  |  Effective depuis le {doc['effective']}",
        FICTIONAL_NOTICE,
        "",
    ]


def render_pdf(doc, dest: Path) -> int:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import (
        PageBreak,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=styles["Heading1"], fontSize=16, leading=20, spaceAfter=10)
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=12, leading=15, spaceBefore=14, spaceAfter=6)
    body = ParagraphStyle("body", parent=styles["BodyText"], fontSize=10.5, leading=15, spaceAfter=8, alignment=4)
    meta = ParagraphStyle("meta", parent=styles["BodyText"], fontSize=9, leading=12, textColor="#444444", spaceAfter=4)
    cell = ParagraphStyle("cell", parent=body, fontSize=9, leading=12, spaceAfter=2)
    cell_h = ParagraphStyle("cellh", parent=cell, fontName="Helvetica-Bold", textColor="#10243e")

    story = [Paragraph(doc["title"], h1)]
    for line in _header_lines(doc)[1:]:
        if line:
            story.append(Paragraph(line.replace("&", "&amp;"), meta))
    story.append(Spacer(1, 0.4 * cm))
    for idx, (title, paras, table) in enumerate(doc["sections"]):
        # Formal policy layout: each article/section starts on a new page.
        if idx > 0:
            story.append(PageBreak())
        story.append(Paragraph(title.replace("&", "&amp;"), h2))
        for p in paras:
            story.append(Paragraph(p.replace("&", "&amp;"), body))
        if table:
            rows = []
            for r_i, row in enumerate(table):
                st = cell_h if r_i == 0 else cell
                rows.append([Paragraph(str(c).replace("&", "&amp;"), st) for c in row])
            t = Table(rows, hAlign="LEFT")
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), "#1f4e79"),
                ("TEXTCOLOR", (0, 0), (-1, 0), "#ffffff"),
                ("GRID", (0, 0), (-1, -1), 0.4, "#9db8d6"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), ["#ffffff", "#eef3f9"]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            story.append(Spacer(1, 0.15 * cm))
            story.append(t)
            story.append(Spacer(1, 0.25 * cm))

    def footer(canvas, doc_):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor("#607d9b")
        canvas.drawString(2 * cm, 1 * cm, "Atlas Technologies (fictif) — Enterprise RAG demo corpus")
        canvas.drawRightString(A4[0] - 2 * cm, 1 * cm, f"Page {doc_.page}")
        canvas.restoreState()

    doc_pdf = SimpleDocTemplate(str(dest), pagesize=A4,
                                leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
                                title=doc["title"], author="Atlas Technologies (fictif)")
    doc_pdf.build(story, onFirstPage=footer, onLaterPages=footer)
    import fitz

    return len(fitz.open(str(dest)))


def render_docx(doc, dest: Path):
    from docx import Document as DocxDocument
    from docx.shared import Pt

    d = DocxDocument()
    style = d.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    d.add_heading(doc["title"], level=0)
    for line in _header_lines(doc)[1:]:
        if line:
            d.add_paragraph(line)
    for title, paras, table in doc["sections"]:
        d.add_heading(title, level=1)
        for p in paras:
            d.add_paragraph(p)
        if table:
            t = d.add_table(rows=1, cols=len(table[0]))
            t.style = "Light Grid Accent 1"
            for j, val in enumerate(table[0]):
                t.rows[0].cells[j].text = str(val)
            for row in table[1:]:
                cells = t.add_row().cells
                for j, val in enumerate(row):
                    cells[j].text = str(val)
            d.add_paragraph("")
    d.core_properties.title = doc["title"]
    d.core_properties.author = "Atlas Technologies (fictif)"
    d.save(str(dest))


def render_txt(doc, dest: Path):
    lines = _header_lines(doc)
    for title, paras, table in doc["sections"]:
        lines.append(f"# {title}")
        lines.append("")
        for p in paras:
            lines.append(p)
            lines.append("")
        if table:
            for row in table:
                lines.append(" | ".join(str(c) for c in row))
            lines.append("")
    dest.write_text("\n".join(lines), encoding="utf-8")


def main():
    counts = {"pdf": 0, "docx": 0, "txt": 0}
    pdf_pages = 0
    for doc in DOCUMENTS:
        dest = OUT / doc["folder"] / doc["filename"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        if doc["fmt"] == "pdf":
            pages = render_pdf(doc, dest)
            pdf_pages += pages
            print(f"[PDF  {pages:2d}p] {dest.relative_to(ROOT)}")
        elif doc["fmt"] == "docx":
            render_docx(doc, dest)
            print(f"[DOCX      ] {dest.relative_to(ROOT)}")
        else:
            render_txt(doc, dest)
            print(f"[TXT       ] {dest.relative_to(ROOT)}")
        counts[doc["fmt"]] += 1
    print(f"\nTotal: {sum(counts.values())} documents {counts} — "
          f"PDF pages: {pdf_pages} (DOCX/TXT : pagination dépendante du lecteur).")


if __name__ == "__main__":
    main()
