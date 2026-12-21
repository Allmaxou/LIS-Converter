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
