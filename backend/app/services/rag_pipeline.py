"""Orchestrates: query -> retrieval -> skill analysis -> generation -> validation."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.groq_config import GROQ_MODEL
from app.models import Job, UserProfile
from app.schemas.rag import ExplainResponse, ImprovementTip, JobExplanation
from app.services.llm_explainer import LLMError, explain_with_llm
from app.services.rag_retrieval import RetrievedJob, retrieve_top_jobs
from app.services.skill_matching import compare_skills


def build_query(profile: UserProfile) -> str:
    parts: list[str] = []
    if profile.headline:
        parts.append(profile.headline)
    if profile.skills:
        parts.append("Skills: " + ", ".join(profile.skills))
    if profile.bio:
        parts.append(profile.bio)
    parts.append(f"{profile.experience_level} level")
    return ". ".join(parts)


def _load_vocabulary(db: Session) -> set[str]:
    vocabulary: set[str] = set()
    for skills in db.scalars(select(Job.required_skills)):
        vocabulary.update(skills or [])
    return vocabulary


def _fallback_explanation(
    profile: UserProfile, job: Job, matching: list[str], missing: list[str]
) -> str:
    total = len(job.required_skills)
    if matching:
        parts = [
            f"You already have {len(matching)} of the {total} listed skills "
            f"for this role: {', '.join(matching)}."
        ]
    else:
        parts = [f"None of the {total} listed skills for this role are in your profile yet."]
    if missing:
        parts.append(f"Listed skills not in your profile: {', '.join(missing)}.")
    parts.append(
        f"The job is listed at {job.experience_level} level and your profile "
        f"says {profile.experience_level}."
    )
    return " ".join(parts)


def _fallback_tips(missing: list[str]) -> list[ImprovementTip]:
    return [
        ImprovementTip(
            skill=skill,
            tip=f"Learn the basics of {skill} from its official documentation and "
            "build a small hands-on project with it.",
        )
        for skill in missing[:3]
    ]


def _explain_one(
    profile: UserProfile, hit: RetrievedJob, vocabulary: set[str]
) -> JobExplanation:
    job = hit.job
    matching, missing = compare_skills(profile.skills, job.required_skills)
    coverage = round(100 * len(matching) / max(len(job.required_skills), 1))

    try:
        explanation, tips = explain_with_llm(profile, job, matching, missing, vocabulary)
        source, reason = "llm", None
    except LLMError as exc:
        explanation = _fallback_explanation(profile, job, matching, missing)
        tips = []
        source, reason = "fallback", str(exc)

    if missing and not tips:
        tips = _fallback_tips(missing)

    return JobExplanation(
        job_id=job.id,
        title=job.title,
        company=job.company,
        location=job.location,
        work_mode=job.work_mode,
        experience_level=job.experience_level,
        retrieval_score=round(hit.score, 3),
        skill_coverage_percent=coverage,
        matching_skills=matching,
        missing_skills=missing,
        explanation=explanation,
        improvement_tips=tips,
        explanation_source=source,
        fallback_reason=reason,
    )


def explain_matches(
    db: Session, profile: UserProfile, query: str | None, top_k: int
) -> ExplainResponse:
    query_used = (query or "").strip() or build_query(profile)
    retrieval = retrieve_top_jobs(db, query_used, top_k)  # RETRIEVAL
    vocabulary = _load_vocabulary(db)
    results = [_explain_one(profile, hit, vocabulary) for hit in retrieval.items]  # GENERATION
    return ExplainResponse(
        profile_id=profile.id,
        query_used=query_used,
        retrieval_method=retrieval.method,
        llm_model=GROQ_MODEL,
        results=results,
    )