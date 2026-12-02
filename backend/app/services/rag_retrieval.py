"""Retrieval step: decide WHICH jobs go into the LLM context.

Semantic search is the primary method. If it fails for any reason (model not
downloaded, library missing, ...), keyword search is used and the reason is
reported in RetrievalResult.method.
"""
import logging
import math
import re
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Job
from app.models.enums import ExperienceLevel, JobType, WorkMode

logger = logging.getLogger("skillsync.search")


@dataclass
class RetrievedJob:
    job: Job
    score: float


@dataclass
class RetrievalResult:
    method: str
    items: list[RetrievedJob]


def _semantic_search(db: Session, query: str, top_k: int) -> list[RetrievedJob]:
    from app.services.embedding_service import semantic_search

    return [RetrievedJob(job=job, score=score) for job, score in semantic_search(db, query, top_k)]


_TOKEN = re.compile(r"[a-z0-9+#.]+")
_STOP = {
    "a", "an", "and", "the", "to", "of", "in", "for", "on", "with", "is", "are",
    "you", "your", "our", "we", "will", "be", "as", "at", "by", "or", "that",
}


def _tokens(text: str) -> set[str]:
    cleaned = (t.strip(".") for t in _TOKEN.findall(text.lower()))
    return {t for t in cleaned if t and t not in _STOP}


def _lexical_search(db: Session, query: str, top_k: int) -> list[RetrievedJob]:
    """Keyword-overlap retriever (cosine on binary word sets). Used as a fallback
    and as a baseline for comparison."""
    q = _tokens(query)
    scored: list[RetrievedJob] = []
    for job in db.scalars(select(Job)):
        text = f"{job.title} {job.description} {' '.join(job.required_skills)}"
        j = _tokens(text)
        if not q or not j:
            continue
        score = len(q & j) / math.sqrt(len(q) * len(j))
        scored.append(RetrievedJob(job=job, score=round(score, 3)))
    scored.sort(key=lambda item: item.score, reverse=True)
    return scored[:top_k]


def retrieve_top_jobs(db: Session, query: str, top_k: int) -> RetrievalResult:
    try:
        return RetrievalResult("semantic", _semantic_search(db, query, top_k))
    except Exception as exc:  # model missing, offline first run, corrupted vectors...
        db.rollback()
        logger.warning("Semantic search failed, using keyword search: %s: %s", type(exc).__name__, exc)
        return RetrievalResult(
            f"lexical_fallback (semantic search unavailable: {type(exc).__name__})",
            _lexical_search(db, query, top_k),
        )
def filter_hits(
    items: list[RetrievedJob],
    work_mode: WorkMode | None = None,
    job_type: JobType | None = None,
    experience_level: ExperienceLevel | None = None,
) -> list[RetrievedJob]:
    """Keep ranked results that satisfy every filter given. Order is preserved."""
    kept: list[RetrievedJob] = []
    for item in items:
        job = item.job
        if work_mode and job.work_mode != work_mode.value:
            continue
        if job_type and job.job_type != job_type.value:
            continue
        if experience_level and job.experience_level != experience_level.value:
            continue
        kept.append(item)
    return kept