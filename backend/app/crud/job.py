from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import ExperienceLevel, JobType, WorkMode
from app.models.job import Job
from app.schemas.job import JobCreate, JobUpdate


def create_job(db: Session, job_in: JobCreate) -> Job:
    job = Job(**job_in.model_dump(mode="json"))
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def get_job(db: Session, job_id: int) -> Job | None:
    return db.get(Job, job_id)


def list_jobs(
    db: Session,
    skip: int = 0,
    limit: int = 20,
    experience_level: ExperienceLevel | None = None,
    work_mode: WorkMode | None = None,
    job_type: JobType | None = None,
    location: str | None = None,
) -> list[Job]:
    stmt = select(Job)
    if experience_level:
        stmt = stmt.where(Job.experience_level == experience_level.value)
    if work_mode:
        stmt = stmt.where(Job.work_mode == work_mode.value)
    if job_type:
        stmt = stmt.where(Job.job_type == job_type.value)
    if location:
        # Escape LIKE wildcards so a user-supplied % or _ matches itself, not everything
        escaped = location.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        stmt = stmt.where(Job.location.ilike(f"%{escaped}%", escape="\\"))
    stmt = stmt.order_by(Job.id).offset(skip).limit(limit)
    return list(db.scalars(stmt))


def update_job(db: Session, job: Job, job_in: JobUpdate) -> Job:
    changes = job_in.model_dump(exclude_unset=True, mode="json")
    for field, value in changes.items():
        if value is not None:  # ignore explicit nulls on required fields
            setattr(job, field, value)
    db.commit()
    db.refresh(job)
    return job


def delete_job(db: Session, job: Job) -> None:
    db.delete(job)
    db.commit()