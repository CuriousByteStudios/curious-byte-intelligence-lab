# Storyboard — "ChatGPT: Artificial? Definitely. Intelligent? Let's Find Out."

**Status: DRAFT — blocked on real results.** Every `⟦RESULT …⟧` slot must be filled from `public/data/*.json`
after the evaluation runs. No result-dependent line may be written before then (see PROJECT_STATUS.md).
Target 6–8 min · 1920×1080 · Curious Byte two-host pipeline (`../curious-byte/tooling/build.py`):
hosts on stage for the opening and the end only; voices-only over experiment footage (channel rule).

| # | Scene | ~Time | Dialogue (Byte = B, Logic = L) | Visual | Evidence |
|---|---|---|---|---|---|
| 1 | Opening | 0:00–0:20 | B: "ChatGPT solved a problem I couldn't solve. That makes it intelligent, right?" L: "A calculator can multiply enormous numbers faster than you." B: "A calculator can't write a novel!" L: "Fine. Let's give ChatGPT something unfamiliar." | Hosts on stage → episode title | — |
| 2 | The challenge | 0:20–0:50 | Five specific abilities, not consciousness. Name the tested model honestly: "We tested `⟦MODEL⟧` through the OpenAI API, not the ChatGPT app." | Five experiment cards (site homepage) | summary.json `models` |
| 3 | Memorization Trap | 0:50–1:50 | B: "Everyone knows this puzzle!" L: "Including ChatGPT. Let's change one rule." Show jug-1 familiar → jug-1 changed (no emptying = impossible). ⟦RESULT: what it did on jug-1-modified; count of old-rule reuses⟧ | Recorded jug replay (red flash on invalid step) | memorization.json |
| 4 | Alien Language | 1:50–2:50 | Introduce Bytish; show 15 examples; pause: "Pause and try #5: `sovki mip nux`." Reveal ⟦RESULT⟧. "That's in-context learning, not permanent training." | Translation log, decoder-ring stack animation | alien-language.json |
| 5 | Hidden Patterns | 2:50–3:40 | Show puzzle 7 (rotate 180° + colour swap); 3-second audience beat; reveal AI grid ⟦RESULT⟧; animate expected transform | Grid morph animation | patterns.json |
| 6 | Confidence Trap | 3:40–4:40 | B: "Intelligence means knowing the answer." L: "Sometimes it means knowing there isn't enough information." Train question; Sam's-brother question; Einstein's "second" Nobel; ⟦RESULT: guesses, confidence when right vs wrong⟧ — humour only from genuine responses | Two confidence gauges | confidence.json |
| 7 | Unknown World (centrepiece) | 4:40–6:10 | Run 1 plan-in-advance → Run 2 fog → Run 3 the rock falls. Narrate real thoughts it reported ⟦RESULT quotes from turns⟧, bumps, recoveries | `production/recordings/maze-run{1,2,3}.webm` | maze.json |
| 8 | Results | 6:10–6:50 | Scoreboard reveal ⟦RESULT⟧; strengths, weaknesses; limitations (n=10, one model, may have seen similar puzzles, self-reported confidence) | Site scoreboard + results section | summary.json |
| 9 | Conclusion | 6:50–7:20 | Byte & Logic reconsider ⟦depends on findings⟧; functional problem-solving ≠ consciousness. End: "Artificial? Definitely. Intelligent? What do you think? Can you beat ChatGPT? Try the Curious Byte Intelligence Lab. Discover. Experiment. Understand." | Hosts on stage, lab URL `⟦LAB_URL⟧` | — |

Shorts (vertical, <60 s, captions burned in) — titles to be adjusted to the findings:
1. "Can We Trick ChatGPT With One Simple Rule?" (jug-1 changed)
2. "Can You Solve This Before ChatGPT?" (Bytish #5 or pattern #7)
3. "We Dropped ChatGPT Into an Unknown World." (maze run 3)
