from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class HistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)


class ChatRequest(BaseModel):
    profile_id: int = Field(ge=1)
    message: str = Field(min_length=1, max_length=1000)
    history: list[HistoryMessage] = Field(
        default_factory=list,
        max_length=10,
        description="Optional previous turns so the agent can follow up.",
    )


class ToolTrace(BaseModel):
    tool: str
    arguments: dict[str, Any]
    ok: bool
    summary: str


class ChatResponse(BaseModel):
    profile_id: int
    answer: str
    tool_calls: list[ToolTrace]
    verified_actions: list[str]
    warnings: list[str]
    rounds: int


class SavedJobRead(BaseModel):
    job_id: int
    title: str
    company: str
    location: str
    work_mode: str
    experience_level: str
    job_type: str
    saved_at: datetime