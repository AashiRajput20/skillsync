from fastapi import APIRouter, HTTPException

from app.api.deps import DbSession
from app.core.groq_config import GROQ_API_KEY, GROQ_MODEL
from app.crud import user_profile as profile_crud
from app.schemas.rag import ExplainRequest, ExplainResponse
from app.services.rag_pipeline import explain_matches

router = APIRouter(prefix="/rag", tags=["RAG Explanations"])


@router.get("/status")
def rag_status():
    """Shows whether the key was loaded. Never returns the key itself."""
    return {"groq_key_configured": bool(GROQ_API_KEY), "model": GROQ_MODEL}


@router.post("/explain", response_model=ExplainResponse)
def explain(request: ExplainRequest, db: DbSession):
    profile = profile_crud.get_profile(db, request.profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail=f"Profile {request.profile_id} not found")
    return explain_matches(db, profile, request.query, request.top_k)