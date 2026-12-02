from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import jobs, profiles, rag, agent, search
from app.core.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  # create tables on startup if missing
    yield


app = FastAPI(
    title="SkillSync AI",
    description="AI-powered skill matching platform",
    version="0.2.0",
    lifespan=lifespan,
)

app.include_router(jobs.router)
app.include_router(profiles.router)
app.include_router(rag.router)
app.include_router(agent.router)
app.include_router(search.router)


@app.get("/")
def read_root():
    return {"message": "Welcome to SkillSync AI", "status": "running"}


@app.get("/health")
def health_check():
    return {"status": "ok"}