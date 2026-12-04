# Project status — 2026-12-04

## ✅ Evaluation complete (2026-12-04)
Credit was added. Pilot (4 tasks, $0.015), then the full run. **All 43 tasks evaluated, total $0.31 for 75 requests.**
Scores: Memorization 9/10 · Bytish 10/10 · Patterns 10/10 · Confidence 10/10 · Maze 3/3 (0 invalid moves).
Every response was read in an audit; there were no grade overrides (`datasets/confidence_audit.json`).

## ✅ Resolved: GitHub access
Pushed to `main` as CuriousByteStudios on 2026-12-04. Render deployment is the next step (see README → Deploy).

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
- Main episode MP4, 3 Shorts, subtitle files, chapters: the narration has to describe real findings.
- YouTube description, pinned comment, Instagram captions, Blogger/Medium/DEV articles: these depend on the findings (`promotion/README.md`).
- Render deployment and the live check after deployment are still pending.

## Cost report
| Item | Value |
|---|---|
| Model (default) | `chat-latest` ($5 in / $0.50 cached / $30 out per 1M tokens; supports only reasoning effort "medium", so it's left unset) |
| Pricing source | developers.openai.com/api/docs/pricing, verified 2026-12-04 |
| Requests billed | 75 (1 credit probe + 41 single tasks + 33 maze turns); 7 earlier attempts were rejected for no credit and not billed |
| Spent | **$0.3129** (`results/cost_report.json`), far below the $5 target; no reasoning tokens were used |

## Known limitations
See README → Limitations. Also: regex grading in the Confidence Trap needs the documented manual audit after the run,
and the maze's run 2 exploration is tight within 25 actions by design (optimal 13).
