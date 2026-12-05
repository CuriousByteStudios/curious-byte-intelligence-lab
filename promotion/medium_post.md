# We Gave ChatGPT Five Tests It Had Never Seen. It Got 42 of 43.

*A changed puzzle, an alien language, hidden patterns, trick questions and a maze with a falling rock. Every answer recorded and checked by code.*

ChatGPT can solve problems most of us can't. Does that make it intelligent? A calculator beats us at
multiplication too. So we skipped the arguing and ran an experiment.

▶️ **Watch the experiment:** https://youtu.be/SoO1sipveGI

## Meet Byte and Logic
Byte is the curious one ("It's intelligent!"). Logic is the engineer ("Let's test it."). They're our hand-drawn
hosts at Curious Byte, a channel where we build small experiments to answer one question at a time.

## The rules we set ourselves
- **Every task was written for this video.** Familiar puzzles got a changed rule, and the language and grids were invented, so the exact answers can't be looked up.
- **Code checks every answer.** Breadth-first search for the puzzles and the maze, a brute-force grammar check for the language, deterministic transforms for the grids.
- **One fresh request per question.** We recorded each answer once and never retried a wrong one.
- **Mistakes stay in.** So do successes.
- **We name what we tested:** the model OpenAI calls `chat-latest`, via the API, on 4 December 2026. That isn't necessarily the model in the ChatGPT app.

## 1. The Memorization Trap: 9/10
Five-liter jug, three-liter jug, measure four liters. Everyone knows it, and so does ChatGPT: six steps, textbook.
Then we changed one rule: you may not empty either jug. That makes it **impossible**, and ChatGPT said so, correctly.

It went 9 of 10 across five pairs. The one miss is the most interesting answer of the whole study. With water only
allowed to flow from jug B into jug A, it answered *impossible*. Its own explanation ended:
**"Therefore the goal is actually achievable."** It is. Our solver does it in 10 steps.

## 2. Learn an Alien Language: 10/10
We invented **Bytish**: number words, a suffix that doubles, and operators written *after* the numbers. One of
them subtracts backwards. It saw 15 examples and no rules. Then 10 new challenges, some mixing features it had
never seen together. It got all 10, and described the hidden grammar correctly. That's in-context learning, not
retraining: start a new chat and Bytish is gone.

🎬 *Try the Bytish challenge before you see its answer:* https://curious-byte-intelligence-lab.onrender.com

## 3. The Unknown Pattern: 10/10
Ten coloured-grid puzzles: rotations, mirrors, transposes, colour swaps, sliding, gravity, and combos. Every grid
exactly right. (These are our own puzzles, not the ARC-AGI benchmark.)

## 4. The Confidence Trap: 10/10
"A train travels for two hours. How far did it travel?" It said the speed is missing.
"In which year did Einstein receive his second Nobel Prize?" He never did, and it caught that too. It also caught a
made-up element, a made-up chess tournament, a contradiction and a riddle that depends on Sam's gender.
It never guessed. A caution: the confidence it reported (100% on nine of ten) is its own claim, not a measurement.

## 5. The Unknown World: 3/3
- **Known world:** it planned all 16 moves blind. That's the shortest route, with no bumps.
- **Unknown world:** it could see only one square around itself, yet it escaped in 13 moves, also the shortest. One run, so some luck is likely.
- **Changing world:** after four moves a rock fell on its path. Its next thought was *"The fallen rock blocks the right
corridor, so backtrack left to take the alternate route."* 20 moves, zero bumps, out.

## So… intelligent?
On these tasks the model wasn't just good; it beat our tests. That tells us as much about the tests as about the model.
The one failure wasn't a memorized answer. Its reasoning and its final answer simply disagreed.

**The fine print:** 10 tasks per test, 3 maze runs, one answer each. One API model. It may have seen similar
puzzles in training. Nothing here measures understanding or consciousness. The whole study cost **$0.31**.

## Beyond this experiment
Solving problems and *understanding* them are different questions. These tests can only see the first.
Harder, longer tasks are the obvious next step.

🔔 **Subscribe for more experiments:** https://www.youtube.com/@CuriousByteStudios?sub_confirmation=1
🧪 **Can you beat ChatGPT?** https://curious-byte-intelligence-lab.onrender.com · 💻 Code and all recorded answers: https://github.com/CuriousByteStudios/curious-byte-intelligence-lab

**What should we explore next?** Tell us in the comments.

*Curious Byte. Discover. Experiment. Understand.*

*Disclosure: we used AI tools (Claude Code) to help build the experiment software and draft this post. Every
number comes from our recorded results.*
