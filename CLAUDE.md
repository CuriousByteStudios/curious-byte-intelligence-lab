# Curious Byte Intelligence Lab — working rules

Public repo. Two parts that must stay independent:
- `research/` runs locally with `OPENAI_API_KEY` (env var only: never print, log, commit or deploy it).
- `public/` is a static site that must work forever without any API key. No AI SDK, no fetch to any origin but
  itself (enforced by CSP `connect-src 'self'` in index.html + render.yaml), no backend, no accounts, no persistence.

Integrity (non-negotiable):
- Never fabricate or "fix" AI responses. Missing results are exported as `not_evaluated` and shown as **Not Evaluated**.
- Datasets in `datasets/` are frozen (hash in MANIFEST.json) before evaluation; don't regenerate after results exist.
- Don't retry a wrong answer. Only infrastructure failures are retried (max 2), and billing errors stop the run.
- Fixture data (`--fixture`) lives only in `tests/fixtures/`, is labelled FIXTURE, and must never reach `public/`.
- Budget: target < $5, hard cap $10 (`research/budget_manager.py`). Re-verify prices before changing models.
- Disclose the exact tested model and date. It's the API model, not "the ChatGPT app".

Before committing: `python3 -m unittest tests.test_research`, `env -u OPENAI_API_KEY python3 -m unittest tests.test_site`,
`python3 tests/secret_scan.py`. No force-push.

Video production reuses `../curious-byte/` (tooling/build.py, Byte & Logic sprites/voices, channel rules in
`../instructions/YT_Instructions.md`). Every on-screen number must trace to `public/data/*.json`.
