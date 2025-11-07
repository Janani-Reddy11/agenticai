from __future__ import annotations
from typing import List, Dict, Any
import textwrap
import google.generativeai as genai

from .config import settings
from .rag import ensure_store

if settings.GEMINI_API_KEY:
    genai.configure(api_key=settings.GEMINI_API_KEY)

SYSTEM_PROMPT = (
    "You are an agent that answers user questions using the provided context. "
    "When you use context, cite sources as [source] after the sentence. If you don't know, say you don't know."
)


def build_prompt(query: str, context_docs: List[Dict]) -> str:
    context_block = "\n\n".join(
        f"Source: {d['source']}\n{d['text']}" for d in context_docs
    )
    return textwrap.dedent(f"""
    {SYSTEM_PROMPT}

    Context:
    {context_block}

    Question: {query}
    Provide a helpful, concise answer with citations.
    """)


def chat(query: str, history: List[Dict[str, str]] | None = None) -> Dict[str, Any]:
    store = ensure_store()
    docs = store.query(query, k=6)
    prompt = build_prompt(query, docs)
    model = genai.GenerativeModel(settings.GEMINI_MODEL)
    resp = model.generate_content(prompt)
    text = resp.text if hasattr(resp, "text") else str(resp)
    return {
        "answer": text,
        "contexts": [{"source": d["source"], "score": d.get("score") } for d in docs],
    }
