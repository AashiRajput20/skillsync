# SkillSync AI

**An AI job-matching assistant: semantic search, explainable recommendations, and a tool-calling agent that only reports actions that really happened.**

> Built as a full-stack AI/SDE portfolio project: FastAPI, SQLite, sentence embeddings, Retrieval-Augmented Generation with Groq, a Streamlit UI, pytest, and Docker.

## Overview

SkillSync AI stores software-engineering job postings and candidate profiles. A candidate describes what they want in plain English. The system finds relevant jobs by meaning, compares the candidate's skills with each job's requirements, and uses an LLM to explain each match in plain language. A chat agent can also search, save jobs and store preferences by calling real, validated tools.

## Problem statement

Keyword job boards miss good matches (a search for "keep servers reliable" doesn't find "Site Reliability Engineer") and rarely explain why a job fits or what to learn next. SkillSync AI aims to:

- find jobs by **meaning**, not just matching words
- show **which skills match and which are missing**, computed by code rather than guessed by an LLM
- let a user act through natural language **without trusting an LLM's word** that something was done

## Features

- **Semantic job search** using `all-MiniLM-L6-v2` embeddings, with metadata filters (work mode, job type, experience level)
- **Automatic keyword fallback** if the embedding model is unavailable, and the API says which method answered
- **RAG explanations**: for each retrieved job, a short explanation, matching skills, missing skills and learning tips
- **Hallucination guardrails**: skill lists computed in Python, a strict prompt, temperature 0, skills named in the answer must come from the job or profile, and a template fallback if the LLM is down
- **AI agent with tool calling**: `search_jobs`, `get_job_details`, `get_user_profile`, `save_job`, `get_saved_jobs`, and `update_preferences`
- **Agent safety**: arguments validated with Pydantic (unknown fields rejected), no SQL or code tools, the server decides which user is acting, and `verified_actions` is written by code from successful tool results
- **Streamlit UI**: dashboard, profile form, skills and preferences editor, job search with recommendation cards, chat assistant, saved jobs
- **Search evaluation** with Precision@5 and MRR on a labelled query set
- **Pytest suite** that needs no paid API: Groq is mocked, embeddings are faked, and a separate test database is used
- **Docker Compose** for the backend and frontend, with SQLite and the model cache in named volumes

## Technology stack

| Layer | Technology |
|---|---|
| Backend | Python 3.11, FastAPI, Pydantic, SQLAlchemy 2 |
| Database | SQLite |
| Semantic search | sentence-transformers (`all-MiniLM-L6-v2`), NumPy cosine similarity |
| LLM | Groq API (configurable model), tool calling and JSON mode |
| Frontend | Streamlit |
| Testing | pytest, FastAPI TestClient |
| Deployment | Docker, Docker Compose |

## System architecture

```
Streamlit UI (8501)  --HTTP-->  FastAPI (8000)  -->  SQLite (jobs, profiles, saved_jobs, job_embeddings)
                                    |
                                    +--> Embedding model (local, CPU)
                                    +--> Groq LLM (remote, optional)
```

```
                         RAG explanation flow

 Profile + query --> RETRIEVAL (embeddings, no LLM) --> top-k jobs
                                                          |
                              SKILL ANALYSIS (plain Python set comparison)
                                                          |
                              GENERATION (Groq): explain using only the supplied job + profile
                                                          |
                              VALIDATION: grounding check --> else template fallback
```

### RAG and agent workflow

**Retrieval vs generation.** Retrieval answers *which jobs are relevant?* by returning stored records ranked by similarity. Generation answers *why is this job relevant?* by writing new text. Retrieval can't invent jobs. Generation can, so it is constrained.

**RAG (`POST /rag/explain`)**
1. Build a query from the request, or from the profile if none is given.
2. Retrieve the top-k jobs with semantic search.
3. Compute matching and missing skills in Python.
4. Send only the retrieved job, the profile and the computed skill lists to the LLM, with rules that forbid outside facts.
5. Reject output that names skills absent from both job and profile, then fall back to a template explanation. Each result is labelled `llm` or `fallback`.

**Agent (`POST /agent/chat`)**
1. The LLM sees the user message and the tool definitions.
2. If it requests a tool, the server validates the arguments and runs a fixed Python function. The server injects the user id, so any `user_id` from the model is discarded.
3. The result (`ok` or an error) goes back to the LLM. This repeats for at most 6 rounds.
4. The response includes `tool_calls` (what ran, and whether it succeeded), `verified_actions` (written by code), and `warnings` if the text claims an action that no successful tool call backs up.

With no LLM available, the agent returns **503** with the reason rather than a made-up answer.

## Folder structure

```
skillsync-ai/
├── backend/
│   ├── app/
│   │   ├── api/          jobs, profiles, search, rag, agent routes
│   │   ├── core/         config, database, Groq/search settings, redaction
│   │   ├── crud/         database operations
│   │   ├── evaluation/   metrics and labelled dataset
│   │   ├── models/       SQLAlchemy tables
│   │   ├── schemas/      Pydantic request/response models
│   │   ├── services/     embeddings, retrieval, RAG, LLM, agent and tools
│   │   └── main.py
│   ├── scripts/          seed, build_embeddings, evaluate_search, check_db, test_groq, security_check
│   ├── tests/            pytest suite
│   ├── Dockerfile
│   └── pytest.ini
├── frontend/
│   ├── pages/            Profile, Skills, Job Search, AI Assistant, Saved Jobs
│   ├── app.py            dashboard
│   ├── api_client.py     all backend calls
│   ├── ui_kit.py         styling and helpers
│   └── Dockerfile
├── docs/                 evaluation results and screenshots
├── data/                 SQLite database (git-ignored)
├── docker-compose.yml
├── requirements.txt
├── requirements-backend.txt
├── requirements-frontend.txt
├── requirements-dev.txt
├── .env.example
└── README.md
```

## Installation (Windows, CMD)

Requires **Python 3.11** and **Git**. Docker Desktop is optional.

```cmd
git clone https://github.com/YOUR_USERNAME/skillsync-ai.git
cd skillsync-ai
py -3.11 -m venv venv
venv\Scripts\activate.bat
pip install -r requirements-dev.txt
```

`sentence-transformers` installs PyTorch, so the install can take several minutes.

## Environment variables

```cmd
copy .env.example .env
code .env
```

| Variable | Purpose | Default |
|---|---|---|
| `GROQ_API_KEY` | Groq API key from https://console.groq.com/keys | none (AI features use fallbacks) |
| `GROQ_MODEL` | Chat model. Run `python -m scripts.test_groq` to list models your key can use | `openai/gpt-oss-20b` |
| `GROQ_TIMEOUT_SECONDS` | Request timeout | `20` |
| `EMBEDDING_MODEL` | Sentence-transformers model | `sentence-transformers/all-MiniLM-L6-v2` |

`.env` is git-ignored. **Never commit a real key.** Run `python -m scripts.security_check` from `backend` before pushing.

## Run locally

Use two CMD windows.

**Terminal 1: backend**
```cmd
cd skillsync-ai
venv\Scripts\activate.bat
cd backend
python -m scripts.seed_jobs
python -m scripts.build_embeddings
uvicorn app.main:app --reload
```

**Terminal 2: frontend**
```cmd
cd skillsync-ai
venv\Scripts\activate.bat
cd frontend
streamlit run app.py
```

- API docs: http://127.0.0.1:8000/docs
- UI: http://localhost:8501

## Run with Docker

```cmd
docker compose build
docker compose up -d
docker compose ps
```

The backend seeds jobs and builds embeddings on first start. Data lives in named volumes, so `docker compose down` keeps it and `docker compose down -v` deletes it. Ports are bound to `127.0.0.1` only.

## API endpoints

Interactive documentation is at `/docs`.

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/jobs` | Create a job |
| GET | `/jobs` | List jobs (filters: `work_mode`, `job_type`, `experience_level`, `location`; pagination) |
| GET / PUT / DELETE | `/jobs/{job_id}` | Read, update, delete a job |
| POST | `/profiles` | Create a profile |
| GET | `/profiles`, `/profiles/{profile_id}` | List or read profiles |
| PUT | `/profiles/{profile_id}/skills` | Replace the skills list |
| PUT | `/profiles/{profile_id}/preferences` | Update preferences |
| GET | `/search/jobs?q=...` | Semantic search with optional filters |
| POST | `/rag/explain` | Retrieve jobs and explain each match |
| GET | `/rag/status` | Whether a key is configured, and the model name (never the key) |
| POST | `/agent/chat` | Natural-language agent |
| GET | `/agent/saved/{profile_id}` | List saved jobs |
| POST / DELETE | `/agent/saved/{profile_id}/{job_id}` | Save or remove a job |

Errors use standard codes: `404` missing record, `409` duplicate email, `422` invalid input, `503` LLM unavailable (agent only).

## Example natural-language queries

- `I want to train and deploy machine learning models`
- `keep large production systems available and respond to outages`
- `internship for a student learning Python`
- `building native apps for iPhone and Android phones`

Agent examples (AI Assistant page):

- `I am a Python developer looking for remote internships. Find suitable jobs and save the best two.`
- `Remember that I prefer remote work and full-time roles.`
- `Show me my saved jobs.`

If no job satisfies a stated constraint, the agent reports that and asks what to relax instead of saving a mismatch.

## Evaluation

**Method.** 17 natural-language queries were hand-labelled with the job IDs a reasonable reader would consider relevant, written from the job descriptions before any retrieval was run. Each query is run against keyword search (word overlap) and semantic search (MiniLM embeddings).

- **Precision@5**: the fraction of the top 5 results that are relevant.
- **MRR**: the mean over queries of 1 divided by the rank of the first relevant result.

A query with one relevant job can never exceed P@5 = 0.2, so the table also shows the best achievable P@5 and a random-ranking baseline.

<!-- EVAL_RESULTS_START -->
_Results not generated yet. Run `python -m scripts.render_eval_markdown --write` from the `backend` folder after `python -m scripts.evaluate_search`._
<!-- EVAL_RESULTS_END -->

**Limitations.** The dataset is small (32 jobs, 17 queries, one author labelling), so results are indicative rather than a benchmark. Scores describe this embedding model on this job set, not real-world job postings.

Reproduce:
```cmd
cd backend
python -m scripts.evaluate_search --details
```

## Testing

```cmd
cd backend
pytest
```

The suite uses a separate SQLite file, an empty `GROQ_API_KEY`, a mocked LLM and fake embeddings, so it makes no paid API calls. It covers profile and job CRUD, search, RAG, the agent endpoint, each agent tool, input validation, error handling and the evaluation metrics. The tests check plumbing and guardrails, **not** the quality of the real model's answers.

## Security notes

- Secrets live only in `.env`, which is git-ignored and excluded from Docker images. Provider errors are redacted before being returned.
- The agent has no SQL or code tool, rejects unknown arguments, and cannot choose which user it acts for.
- Profile text (headline, bio, skills, experience level) is sent to Groq when AI features are used. Names and emails are not.
- **There is no authentication or rate limiting.** Any caller can use any profile id, and AI endpoints spend your Groq quota. Run locally or bind to localhost, as Docker Compose does, and do not expose it publicly.

## Screenshots

Add images to `docs/screenshots/` and update the paths.

| Dashboard | Job search |
|---|---|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Job search](docs/screenshots/job-search.png) |

| AI assistant | Saved jobs |
|---|---|
| ![AI assistant](docs/screenshots/assistant.png) | ![Saved jobs](docs/screenshots/saved-jobs.png) |

## Future improvements

- Authentication and per-user authorization, plus rate limiting
- Profile editing (name, email, bio) and a resume-upload parser
- Alembic migrations, and PostgreSQL with pgvector for larger datasets
- A hybrid retriever (keyword + semantic) and a cross-encoder re-ranker
- A larger labelled evaluation set with several annotators
- Streaming chat responses and persisted conversations
- CI that runs pytest and the security check on every push

## License

Add a license file (for example MIT) before publishing.

## Author

Your Name · [Aashi Rajput](https://github.com/AashiRajput20)