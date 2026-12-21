"""Extraction locale de texte depuis des PDF natifs (pdfplumber). Pas d'OCR dans le MVP."""
from __future__ import annotations

import io

import pdfplumber


def extract_pdf_text(data: bytes, tables: bool = False) -> dict:
    pages: list[str] = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        page_count = len(pdf.pages)
        for page in pdf.pages:
            txt = ""
            if tables:
                rows = []
                for table in page.extract_tables():
                    for row in table:
                        rows.append("  ".join((c or "").replace("\n", " ").strip() for c in row))
                txt = "\n".join(rows)
            if not txt.strip():
                txt = page.extract_text(x_tolerance=2, y_tolerance=3) or ""
            pages.append(txt)

    text = "\n\n".join(p.strip() for p in pages if p.strip())
    warnings = []
    if not text.strip():
        warnings.append("Aucun texte trouvé : PDF probablement scanné (image). L'OCR n'est pas encore disponible.")
    return {"text": text, "pages": page_count, "warnings": warnings}
