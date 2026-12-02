"""Deterministic skill comparison. No LLM involved."""
import re

# Small alias table so "Postgres" and "PostgreSQL" count as the same skill.
ALIASES = {
    "js": "javascript",
    "ts": "typescript",
    "postgres": "postgresql",
    "node": "node.js",
    "nodejs": "node.js",
    "reactjs": "react",
    "react.js": "react",
    "k8s": "kubernetes",
    "golang": "go",
    "sklearn": "scikit-learn",
    "ml": "machine learning",
    "cicd": "ci/cd",
}


def normalize_skill(skill: str) -> str:
    key = skill.strip().lower()
    return ALIASES.get(key, key)


def compare_skills(
    candidate_skills: list[str], required_skills: list[str]
) -> tuple[list[str], list[str]]:
    """Return (matching, missing), using the job's own spelling of each skill."""
    have = {normalize_skill(s) for s in candidate_skills}
    matching: list[str] = []
    missing: list[str] = []
    for skill in required_skills:
        (matching if normalize_skill(skill) in have else missing).append(skill)
    return matching, missing


def _mentioned_skills(text: str, vocabulary: set[str]) -> set[str]:
    found: set[str] = set()
    for skill in vocabulary:
        clean = skill.strip()
        if len(clean) <= 2:  # skip "C", "Go": too ambiguous in plain English
            continue
        pattern = r"(?<![\w+#])" + re.escape(clean) + r"(?![\w+#])"
        if re.search(pattern, text, re.IGNORECASE):
            found.add(normalize_skill(clean))
    return found


def find_ungrounded_skills(
    text: str, allowed: set[str], vocabulary: set[str]
) -> list[str]:
    """Known skills mentioned in `text` that are in neither the job nor the profile."""
    allowed_norm = {normalize_skill(s) for s in allowed}
    return sorted(_mentioned_skills(text, vocabulary) - allowed_norm)