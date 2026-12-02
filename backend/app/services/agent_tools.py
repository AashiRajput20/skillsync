"""Tools the agent may call.

Safety design:
- The model can only choose from the tools registered in TOOLS. There is no
  SQL tool and no code-execution tool.
- Every argument set is validated by a Pydantic model (unknown fields rejected).
- The model never chooses the user. The server passes the profile id, and any
  "user_id" the model sends is discarded.
"""
import json
import logging
from dataclasses import dataclass, field
from typing import Any, Callable

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.crud import user_profile as profile_crud
from app.models import Job, SavedJob, UserProfile
from app.models.enums import ExperienceLevel, JobType, WorkMode
from app.schemas.common import clean_str_list
from app.schemas.user_profile import PreferencesUpdate
from app.services.rag_retrieval import retrieve_top_jobs
from app.services.skill_matching import compare_skills
from app.services.rag_retrieval import filter_hits, retrieve_top_jobs
logger = logging.getLogger("skillsync.agent")


class ToolError(Exception):
    """An expected failure with a message that is safe to show the model."""


# ---------------------------------------------------------------- arguments
class _Args(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SearchJobsArgs(_Args):
    query: str = Field(min_length=2, max_length=300)
    work_mode: WorkMode | None = None
    job_type: JobType | None = None
    experience_level: ExperienceLevel | None = None
    limit: int = Field(default=5, ge=1, le=10)


class GetJobDetailsArgs(_Args):
    job_id: int = Field(ge=1)


class NoArgs(_Args):
    pass


class SaveJobArgs(_Args):
    job_id: int = Field(ge=1)


class UpdatePreferencesArgs(_Args):
    preferred_work_modes: list[WorkMode] | None = None
    preferred_job_types: list[JobType] | None = None
    preferred_locations: list[str] | None = Field(default=None, max_length=10)
    experience_level: ExperienceLevel | None = None
    add_skills: list[str] | None = Field(default=None, max_length=20)

    @model_validator(mode="after")
    def at_least_one_field(self):
        if all(v is None for v in self.model_dump().values()):
            raise ValueError("provide at least one preference or skill to save")
        return self


# ---------------------------------------------------------------- helpers
def _profile_or_error(db: Session, user_id: int) -> UserProfile:
    profile = db.get(UserProfile, user_id)
    if profile is None:
        raise ToolError(f"Profile {user_id} not found")
    return profile


def _job_or_error(db: Session, job_id: int) -> Job:
    job = db.get(Job, job_id)
    if job is None:
        raise ToolError(f"Job {job_id} not found")
    return job


def _job_summary(job: Job) -> dict[str, Any]:
    return {
        "job_id": job.id,
        "title": job.title,
        "company": job.company,
        "location": job.location,
        "work_mode": job.work_mode,
        "experience_level": job.experience_level,
        "job_type": job.job_type,
        "required_skills": job.required_skills,
    }


def list_saved_jobs(db: Session, profile_id: int) -> list[dict[str, Any]]:
    rows = db.execute(
        select(SavedJob, Job)
        .join(Job, Job.id == SavedJob.job_id)
        .where(SavedJob.profile_id == profile_id)
        .order_by(SavedJob.id)
    ).all()
    return [
        {
            "job_id": job.id,
            "title": job.title,
            "company": job.company,
            "location": job.location,
            "work_mode": job.work_mode,
            "experience_level": job.experience_level,
            "job_type": job.job_type,
            "saved_at": saved.created_at,
        }
        for saved, job in rows
    ]


# ---------------------------------------------------------------- tools
def search_jobs(db: Session, user_id: int, args: SearchJobsArgs) -> dict[str, Any]:
    profile = _profile_or_error(db, user_id)
    retrieval = retrieve_top_jobs(db, args.query, top_k=100)  # then filter by metadata

    jobs: list[dict[str, Any]] = []
    candidates = filter_hits(
        retrieval.items, args.work_mode, args.job_type, args.experience_level
    )
    for hit in candidates:
        job = hit.job
        matching, missing = compare_skills(profile.skills, job.required_skills)
        coverage = round(100 * len(matching) / max(len(job.required_skills), 1))
        jobs.append(
            {
                **_job_summary(job),
                "relevance_score": round(hit.score, 3),
                "skill_coverage_percent": coverage,
                "your_matching_skills": matching,
                "your_missing_skills": missing,
            }
        )
        if len(jobs) >= args.limit:
            break

    filters = {
        name: value.value
        for name, value in (
            ("work_mode", args.work_mode),
            ("job_type", args.job_type),
            ("experience_level", args.experience_level),
        )
        if value
    }
    data: dict[str, Any] = {
        "count": len(jobs),
        "applied_filters": filters,
        "retrieval_method": retrieval.method,
        "jobs": jobs,
    }
    if not jobs:
        data["note"] = (
            "No jobs matched. Never invent jobs. You may retry once with fewer "
            "filters, and must tell the user which constraint you relaxed."
        )
    return data


def get_job_details(db: Session, user_id: int, args: GetJobDetailsArgs) -> dict[str, Any]:
    profile = _profile_or_error(db, user_id)
    job = _job_or_error(db, args.job_id)
    matching, missing = compare_skills(profile.skills, job.required_skills)
    is_saved = (
        db.scalar(
            select(SavedJob.id).where(
                SavedJob.profile_id == user_id, SavedJob.job_id == job.id
            )
        )
        is not None
    )
    return {
        **_job_summary(job),
        "description": job.description,
        "your_matching_skills": matching,
        "your_missing_skills": missing,
        "already_saved": is_saved,
    }


def get_user_profile(db: Session, user_id: int, args: NoArgs) -> dict[str, Any]:
    p = _profile_or_error(db, user_id)
    return {
        "profile_id": p.id,
        "full_name": p.full_name,
        "headline": p.headline,
        "bio": p.bio,
        "experience_level": p.experience_level,
        "years_of_experience": p.years_of_experience,
        "skills": p.skills,
        "preferred_locations": p.preferred_locations,
        "preferred_work_modes": p.preferred_work_modes,
        "preferred_job_types": p.preferred_job_types,
    }


def save_job(db: Session, user_id: int, args: SaveJobArgs) -> dict[str, Any]:
    _profile_or_error(db, user_id)
    job = _job_or_error(db, args.job_id)

    def already_saved() -> dict[str, Any]:
        return {
            "status": "already_saved",
            "job_id": job.id,
            "title": job.title,
            "company": job.company,
            "action_summary": f"Job #{job.id} ({job.title}) was already saved; nothing changed",
        }

    existing = db.scalar(
        select(SavedJob).where(SavedJob.profile_id == user_id, SavedJob.job_id == job.id)
    )
    if existing:
        return already_saved()

    db.add(SavedJob(profile_id=user_id, job_id=job.id))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return already_saved()

    return {
        "status": "saved",
        "job_id": job.id,
        "title": job.title,
        "company": job.company,
        "action_summary": f"Saved job #{job.id}: {job.title} at {job.company}",
    }


def get_saved_jobs(db: Session, user_id: int, args: NoArgs) -> dict[str, Any]:
    _profile_or_error(db, user_id)
    jobs = list_saved_jobs(db, user_id)
    return {"count": len(jobs), "saved_jobs": jobs}


def update_preferences(
    db: Session, user_id: int, args: UpdatePreferencesArgs
) -> dict[str, Any]:
    profile = _profile_or_error(db, user_id)
    changed: dict[str, Any] = {}

    pref_fields = args.model_dump(exclude={"add_skills"}, exclude_none=True)
    if pref_fields:
        profile_crud.update_preferences(db, profile, PreferencesUpdate(**pref_fields))
        for name in pref_fields:
            changed[name] = getattr(profile, name)

    if args.add_skills:
        merged = clean_str_list(list(profile.skills or []) + args.add_skills)
        profile.skills = merged
        db.commit()
        db.refresh(profile)
        changed["skills"] = profile.skills

    summary = "Updated profile: " + ", ".join(f"{k}={v}" for k, v in changed.items())
    return {"status": "updated", "saved": changed, "action_summary": summary}


# ---------------------------------------------------------------- registry
@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    parameters: dict[str, Any]
    args_model: type[_Args]
    func: Callable[[Session, int, Any], dict[str, Any]]
    mutating: bool = False


_EMPTY = {"type": "object", "properties": {}}
_WORK_MODES = [e.value for e in WorkMode]
_JOB_TYPES = [e.value for e in JobType]
_LEVELS = [e.value for e in ExperienceLevel]

TOOLS: dict[str, Tool] = {
    t.name: t
    for t in [
        Tool(
            "search_jobs",
            "Search the job database. Returns jobs ranked by relevance, each with the "
            "user's matching and missing skills. Use filters only for constraints the "
            "user actually stated.",
            {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Short search text, e.g. 'python backend'"},
                    "work_mode": {"type": "string", "enum": _WORK_MODES},
                    "job_type": {"type": "string", "enum": _JOB_TYPES},
                    "experience_level": {"type": "string", "enum": _LEVELS},
                    "limit": {"type": "integer", "minimum": 1, "maximum": 10},
                },
                "required": ["query"],
            },
            SearchJobsArgs,
            search_jobs,
        ),
        Tool(
            "get_job_details",
            "Get the full description and skill comparison for one job by its id.",
            {
                "type": "object",
                "properties": {"job_id": {"type": "integer", "minimum": 1}},
                "required": ["job_id"],
            },
            GetJobDetailsArgs,
            get_job_details,
        ),
        Tool(
            "get_user_profile",
            "Get the current user's profile: skills, experience level, and saved preferences.",
            _EMPTY,
            NoArgs,
            get_user_profile,
        ),
        Tool(
            "save_job",
            "Save one job to the current user's saved list. Takes a job id from earlier tool results.",
            {
                "type": "object",
                "properties": {"job_id": {"type": "integer", "minimum": 1}},
                "required": ["job_id"],
            },
            SaveJobArgs,
            save_job,
            mutating=True,
        ),
        Tool(
            "get_saved_jobs",
            "List the jobs the current user has saved.",
            _EMPTY,
            NoArgs,
            get_saved_jobs,
        ),
        Tool(
            "update_preferences",
            "Store job preferences the user explicitly stated (work mode, job type, "
            "locations, experience level) and/or skills they said they have. "
            "Replaces the stored value of each field you pass.",
            {
                "type": "object",
                "properties": {
                    "preferred_work_modes": {"type": "array", "items": {"type": "string", "enum": _WORK_MODES}},
                    "preferred_job_types": {"type": "array", "items": {"type": "string", "enum": _JOB_TYPES}},
                    "preferred_locations": {"type": "array", "items": {"type": "string"}},
                    "experience_level": {"type": "string", "enum": _LEVELS},
                    "add_skills": {"type": "array", "items": {"type": "string"}},
                },
            },
            UpdatePreferencesArgs,
            update_preferences,
            mutating=True,
        ),
    ]
}

