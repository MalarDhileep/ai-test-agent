"""API tests. The RAG module is replaced by a fake, so no model download and no LLM quota."""
import os
import sys
import types

os.environ["SKIP_SAMPLE_INGEST"] = "1"

fake_rag = types.ModuleType("app.rag")
fake_rag.ask = lambda question, k=5, errors_only=False: {
    "answer": f"fake answer to {question} [app.log:1-20]", "contexts": ["ctx"],
    "sources": [{"source": "app.log", "start_line": 1, "end_line": 20}]}
fake_rag.error_summary = lambda path: {"errors_by_service": {"payment": 3}, "summary": "gateway down"}
sys.modules["app.rag"] = fake_rag

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_ask_returns_answer_with_sources():
    r = client.post("/ask", json={"question": "Why did payments fail?"})
    assert r.status_code == 200
    body = r.json()
    assert "[app.log:1-20]" in body["answer"] and body["sources"][0]["source"] == "app.log"


def test_ask_rejects_empty_question():
    assert client.post("/ask", json={"question": ""}).status_code == 422


def test_ask_rejects_bad_k():
    assert client.post("/ask", json={"question": "hello there", "k": 0}).status_code == 422


def test_errors_summary():
    r = client.get("/errors/summary")
    assert r.status_code == 200 and r.json()["errors_by_service"] == {"payment": 3}


def test_errors_summary_unknown_file():
    assert client.get("/errors/summary", params={"file": "nope.log"}).status_code == 404


def test_upload_rejects_other_file_types():
    r = client.post("/upload", files={"file": ("evil.exe", b"MZ", "application/octet-stream")})
    assert r.status_code == 400
