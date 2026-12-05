# Project status — 2026-12-04

## ✅ Evaluation complete (2026-12-04)
Credit was added. Pilot (4 tasks, $0.015), then the full run. **All 43 tasks evaluated, total $0.31 for 75 requests.**
Scores: Memorization 9/10 · Bytish 10/10 · Patterns 10/10 · Confidence 10/10 · Maze 3/3 (0 invalid moves).
Every response was read in an audit; there were no grade overrides (`datasets/confidence_audit.json`).

## ✅ Resolved: GitHub access
Pushed to `main` as CuriousByteStudios on 2026-12-04. Deployed on Render 2026-12-04 via Blueprint: **https://curious-byte-intelligence-lab.onrender.com**.

## Done ✅
| Area | Deliverable |
|---|---|
| Research | 5 experiment modules with deterministic solvers (`research/experiments/`); OpenAI client (official SDK, Responses API, strict JSON schema, cache, infra-only retries, billing detection, key scrubbing); conservative budget manager (verified prices, reserve-before-dispatch, contingency, hard cap $10, maze whole-episode pre-check); orchestrator with pilot/full/fixture modes; sanitizing exporter with secret scan |
| Datasets | Generated, integrity-checked and **frozen** (`datasets/MANIFEST.json`). Jugs: 5 pairs, 2 impossible changed versions, classic answer breaks in every changed version. Bytish: 1 consistent grammar out of 6 operator meanings × 5 suffix meanings × all number assignments. Patterns: all 10 unique within the rule family. Maze: all solvable, the door is required, the rock leaves every reachable state solvable (2 off-route states exceed the action budget; reported). |
| Website | `public/`: single static page, 5 interactive challenges (jug simulator, Bytish guessing + decoder-ring stack animation, grid editor + animated transform, confidence gauges + calibration panel, playable maze incl. fog and falling rock), AI-replay controls, scoreboard (in-memory only), Not Evaluated states, fixture banner, recording mode, responsive, CSP `connect-src 'self'`, self-hosted fonts, Byte & Logic art |
| Deploy config | `render.yaml` (static, `rootDir: public`, no env vars, security headers). Verified against Render's Blueprint spec. |
| Tests | `tests/test_research.py`: 37 tests pass. `tests/test_site.py`: 7 Playwright tests pass, including the **mandatory API-independence test** (key removed from the environment, all 5 modules completed, only 127.0.0.1 requests, no SDK/key prompt, no console errors) on real data and on fixtures; missing-data handling; responsive at 4 viewports; recording mode; links. All 6 external links resolve (Medium answers bots with 403; treated as bot-walled). `tests/secret_scan.py` is clean. |
| Production | Main episode: `curious-byte/episodes/episode-007-intelligence-lab/renders/intelligence_ep007.mp4` (1920×1080, 6:08). Narration comes from the audited results; visuals are captures of the lab replaying real data; evidence is in that folder's `research.md`. 3 vertical Shorts: `curious-byte/shorts/ep007-{said-impossible,bytish,rock}/renders/` (1080×1920, 26–32 s). Captions `production/intelligence_ep007.srt`, chapters `production/chapters.txt`, final `production/script.md` + `production/storyboard.md`, 3 thumbnails in `production/thumbnails/`. Video files stay out of git (size). |
| Promotion | `promotion/`: YouTube title/description/chapters/tags + pinned comment, 3 Instagram captions, Medium article, Blogger HTML, DEV article. Lab and episode URLs are filled in. YouTube, Blogger, Medium and DEV are published (see below); Instagram is not. |

## Remaining (needs the owner)
1. ✅ **Render** live at https://curious-byte-intelligence-lab.onrender.com (Blueprint, auto-deploy on commit, no env vars). Live check passed 2026-12-04 with no API key: real data, CSP header, only same-origin requests, no console errors; research/ and render.yaml return 404.
2. ✅ **YouTube** published 2026-12-04 with the owner's approval. Episode: https://youtu.be/SoO1sipveGI (English SRT, chapters, thumbnail). Shorts, each with the episode as Related video: https://youtube.com/shorts/qvyb4zCYs_k (said impossible), https://youtube.com/shorts/ccHGhfevkn8 (Bytish), https://youtube.com/shorts/gvG0NJAxPMw (rock). `CONFIG.EPISODE_URL` and the promotion files are set.
3. ✅ Pinned comment posted on the episode (2026-12-04). Articles published 2026-12-04 with the owner's approval: Blogger https://curiousbytestudios.blogspot.com/2026/12/we-gave-chatgpt-five-tests-it-had-never.html · Medium https://medium.com/@studio.curiousbyte/we-gave-chatgpt-five-tests-it-had-never-seen-it-got-42-of-43-b1c13ac02871 · DEV https://dev.to/curiousbytestudios/testing-an-llm-on-tasks-it-cant-have-memorized-solvers-frozen-datasets-and-a-031-budget-3aa9 (no canonical URL: it is a different, developer-focused article). Still open: Instagram posts.
4. Optional: revoke the temporary API key `curious-byte-temp` (it expires 2026-12-05; no further API calls are needed).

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
