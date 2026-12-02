from collections import Counter

import streamlit as st

st.set_page_config(page_title="Skills · SkillSync AI", page_icon="🛠️", layout="wide")

import api_client as api
import ui_kit as ui
from settings import EXPERIENCE_LEVELS, JOB_TYPES, WORK_MODES, label

ui.inject_css()
profile = ui.render_sidebar()
ui.page_header("Skills and Preferences", "Keep these accurate: matching and explanations depend on them")
ui.require_profile(profile)
pid = profile["id"]

# Skill vocabulary from the job database, so you can pick instead of typing.
vocab_counts: Counter = Counter()
try:
    for job in api.list_jobs(limit=100):
        vocab_counts.update(job.get("required_skills", []))
except api.ApiError as exc:
    ui.show_error("Could not load the skill list from jobs", exc)

current = list(profile.get("skills", []))
options = sorted(set(vocab_counts) | set(current), key=str.lower)

tab_skills, tab_prefs = st.tabs(["Skills", "Preferences"])

# ------------------------------------------------------------------ skills
with tab_skills:
    st.markdown(ui.label_html("Current skills") + ui.chips(current, "green"), unsafe_allow_html=True)

    have = {s.lower() for s in current}
    suggestions = [s for s, _ in vocab_counts.most_common(30) if s.lower() not in have][:8]
    if suggestions:
        st.markdown(
            ui.label_html("In demand and not in your profile") + ui.chips(suggestions, "amber"),
            unsafe_allow_html=True,
        )

    version = st.session_state.get("skills_ver", 0)
    with st.container(border=True):
        with st.form("skills_form"):
            selected = st.multiselect(
                "Skills",
                options=options,
                default=current,
                key=f"skills_sel_{pid}_{version}",
                help="Saving replaces your whole skills list with what is selected here plus anything typed below.",
            )
            custom = st.text_input(
                "Add other skills (comma-separated)",
                key=f"skills_custom_{pid}_{version}",
                placeholder="e.g. LangChain, Streamlit",
            )
            submitted = st.form_submit_button("Save skills", type="primary")

    if submitted:
        new_skills = selected + ui.split_csv(custom)
        with st.spinner("Saving skills..."):
            try:
                updated = api.update_skills(pid, new_skills)
            except api.ApiError as exc:
                ui.show_error("Could not save skills", exc)
            else:
                st.session_state["skills_ver"] = version + 1
                ui.flash("success", f"Skills saved ({len(updated['skills'])} total).")
                st.rerun()

# ------------------------------------------------------------------ preferences
with tab_prefs:
    with st.container(border=True):
        with st.form("prefs_form"):
            c1, c2 = st.columns(2)
            modes = c1.multiselect(
                "Preferred work modes",
                WORK_MODES,
                default=[m for m in profile["preferred_work_modes"] if m in WORK_MODES],
                format_func=label,
            )
            types = c2.multiselect(
                "Preferred job types",
                JOB_TYPES,
                default=[t for t in profile["preferred_job_types"] if t in JOB_TYPES],
                format_func=label,
            )
            level_index = (
                EXPERIENCE_LEVELS.index(profile["experience_level"])
                if profile["experience_level"] in EXPERIENCE_LEVELS
                else 1
            )
            level = st.selectbox("Experience level", EXPERIENCE_LEVELS, index=level_index, format_func=label)
            locations = st.text_input(
                "Preferred locations (comma-separated)",
                value=", ".join(profile["preferred_locations"]),
            )
            submitted_prefs = st.form_submit_button("Save preferences", type="primary")

    if submitted_prefs:
        payload = {
            "preferred_work_modes": modes,
            "preferred_job_types": types,
            "preferred_locations": ui.split_csv(locations),
            "experience_level": level,
        }
        with st.spinner("Saving preferences..."):
            try:
                api.update_preferences(pid, payload)
            except api.ApiError as exc:
                ui.show_error("Could not save preferences", exc)
            else:
                ui.flash("success", "Preferences saved.")
                st.rerun()