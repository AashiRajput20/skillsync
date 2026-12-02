import os

API_BASE_URL = os.getenv("SKILLSYNC_API_URL", "http://127.0.0.1:8000").rstrip("/")

REQUEST_TIMEOUT = 15  # normal calls, seconds
# /rag/explain and /agent/chat call Groq several times, so they get longer.
SLOW_TIMEOUT = 180

WORK_MODES = ["remote", "hybrid", "onsite"]
JOB_TYPES = ["full_time", "part_time", "contract", "internship"]
EXPERIENCE_LEVELS = ["intern", "junior", "mid", "senior", "lead"]


def label(value: str) -> str:
    """'full_time' -> 'Full Time'"""
    return str(value).replace("_", " ").title()