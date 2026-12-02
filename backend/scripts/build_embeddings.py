"""Create or refresh job embeddings.
Run from the backend folder:
    python -m scripts.build_embeddings             (only new or changed jobs)
    python -m scripts.build_embeddings --rebuild   (re-embed everything)
The first run downloads the model (about 90 MB), so it needs internet once.
"""
import sys
import time

from app.core.database import SessionLocal, init_db
from app.core.search_config import EMBEDDING_MODEL
from app.services.embedding_service import sync_job_embeddings


def main() -> None:
    init_db()
    print(f"Model: {EMBEDDING_MODEL}")
    started = time.time()
    with SessionLocal() as db:
        stats = sync_job_embeddings(db, rebuild="--rebuild" in sys.argv)
    print(
        f"Jobs: {stats['jobs']} | embedded now: {stats['embedded']} | "
        f"removed stale: {stats['removed']} | {time.time() - started:.1f}s"
    )


if __name__ == "__main__":
    main()