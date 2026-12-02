from collections import Counter

import streamlit as st

st.set_page_config(page_title="SkillSync AI", page_icon="🎯", layout="wide")

import api_client as api
import ui_kit as ui
from settings import label

ui.inject_css()
profile = ui.render_sidebar()
ui.page_header("Dashboard", "Your AI-powered job search workspace")

# ---------------------------------------------------------------- load data
jobs: list[dict] = []
try:
    jobs = api.list_jobs(limit=100)
except api.ApiError as exc:
    ui.show_error("Could not load jobs", exc)

saved: list[dict] = []
if profile:
    try:
        saved = api.list_saved(profile["id"])
    except api.ApiError as exc:
        ui.show_error("Could not load saved jobs", exc)

# ---------------------------------------------------------------- no profile yet
if profile is None:
    with st.container(border=True):
        st.markdown("### Welcome to SkillSync AI")
        st.write(
            "Create a profile with your skills and preferences. SkillSync then finds "
            "matching jobs, shows which skills you have and which you are missing, "
            "and explains each match."
        )
        st.page_link("pages/1_Profile.py", label="Create your profile", icon="👤")
    st.stop()

# ---------------------------------------------------------------- profile readiness
checks = [
    ("Add a headline", bool(profile.get("headline"))),
    ("Write a short bio", bool(profile.get("bio"))),
    ("List at least 3 skills", len(profile.get("skills", [])) >= 3),
    (
        "Set work mode or job type preferences",
        bool(profile.get("preferred_work_modes") or profile.get("preferred_job_types")),
    ),
    ("Save your first job", len(saved) > 0),
]
done = sum(1 for _, ok in checks if ok)
completeness = round(100 * done / len(checks))

# ---------------------------------------------------------------- metrics
m1, m2, m3, m4 = st.columns(4)
m1.metric("Jobs available", f"{len(jobs)}{'+' if len(jobs) >= 100 else ''}")
m2.metric("Saved jobs", len(saved))
m3.metric("Your skills", len(profile.get("skills", [])))
m4.metric("Profile completeness", f"{completeness}%")

st.write("")
left, right = st.columns(2)

# ---------------------------------------------------------------- left: next steps + quick links
with left:
    with st.container(border=True):
        st.markdown(f"**Welcome back, {profile['full_name'].split()[0]}**")
        st.markdown(
            ui.label_html("Next steps")
            + "".join(
                f'<div class="ss-body">{"✅" if ok else "⬜"}&nbsp; {ui.esc(text)}</div>'
                for text, ok in checks
            ),
            unsafe_allow_html=True,
        )
        st.write("")
        st.page_link("pages/3_Job_Search.py", label="Search jobs", icon="🔍")
        st.page_link("pages/4_AI_Assistant.py", label="Ask the AI assistant", icon="💬")
        st.page_link("pages/2_Skills_and_Preferences.py", label="Edit skills and preferences", icon="🛠️")

    with st.container(border=True):
        st.markdown("**Recently saved**")
        if not saved:
            st.caption("Nothing saved yet.")
        for item in list(reversed(saved))[:3]:
            st.markdown(
                f'<div class="ss-body"><b>{ui.esc(item["title"])}</b> '
                f'<span class="ss-muted">· {ui.esc(item["company"])} · {ui.esc(item["location"])}</span></div>',
                unsafe_allow_html=True,
            )
        if saved:
            st.page_link("pages/5_Saved_Jobs.py", label="View all saved jobs", icon="⭐")

# ---------------------------------------------------------------- right: skills in demand
with right:
    with st.container(border=True):
        st.markdown("**Most requested skills**")
        st.caption("Across all jobs in the database. Green means it is in your profile.")
        counts = Counter(skill for job in jobs for skill in job.get("required_skills", []))
        have = {s.lower() for s in profile.get("skills", [])}
        top = counts.most_common(8)
        if not top:
            st.caption("No job data yet.")
        peak = top[0][1] if top else 1
        for skill, count in top:
            pct = round(100 * count / peak)
            color = "#16A34A" if skill.lower() in have else "#6366F1"
            st.markdown(
                f'<div class="ss-row"><span>{ui.esc(skill)}</span><span class="ss-muted">{count} jobs</span></div>'
                f'<div class="ss-bar"><div style="width:{pct}%;background:{color}"></div></div>',
                unsafe_allow_html=True,
            )

# ---------------------------------------------------------------- system status
with st.expander("System status"):
    try:
        api.health()
        st.markdown(f"**Backend:** online at `{api.API_BASE_URL}`")
    except api.ApiError as exc:
        st.markdown(f"**Backend:** problem, {exc.message}")
    try:
        rag = api.rag_status()
        key = "configured" if rag.get("groq_key_configured") else "NOT configured"
        st.markdown(f"**Groq key:** {key} · **Model:** `{rag.get('model')}`")
        st.caption(
            "\"Configured\" only means a key was found in `.env`. A real AI request is the "
            "only proof it works. Search results are labelled AI or Template accordingly."
        )
    except api.ApiError as exc:
        st.markdown(f"**AI status:** unavailable, {exc.message}")