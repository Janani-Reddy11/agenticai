import os
from dotenv import load_dotenv

load_dotenv()
# Reduce Chroma telemetry overhead
os.environ.setdefault("CHROMA_ANONYMIZED_TELEMETRY", "FALSE")

class Settings:
    GEMINI_API_KEY: str | None = os.getenv("GEMINI_API_KEY")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    GEMBED_MODEL: str = os.getenv("GEMBED_MODEL", "text-embedding-004")
    VECTORSTORE_PATH: str = os.getenv("VECTORSTORE_PATH", "data/vectorstore")
    VECTORSTORE_COLLECTION: str = os.getenv("VECTORSTORE_COLLECTION", "knowledge_base")
    HOST: str = os.getenv("HOST", "127.0.0.1")
    PORT: int = int(os.getenv("PORT", "8000"))

settings = Settings()
