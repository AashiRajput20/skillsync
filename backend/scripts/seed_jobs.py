"""Seed the database with sample jobs.

Run from the backend folder:
    python -m scripts.seed_jobs            (skips if jobs already exist)
    python -m scripts.seed_jobs --reset    (deletes all jobs, then re-seeds)
"""
import sys

from sqlalchemy import delete, func, select

from app.core.database import SessionLocal, init_db
from app.models import Job
from scripts.job_data import JOBS


def seed(reset: bool = False) -> None:
    init_db()
    with SessionLocal() as db:
        existing = db.scalar(select(func.count(Job.id))) or 0

        if existing and not reset:
            print(f"Database already has {existing} jobs. Nothing inserted.")
            print("Use --reset to wipe jobs and re-seed.")
            return

        if reset and existing:
            db.execute(delete(Job))
            db.commit()
            print(f"Deleted {existing} existing jobs.")

        db.add_all([Job(**job) for job in JOBS])
        db.commit()
        total = db.scalar(select(func.count(Job.id)))
        print(f"Inserted {len(JOBS)} jobs. Total jobs in database: {total}")


if __name__ == "__main__":
    seed(reset="--reset" in sys.argv)