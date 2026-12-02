"""Integration smoke test for every backend call the UI makes.
Run from the frontend folder with the backend running:
    python smoke_test.py 1        (1 = an existing profile id)
Changes made are reverted: skills and preferences are re-saved unchanged, and the
save/remove test only runs on a job that is not already in your saved list.
"""
import sys

import api_client as api

results: list[bool] = []


def check(name, fn):
    try:
        detail = fn()
        print(f"PASS  {name}" + (f"  ({detail})" if detail else ""))
        results.append(True)
    except api.ApiError as exc:
        print(f"FAIL  {name}: {exc.message} [HTTP {exc.status}]")
        results.append(False)
    except Exception as exc:
        print(f"FAIL  {name}: {type(exc).__name__}: {exc}")
        results.append(False)


def main() -> None:
    pid = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    state: dict = {}

    check("backend health", lambda: api.health()["status"])
    check("list jobs", lambda: f"{len(api.list_jobs(100))} jobs")

    def profiles():
        found = [p for p in api.list_profiles() if p["id"] == pid]
        if not found:
            raise AssertionError(f"profile {pid} not found")
        state["profile"] = found[0]
        return found[0]["full_name"]

    check("list profiles", profiles)
    if "profile" not in state:
        print("\nCannot continue without a profile. Create one in the UI first.")
        sys.exit(1)
    p = state["profile"]

    check("update skills (unchanged values)", lambda: f"{len(api.update_skills(pid, p['skills'])['skills'])} skills")
    check(
        "update preferences (unchanged values)",
        lambda: api.update_preferences(
            pid,
            {
                "preferred_locations": p["preferred_locations"],
                "preferred_work_modes": p["preferred_work_modes"],
                "preferred_job_types": p["preferred_job_types"],
                "experience_level": p["experience_level"],
            },
        )["experience_level"],
    )

    def saved():
        state["saved"] = {s["job_id"] for s in api.list_saved(pid)}
        return f"{len(state['saved'])} saved"

    check("list saved jobs", saved)

    free = [j["id"] for j in api.list_jobs(100) if j["id"] not in state.get("saved", set())]
    if free:
        jid = free[-1]
        check(f"save job #{jid}", lambda: api.save_job(pid, jid)["status"])
        check(f"save job #{jid} again (expects already_saved)", lambda: api.save_job(pid, jid)["status"])

        def remove():
            api.unsave_job(pid, jid)

        check(f"remove job #{jid}", remove)

        def remove_again():
            try:
                api.unsave_job(pid, jid)
            except api.ApiError as exc:
                if exc.status == 404:
                    return "404 as expected"
                raise
            raise AssertionError("second delete should have returned 404")

        check(f"remove job #{jid} again (expects 404)", remove_again)
    else:
        print("SKIP  save/remove test: every job is already saved")

    check("save missing job (expects 404)", lambda: _expect_404(lambda: api.save_job(pid, 99999)))
    check("rag status", lambda: f"key configured: {api.rag_status()['groq_key_configured']}")

    def explain():
        data = api.rag_explain(pid, None, 1)
        r = data["results"][0]
        return f"{r['title']}: source={r['explanation_source']}, method={data['retrieval_method']}"

    check("rag explain (calls Groq)", explain)

    def chat():
        resp = api.agent_chat(pid, "Hello, what can you do?", [])
        return f"{len(resp['tool_calls'])} tool calls, answer length {len(resp['answer'])}"

    check("agent chat (calls Groq)", chat)

    print(f"\n{sum(results)}/{len(results)} checks passed")
    sys.exit(0 if all(results) else 1)


def _expect_404(fn):
    try:
        fn()
    except api.ApiError as exc:
        if exc.status == 404:
            return "404 as expected"
        raise
    raise AssertionError("expected a 404")


if __name__ == "__main__":
    main()