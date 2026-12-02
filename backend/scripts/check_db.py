"""Print a summary of what is inside the database.

Run from the backend folder:
    python -m scripts.check_db
"""
from sqlalchemy import func, select

from app.core.config import DATABASE_PATH
from app.core.database import SessionLocal, init_db
from app.models import Job, UserProfile


def main() -> None:
    init_db()
    print(f"Database file: {DATABASE_PATH}")
    print(f"File exists:   {DATABASE_PATH.exists()}")

    with SessionLocal() as db:
        job_count = db.scalar(select(func.count(Job.id)))
        profile_count = db.scalar(select(func.count(UserProfile.id)))
        print(f"\nJobs:     {job_count}")
        print(f"Profiles: {profile_count}")

        print("\nJobs by work mode:")
        for mode, count in db.execute(
            select(Job.work_mode, func.count()).group_by(Job.work_mode)
        ):
            print(f"  {mode:<8} {count}")

        print("\nJobs by experience level:")
        for level, count in db.execute(
            select(Job.experience_level, func.count()).group_by(Job.experience_level)
        ):
            print(f"  {level:<8} {count}")

        print("\nFirst 5 jobs:")
        for job in db.scalars(select(Job).order_by(Job.id).limit(5)):
            print(f"  [{job.id}] {job.title} @ {job.company} ({job.location})")

        print("\nProfiles:")
        profiles = list(db.scalars(select(UserProfile).order_by(UserProfile.id)))
        if not profiles:
            print("  (none yet)")
        for p in profiles:
            print(f"  [{p.id}] {p.full_name} <{p.email}> skills={p.skills}")


if __name__ == "__main__":
    main()