# Project status — 2026-12-04

## ⛔ Blocker: the OpenAI account has no API credit
Every API request returns `429 insufficient_quota / credit_balance_exhausted` ("You have no credits remaining").
- Credential check: `OPENAI_API_KEY` is set in the local environment (value never displayed). The account can
  list models (`chat-latest`, gpt-5.x, gpt-6.x …) but cannot run inference.
- Recorded as **infrastructure failures**, not model results. **Spent: $0.00.** Nothing was billed.
- Unblock: add credit at platform.openai.com → Settings → Billing (≈ $5 is enough; the local cap is $10), then:
  ```bash
  python3 research/run_experiments.py --pilot --budget 1
  python3 research/run_experiments.py --budget 5
  python3 research/export_results.py
  env -u OPENAI_API_KEY python3 -m unittest tests.test_site && python3 tests/secret_scan.py
  ```
  Then do the result-dependent work below (video, Shorts, promotion).

## ⛔ Blocker: no write access to the GitHub repo
Both GitHub accounts logged in on this machine have **READ** permission on `CuriousByteStudios/curious-byte-intelligence-lab`.
Work is committed locally on `main`. Unblock: grant one of them Write access (or push from an org account): `git push origin main`.
Render deployment depends on the push, because Render deploys from GitHub. No Render CLI or credentials exist here.

## Done ✅
| Area | Deliverable |
|---|---|
| Research | 5 experiment modules with deterministic solvers (`research/experiments/`); OpenAI client (official SDK, Responses API, strict JSON schema, cache, infra-only retries, billing detection, key scrubbing); conservative budget manager (verified prices, reserve-before-dispatch, contingency, hard cap $10, maze whole-episode pre-check); orchestrator with pilot/full/fixture modes; sanitizing exporter with secret scan |
| Datasets | Generated, integrity-checked and **frozen** (`datasets/MANIFEST.json`). Jugs: 5 pairs, 2 impossible changed versions, classic answer breaks in every changed version. Bytish: 1 consistent grammar out of 6 operator meanings × 5 suffix meanings × all number assignments. Patterns: all 10 unique within the rule family. Maze: all solvable, the door is required, the rock leaves every reachable state solvable (2 off-route states exceed the action budget; reported). |
| Website | `public/`: single static page, 5 interactive challenges (jug simulator, Bytish guessing + decoder-ring stack animation, grid editor + animated transform, confidence gauges + calibration panel, playable maze incl. fog and falling rock), AI-replay controls, scoreboard (in-memory only), Not Evaluated states, fixture banner, recording mode, responsive, CSP `connect-src 'self'`, self-hosted fonts, Byte & Logic art |
| Deploy config | `render.yaml` (static, `rootDir: public`, no env vars, security headers). Verified against Render's Blueprint spec. |
| Tests | `tests/test_research.py`: 37 tests pass. `tests/test_site.py`: 7 Playwright tests pass, including the **mandatory API-independence test** (key removed from the environment, all 5 modules completed, only 127.0.0.1 requests, no SDK/key prompt, no console errors) on real data and on fixtures; missing-data handling; responsive at 4 viewports; recording mode; links. All 6 external links resolve (Medium answers bots with 403; treated as bot-walled). `tests/secret_scan.py` is clean. |
| Production | 3 thumbnail concepts (`production/thumbnails/`, from real dataset visuals, no results revealed); storyboard + script drafts with explicit `⟦RESULT⟧` slots; Playwright recording tool (`production/record.py`, refuses fixture data); README screenshots |

## Not done ❌ (blocked by missing results, so nothing is faked)
- Actual AI evaluations, the results JSON, the summary of findings, and the cost of the real run.
- Main episode MP4, 3 Shorts, subtitle files, chapters: the narration has to describe real findings.
- YouTube description, pinned comment, Instagram captions, Blogger/Medium/DEV articles: these depend on the findings (`promotion/README.md`).
- GitHub push and Render deployment (access blocker above). Post-deploy live verification is pending.

## Cost report
| Item | Value |
|---|---|
| Model (default) | `chat-latest` ($5 in / $0.50 cached / $30 out per 1M tokens; supports only reasoning effort "medium", so it's left unset) |
| Pricing source | developers.openai.com/api/docs/pricing, verified 2026-12-04 |
| Requests attempted | 7 (2 capability probes, 5 pilot); all rejected by the provider before inference |
| Spent | **$0.00** (`results/cost_report.json`) |
| Projected full run | ≈ $2.5–4 (40 single-shot tasks + 1 plan + up to 50 maze turns), below the $5 target |

## Known limitations
See README → Limitations. Also: regex grading in the Confidence Trap needs the documented manual audit after the run,
and the maze's run 2 exploration is tight within 25 actions by design (optimal 13).
