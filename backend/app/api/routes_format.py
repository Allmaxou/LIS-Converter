"""POST /api/format : conversion du texte selon le laboratoire et le gabarit."""
from fastapi import APIRouter, HTTPException

from ..core.pipeline import format_text
from ..schemas import FormatRequest

router = APIRouter(prefix="/api", tags=["format"])


def _bad_request(error: Exception) -> HTTPException:
    return HTTPException(400, str(error).strip("'\""))


@router.post("/format")
def format_endpoint(request: FormatRequest):
    try:
        return format_text(request.text, request.lab, request.profile)
    except (KeyError, ValueError) as error:
        raise _bad_request(error)