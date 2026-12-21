"""Extraction locale de texte depuis des PDF natifs (pdfplumber). Pas d'OCR dans le MVP."""
from __future__ import annotations

import io

import pdfplumber

SCANNED_WARNING = "Aucun texte trouvé : PDF probablement scanné (image). L'OCR n'est pas encore disponible."


def _page_text(page, read_tables: bool) -> str:
    text = ""
    if read_tables:
        rows = []
        for table in page.extract_tables():
            for row in table:
                rows.append("  ".join((cell or "").replace("\n", " ").strip() for cell in row))
        text = "\n".join(rows)
    return text if text.strip() else (page.extract_text(x_tolerance=2, y_tolerance=3) or "")


def extract_pdf_text(data: bytes, read_tables: bool = False) -> dict:
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        page_count = len(pdf.pages)
        pages = [_page_text(page, read_tables) for page in pdf.pages]
    text = "\n\n".join(page.strip() for page in pages if page.strip())
    return {"text": text, "pages": page_count, "warnings": [] if text.strip() else [SCANNED_WARNING]}
