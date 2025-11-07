from __future__ import annotations
from app.rag import iter_documents, ensure_store


def main():
    docs = iter_documents("data/source")
    store = ensure_store()
    store.add_texts(docs)
    print(f"Ingested {len(docs)} chunks.")


if __name__ == "__main__":
    main()
