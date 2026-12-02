"""Every call to the FastAPI backend lives here. Pages never use requests directly."""
from typing import Any

import requests

from settings import API_BASE_URL, REQUEST_TIMEOUT, SLOW_TIMEOUT


class ApiError(Exception):
    """A readable error. status is None when the backend could not be reached."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.message = message
        self.status = status


def _detail_to_text(detail: Any) -> str:
    if isinstance(detail, str):
        return detail
    if isinstance(detail, list):  # FastAPI 422 validation errors
        parts = []
        for item in detail:
            if isinstance(item, dict):
                loc = ".".join(str(p) for p in item.get("loc", []) if p != "body")
                msg = item.get("msg", "invalid value")
                parts.append(f"{loc}: {msg}" if loc else str(msg))
            else:
                parts.append(str(item))
        return "; ".join(parts)
    return str(detail)


def _request(
    method: str,
    path: str,
    *,
    json: Any = None,
    params: dict | None = None,
    timeout: int = REQUEST_TIMEOUT,
) -> Any:
    url = f"{API_BASE_URL}{path}"
    try:
        resp = requests.request(method, url, json=json, params=params, timeout=timeout)
    except requests.exceptions.ConnectionError:
        raise ApiError(f"Cannot reach the backend at {API_BASE_URL}. Is it running?") from None
    except requests.exceptions.Timeout:
        raise ApiError(f"The backend did not answer within {timeout} seconds.") from None
    except requests.exceptions.RequestException as exc:
        raise ApiError(f"Request failed ({type(exc).__name__}).") from None

    if resp.status_code == 204:
        return None
    try:
        body = resp.json()
    except ValueError:
        body = None
    if resp.status_code >= 400:
        detail = body.get("detail") if isinstance(body, dict) else None
    if detail is not None:
        text = _detail_to_text(detail)
    elif resp.status_code >= 500:
        text = (
            f"The backend hit an unexpected error (HTTP {resp.status_code}). "
            "Check the backend CMD window for details."
        )
    else:
        text = f"HTTP {resp.status_code}"
    raise ApiError(text, resp.status_code)     
    return body


# ---- system
def health() -> dict:
    return _request("GET", "/health")


def rag_status() -> dict:
    return _request("GET", "/rag/status")


# ---- jobs
def list_jobs(limit: int = 100) -> list[dict]:
    return _request("GET", "/jobs", params={"limit": limit})


def get_job(job_id: int) -> dict:
    return _request("GET", f"/jobs/{job_id}")


# ---- profiles
def list_profiles() -> list[dict]:
    return _request("GET", "/profiles", params={"limit": 100})


def create_profile(payload: dict) -> dict:
    return _request("POST", "/profiles", json=payload)


def update_skills(profile_id: int, skills: list[str]) -> dict:
    return _request("PUT", f"/profiles/{profile_id}/skills", json={"skills": skills})


def update_preferences(profile_id: int, payload: dict) -> dict:
    return _request("PUT", f"/profiles/{profile_id}/preferences", json=payload)


# ---- AI
def rag_explain(profile_id: int, query: str | None, top_k: int) -> dict:
    body: dict[str, Any] = {"profile_id": profile_id, "top_k": top_k}
    if query:
        body["query"] = query
    return _request("POST", "/rag/explain", json=body, timeout=SLOW_TIMEOUT)


def agent_chat(profile_id: int, message: str, history: list[dict]) -> dict:
    body = {"profile_id": profile_id, "message": message, "history": history}
    return _request("POST", "/agent/chat", json=body, timeout=SLOW_TIMEOUT)


# ---- saved jobs
def list_saved(profile_id: int) -> list[dict]:
    return _request("GET", f"/agent/saved/{profile_id}")


def save_job(profile_id: int, job_id: int) -> dict:
    return _request("POST", f"/agent/saved/{profile_id}/{job_id}")


def unsave_job(profile_id: int, job_id: int) -> None:
    _request("DELETE", f"/agent/saved/{profile_id}/{job_id}")