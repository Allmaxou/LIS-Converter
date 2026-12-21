"""Constantes de l'application (chemins et limites)."""
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
CONFIG_PATH = APP_DIR / "rules_config.json"
FRONTEND_DIR = APP_DIR.parents[1] / "frontend"

MAX_PDF_BYTES = 20 * 1024 * 1024
MAX_TEXT_CHARS = 500_000
