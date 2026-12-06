import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from legal_lense.api import create_app  # noqa: E402
from legal_lense.config import Settings  # noqa: E402
from legal_lense.ingestion.ocr import MultiEngineOCR  # noqa: E402
from legal_lense.nlp import ClauseTagger  # noqa: E402
from legal_lense.pipeline import Pipeline  # noqa: E402
from legal_lense.storage import DocumentStore  # noqa: E402


@pytest.fixture
def client(tmp_path, fake_runner):
    pipeline = Pipeline(ocr=MultiEngineOCR([]), tagger=ClauseTagger(), runner=fake_runner,
                        store=DocumentStore(tmp_path / "api.db"))
    settings = Settings(gemini_api_key="test", max_upload_mb=1, database_path=tmp_path / "api.db")
    c = TestClient(create_app(settings, pipeline))
    res = c.post("/api/auth/register", json={"username": "asha", "email": "asha@example.com",
                                             "password": "correct-horse-9"})
    assert res.status_code == 201, res.text
    return c


def test_health(client):
    body = client.get("/api/health").json()
    assert body["status"] == "ok" and body["tagger"] == "keywords"


def test_analyze_list_get_delete(client, text_pdf):
    res = client.post("/api/analyze", files={"document": ("contract.pdf", text_pdf, "application/pdf")})
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["risk_score"] == 30 and len(body["report"]["risks"]) == 1

    listing = client.get("/api/documents").json()
    assert listing[0]["id"] == body["id"]
    assert client.get(f"/api/documents/{body['id']}").status_code == 200
    assert client.delete(f"/api/documents/{body['id']}").status_code == 204
    assert client.get(f"/api/documents/{body['id']}").status_code == 404


def test_rejects_bad_type(client):
    res = client.post("/api/analyze", files={"document": ("evil.pdf", b"MZ not a pdf", "application/pdf")})
    assert res.status_code == 400


def test_rejects_large_file(client):
    big = b"%PDF-" + b"0" * (1024 * 1024 + 10)
    res = client.post("/api/analyze", files={"document": ("big.pdf", big, "application/pdf")})
    assert res.status_code == 413


def test_scanned_without_ocr_is_422(client, scanned_pdf):
    res = client.post("/api/analyze", files={"document": ("scan.pdf", scanned_pdf, "application/pdf")})
    assert res.status_code == 422


def test_reports_need_sign_in(client):
    client.post("/api/auth/logout")
    assert client.get("/api/documents").status_code == 401
    res = client.post("/api/analyze", files={"document": ("c.txt", b"x" * 100, "text/plain")})
    assert res.status_code == 401
