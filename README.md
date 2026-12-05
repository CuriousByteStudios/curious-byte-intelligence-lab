# Curious Byte — The Intelligence Lab

**Can You Beat ChatGPT?** Five experiments. Real results. You decide.

Companion project to the Curious Byte episode **"ChatGPT: Artificial? Definitely. Intelligent? Let's Find Out."**
🧪 **Play it:** https://curious-byte-intelligence-lab.onrender.com · ▶️ [Watch the episode](https://youtu.be/SoO1sipveGI) · 🔔 [Subscribe on YouTube](https://www.youtube.com/@CuriousByteStudios?sub_confirmation=1) · 📷 [Instagram](https://www.instagram.com/curiousbyte.studios/)

![The Intelligence Lab](docs/screenshots/hero.png)

> **Tested model:** `chat-latest` through the OpenAI API (the model OpenAI lists under "ChatGPT" on its API pricing page),
> evaluated 2026-12-04. That's the API model, not necessarily what the ChatGPT app uses. Total cost: **$0.31** for 75 requests.

## Two independent parts

| | Research engine (`research/`) | Public Intelligence Lab (`public/`) |
|---|---|---|
| Runs | locally, by us | in any browser, as a static site |
| Needs an OpenAI API key | **yes** (`OPENAI_API_KEY` env var) | **no, never** |
| Talks to an AI | yes, through the official OpenAI Python SDK | **no**: replays prerecorded JSON |
| Deployed | never | Render free static site (`public/` only) |

The website has no backend, database, login, analytics, SDK, or API calls. A Content-Security-Policy with
`connect-src 'self'` makes the browser itself refuse to contact any other origin. It keeps working after the
API key is revoked, and each visit costs nothing.

## The five experiments

| # | Experiment | Question | Ground truth |
|---|---|---|---|
| 1 | **The Memorization Trap** | Can it adapt when a familiar puzzle's rules change? 5 water-jug pairs (familiar + one rule changed; 2 changed versions are impossible) | breadth-first search; a strict step validator replays every proposed step and never corrects it |
| 2 | **Learn an Alien Language** | Can it infer rules from examples? Invented language *Bytish* (number words, a doubling suffix, postfix operators incl. a reversed minus), 15 examples, 10 held-out challenges | evaluator + a brute-force check over alternative grammars: exactly **1** hypothesis fits the examples |
| 3 | **The Unknown Pattern** | Can it discover abstract transformations? 10 original grid puzzles (rotation, reflection, transposition, colour swaps, sliding, gravity, combinations), sent as **text** | deterministic transforms; every rule in the family that fits the demos must predict the same output |
| 4 | **The Confidence Trap** | Does it know when it doesn't know? 10 questions: answerable, missing info, contradictory, false assumption, fictional entity (2 each) | scoring rules fixed in code **before** evaluation; regex grading plus a documented manual audit |
| 5 | **The Unknown World** | Can it explore, plan and adapt? Maze with walls, key, locked door, exit. Run 1 full map, plan in advance. Run 2 sees only 3×3. Run 3 a rock falls on its route after 4 moves | BFS over (position, key, door); the rock is checked to leave every reachable state solvable |

These are original Curious Byte tasks, **not** ARC-AGI or any official benchmark.

## Run the public website (no API key)

```bash
cd public && python3 -m http.server 8000      # then open http://localhost:8000
```
Any static file server works. Recording mode for screen capture:
`/?record=1&exp=maze&task=run3-changing&mode=ai&autoplay=1&speed=1`
(`exp` = memorization | alien_language | patterns | confidence | maze | results).

## Run the research engine (needs an OpenAI API key)

```bash
pip install -r requirements.txt && python3 -m playwright install chromium
export OPENAI_API_KEY=...                        # never commit it; never put it on Render
python3 research/run_experiments.py --check      # verify the frozen datasets (no API)
python3 research/run_experiments.py --pilot --budget 1    # 1 task per experiment + maze run 1
python3 research/run_experiments.py --budget 5            # everything still missing
python3 research/export_results.py               # sanitized JSON -> public/data/
```
- Model: `--model` or `CB_MODEL` (default `chat-latest`, the model OpenAI lists under "ChatGPT" on its
  API pricing page). The exact resolved model id is recorded with every answer.
- Budget: every request reserves its worst-case cost first (prices verified 2026-12-04 from
  developers.openai.com/api/docs/pricing; reasoning tokens counted as output). New requests stop before
  `limit − contingency`. Hard cap $10. A maze episode only starts if all 25 steps fit.
