import json

import streamlit as st

st.set_page_config(page_title="AI Assistant · SkillSync AI", page_icon="💬", layout="wide")

import api_client as api
import ui_kit as ui

EXAMPLES = {
    "Find and save remote internships": "I am a Python developer looking for remote internships. Find suitable jobs and save the best two.",
    "Show my saved jobs": "Show me my saved jobs.",
    "Remember my preferences": "Remember that I prefer remote work and full-time roles.",
}

ui.inject_css()
profile = ui.render_sidebar()
ui.page_header(
    "AI Assistant",
    "Ask in plain English. The agent searches, saves jobs and stores preferences using real tools.",
)
ui.require_profile(profile)
pid = profile["id"]

# Chat belongs to one profile: switching profile starts a fresh conversation.
if st.session_state.get("chat_profile_id") != pid:
    st.session_state["chat_profile_id"] = pid
    st.session_state["chat_messages"] = []
messages: list[dict] = st.session_state["chat_messages"]


def build_history(msgs: list[dict]) -> list[dict]:
    hist = [
        {"role": m["role"], "content": m["content"][:2000]}
        for m in msgs
        if not m.get("error") and m["content"].strip()
    ]
    return hist[-10:]  # the backend accepts at most 10 turns


def render_message(msg: dict) -> None:
    with st.chat_message(msg["role"]):
        if msg.get("error"):
            st.error(msg["content"])
            return
        st.markdown(msg["content"])
        if msg["role"] != "assistant":
            return
        if msg.get("verified_actions"):
            st.success(
                "**Completed and verified by the server:**\n"
                + "\n".join(f"- {a}" for a in msg["verified_actions"])
            )
        for warning in msg.get("warnings", []):
            st.warning(warning)
        calls = msg.get("tool_calls", [])
        if calls:
            with st.expander(f"Tool calls ({len(calls)})"):
                for c in calls:
                    st.markdown(f"{'✅' if c['ok'] else '❌'} `{c['tool']}`: {c['summary']}")
                    st.code(json.dumps(c["arguments"], ensure_ascii=False), language="json")


typed = st.chat_input("Message the assistant...", max_chars=1000)
prompt = typed or st.session_state.pop("pending_prompt", None)

top_left, top_right = st.columns([5, 1])
top_left.caption(
    "Actions are only reported as done when the matching tool call succeeded. "
    "Open \"Tool calls\" under any answer to see exactly what ran."
)
if messages and top_right.button("Clear chat"):
    st.session_state["chat_messages"] = []
    st.rerun()

if not messages and not prompt:
    st.markdown("**Try one of these:**")
    cols = st.columns(len(EXAMPLES))
    for col, (name, text) in zip(cols, EXAMPLES.items()):
        if col.button(name, key=f"ex_{name}"):
            st.session_state["pending_prompt"] = text
            st.rerun()

for msg in messages:
    render_message(msg)

if prompt:
    user_msg = {"role": "user", "content": prompt}
    render_message(user_msg)
    with st.chat_message("assistant"):
        with st.spinner("The agent is working. It may call several tools..."):
            try:
                resp = api.agent_chat(pid, prompt, build_history(messages))
                assistant_msg = {
                    "role": "assistant",
                    "content": resp["answer"],
                    "tool_calls": resp["tool_calls"],
                    "verified_actions": resp["verified_actions"],
                    "warnings": resp["warnings"],
                }
            except api.ApiError as exc:
                assistant_msg = {"role": "assistant", "content": exc.message, "error": True}
    messages.append(user_msg)
    messages.append(assistant_msg)
    st.rerun()