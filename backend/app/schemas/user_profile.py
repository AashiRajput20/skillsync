from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import ExperienceLevel, JobType, WorkMode
from app.schemas.common import clean_str_list

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class ProfileCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(max_length=255, pattern=EMAIL_PATTERN)
    headline: str | None = Field(default=None, max_length=200)
    bio: str | None = Field(default=None, max_length=2000)
    experience_level: ExperienceLevel = ExperienceLevel.junior
    years_of_experience: int = Field(default=0, ge=0, le=60)
    skills: list[str] = Field(default_factory=list, max_length=50)
    preferred_locations: list[str] = Field(default_factory=list, max_length=20)
    preferred_work_modes: list[WorkMode] = Field(default_factory=list)
    preferred_job_types: list[JobType] = Field(default_factory=list)

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("skills", "preferred_locations")
    @classmethod
    def normalize_lists(cls, value: list[str]) -> list[str]:
        return clean_str_list(value)


class SkillsUpdate(BaseModel):
    """Replaces the user's whole skills list."""

    skills: list[str] = Field(max_length=50)
    @field_validator("skills")
    @classmethod
    def normalize_skills(cls, value: list[str]) -> list[str]:
        return clean_str_list(value)


class PreferencesUpdate(BaseModel):
    """Only the fields you send are changed."""

    preferred_locations: list[str] | None = Field(default=None, max_length=20)
    preferred_work_modes: list[WorkMode] | None = None
    preferred_job_types: list[JobType] | None = None
    experience_level: ExperienceLevel | None = None

    @field_validator("preferred_locations")
    @classmethod
    def normalize_locations(cls, value: list[str] | None) -> list[str] | None:
        return None if value is None else clean_str_list(value)


class ProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    headline: str | None
    bio: str | None
    experience_level: ExperienceLevel
    years_of_experience: int
    skills: list[str]
    preferred_locations: list[str]
    preferred_work_modes: list[WorkMode]
    preferred_job_types: list[JobType]
    created_at: datetime
    updated_at: datetime