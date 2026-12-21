"""Modeles des requetes de l'API."""
from pydantic import BaseModel, Field

from .settings import MAX_TEXT_CHARS


class FormatRequest(BaseModel):
    text: str = Field(max_length=MAX_TEXT_CHARS)
    lab: str = "generic"
    profile: str

class ReferenceRequest(BaseModel):
    text: str = Field(max_length=MAX_TEXT_CHARS)
