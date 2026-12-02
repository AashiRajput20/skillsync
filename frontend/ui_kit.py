"""Shared styling and helpers used by every page."""
import html

import streamlit as st

import api_client as api

CSS = """
<style>
.block-container { padding-top: 2rem; padding-bottom: 3rem; max-width: 1100px; }
footer { visibility: hidden; }
h1, h2, h3 { letter-spacing: -0.015em; }

.ss-header h1 { margin: 0; padding: 0; font-size: 1.9rem; font-weight: 700; color: #0F172A; }
.ss-sub { color: #64748B; margin: .25rem 0 1.25rem; font-size: 1rem; }
.ss-brand { font-size: 1.35rem; font-weight: 700; color: #0F172A; margin-bottom: .5rem; }
.ss-brand span { color: #4F46E5; }
.ss-title { font-size: 1.15rem; font-weight: 650; color: #0F172A; margin: 0 0 2px 0; }
.ss-muted { color: #64748B; font-size: .9rem; }
.ss-body { color: #1E293B; font-size: .97rem; line-height: 1.55; }
.ss-label { font-size: .72rem; font-weight: 600; letter-spacing: .06em;
            text-transform: uppercase; color: #64748B; margin: .7rem 0 .25rem; }

.ss-chip { display: inline-block; padding: 2px 10px; margin: 2px 6px 2px 0;
           border-radius: 999px; font-size: .78rem; font-weight: 500;
           border: 1px solid transparent; line-height: 1.6; }
.ss-green  { background: #DCFCE7; color: #166534; border-color: #BBF7D0; }
.ss-amber  { background: #FEF3C7; color: #92400E; border-color: #FDE68A; }
.ss-gray   { background: #F1F5F9; color: #334155; border-color: #E2E8F0; }
.ss-indigo { background: #EEF2FF; color: #3730A3; border-color: #C7D2FE; }

.ss-bar { height: 8px; background: #E2E8F0; border-radius: 999px; overflow: hidden; }
.ss-bar > div { height: 100%; border-radius: 999px; }
.ss-score { font-weight: 700; font-size: 1.7rem; line-height: 1.1; }
.ss-row { display: flex; justify-content: space-between; font-size: .9rem;
          color: #1E293B; margin: 8px 0 3px; }

div[data-testid="stMetric"] { background: #FFFFFF; border: 1px solid #E2E8F0;
                              border-radius: 12px; padding: 14px 16px; }

@media (max-width: 640px) {
  .block-container { padding-left: 1rem; padding-right: 1rem; }
  .ss-header h1 { font-size: 1.5rem; }
}
</style>
"""

BACKEND_HELP = r"""cd %USERPROFILE%\Documents\skillsync-ai
venv\Scripts\activate.bat
cd backend
uvicorn app.main:app --reload"""


# ------------------------------------------------------------ text helpers
def esc(value) -> str:
    """Escape text before putting it inside HTML. Job text and LLM output are untrusted."""
    return html.escape(str(value), quote=True)


def split_csv(text: str) -> list[str]:
    return [p.strip() for p in (text or "").split(",") if p.strip()]


def fmt_date(iso: str) -> str:
    return str(iso)[:10]


# ------------------------------------------------------------ html snippets
def chips(items, kind: str = "gray") -> str:
    items = list(items or [])
    if not items:
        return '<span class="ss-muted">None</span>'
    return "".join(f'<span class="ss-chip ss-{kind}">{esc(i)}</span>' for i in items)


def label_html(text: str) -> str:
    return f'<div class="ss-label">{esc(text)}</div>'


def score_color(percent: int) -> str:
    if percent >= 70:
        return "#16A34A"
    if percent >= 40:
        return "#D97706"
    return "#DC2626"


def score_block(percent: int, relevance: float | None = None) -> str:
    percent = max(0, min(100, int(percent)))
    color = score_color(percent)
    rel = (
        f'<div class="ss-muted" style="margin-top:6px">search relevance {relevance:.2f}</div>'
        if relevance is not None
        else ""
    )
    return (
        '<div style="text-align:right">'
        f'<div class="ss-score" style="color:{color}">{percent}%</div>'
        '<div class="ss-muted">skill match</div>'
        f'<div class="ss-bar" style="margin-top:6px"><div style="width:{percent}%;background:{color}"></div></div>'
        f"{rel}</div>"
    )


# ------------------------------------------------------------ page chrome
def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def flash(kind: str, message: str) -> None:
    """Queue a message that survives the next st.rerun()."""
    st.session_state["_flash"] = (kind, message)


def show_flash() -> None:
    item = st.session_state.pop("_flash", None)
    if not item:
        return
    kind, message = item
    {"success": st.success, "error": st.error, "warning": st.warning}.get(kind, st.info)(message)


def page_header(title: str, subtitle: str = "") -> None:
    st.markdown(
        f'<div class="ss-header"><h1>{esc(title)}</h1><div class="ss-sub">{esc(subtitle)}</div></div>',
        unsafe_allow_html=True,
    )
    show_flash()


def show_error(title: str, exc: api.ApiError) -> None:
    hint = ""
    if exc.status is None:
        hint = "\n\nCheck that the backend CMD window is still running."
    elif exc.status == 503:
        hint = (
            "\n\nThe AI service could not be used. In the backend folder run "
            "`python -m scripts.test_groq` to diagnose it."
        )
    st.error(f"**{title}.** {exc.message}{hint}")


def render_sidebar() -> dict | None:
    """Draws the sidebar, loads profiles and returns the active profile (or None).
    Stops the page with instructions if the backend is unreachable."""
    profiles: list[dict] = []
    error: api.ApiError | None = None

    with st.sidebar:
        st.markdown('<div class="ss-brand">SkillSync <span>AI</span></div>', unsafe_allow_html=True)
        try:
            profiles = api.list_profiles()
        except api.ApiError as exc:
            error = exc

        if error is not None:
            st.caption("Backend offline")
        elif not profiles:
            st.caption("No profiles yet. Create one on the Profile page.")
            st.session_state["profile_id"] = None
        else:
            ids = [p["id"] for p in profiles]
            names = {p["id"]: p["full_name"] for p in profiles}
            current = st.session_state.get("profile_id")
            if current not in ids:
                current = ids[0]
            chosen = st.selectbox(
                "Active profile",
                ids,
                index=ids.index(current),
                format_func=lambda i: f"{names[i]} (#{i})",
            )
            st.session_state["profile_id"] = chosen
            st.caption(f"API: {api.API_BASE_URL}")

    if error is not None:
        st.error(f"**Backend unavailable.** {error.message}")
        st.markdown("Start the backend in its own CMD window, then reload this page:")
        st.code(BACKEND_HELP, language="bat")
        st.stop()

    chosen_id = st.session_state.get("profile_id")
    return next((p for p in profiles if p["id"] == chosen_id), None)


def require_profile(profile: dict | None) -> None:
    if profile is None:
        st.info("Create a profile first. Everything else is personalised to it.")
        st.page_link("pages/1_Profile.py", label="Go to Profile", icon="👤")
        st.stop()