TOOL_SPECS = [
    {
        "type": "function",
        "function": {"name": t.name, "description": t.description, "parameters": t.parameters},
    }
    for t in TOOLS.values()
]


# ---------------------------------------------------------------- executor
@dataclass
class ToolResult:
    ok: bool
    data: dict[str, Any] | None = None
    error: str | None = None
    arguments: dict[str, Any] = field(default_factory=dict)

    def to_message(self) -> str:
        payload = {"ok": True, "data": self.data} if self.ok else {"ok": False, "error": self.error}
        return json.dumps(payload, ensure_ascii=False, default=str)


def execute_tool(db: Session, user_id: int, name: str, raw_arguments: str | None) -> ToolResult:
    tool = TOOLS.get(name)
    if tool is None:
        return ToolResult(False, error=f"Unknown tool '{name}'. Available tools: {', '.join(TOOLS)}")

    try:
        parsed = json.loads(raw_arguments) if raw_arguments and raw_arguments.strip() else {}
    except json.JSONDecodeError:
        return ToolResult(False, error="Arguments were not valid JSON")
    if not isinstance(parsed, dict):
        return ToolResult(False, error="Arguments must be a JSON object")

    parsed.pop("user_id", None)  # the server decides who the user is, never the model

    try:
        args = tool.args_model.model_validate(parsed)
    except ValidationError as exc:
        details = "; ".join(
            f"{'.'.join(str(p) for p in e['loc']) or 'arguments'}: {e['msg']}"
            for e in exc.errors()
        )
        return ToolResult(False, arguments=parsed, error=f"Invalid arguments: {details}")

    try:
        return ToolResult(True, data=tool.func(db, user_id, args), arguments=parsed)
    except ToolError as exc:
        db.rollback()
        return ToolResult(False, arguments=parsed, error=str(exc))
    except Exception:
        db.rollback()
        logger.exception("Tool %s crashed", name)
        return ToolResult(False, arguments=parsed, error="Internal tool error. The action did not complete.")