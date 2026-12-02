"""Remove anything key-shaped from text before it leaves the server."""
import re

from app.core.groq_config import GROQ_API_KEY

_KEY_SHAPES = re.compile(r"gsk_[A-Za-z0-9_\-]{8,}|hf_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_\-]{20,}")


def redact(text: str) -> str:
    if GROQ_API_KEY:
        text = text.replace(GROQ_API_KEY, "[redacted]")
    return _KEY_SHAPES.sub("[redacted]", text)