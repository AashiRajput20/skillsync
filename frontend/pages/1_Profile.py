import re

import streamlit as st

st.set_page_config(page_title="Profile · SkillSync AI", page_icon="👤", layout="wide")

import api_client as api
import ui_kit as ui
from settings import EXPERIENCE_LEVELS, JOB_TYPES, WORK_MODES, label

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

ui.inject_css()
profile = ui.render_sidebar()
ui.page_header("Profile", "Who you are and what you are looking for")


def create_profile_form() -> None:
    with st.form("create_profile_form"):
        c1, c2 = st.columns(2)
        full_name = c1.text_input("Full name *", max_chars=120)
        email = c2.text_input("Email *", max_chars=255)
        headline = st.text_input(
            "Headline", max_chars=200, placeholder="e.g. Python developer interested in backend and AI"
        )
        bio = st.text_area("About you", height=100)
        c3, c4 = st.columns(2)
        level = c3.selectbox("Experience level", EXPERIENCE_LEVELS, index=1, format_func=label)
        years = c4.number_input("Years of experience", min_value=0, max_value=60, value=0, step=1)
        skills = st.text_input("Skills (comma-separated)", placeholder="Python, SQL, Git")
        st.markdown("**Preferences** (you can change these later)")
        c5, c6 = st.columns(2)
        modes = c5.multiselect("Work modes", WORK_MODES, format_func=label)
        types = c6.multiselect("Job types", JOB_TYPES, format_func=label)
        locations = st.text_input("Preferred locations (comma-separated)", placeholder="Surat, Remote")
        submitted = st.form_submit_button("Create profile", type="primary")

    if not submitted:
        return

    errors = []
    if len(full_name.strip()) < 2:
        errors.append("Enter your full name (at least 2 characters).")
    if not EMAIL_RE.match(email.strip()):
        errors.append("Enter a valid email address.")
    if errors:
        for message in errors:
            st.error(message)
        return

    payload = {
        "full_name": full_name.strip(),
        "email": email.strip(),
        "headline": headline.strip() or None,
        "bio": bio.strip() or None,
        "experience_level": level,
        "years_of_experience": int(years),
        "skills": ui.split_csv(skills),
        "preferred_locations": ui.split_csv(locations),
        "preferred_work_modes": modes,
        "preferred_job_types": types,
    }
    with st.spinner("Creating profile..."):
        try:
            created = api.create_profile(payload)
        except api.ApiError as exc:
            ui.show_error("Could not create the profile", exc)
            return
    st.session_state["profile_id"] = created["id"]
    ui.flash("success", f"Profile created for {created['full_name']}. Try a job search next.")
    st.rerun()


def show_profile(p: dict) -> None:
    with st.container(border=True):
        st.markdown(
            f'<p class="ss-title">{ui.esc(p["full_name"])}</p>'
            f'<div class="ss-muted">{ui.esc(p["email"])}</div>',
            unsafe_allow_html=True,
        )
        if p.get("headline"):
            st.markdown(f'<div class="ss-body" style="margin-top:6px">{ui.esc(p["headline"])}</div>', unsafe_allow_html=True)
        m1, m2, m3 = st.columns(3)
        m1.metric("Experience level", label(p["experience_level"]))
        m2.metric("Years of experience", p["years_of_experience"])
        m3.metric("Skills", len(p["skills"]))
        if p.get("bio"):
            st.markdown(ui.label_html("About"), unsafe_allow_html=True)
            st.markdown(f'<div class="ss-body">{ui.esc(p["bio"])}</div>', unsafe_allow_html=True)
        st.markdown(ui.label_html("Skills") + ui.chips(p["skills"], "green"), unsafe_allow_html=True)
        st.markdown(
            ui.label_html("Preferred work modes")
            + ui.chips([label(x) for x in p["preferred_work_modes"]], "indigo")
            + ui.label_html("Preferred job types")
            + ui.chips([label(x) for x in p["preferred_job_types"]], "indigo")
            + ui.label_html("Preferred locations")
            + ui.chips(p["preferred_locations"], "gray"),
            unsafe_allow_html=True,
        )
        st.caption(f"Profile #{p['id']} · created {ui.fmt_date(p['created_at'])}")


if profile is None:
    st.markdown("### Create your profile")
    st.caption("Fields marked * are required.")
    create_profile_form()
else:
    tab_view, tab_new = st.tabs(["Current profile", "Create another profile"])
    with tab_view:
        show_profile(profile)
        st.caption(
            "Update skills and preferences on the Skills and Preferences page. "
            "Name, email and bio cannot be edited yet because the backend has no endpoint for that."
        )
        st.page_link("pages/2_Skills_and_Preferences.py", label="Edit skills and preferences", icon="🛠️")
    with tab_new:
        create_profile_form()