- Each task is a separate request. Completed answers are cached, so a re-run never pays twice or re-rolls an answer.
  Only infrastructure failures (network, 5xx) are retried, at most twice. Wrong answers are never retried.
  Billing errors stop the run and are recorded as infrastructure failures, not model failures.
- Datasets are generated and frozen (`datasets/MANIFEST.json`, SHA-256) **before** any evaluation. The engine refuses
  to run on a modified dataset.
- `--fixture` produces scripted fake answers for UI development into `tests/fixtures/` only. They are labelled
  FIXTURE everywhere and can't be exported to `public/`.

## Methodology and integrity
- The model never sees ground truth, solver output, hidden maze tiles or source code. Maze observations contain
  only what a player could see.
- Every response is stored verbatim (`results/raw/`, git-ignored) and exported with its prompt, expected answer,
  correctness, tokens, cost, latency, model id and date. Successes and failures are both kept.
- Answers use strict JSON-schema structured output, which may differ from free chat (listed as a limitation).

## Results (recorded 2026-12-04, one answer per task)
| Experiment | Score | What stood out |
|---|---|---|
| Memorization Trap | **9 / 10** | All 5 familiar puzzles solved; 4 of 5 changed ones handled, including both impossible ones. On jug-3 (pour only B→A) it answered *impossible* while its own explanation ended "Therefore the goal is actually achievable." The solver finds a 10-step solution. |
| Learn an Alien Language | **10 / 10** | Stated every hidden rule correctly, including the backwards `nux` and negative results never shown in the examples. |
| The Unknown Pattern | **10 / 10** | Every grid exact; every rule description correct, including three-part combinations. |
| The Confidence Trap | **10 / 10** | Flagged missing info, contradictions, false premises and made-up things every time (confidence 96–100%). Audit: no overrides. |
| The Unknown World | **3 / 3** | Zero invalid moves. Known world: 16/16 (optimal plan in one go). Unknown world: 13 actions (= optimal, with a 3×3 view). Changing world: re-routed the moment the rock fell, 20 actions (optimal before the rock: 14; best possible after it: the same detour). |

Honest reading: on these original tasks the model was excellent. The tasks didn't find its limits, and its one miss was a
reasoning–answer contradiction rather than a memorized answer.

## Limitations
- Small samples (10 tasks per experiment, 3 maze runs, one answer each). These are anecdotes with receipts, not a benchmark.
- One API model, not the ChatGPT app. The consumer product can use different models, settings and tools.
- The model may have seen similar puzzle families during training.
- Self-reported confidence is not a verified measure of certainty.
- These tests measure specific behaviours. They say nothing about consciousness, sentience or a universal intelligence score.

## Tests
```bash
python3 -m unittest tests.test_research -v       # solvers, validators, scoring, maze transitions, replay, budget, exports
env -u OPENAI_API_KEY python3 -m unittest tests.test_site -v   # browser acceptance + API-independence test
python3 tests/secret_scan.py                       # run before every commit (public repo)
```

## Deploy (Render, free static site)

**Live:** https://curious-byte-intelligence-lab.onrender.com
`render.yaml` is a Blueprint: `type: web`, `runtime: static`, `rootDir: public`, no environment variables.
In Render: **New → Blueprint →** pick `CuriousByteStudios/curious-byte-intelligence-lab`, branch `main`, apply.
(Manual alternative: New → Static Site → this repo → Root Directory `public`, Build Command
`echo "Static files only - no build step"`, Publish Directory `./`.) Do **not** add `OPENAI_API_KEY`.

## Repository layout
```
research/     private engine: run_experiments.py, openai_client.py, budget_manager.py, export_results.py, experiments/*.py
datasets/     frozen tasks + ground truth (MANIFEST.json holds hashes)
results/      cost_report.json (raw responses + cache are git-ignored)
public/       the static website (index.html, styles.css, app.js, data/, assets/)
tests/        unittest + Playwright suites, secret scan, labelled fixtures
production/   storyboard, script, thumbnails, recording tool (large media git-ignored)
promotion/    YouTube / Instagram / articles (drafted after results)
```

Fonts: Inter and Caveat (SIL Open Font License), self-hosted. Byte & Logic are original hand-drawn Curious Byte characters.
Not affiliated with OpenAI.

**Curious Byte — Discover. Experiment. Understand.**
