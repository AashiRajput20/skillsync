from typing import Literal

from pydantic import BaseModel, Field


class ExplainRequest(BaseModel):
    profile_id: int
    query: str | None = Field(
        default=None,
        max_length=500,
        description="Optional search text. If omitted, it is built from the profile.",
    )
    top_k: int = Field(default=3, ge=1, le=5)


class ImprovementTip(BaseModel):
    skill: str
    tip: str = Field(min_length=1, max_length=400)


class JobExplanation(BaseModel):
    job_id: int
    title: str
    company: str
    location: str
    work_mode: str
    experience_level: str
    retrieval_score: float
    skill_coverage_percent: int
    matching_skills: list[str]
    missing_skills: list[str]
    explanation: str
    improvement_tips: list[ImprovementTip]
    explanation_source: Literal["llm", "fallback"]
    fallback_reason: str | None = None


class ExplainResponse(BaseModel):
    profile_id: int
    query_used: str
    retrieval_method: str
    llm_model: str
    results: list[JobExplanation]