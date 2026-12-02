"""Evaluate keyword and semantic search with Precision@5 and MRR.
Run from the backend folder, against your real seeded database:
    python -m scripts.evaluate_search              (summary table)
    python -m scripts.evaluate_search --details    (also prints each query's top 5)
Loads the real embedding model, so the first run takes a while.
Results are saved to docs/evaluation_results.json.
"""
import json
import sys
from datetime import datetime, timezone

from sqlalchemy import select

from app.core.config import BASE_DIR, DATABASE_PATH
from app.core.database import SessionLocal, init_db
from app.core.search_config import EMBEDDING_MODEL
from app.evaluation.dataset import EVAL_QUERIES
from app.evaluation.metrics import (
    first_relevant_rank,
    max_precision_at_k,
    mean,
    precision_at_k,
    reciprocal_rank,
)
from app.models import Job
from app.services.embedding_service import semantic_search
from app.services.rag_retrieval import _lexical_search

K = 5


def semantic_ranking(db, query, n):
    # Called directly, NOT through retrieve_top_jobs: if semantic search is broken we want
    # an error here, not a silent fallback that would measure keyword search instead.
    return [job.id for job, _score in semantic_search(db, query, n)]


def keyword_ranking(db, query, n):
    return [hit.job.id for hit in _lexical_search(db, query, n)]


def check_labels(db) -> tuple[list[str], dict[int, str]]:
    titles = {job.id: job.title for job in db.scalars(select(Job))}
    problems = []
    for q in EVAL_QUERIES:
        for job_id, expected in q["relevant"].items():
            actual = titles.get(job_id)
            if actual != expected:
                problems.append(f"{q['id']}: job #{job_id} should be '{expected}' but is {actual!r}")
    return problems, titles


def evaluate(rank_fn, db, n_jobs) -> list[dict]:
    rows = []
    for q in EVAL_QUERIES:
        relevant = set(q["relevant"])
        ranked = rank_fn(db, q["query"], n_jobs)
        rows.append(
            {
                "id": q["id"],
                "query": q["query"],
                "relevant_ids": sorted(relevant),
                "top5_ids": ranked[:K],
                "p_at_5": precision_at_k(ranked, relevant, K),
                "reciprocal_rank": reciprocal_rank(ranked, relevant),
                "first_relevant_rank": first_relevant_rank(ranked, relevant),
            }
        )
    return rows


def short(text: str, width: int) -> str:
    return text if len(text) <= width else text[: width - 1] + "~"


def main() -> None:
    show_details = "--details" in sys.argv
    init_db()
    print(f"Database : {DATABASE_PATH}")
    print(f"Model    : {EMBEDDING_MODEL}")

    with SessionLocal() as db:
        problems, titles = check_labels(db)
        if problems:
            print("\nThe evaluation labels do not match this database. Aborting.")
            print("This usually means the jobs were re-seeded or deleted, so ids moved.")
            for line in problems:
                print("  -", line)
            sys.exit(1)

        n_jobs = len(titles)
        print(f"Jobs     : {n_jobs} | Queries: {len(EVAL_QUERIES)} | K = {K}\n")

        keyword = evaluate(keyword_ranking, db, n_jobs)
        semantic = evaluate(semantic_ranking, db, n_jobs)

    print(f"{'ID':<5}{'Rel':>4}  {'Query':<46}{'P@5 kw':>7}{'P@5 sem':>8}{'RR kw':>7}{'RR sem':>8}")
    print("-" * 87)
    for kw, sem in zip(keyword, semantic):
        print(
            f"{kw['id']:<5}{len(kw['relevant_ids']):>4}  {short(kw['query'], 45):<46}"
            f"{kw['p_at_5']:>7.2f}{sem['p_at_5']:>8.2f}"
            f"{kw['reciprocal_rank']:>7.2f}{sem['reciprocal_rank']:>8.2f}"
        )

    summary = {
        "keyword": {
            "mean_p_at_5": mean([r["p_at_5"] for r in keyword]),
            "mrr": mean([r["reciprocal_rank"] for r in keyword]),
        },
        "semantic": {
            "mean_p_at_5": mean([r["p_at_5"] for r in semantic]),
            "mrr": mean([r["reciprocal_rank"] for r in semantic]),
        },
        "ceiling_p_at_5": mean([max_precision_at_k(len(q["relevant"]), K) for q in EVAL_QUERIES]),
        "random_baseline_p_at_5": mean([len(q["relevant"]) / n_jobs for q in EVAL_QUERIES]),
    }
    sem_better = sum(s["reciprocal_rank"] > k["reciprocal_rank"] for s, k in zip(semantic, keyword))
    kw_better = sum(k["reciprocal_rank"] > s["reciprocal_rank"] for s, k in zip(semantic, keyword))
    ties = len(keyword) - sem_better - kw_better

    print("-" * 87)
    print(f"{'':<11}{'Keyword':>12}{'Semantic':>12}")
    print(f"{'Mean P@5':<11}{summary['keyword']['mean_p_at_5']:>12.3f}{summary['semantic']['mean_p_at_5']:>12.3f}")
    print(f"{'MRR':<11}{summary['keyword']['mrr']:>12.3f}{summary['semantic']['mrr']:>12.3f}")
    print(f"\nBest achievable mean P@5 on this dataset : {summary['ceiling_p_at_5']:.3f}")
    print(f"Random-ranking mean P@5                  : {summary['random_baseline_p_at_5']:.3f}")
    print(f"Queries where semantic RR is higher / lower / equal: {sem_better} / {kw_better} / {ties}")

    if show_details:
        print("\nSemantic top 5 per query  (* = labelled relevant)")
        for q, sem in zip(EVAL_QUERIES, semantic):
            print(f"\n{q['id']}  {q['query']}")
            for rank, job_id in enumerate(sem["top5_ids"], start=1):
                mark = "*" if job_id in q["relevant"] else " "
                print(f"   {rank}. {mark} #{job_id:<3} {titles[job_id]}")
            if sem["first_relevant_rank"] is None or sem["first_relevant_rank"] > K:
                missed = ", ".join(f"#{i} {t}" for i, t in q["relevant"].items())
                print(f"      relevant jobs: {missed}")

    out_dir = BASE_DIR / "docs"
    out_dir.mkdir(exist_ok=True)
    out_file = out_dir / "evaluation_results.json"
    out_file.write_text(
        json.dumps(
            {
                "run_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "embedding_model": EMBEDDING_MODEL,
                "jobs": n_jobs,
                "queries": len(EVAL_QUERIES),
                "k": K,
                "summary": summary,
                "per_query": {"keyword": keyword, "semantic": semantic},
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"\nSaved: {out_file}")


if __name__ == "__main__":
    main()