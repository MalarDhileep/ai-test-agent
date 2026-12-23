"""Load logs and docs, chunk them, embed them locally and store them in ChromaDB."""
import os

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.log_parser import parse_line

# Free and local: no API key needed for embeddings.
emb = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
db = Chroma(collection_name="logs", embedding_function=emb,
            persist_directory=os.getenv("CHROMA_DIR", "chroma_db"))

WINDOW = int(os.getenv("LOG_WINDOW", "20"))


def ingest_log(path: str, window: int = WINDOW) -> int:
    """Log lines only make sense next to their neighbours, so store 20-line windows."""
    lines = open(path, encoding="utf-8").read().splitlines()
    name = os.path.basename(path)
    docs = []
    for i in range(0, len(lines), window):
        chunk = lines[i:i + window]
        levels = {parse_line(l).get("level") for l in chunk}
        docs.append(Document(page_content="\n".join(chunk), metadata={
            "source": name, "start_line": i + 1, "end_line": i + len(chunk),
            "has_error": "ERROR" in levels, "kind": "log"}))
    db.add_documents(docs, ids=[f"{name}:{d.metadata['start_line']}" for d in docs])
    return len(docs)


def ingest_doc(path: str) -> int:
    """Docs are prose, so a normal text splitter with overlap works better."""
    text = open(path, encoding="utf-8").read()
    name = os.path.basename(path)
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=80)
    docs = splitter.create_documents([text], metadatas=[{"source": name, "has_error": False, "kind": "doc"}])
    db.add_documents(docs, ids=[f"{name}:chunk{i}" for i in range(len(docs))])
    return len(docs)


def ingest_path(path: str) -> int:
    return ingest_log(path) if path.endswith(".log") else ingest_doc(path)


def is_empty() -> bool:
    return len(db.get(limit=1)["ids"]) == 0
