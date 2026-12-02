import os
from pathlib import Path

# backend/app/core/config.py -> parents[3] is the project root
BASE_DIR = Path(__file__).resolve().parents[3]
DATA_DIR = BASE_DIR / "data"

# SKILLSYNC_DB_PATH (a real environment variable, not .env) lets tests use their own
# database file. When it is not set, the app uses data/skillsync.db as before.
DATABASE_PATH = Path(os.getenv("SKILLSYNC_DB_PATH") or DATA_DIR / "skillsync.db")

DATABASE_URL = f"sqlite:///{DATABASE_PATH.as_posix()}"