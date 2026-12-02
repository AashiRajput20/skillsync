import os

from dotenv import load_dotenv

from app.core.config import BASE_DIR

load_dotenv(BASE_DIR / ".env")

EMBEDDING_MODEL: str = os.getenv(
    "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
).strip()