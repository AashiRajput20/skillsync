"""Test the tools and their validation directly. No LLM involved.
Run from the backend folder:
    python -m scripts.test_agent_tools 1        (1 = an existing profile id)
Does not modify the database.
"""
import sys

from app.core.database import SessionLocal, init_db
from app.services.agent_tools import execute_tool

CASES = [
    ("search_jobs", '{"query": "python backend"}', "valid search"),
    ("search_jobs", '{"query": "x"}', "query too short"),
    ("search_jobs", '{"query": "python", "work_mode": "moon"}', "invalid enum"),
    ("search_jobs", '{"query": "python", "sql": "DROP TABLE jobs"}', "unknown argument (SQL attempt)"),
    ("search_jobs", '{"query": "python", "limit": 500}', "limit out of range"),
    ("get_job_details", '{"job_id": "abc"}', "job_id not a number"),
    ("get_job_details", '{"job_id": 9999}', "job does not exist"),
    ("get_job_details", '{"job_id": 1}', "valid details"),
    ("save_job", '{"job_id": 0}', "job_id below minimum"),
    ("save_job", '{"job_id": 9999}', "save a job that does not exist"),
    ("save_job", "not json", "malformed JSON"),
    ("run_sql", '{"query": "select * from jobs"}', "tool that does not exist"),
    ("update_preferences", "{}", "empty update"),
    ("get_user_profile", '{"user_id": 2}', "model tries another user id"),
]


def main() -> None:
    profile_id = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    init_db()
    with SessionLocal() as db:
        for name, raw, label in CASES:
            result = execute_tool(db, profile_id, name, raw)
            if result.ok:
                extra = ""
                if name == "get_user_profile":
                    extra = f" (returned profile_id={result.data['profile_id']})"
                elif name == "search_jobs":
                    extra = f" ({result.data['count']} jobs)"
                outcome = "OK" + extra
            else:
                outcome = "REJECTED: " + (result.error or "")
            print(f"{label:<34} -> {outcome}")


if __name__ == "__main__":
    main()