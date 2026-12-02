"""Semantic search: embed jobs and queries, rank by cosine similarity.

embed_texts() is the only function that touches the model. Tests can replace it
with a fake so they never download or run the real model.
"""
import hashlib
import logging
from functools import lru_cache

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.core.search_config import EMBEDDING_MODEL
from app.models import Job, JobEmbedding

logger = logging.getLogger("skillsync.search")


@lru_cache(maxsize=1)
def _get_model():
    # Imported here so the app starts even if the library is missing.
    from sentence_transformers import SentenceTransformer

    logger.info("Loading embedding model %s", EMBEDDING_MODEL)
    return SentenceTransformer(EMBEDDING_MODEL)


def embed_texts(texts: list[str]) -> np.ndarray:
    """Return an (n, dim) float32 array of L2-normalized vectors."""
    vectors = _get_model().encode(
        texts,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False,
    )
    return np.asarray(vectors, dtype=np.float32)


def job_text(job: Job) -> str:
    """The text that represents a job. Metadata is included so that queries like
    'remote internship' can match the work mode and job type too."""
    return (
        f"{job.title} at {job.company}. "
        f"Skills: {', '.join(job.required_skills)}. "
        f"{job.description} "
        f"Experience level: {job.experience_level}. "
        f"Work mode: {job.work_mode}. Job type: {job.job_type}. "
        f"Location: {job.location}."
    )


def _text_hash(text: str) -> str:
    return hashlib.sha256(f"{EMBEDDING_MODEL}|{text}".encode("utf-8")).hexdigest()


def sync_job_embeddings(db: Session, rebuild: bool = False) -> dict[str, int]:
    """Make the stored vectors match the jobs table. Only changed jobs are re-embedded."""
    jobs = list(db.scalars(select(Job)))
    existing = {row.job_id: row for row in db.scalars(select(JobEmbedding))}
    job_ids = {job.id for job in jobs}

    removed = 0
    for job_id, row in existing.items():
        if job_id not in job_ids:  # job was deleted
            db.delete(row)
            removed += 1

    todo = []
    for job in jobs:
        text = job_text(job)
        digest = _text_hash(text)
        row = existing.get(job.id)
        if rebuild or row is None or row.text_hash != digest:
            todo.append((job, text, digest, row))

    if todo:
        vectors = embed_texts([item[1] for item in todo])
        for (job, _text, digest, row), vector in zip(todo, vectors):
            if row is None:
                db.add(
                    JobEmbedding(
                        job_id=job.id,
                        model_name=EMBEDDING_MODEL,
                        text_hash=digest,
                        vector=vector.tobytes(),
                    )
                )
            else:
                row.model_name = EMBEDDING_MODEL
                row.text_hash = digest
                row.vector = vector.tobytes()

    if todo or removed:
        try:
            db.commit()
        except IntegrityError:
            # A concurrent request stored the same vectors first. Theirs are equally valid.
            db.rollback()
    return {"jobs": len(jobs), "embedded": len(todo), "removed": removed}


def semantic_search(db: Session, query: str, top_k: int) -> list[tuple[Job, float]]:
    """Return (job, cosine_similarity) pairs, best first."""
    query = query.strip()
    if not query:
        return []

    sync_job_embeddings(db)  # cheap when nothing changed
    rows = db.execute(
        select(JobEmbedding, Job).join(Job, Job.id == JobEmbedding.job_id)
    ).all()
    if not rows:
        return []

    matrix = np.vstack([np.frombuffer(emb.vector, dtype=np.float32) for emb, _ in rows])
    query_vector = embed_texts([query])[0]
    scores = matrix @ query_vector  # vectors are normalized, so this is cosine similarity

    order = np.argsort(-scores)[:top_k]
    return [(rows[i][1], round(float(scores[i]), 3)) for i in order]