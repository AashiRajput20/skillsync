"""Ranking metrics. Pure functions: no database, no model."""


def precision_at_k(retrieved: list[int], relevant: set[int], k: int = 5) -> float:
    """Fraction of the top-k results that are relevant.
    Always divides by k, even if fewer than k results were returned."""
    if k < 1:
        raise ValueError("k must be at least 1")
    return sum(1 for job_id in retrieved[:k] if job_id in relevant) / k


def reciprocal_rank(retrieved: list[int], relevant: set[int]) -> float:
    """1 / rank of the first relevant result (rank starts at 1). 0.0 if none is found."""
    for rank, job_id in enumerate(retrieved, start=1):
        if job_id in relevant:
            return 1.0 / rank
    return 0.0


def first_relevant_rank(retrieved: list[int], relevant: set[int]) -> int | None:
    for rank, job_id in enumerate(retrieved, start=1):
        if job_id in relevant:
            return rank
    return None


def max_precision_at_k(n_relevant: int, k: int = 5) -> float:
    """Best possible P@k when only n_relevant jobs exist."""
    return min(n_relevant, k) / k


def mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0