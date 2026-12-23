"""Point d'entree : assemble l'API et sert le front-end statique."""
import mimetypes

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles

from . import __version__
from .api import routers
from .settings import API_DOCS, FRONTEND_DIR

# Windows peut declarer .js en text/plain, ce qui bloque les modules ES du navigateur.
mimetypes.add_type("text/javascript", ".js")

DOCS_URL = "/api/docs" if API_DOCS else None   # Swagger UI (CDN) : exclue de la CSP stricte
SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; object-src 'none'; "
                               "base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}

app = FastAPI(title="Convertisseur LIS AS/400", version=__version__, docs_url=DOCS_URL, redoc_url=None,
              openapi_url="/api/openapi.json" if API_DOCS else None)
for router in routers:
    app.include_router(router)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path != DOCS_URL:
        response.headers.update(SECURITY_HEADERS)
    # API : resultats de labo, jamais en cache. Front : revalide a chaque chargement (mise a jour visible aussitot).
    response.headers["Cache-Control"] = "no-store" if path.startswith("/api/") else "no-cache"
    return response


# Doit rester en dernier : monte le front a la racine.
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
