from fastapi import APIRouter, HTTPException, Query, Response, status

from app.api.deps import DbSession
from app.crud import job as job_crud
from app.models.enums import ExperienceLevel, JobType, WorkMode
from app.schemas.job import JobCreate, JobRead, JobUpdate

router = APIRouter(prefix="/jobs", tags=["Jobs"])


def _get_job_or_404(db: DbSession, job_id: int):
    job = job_crud.get_job(db, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    return job


@router.post("", response_model=JobRead, status_code=status.HTTP_201_CREATED)
def create_job(job_in: JobCreate, db: DbSession):
    return job_crud.create_job(db, job_in)


@router.get("", response_model=list[JobRead])
def list_jobs(
    db: DbSession,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    experience_level: ExperienceLevel | None = None,
    work_mode: WorkMode | None = None,
    job_type: JobType | None = None,
    location: str | None = Query(None, max_length=100, description="Partial match, e.g. 'pune'"),
):
    return job_crud.list_jobs(
        db,
        skip=skip,
        limit=limit,
        experience_level=experience_level,
        work_mode=work_mode,
        job_type=job_type,
        location=location,
    )


@router.get("/{job_id}", response_model=JobRead)
def get_job(job_id: int, db: DbSession):
    return _get_job_or_404(db, job_id)


@router.put("/{job_id}", response_model=JobRead)
def update_job(job_id: int, job_in: JobUpdate, db: DbSession):
    job = _get_job_or_404(db, job_id)
    return job_crud.update_job(db, job, job_in)


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job(job_id: int, db: DbSession):
    job = _get_job_or_404(db, job_id)
    job_crud.delete_job(db, job)
    return Response(status_code=status.HTTP_204_NO_CONTENT)