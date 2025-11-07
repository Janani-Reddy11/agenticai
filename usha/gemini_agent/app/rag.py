from __future__ import annotations
import os
import pathlib
from typing import Iterable, List, Dict

import chromadb
from chromadb.utils import embedding_functions

import google.generativeai as genai
from pypdf import PdfReader

from .config import settings

# Configure Gemini
if settings.GEMINI_API_KEY:
    genai.configure(api_key=settings.GEMINI_API_KEY)

# Embedding helper (custom to call Gemini embeddings)
class GeminiEmbeddings:
    def __init__(self, model: str):
        # Ensure model id has the correct prefix expected by google-generativeai
        if not (model.startswith("models/") or model.startswith("tunedModels/")):
            self.model = f"models/{model}"
        else:
            self.model = model

    def embed(self, texts: List[str]) -> List[List[float]]:
        # Batch embed to speed up ingestion; handle both single and batch response shapes.
        out: List[List[float]] = []
        BATCH = 64
        for i in range(0, len(texts), BATCH):
            batch = texts[i:i+BATCH]
            resp = genai.embed_content(model=self.model, content=batch)
            # Possible shapes:
            # - dict with key 'embeddings': [{values: [...]}, ...]
            # - object with .embeddings -> list of Embedding with .values
            # - when content is a single string: dict with 'embedding' or object with .embedding
            if isinstance(resp, dict):
                if 'embeddings' in resp and isinstance(resp['embeddings'], list):
                    for emb in resp['embeddings']:
                        vals = emb.get('values') if isinstance(emb, dict) else getattr(emb, 'values', None)
                        if not vals:
                            raise RuntimeError("Missing embedding values in batch response")
                        out.append(vals)
                elif 'embedding' in resp:
                    vals = resp['embedding'].get('values')
                    if not vals:
                        raise RuntimeError("Missing embedding values in single response")
                    out.append(vals)
                else:
                    raise RuntimeError("Unexpected embedding response format (dict)")
            else:
                embeddings = getattr(resp, 'embeddings', None)
                if embeddings is not None:
                    for emb in embeddings:
                        vals = getattr(emb, 'values', None)
                        if not vals:
                            raise RuntimeError("Missing embedding values in batch response (obj)")
                        out.append(vals)
                else:
                    emb = getattr(resp, 'embedding', None)
                    vals = getattr(emb, 'values', None)
                    if not vals:
                        raise RuntimeError("Missing embedding values in single response (obj)")
                    out.append(vals)
        return out

# Simple splitter
def simple_chunk(text: str, chunk_size: int = 1200, chunk_overlap: int = 50) -> List[str]:
    chunks: List[str] = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + chunk_size, n)
        chunks.append(text[start:end])
        start = end - chunk_overlap
        if start < 0:
            start = 0
        if start >= n:
            break
    return chunks

# Loaders

def load_txt(path: str) -> List[Dict]:
    text = pathlib.Path(path).read_text(encoding="utf-8", errors="ignore")
    return [{"text": c, "source": os.path.basename(path)} for c in simple_chunk(text)]


def load_pdf(path: str) -> List[Dict]:
    reader = PdfReader(path)
    pages = []
    for i, page in enumerate(reader.pages):
        try:
            t = page.extract_text() or ""
        except Exception:
            t = ""
        if not t.strip():
            continue
        for c in simple_chunk(t):
            pages.append({"text": c, "source": f"{os.path.basename(path)}#page={i+1}"})
    return pages


def iter_documents(source_dir: str) -> List[Dict]:
    docs: List[Dict] = []
    p = pathlib.Path(source_dir)
    if not p.exists():
        return docs
    for fp in p.rglob("*"):
        if fp.is_dir():
            continue
        if fp.suffix.lower() in {".txt"}:
            docs.extend(load_txt(str(fp)))
        elif fp.suffix.lower() in {".pdf"}:
            docs.extend(load_pdf(str(fp)))
    return docs


def docs_from_path(path: str) -> List[Dict]:
    fp = pathlib.Path(path)
    if not fp.exists() or not fp.is_file():
        return []
    if fp.suffix.lower() == ".txt":
        return load_txt(str(fp))
    if fp.suffix.lower() == ".pdf":
        return load_pdf(str(fp))
    return []


class VectorStore:
    def __init__(self, persist_path: str, collection: str, embed_model: str):
        pathlib.Path(persist_path).mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=persist_path)
        self.collection = self.client.get_or_create_collection(name=collection)
        self.embedder = GeminiEmbeddings(embed_model)

    def add_texts(self, items: List[Dict]):
        if not items:
            return
        texts = [it["text"] for it in items]
        metadatas = [{"source": it.get("source", "unknown") } for it in items]
        ids = [f"doc-{i}" for i in range(self.collection.count() + 1, self.collection.count() + 1 + len(items))]
        embeddings = self.embedder.embed(texts)
        self.collection.add(ids=ids, documents=texts, metadatas=metadatas, embeddings=embeddings)

    def query(self, query: str, k: int = 5) -> List[Dict]:
        q_emb = self.embedder.embed([query])[0]
        res = self.collection.query(query_embeddings=[q_emb], n_results=k, include=["documents", "metadatas", "distances"])
        docs = []
        for i in range(len(res["ids"][0])):
            docs.append({
                "text": res["documents"][0][i],
                "source": res["metadatas"][0][i].get("source", "unknown"),
                "score": res["distances"][0][i],
            })
        return docs


def ensure_store() -> VectorStore:
    return VectorStore(
        persist_path=settings.VECTORSTORE_PATH,
        collection=settings.VECTORSTORE_COLLECTION,
        embed_model=settings.GEMBED_MODEL,
    )

