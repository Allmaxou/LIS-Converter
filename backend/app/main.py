"""Point d'entree : assemble l'API et sert le front-end statique."""
import mimetypes

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from .api import routers
from .settings import FRONTEND_DIR

# Windows peut declarer .js en text/plain, ce qui bloque les modules ES du navigateur.
mimetypes.add_type("text/javascript", ".js")

app = FastAPI(title="Convertisseur LIS AS/400", docs_url="/api/docs", redoc_url=None,
              openapi_url="/api/openapi.json")
for router in routers:
    app.include_router(router)

# Doit rester en dernier : monte le front a la racine.
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
