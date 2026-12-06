import sqlite3

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from legal_lense.api import create_app  # noqa: E402
from legal_lense.auth import COOKIE_NAME, hash_password, verify_password  # noqa: E402
from legal_lense.config import Settings  # noqa: E402
from legal_lense.ingestion.ocr import MultiEngineOCR  # noqa: E402
from legal_lense.nlp import ClauseTagger  # noqa: E402
from legal_lense.pipeline import Pipeline  # noqa: E402
from legal_lense.storage import DocumentStore  # noqa: E402

PASSWORD = "correct-horse-9"


@pytest.fixture
def app(tmp_path, fake_runner):
    pipeline = Pipeline(ocr=MultiEngineOCR([]), tagger=ClauseTagger(), runner=fake_runner,
                        store=DocumentStore(tmp_path / "auth.db"))
    settings = Settings(gemini_api_key="test", database_path=tmp_path / "auth.db", auth_dev_reset_links=True)
    return create_app(settings, pipeline)


def register(client, username="asha", email="asha@example.com", password=PASSWORD):
    return client.post("/api/auth/register", json={"username": username, "email": email, "password": password})


def test_password_hashing():
    h = hash_password("s3cret-pass")
    assert h.startswith("scrypt$") and "s3cret" not in h
    assert verify_password("s3cret-pass", h)
    assert not verify_password("wrong-pass1", h)
    assert not verify_password("anything", "garbage")


def test_register_login_logout_me(app):
    c = TestClient(app)
    assert c.get("/api/auth/me").status_code == 401
    res = register(c)
    assert res.status_code == 201 and res.json()["username"] == "asha"
    assert "password" not in res.text
    cookie = res.headers["set-cookie"]
    assert COOKIE_NAME in cookie and "HttpOnly" in cookie and "samesite=lax" in cookie.lower()
    assert c.get("/api/auth/me").json()["email"] == "asha@example.com"

    assert c.post("/api/auth/logout").status_code == 204
    assert c.get("/api/auth/me").status_code == 401

    # sign in with username (any case) or email
    assert c.post("/api/auth/login", json={"identifier": "ASHA", "password": PASSWORD}).status_code == 200
    c.post("/api/auth/logout")
    res = c.post("/api/auth/login", json={"identifier": "asha@example.com", "password": PASSWORD, "remember": True})
    assert res.status_code == 200 and "Max-Age" in res.headers["set-cookie"]


def test_register_validation_and_duplicates(app):
    c = TestClient(app)
    assert register(c, username="a b").status_code == 422
    assert register(c, email="not-an-email").status_code == 422
    assert register(c, password="short1").status_code == 422
    assert register(c, password="onlyletters").status_code == 422
    assert register(c).status_code == 201
    assert register(TestClient(app), email="other@example.com").status_code == 409
    assert register(TestClient(app), username="other", email="ASHA@example.com").status_code == 409


def test_wrong_password_and_rate_limit(app):
    c = TestClient(app)
    register(c)
    c.post("/api/auth/logout")
    bad = {"identifier": "asha", "password": "nope-nope-1"}
    assert c.post("/api/auth/login", json=bad).json()["detail"] == "Incorrect username or password."
    assert c.post("/api/auth/login", json={"identifier": "ghost", "password": "x"}).status_code == 401
    codes = [c.post("/api/auth/login", json=bad).status_code for _ in range(10)]
    assert codes[-1] == 429
    # even the right password is refused while locked out
    assert c.post("/api/auth/login", json={"identifier": "asha", "password": PASSWORD}).status_code == 429


