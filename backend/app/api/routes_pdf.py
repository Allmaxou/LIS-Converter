"""POST /api/extract-pdf : texte brut d'un PDF."""
from fastapi import APIRouter, File, HTTPException, Query, UploadFile

from ..core.pdf import extract_pdf_text
from ..settings import MAX_PDF_BYTES

router = APIRouter(prefix="/api", tags=["pdf"])


@router.post("/extract-pdf")
def extract_pdf(file: UploadFile = File(...), tables: bool = Query(False)):
    data = file.file.read(MAX_PDF_BYTES + 1)
    if len(data) > MAX_PDF_BYTES:
        raise HTTPException(413, "PDF trop volumineux (20 Mo maximum).")
    if not data.startswith(b"%PDF"):
        raise HTTPException(415, "Le fichier n'est pas un PDF valide.")
    try:
        return extract_pdf_text(data, tables)
    except Exception:  # PDF protege par mot de passe, corrompu...
        raise HTTPException(422, "PDF illisible ou protégé par mot de passe.")
