import os

from dotenv import load_dotenv

from app.core.config import BASE_DIR

# Reads skillsync-ai/.env if it exists. Real environment variables take priority.
load_dotenv(BASE_DIR / ".env")

_PLACEHOLDER = "your_groq_api_key_here"


def _positive_float(name: str, default: float) -> float:
    """A bad value in .env must not crash the app at import time."""
    try:
        value = float(os.getenv(name, default))
    except ValueError:
        return default
    return value if value > 0 else default


_raw_key = os.getenv("GROQ_API_KEY", "").strip()
GROQ_API_KEY: str = "" if _raw_key == _PLACEHOLDER else _raw_key

# Run `python -m scripts.test_groq` to see which models your key can use.
GROQ_MODEL: str = os.getenv("GROQ_MODEL", "").strip() or "openai/gpt-oss-20b"
GROQ_TIMEOUT_SECONDS: float = _positive_float("GROQ_TIMEOUT_SECONDS", 20.0)