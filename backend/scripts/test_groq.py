"""Diagnose Groq problems. Run from the backend folder:
    python -m scripts.test_groq
Never prints your key.
"""
from groq import Groq

from app.core.groq_config import GROQ_API_KEY, GROQ_MODEL, GROQ_TIMEOUT_SECONDS
from app.core.redact import redact

PING_TOOL = {
    "type": "function",
    "function": {
        "name": "ping",
        "description": "Returns pong.",
        "parameters": {"type": "object", "properties": {}},
    },
}
PROMPT = 'Reply with the JSON {"ok": true}. If a tool named ping exists, call it.'


def main() -> None:
    print("Key loaded:           ", bool(GROQ_API_KEY))
    print("Key length:           ", len(GROQ_API_KEY))
    print("Quotes/spaces in key: ", any(c in GROQ_API_KEY for c in " \t\r\n\"'"))
    print("Model setting:        ", repr(GROQ_MODEL))
    if not GROQ_API_KEY:
        print("\nNo key loaded. Fix .env first.")
        return

    client = Groq(api_key=GROQ_API_KEY, timeout=GROQ_TIMEOUT_SECONDS)

    print("\n--- 1) Models available to your key ---")
    try:
        ids = sorted(m.id for m in client.models.list().data)
    except Exception as exc:
        print(f"{label}: FAILED -> {type(exc).__name__}: {redact(str(exc))}")
        return
    print("\n".join(ids))
    print("\nYour model is in the list:", GROQ_MODEL in ids)

    print("\n--- 2) Test calls with your model ---")
    tests = [
        ("plain", {}),
        ("json mode", {"response_format": {"type": "json_object"}}),
        ("tool calling", {"tools": [PING_TOOL], "tool_choice": "auto"}),
    ]
    for label, extra in tests:
        try:
            client.chat.completions.create(
                model=GROQ_MODEL,
                messages=[{"role": "user", "content": PROMPT}],
                max_tokens=400,
                **extra,
            )
            print(f"{label}: OK")
        except Exception as exc:
            print(f"{label}: FAILED -> {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    main()