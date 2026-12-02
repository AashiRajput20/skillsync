import streamlit as st

st.set_page_config(page_title="Job Search · SkillSync AI", page_icon="🔍", layout="wide")

import api_client as api
import ui_kit as ui
from settings import label

ui.inject_css()
profile = ui.render_sidebar()
ui.page_header("Job Search", "Describe what you want. Each result is explained against your profile.")
ui.require_profile(profile)
pid = profile["id"]


def render_card(result: dict, saved_ids: set[int]) -> None:
    jid = result["job_id"]
    with st.container(border=True):
        left, right = st.columns([3, 1])
        with left:
            st.markdown(
                f'<p class="ss-title">{ui.esc(result["title"])}</p>'
                f'<div class="ss-muted">{ui.esc(result["company"])} · {ui.esc(result["location"])}</div>'
                + ui.chips([label(result["work_mode"]), f'{label(result["experience_level"])} level'], "indigo"),
                unsafe_allow_html=True,
            )
        with right:
            st.markdown(
                ui.score_block(result["skill_coverage_percent"], result["retrieval_score"]),
                unsafe_allow_html=True,
            )

        c1, c2 = st.columns(2)
        with c1:
            st.markdown(
                ui.label_html("Matching skills") + ui.chips(result["matching_skills"], "green"),
                unsafe_allow_html=True,
            )
        with c2:
            st.markdown(
                ui.label_html("Missing skills") + ui.chips(result["missing_skills"], "amber"),
                unsafe_allow_html=True,
            )

        is_ai = result["explanation_source"] == "llm"
        badge = ui.chips(["AI explanation" if is_ai else "Template explanation"], "indigo" if is_ai else "gray")
        st.markdown(
            ui.label_html("Why this job")
            + f'<div class="ss-body">{ui.esc(result["explanation"])}</div>'
            + f"<div>{badge}</div>",
            unsafe_allow_html=True,
        )
        if not is_ai and result.get("fallback_reason"):
            st.caption(f"AI unavailable for this result: {result['fallback_reason']}")

        if result["improvement_tips"]:
            with st.expander("How to close the gaps"):
                for tip in result["improvement_tips"]:
                    st.markdown(f"**{tip['skill']}**: {tip['tip']}")

        if jid in saved_ids:
            st.button("Saved ✓", key=f"saved_{pid}_{jid}", disabled=True)
        elif st.button("Save job", key=f"save_{pid}_{jid}", type="primary"):
            try:
                out = api.save_job(pid, jid)
            except api.ApiError as exc:
                ui.show_error("Could not save the job", exc)
            else:
                note = "was already in your saved list" if out.get("status") == "already_saved" else "saved"
                ui.flash("success", f"Job #{jid} ({result['title']}) {note}.")
                st.rerun()


# ------------------------------------------------------------------ search form
with st.form("search_form"):
    query = st.text_input(
        "What are you looking for?",
        max_chars=500,
        placeholder="e.g. backend role using Python and FastAPI. Leave empty to search from my profile.",
    )
    c1, c2 = st.columns([3, 1])
    top_k = c1.slider("Number of results", min_value=1, max_value=5, value=3)
    submitted = c2.form_submit_button("Search", type="primary")

st.caption(
    "Constraints such as \"remote internships only\" are better handled by the "
    "AI Assistant, which can filter. This search ranks by the text you type."
)
st.page_link("pages/4_AI_Assistant.py", label="Ask the AI Assistant instead", icon="💬")

if submitted:
    with st.spinner("Finding jobs and writing explanations. This can take 10 to 40 seconds..."):
        try:
            data = api.rag_explain(pid, query.strip() or None, top_k)
        except api.ApiError as exc:
            st.session_state.pop("search", None)
            ui.show_error("Search failed", exc)
        else:
            st.session_state["search"] = {"profile_id": pid, "data": data}

search = st.session_state.get("search")
if search and search["profile_id"] == pid:
    data = search["data"]
    results = data["results"]

    st.divider()
    st.markdown(f"### {len(results)} recommended job{'s' if len(results) != 1 else ''}")
    st.caption(f"Query used: {data['query_used']}")
    st.caption(f"Retrieval: {data['retrieval_method']} · Model: {data['llm_model']}")

    if "lexical" in data["retrieval_method"]:
       st.warning(
            "Semantic search was unavailable, so these results use keyword matching. "
            f"Details: {data['retrieval_method']}"
        )

    fallbacks = [r for r in results if r["explanation_source"] != "llm"]
    if fallbacks:
        reasons = sorted({r.get("fallback_reason") or "unknown" for r in fallbacks})
        st.warning(
            f"{len(fallbacks)} of {len(results)} explanations are template-based because the AI "
            f"service failed. Skill matching is still computed correctly.\n\n"
            + "\n".join(f"- {r}" for r in reasons)
        )

    saved_ids: set[int] = set()
    try:
        saved_ids = {s["job_id"] for s in api.list_saved(pid)}
    except api.ApiError as exc:
        st.caption(f"Could not check saved jobs: {exc.message}")

    if not results:
        st.info("No jobs matched. Try different words.")
    for result in results:
        render_card(result, saved_ids)