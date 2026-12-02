from fastapi import APIRouter, Query

from app.api.deps import DbSession
from app.models.enums import ExperienceLevel, JobType, WorkMode
from app.schemas.search import SearchHit, SearchResponse
from app.services.rag_retrieval import filter_hits, retrieve_top_jobs

router = APIRouter(prefix="/search", tags=["Search"])


@router.get("/jobs", response_model=SearchResponse)
def search_jobs(
    db: DbSession,
    q: str = Query(..., min_length=2, max_length=300, description="Natural-language query"),
    top_k: int = Query(5, ge=1, le=20),
    work_mode: WorkMode | None = None,
    job_type: JobType | None = None,
    experience_level: ExperienceLevel | None = None,
):
    """Semantic job search. Optional filters are applied after ranking."""
    retrieval = retrieve_top_jobs(db, q, top_k=100)
    matches = filter_hits(retrieval.items, work_mode, job_type, experience_level)[:top_k]

    hits = [
        SearchHit(
            job_id=item.job.id,
            title=item.job.title,
            company=item.job.company,
            location=item.job.location,
            work_mode=item.job.work_mode,
            experience_level=item.job.experience_level,
            job_type=item.job.job_type,
            required_skills=item.job.required_skills,
            score=item.score,
        )
        for item in matches
    ]
    return SearchResponse(
        query=q, retrieval_method=retrieval.method, count=len(hits), results=hits
    )