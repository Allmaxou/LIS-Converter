"""Constantes de l'application (chemins, limites, options d'environnement)."""
import os
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
CONFIG_PATH = APP_DIR / "rules_config.json"
FRONTEND_DIR = APP_DIR.parents[1] / "frontend"

MAX_PDF_BYTES = 20 * 1024 * 1024
MAX_TEXT_CHARS = 500_000

# /api/docs (Swagger) charge ses scripts depuis un CDN externe : desactivee sauf LIS_API_DOCS=1.
API_DOCS = os.environ.get("LIS_API_DOCS") == "1"
