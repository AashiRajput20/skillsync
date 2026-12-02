from fastapi import APIRouter, HTTPException, Path, Response, status
from sqlalchemy import select

from app.api.deps import DbSession
from app.crud import user_profile as profile_crud
from app.models import SavedJob
from app.schemas.agent import ChatRequest, ChatResponse, SavedJobRead
from app.services.agent import AgentUnavailable, run_agent
from app.services.agent_tools import SaveJobArgs, ToolError, list_saved_jobs
from app.services.agent_tools import save_job as save_job_tool

router = APIRouter(prefix="/agent", tags=["AI Agent"])


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, db: DbSession):
    if profile_crud.get_profile(db, request.profile_id) is None:
        raise HTTPException(status_code=404, detail=f"Profile {request.profile_id} not found")
    try:
        return run_agent(
            db,
            request.profile_id,
            request.message,
            [m.model_dump() for m in request.history],
        )
    except AgentUnavailable as exc:
        raise HTTPException(status_code=503, detail=f"The AI agent is unavailable: {exc}")


@router.get("/saved/{profile_id}", response_model=list[SavedJobRead])
def saved_jobs(profile_id: int, db: DbSession):
    """Reads saved jobs straight from the database, without the LLM."""
    if profile_crud.get_profile(db, profile_id) is None:
        raise HTTPException(status_code=404, detail=f"Profile {profile_id} not found")
    return list_saved_jobs(db, profile_id)


@router.post("/saved/{profile_id}/{job_id}")
def save_job_direct(
    db: DbSession,
    profile_id: int = Path(ge=1),
    job_id: int = Path(ge=1),
):
    """Save a job without the LLM. Reuses the agent's validated save_job logic."""
    try:
        return save_job_tool(db, profile_id, SaveJobArgs(job_id=job_id))
    except ToolError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.delete("/saved/{profile_id}/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def unsave_job(
    db: DbSession,
    profile_id: int = Path(ge=1),
    job_id: int = Path(ge=1),
):
    if profile_crud.get_profile(db, profile_id) is None:
        raise HTTPException(status_code=404, detail=f"Profile {profile_id} not found")
    row = db.scalar(
        select(SavedJob).where(SavedJob.profile_id == profile_id, SavedJob.job_id == job_id)
    )
    if row is None:
        raise HTTPException(status_code=404, detail=f"Job {job_id} is not in the saved list")
    db.delete(row)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)