def test_forgot_and_reset_password(app):
    c = TestClient(app)
    register(c)
    other_device = TestClient(app)
    other_device.post("/api/auth/login", json={"identifier": "asha", "password": PASSWORD})

    unknown = c.post("/api/auth/forgot-password", json={"email": "nobody@example.com"}).json()
    assert "dev_reset_url" not in unknown and "If an account" in unknown["message"]

    url = c.post("/api/auth/forgot-password", json={"email": "Asha@Example.com"}).json()["dev_reset_url"]
    token = url.split("token=")[1]
    assert c.post("/api/auth/reset-password", json={"token": token, "password": "weak"}).status_code == 422
    assert c.post("/api/auth/reset-password", json={"token": token, "password": "brand-new-7"}).status_code == 204
    # single use
    assert c.post("/api/auth/reset-password", json={"token": token, "password": "brand-new-8"}).status_code == 400
    # every session is signed out, the old password is gone, the new one works
    assert other_device.get("/api/auth/me").status_code == 401
    assert c.post("/api/auth/login", json={"identifier": "asha", "password": PASSWORD}).status_code == 401
    assert c.post("/api/auth/login", json={"identifier": "asha", "password": "brand-new-7"}).status_code == 200


def test_change_password(app):
    c = TestClient(app)
    register(c)
    other_device = TestClient(app)
    other_device.post("/api/auth/login", json={"identifier": "asha", "password": PASSWORD})
    body = {"current_password": "wrong-one-1", "new_password": "fresh-pass-2"}
    assert c.post("/api/auth/change-password", json=body).status_code == 400
    body["current_password"] = PASSWORD
    assert c.post("/api/auth/change-password", json=body).status_code == 204
    assert c.get("/api/auth/me").status_code == 200  # this session stays signed in
    assert other_device.get("/api/auth/me").status_code == 401


def test_reports_are_private_per_user(app, contract_text):
    alice, bob = TestClient(app), TestClient(app)
    register(alice)
    register(bob, username="bob", email="bob@example.com")
    doc = alice.post("/api/analyze", files={"document": ("c.txt", contract_text.encode(), "text/plain")}).json()

    assert [d["id"] for d in alice.get("/api/documents").json()] == [doc["id"]]
    assert bob.get("/api/documents").json() == []
    assert bob.get(f"/api/documents/{doc['id']}").status_code == 404
    assert bob.delete(f"/api/documents/{doc['id']}").status_code == 404
    # the same file uploaded by bob is a fresh analysis, not alice's cached copy
    mine = bob.post("/api/analyze", files={"document": ("c.txt", contract_text.encode(), "text/plain")}).json()
    assert mine["id"] != doc["id"] and not mine["cached"]


def test_old_database_is_migrated_and_given_to_first_user(tmp_path, fake_runner, contract_text):
    # make a real result in memory, then store it in a table shaped like the pre-accounts schema
    result = Pipeline(ocr=MultiEngineOCR([]), tagger=ClauseTagger(), runner=fake_runner).analyze(
        contract_text.encode(), "old.txt")
    db = tmp_path / "old.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE documents (id TEXT PRIMARY KEY, sha256 TEXT NOT NULL, model TEXT NOT NULL, "
                 "filename TEXT NOT NULL, title TEXT NOT NULL, risk_score INTEGER NOT NULL, risk_band TEXT NOT NULL, "
                 "pages INTEGER NOT NULL, ocr_pages INTEGER NOT NULL, runtime_ms INTEGER NOT NULL, "
                 "created_at TEXT NOT NULL, result_json TEXT NOT NULL, UNIQUE (sha256, model))")
    conn.execute("INSERT INTO documents VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                 (result.id, result.sha256, "fake-model", result.filename, result.report.title, result.risk_score,
                  result.risk_band, 1, 0, 10, result.created_at, result.model_dump_json()))
    conn.commit()
    conn.close()

    store = DocumentStore(db)  # migrates: adds user_id, keeps the row as unowned
    assert store.get(result.id) is not None
    pipeline = Pipeline(ocr=MultiEngineOCR([]), tagger=ClauseTagger(), runner=fake_runner, store=store)
    app = create_app(Settings(gemini_api_key="test", database_path=db), pipeline)
    first, second = TestClient(app), TestClient(app)
    register(first)
    register(second, username="bob", email="bob@example.com")
    assert [d["id"] for d in first.get("/api/documents").json()] == [result.id]
    assert second.get("/api/documents").json() == []
