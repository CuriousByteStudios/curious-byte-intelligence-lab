"""Pre-commit secret scan for this PUBLIC repository (stdlib only; gitleaks is not installed here).

Scans every file git would commit (tracked + untracked-but-not-ignored). Fails on credential-shaped
strings, private-key blocks, .env files, private account emails, and on the *value* of OPENAI_API_KEY if it
happens to be set in the environment (the value itself is never printed).

    python3 tests/secret_scan.py
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATTERNS = {
    "openai-key": r"sk-(proj-|svcacct-)?[A-Za-z0-9_\-]{20,}",
    "anthropic-key": r"sk-ant-[A-Za-z0-9_\-]{20,}",
    "github-token": r"gh[pousr]_[A-Za-z0-9]{30,}",
    "aws-key": r"AKIA[0-9A-Z]{16}",
    "google-api-key": r"AIza[0-9A-Za-z_\-]{35}",
    "slack-token": r"xox[baprs]-[A-Za-z0-9-]{10,}",
    "private-key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "bearer": r"Bearer\s+[A-Za-z0-9._\-]{24,}",
    "key-assignment": r"OPENAI_API_KEY\s*[=:]\s*['\"]?[A-Za-z0-9_\-]{12,}",
    "gmail-address": r"[A-Za-z0-9._%+-]+@gmail\.com",   # account emails are private operational info
}
ALLOW_FILES = {"tests/secret_scan.py", "tests/test_research.py", "research/export_results.py"}  # contain patterns, not secrets


def files():
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=ROOT,
                         capture_output=True, text=True, check=True).stdout.split("\n")
    return [f for f in out if f]


def main():
    key = os.environ.get("OPENAI_API_KEY", "")
    problems = []
    for f in files():
        if f in ALLOW_FILES:
            continue
        base = os.path.basename(f)
        if base == ".env" or base.startswith(".env.") or base.endswith((".pem", ".key")):
            problems.append((f, "forbidden file type"))
            continue
        path = os.path.join(ROOT, f)
        try:
            if os.path.getsize(path) > 5_000_000:
                continue
            txt = open(path, encoding="utf-8", errors="ignore").read()
        except (OSError, IsADirectoryError):
            continue
        for name, pat in PATTERNS.items():
            if re.search(pat, txt):
                problems.append((f, name))
        if key and len(key) > 10 and key in txt:
            problems.append((f, "THE CONFIGURED OPENAI_API_KEY VALUE"))
    n = len(files())
    if problems:
        for f, what in problems:
            print(f"SECRET SCAN FAIL  {f}: {what}")
        sys.exit(1)
    print(f"secret scan: {n} committable files clean")


if __name__ == "__main__":
    main()
