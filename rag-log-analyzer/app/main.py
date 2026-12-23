"""FastAPI app: POST /upload, POST /ask, GET /errors/summary. Swagger UI at /docs."""
import os
import pathlib
import shutil
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

UPLOADS = pathlib.Path("uploads")
SAMPLE = pathlib.Path("sample_data")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load the sample log + runbook the first time, so /ask works straight away.
    if os.getenv("SKIP_SAMPLE_INGEST") == "1":  # tests skip the slow embedding model
        yield
        return
    from app import ingest
    if ingest.is_empty():
        for f in SAMPLE.glob("*"):
            if f.suffix in (".log", ".md") and f.name != "answer_key.md":
                print(f"Ingesting {f}: {ingest.ingest_path(str(f))} chunks")
    yield


app = FastAPI(title="RAG Log Analyzer", lifespan=lifespan)


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    k: int = Field(default=5, ge=1, le=20)
    errors_only: bool = False


@app.post("/upload")
def upload(file: UploadFile = File(...)):
    if not file.filename.endswith((".log", ".md", ".txt")):
        raise HTTPException(400, "Only .log, .md or .txt files")
    from app import ingest
    UPLOADS.mkdir(exist_ok=True)
    dest = UPLOADS / pathlib.Path(file.filename).name
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)
    return {"file": dest.name, "chunks": ingest.ingest_path(str(dest))}


@app.post("/ask")
def ask(q: Question):
    from app import rag
    return rag.ask(q.question, k=q.k, errors_only=q.errors_only)


@app.get("/errors/summary")
def errors_summary(file: str = "app.log"):
    from app import rag
    for folder in (UPLOADS, SAMPLE):
        path = folder / pathlib.Path(file).name
        if path.exists():
            return rag.error_summary(str(path))
    raise HTTPException(404, f"{file} not found")


@app.get("/health")
def health():
    return {"status": "ok"}
