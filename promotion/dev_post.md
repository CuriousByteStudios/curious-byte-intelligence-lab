---
title: "Testing an LLM on tasks it can't have memorized: solvers, frozen datasets and a $0.31 budget"
published: false
tags: ai, python, testing, javascript
canonical_url: ⟦BLOGGER_URL_OR_REMOVE⟧
---

We wanted to ask whether ChatGPT is "intelligent" without settling it by opinion. So we built five small
experiments where **code, not a human, decides what's correct**, ran them once against the OpenAI API, and
published every recorded answer in a static site anyone can replay. Video: https://youtu.be/SoO1sipveGI · Lab: https://curious-byte-intelligence-lab.onrender.com ·
Code: https://github.com/CuriousByteStudios/curious-byte-intelligence-lab

## Design rules
- **Ground truth from solvers.** Water jugs and the maze use breadth-first search. The invented language ("Bytish") is checked by brute-forcing every grammar hypothesis in a family; a dataset is only accepted if **exactly one** hypothesis fits the examples. Grid puzzles come from a family of 8 geometries × moves × colour maps, so we can prove the examples pin down a single rule.
- **Frozen datasets.** Every dataset is SHA-256 hashed into `MANIFEST.json` before the first API call. The runner refuses to evaluate if a hash changes.
- **One request per task, no cherry-picking.** Strict `json_schema` output through the Responses API, `store=False`. Only infrastructure failures are retried (max 2). Billing errors stop the run. Wrong answers are never retried.
- **A budget manager with reservations.** Before each request we reserve the worst-case cost (input estimate + `max_output_tokens` × output price) and settle to actual usage afterwards. A hard cap of $10 is enforced in code. The real run: 75 billed requests, **$0.3129**.
- **The site never talks to an AI.** `public/` is plain HTML/CSS/JS that replays exported JSON. CSP `connect-src 'self'`, no SDK, and a Playwright test that runs with `OPENAI_API_KEY` unset and fails on any request to a non-local origin.

## The maze, briefly
The agent receives a text observation (a 3×3 view in the unknown-world run) and must reply with
`{"thought": ..., "action": "UP|DOWN|LEFT|RIGHT|INTERACT"}`. In run 3, a rock drops onto the shortest path after
4 actions. We verify in advance that a route still exists within the 25-action budget.

## Results (model `chat-latest`, 2026-12-04)
| Experiment | Score |
|---|---|
| Memorization trap (water jugs, one rule changed) | 9/10 |
| Alien language (15 examples → 10 challenges) | 10/10 |
| Grid patterns | 10/10 |
| Confidence trap (questions with no valid answer) | 10/10 |
| Maze (known / unknown / changing) | 3/3, optimal in all three, 0 invalid moves |

The single miss is a structured-output inconsistency. On one jug puzzle the model set `"solvable": false`, while
its `explanation` field ended "Therefore the goal is actually achievable." (it is; BFS finds 10 steps). We score
the structured field, so it counts as wrong. We report it rather than re-asking.

## What we'd change
Our tasks didn't find the model's limits. Next time: larger and harder task families, several samples per task to
measure variance, and a calibration test where confidence is actually predictive. The sample here is small
(10 per test, 3 maze runs, n=1 each), and the model may have seen similar puzzle types during training.

*Built with help from AI tools (Claude Code); all numbers come from the recorded results in the repo.*
