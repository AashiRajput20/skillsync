"""Pre-commit safety check. Run from anywhere:
    python backend\\scripts\\security_check.py
Prints file names and line numbers only. It never prints the text it matched or your key.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLACEHOLDER = "your_groq_api_key_here"

PATTERNS = {
    "Groq-style key": re.compile(r"gsk_(?!x+\b)[A-Za-z0-9]{20,}"),
    "Hugging Face token": re.compile(r"hf_[A-Za-z0-9]{30,}"),
    "OpenAI-style key": re.compile(r"sk-[A-Za-z0-9]{30,}"),
}
SKIP_SUFFIXES = {".db", ".png", ".jpg", ".jpeg", ".gif", ".ico", ".npy", ".pyc", ".safetensors"}


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def own_key() -> str:
    env = ROOT / ".env"
    if not env.exists():
        return ""
    for line in env.read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.strip().startswith("GROQ_API_KEY="):
            value = line.split("=", 1)[1].strip().strip("\"'")
            if len(value) >= 12 and value != PLACEHOLDER:
                return value
    return ""


def main() -> None:
    listing = git("ls-files", "--cached", "--others", "--exclude-standard")
    if listing.returncode != 0:
        print("Could not run git here. Is this folder a Git repository?")
        sys.exit(2)

    files = [f for f in listing.stdout.splitlines() if f]
    problems: list[str] = []
    print(f"Checking the {len(files)} files Git would commit...")

    if ".env" in files:
        problems.append(".env would be committed")
    if git("check-ignore", "-q", ".env").returncode != 0:
        problems.append(".env is NOT ignored by .gitignore")
    problems += [f"{f}: database file would be committed" for f in files if f.endswith(".db")]

    example = ROOT / ".env.example"
    if ".env.example" not in files:
        problems.append(".env.example is missing or ignored")
    elif example.exists():
        for line in example.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.startswith("GROQ_API_KEY=") and line.split("=", 1)[1].strip() != PLACEHOLDER:
                problems.append(".env.example GROQ_API_KEY is not the placeholder")

    secret = own_key()
    for name in files:
        path = ROOT / name
        if path.suffix.lower() in SKIP_SUFFIXES or not path.is_file() or path.stat().st_size > 2_000_000:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if secret and secret in text:
            problems.append(f"{name}: contains your real GROQ_API_KEY")
        for number, line in enumerate(text.splitlines(), start=1):
            for label, pattern in PATTERNS.items():
                if pattern.search(line):
                    problems.append(f"{name}:{number}: looks like a {label}")

    if problems:
        print("\nPROBLEMS FOUND:")
        for item in problems:
            print("  -", item)
        sys.exit(1)
    print("OK: no secrets, databases or unignored .env found.")


if __name__ == "__main__":
    main()