from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import ExperienceLevel, JobType, WorkMode
from app.schemas.common import clean_str_list


class JobBase(BaseModel):
    title: str = Field(min_length=2, max_length=150)
    company: str = Field(min_length=1, max_length=150)
    description: str = Field(min_length=10, max_length=5000)
    required_skills: list[str] = Field(min_length=1, max_length=30)
    experience_level: ExperienceLevel
    location: str = Field(min_length=2, max_length=150)
    work_mode: WorkMode
    job_type: JobType

    @field_validator("required_skills")
    @classmethod
    def normalize_skills(cls, value: list[str]) -> list[str]:
        cleaned = clean_str_list(value)
        if not cleaned:
            raise ValueError("required_skills must contain at least one skill")
        return cleaned


class JobCreate(JobBase):
    pass


class JobUpdate(BaseModel):
    """All fields optional: only the fields you send are changed."""

    title: str | None = Field(default=None, min_length=2, max_length=150)
    company: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, min_length=10, max_length=5000)
    required_skills: list[str] | None = Field(default=None, max_length=30)
    experience_level: ExperienceLevel | None = None
    location: str | None = Field(default=None, min_length=2, max_length=150)
    work_mode: WorkMode | None = None
    job_type: JobType | None = None

    @field_validator("required_skills")
    @classmethod
    def normalize_skills(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        cleaned = clean_str_list(value)
        if not cleaned:
            raise ValueError("required_skills must contain at least one skill")
        return cleaned


class JobRead(JobBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime