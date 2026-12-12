"""Teste ale API-ului. Au nevoie de fastapi și httpx; fără ele sunt sărite."""
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from app.main import create_app  # noqa: E402
from conftest import PDF_BYTES, SAMPLE_PDF, fake_analyzer  # noqa: E402


@pytest.fixture
def client(settings):
    return TestClient(create_app(settings, analyzer=fake_analyzer))


def upload(client, name="doc.pdf", content=PDF_BYTES):
    return client.post("/files", files={"file": (name, content, "application/pdf")})


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_flux_complet(client):
    response = upload(client)
    assert response.status_code == 201
    body = response.json()
    assert body["page_count"] == 3
    assert [p["route"] for p in body["pages"]] == ["text", "visual", "text"]
    file_id = body["id"]

    assert [f["id"] for f in client.get("/files").json()] == [file_id]
    assert client.get(f"/files/{file_id}").json()["filename"] == "doc.pdf"

    page = client.get(f"/files/{file_id}/pages/2").json()
    assert page["text"] == "scurt"
    assert page["route"] == "visual"

    image = client.get(f"/files/{file_id}/pages/1/image")
    assert image.status_code == 200
    assert image.headers["content-type"] == "image/png"

    assert client.delete(f"/files/{file_id}").status_code == 204
    assert client.get(f"/files/{file_id}").status_code == 404
    assert client.get("/files").json() == []


def test_upload_non_pdf_da_422(client):
    assert upload(client, "poza.png", b"\x89PNG....").status_code == 422


def test_resurse_inexistente_dau_404(client):
    assert client.get("/files/999").status_code == 404
    assert client.get("/files/999/pages/1").status_code == 404
    assert client.delete("/files/999").status_code == 404


def test_pagina_inexistenta_da_404(client):
    file_id = upload(client).json()["id"]
    assert client.get(f"/files/{file_id}/pages/99").status_code == 404
    assert client.get(f"/files/{file_id}/pages/99/image").status_code == 404


def test_cu_pdf_real_si_pymupdf(settings):
    """Test cap-coadă pe PDF-ul BiblioNet: aici se verifică și PyMuPDF."""
    pytest.importorskip("pymupdf")
    real_client = TestClient(create_app(settings))  # analizorul real
    body = upload(real_client, "specificatie.pdf", SAMPLE_PDF.read_bytes()).json()

    assert body["page_count"] == 8
    routes = {p["page_number"]: p["route"] for p in body["pages"]}
    assert routes[6] == "visual"                       # pagina cu diagrama
    assert all(routes[n] == "text" for n in (1, 2, 3, 4, 5, 7, 8))
