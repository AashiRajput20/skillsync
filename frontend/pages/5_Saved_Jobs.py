import streamlit as st

st.set_page_config(page_title="Saved Jobs · SkillSync AI", page_icon="⭐", layout="wide")

import api_client as api
import ui_kit as ui
from settings import label

ui.inject_css()
profile = ui.render_sidebar()
ui.page_header("Saved Jobs", "Jobs you saved from search or through the assistant")
ui.require_profile(profile)
pid = profile["id"]

try:
    saved = api.list_saved(pid)
except api.ApiError as exc:
    ui.show_error("Could not load saved jobs", exc)
    st.stop()

if not saved:
    with st.container(border=True):
        st.markdown("**No saved jobs yet.**")
        st.caption("Save jobs from search results or ask the assistant to save them for you.")
        st.page_link("pages/3_Job_Search.py", label="Search jobs", icon="🔍")
        st.page_link("pages/4_AI_Assistant.py", label="Ask the AI Assistant", icon="💬")
    st.stop()

st.markdown(f"**{len(saved)} saved job{'s' if len(saved) != 1 else ''}**")

for item in saved:
    jid = item["job_id"]
    show_key = f"show_details_{pid}_{jid}"
    with st.container(border=True):
        left, right = st.columns([4, 1])
        with left:
            st.markdown(
                f'<p class="ss-title">{ui.esc(item["title"])}</p>'
                f'<div class="ss-muted">{ui.esc(item["company"])} · {ui.esc(item["location"])}</div>'
                + ui.chips(
                    [label(item["work_mode"]), f'{label(item["experience_level"])} level', label(item["job_type"])],
                    "indigo",
                )
                + f'<div class="ss-muted">Saved on {ui.esc(ui.fmt_date(item["saved_at"]))} · job #{jid}</div>',
                unsafe_allow_html=True,
            )
        with right:
            if st.button("Hide details" if st.session_state.get(show_key) else "Details", key=f"detail_btn_{pid}_{jid}"):
                st.session_state[show_key] = not st.session_state.get(show_key, False)
                st.rerun()
            if st.button("Remove", key=f"remove_{pid}_{jid}"):
                try:
                    api.unsave_job(pid, jid)
                except api.ApiError as exc:
                    ui.show_error("Could not remove the job", exc)
                else:
                    ui.flash("success", f"Removed job #{jid} ({item['title']}) from your saved list.")
                    st.rerun()

        if st.session_state.get(show_key):
            try:
                job = api.get_job(jid)
            except api.ApiError as exc:
                ui.show_error("Could not load job details", exc)
            else:
                st.markdown(
                    ui.label_html("Description")
                    + f'<div class="ss-body">{ui.esc(job["description"])}</div>'
                    + ui.label_html("Required skills")
                    + ui.chips(job["required_skills"], "gray"),
                    unsafe_allow_html=True,
                )