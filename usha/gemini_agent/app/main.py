from __future__ import annotations
from fastapi import FastAPI, HTTPException, UploadFile, File
from pydantic import BaseModel
from fastapi.responses import FileResponse
from pathlib import Path
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .agent import chat
from .rag import iter_documents, ensure_store, docs_from_path

app = FastAPI(title="Gemini Agentic RAG")
BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"

# CORS for React dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    query: str
    history: list[dict] | None = None

class ChatResponse(BaseModel):
    answer: str
    contexts: list[dict]

@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(body: ChatRequest):
    try:
        res = chat(body.query, body.history or [])
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ingest")
async def ingest_endpoint():
    docs = iter_documents("data/source")
    store = ensure_store()
    store.add_texts(docs)
    return {"ingested": len(docs)}

@app.post("/upload")
async def upload_endpoint(file: UploadFile = File(...)):
    # Save to a temporary path under data/uploads to keep files organized
    upload_dir = BASE_DIR / "data" / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    temp_path = upload_dir / file.filename
    with temp_path.open("wb") as f:
        f.write(await file.read())
    # Parse and ingest
    docs = docs_from_path(str(temp_path))
    store = ensure_store()
    store.add_texts(docs)
    return {"uploaded": file.filename, "chunks": len(docs)}

@app.get("/")
async def root():
    return {"status": "ok", "model": settings.GEMINI_MODEL}

@app.get("/ui")
async def ui_page():
    index_path = WEB_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="UI not found")
    return FileResponse(index_path)
