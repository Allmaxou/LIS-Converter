"""POST /api/reference : references d'echantillon trouvees dans le texte."""
from fastapi import APIRouter

from ..core.references import extract_references
from ..schemas import ReferenceRequest

router = APIRouter(prefix="/api", tags=["reference"])


@router.post("/reference")
def reference_endpoint(request: ReferenceRequest):
    return {"references": extract_references(request.text)}
