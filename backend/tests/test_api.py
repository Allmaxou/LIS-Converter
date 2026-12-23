from fastapi.testclient import TestClient

from app.main import app
from helpers import PREFIX

client = TestClient(app)


def test_config_exposes_resolved_prefix():
    profiles = client.get("/api/config").json()["profiles"]
    assert {p["id"] for p in profiles} == {"commentaire_70", "lis_saint_luc"}
    assert all(p["prefix"] == PREFIX and p["block_size"] == 13 for p in profiles)

def test_pdf_validation():
    response = client.post("/api/extract-pdf", files={"file": ("x.pdf", b"pas un pdf", "application/pdf")})
    assert response.status_code == 415


def test_frontend_is_served_with_javascript_mime_type():
    assert client.get("/").status_code == 200
    response = client.get("/js/main.js")
    assert response.status_code == 200 and "javascript" in response.headers["content-type"]


def test_security_headers_and_no_cache_on_api():
    page = client.get("/")
    assert "default-src 'self'" in page.headers["content-security-policy"]
    assert page.headers["x-content-type-options"] == "nosniff"
    api = client.post("/api/reference", json={"text": "Votre référence : 5510856 1"})
    assert api.headers["cache-control"] == "no-store"
    assert page.headers["cache-control"] == "no-cache"


def test_docs_disabled_by_default_and_version_exposed():
    from app import __version__
    assert client.get("/api/docs").status_code == 404
    assert client.get("/api/openapi.json").status_code == 404
    assert client.get("/api/config").json()["version"] == __version__
