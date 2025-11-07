# Gemini Agentic RAG Project

This project provides a minimal agentic RAG backend powered by Google Gemini and ChromaDB.

## Features
- Gemini chat with retrieval-augmented generation
- Local vector DB via Chroma (persistent)
- Ingestion script for PDFs and TXT
- FastAPI server with `/chat` and `/ingest`

## Setup
1. Create a virtual environment (Python 3.10+ recommended).
2. `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and set `GEMINI_API_KEY`. Optionally adjust `GEMINI_MODEL`.
4. Put your source documents into `data/source/`.
5. Ingest: `python -m scripts.ingest`
6. Run API: `uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`

## API
- POST `/chat` with body `{ "query": "...", "history": [] }`
- POST `/ingest` triggers ingestion from `data/source/`

## Security
Do not commit `.env` or your API key.
