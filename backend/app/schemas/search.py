from pydantic import BaseModel


class SearchHit(BaseModel):
    job_id: int
    title: str
    company: str
    location: str
    work_mode: str
    experience_level: str
    job_type: str
    required_skills: list[str]
    score: float


class SearchResponse(BaseModel):
    query: str
    retrieval_method: str
    count: int
    results: list[SearchHit]