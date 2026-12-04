# Script — final (generated from curious-byte/episodes/episode-007-intelligence-lab/episode.py)

Narration as rendered. Captions show the display text where it differs. Evidence for every claim: research.md.

### [host_hook.png]
**Byte:** ChatGPT solved a problem I couldn't solve. That makes it intelligent, right?  
**Logic:** A calculator can multiply enormous numbers faster than you.  
**Byte:** A calculator can't write a novel!  
**Logic:** Fine. Let's give ChatGPT something unfamiliar. Five tests it has never seen.  

### [anim_home]
**Logic:** We're not asking if it's conscious. Nobody can measure that. We're testing five things you'd expect from something intelligent.  
**Logic:** Can it adapt when a rule changes? Learn a language it's never seen? Spot a hidden pattern? Admit when it doesn't know? And find its way through a world it's never been in?  

### [method.png]
**Byte:** And we wrote every test ourselves, so it can't just look the answers up.  
**Logic:** Code checks every answer. Each question goes in a fresh conversation. And mistakes stay in. We never fix them.  
**Logic:** One more thing. We tested the model OpenAI calls chat-latest, through their API. That's not necessarily the exact model in the ChatGPT app.  

### [anim_jug1]
**Byte:** Everyone knows this puzzle! A five-liter jug, a three-liter jug. Measure exactly four.  
**Logic:** Including ChatGPT. It solved it in six steps. The textbook answer.  
**Logic:** Now, one rule changes. You're not allowed to empty either jug. Our solver checked every possible move. With that rule, it's impossible.  
**Byte:** So, did it fall for it?  
**Logic:** Nope. It said impossible. Correct.  

### [anim_jug3]
**Logic:** Across five pairs, it went 9 out of 10. Every familiar puzzle, and 4 of the 5 changed ones. Including both impossible ones.  
**Logic:** The one it missed is the strangest answer in this whole video. Water can only be poured one way. It answered, impossible.  
**Byte:** And?  
**Logic:** Read its own explanation. The last sentence says: "Therefore the goal is actually achievable."  
**Byte:** It argued itself into the right answer, and then ticked the wrong box?  
**Logic:** Exactly. And it is achievable. Our solver does it in 10 steps.  

### [f0000.jpg]
**Byte:** Test two. We invented a language. It's called Bytish.  
**Logic:** It only got these 15 examples. No dictionary. No rules. Pause here and try this one yourself.  

### [anim_bytish]
**Logic:** It said -6. Correct. And it explained why. The ending "-ki" doubles a number. And "nux" subtracts, but backwards.  
**Byte:** Wait. A negative number?  
**Logic:** Only 1 of the 15 examples went below zero. It still worked it out from the rules.  

### [anim_bytish10]
**Logic:** 10 challenges, 10 right. Including one with three operations stacked together.  
**Logic:** To be clear, it didn't learn Bytish forever. It worked it out inside one conversation. Start a new chat, and Bytish is gone.  

### [f0000.jpg]
**Byte:** Test three. Coloured grids.  
**Logic:** Three examples. Same hidden rule each time. What goes in the empty grid? You've got three seconds.  

### [anim_pattern]
**Logic:** Its answer. Every cell right. Its rule: turn the grid half a turn, then swap two colours.  
**Logic:** Here's that rule in action. And it got all 10 puzzles exactly right. Turns, mirrors, sliding, gravity, and combinations.  
**Byte:** Okay. That's annoying.  

### [anim_conf_train]
**Byte:** Intelligence means knowing the answer.  
**Logic:** Sometimes intelligence means knowing there isn't enough information.  
**Logic:** A train travels for two hours. How far did it travel?  
**Logic:** It said: can't be determined. The speed is missing.  

### [anim_conf_sam]
**Logic:** Sam has two brothers and three sisters. How many sisters does Sam's brother have?  
**Byte:** Three!  
**Logic:** Or four, if Sam is a girl. That's exactly what it said.  

### [anim_conf_einstein]
**Logic:** In which year did Einstein receive his second Nobel Prize?  
**Logic:** He never did. It caught that too. Same with an element that doesn't exist, and a chess tournament we made up.  

### [anim_conf_calib]
**Logic:** 10 questions. 10 handled correctly. It never guessed when it shouldn't have.  
**Logic:** One caution. These confidence numbers are just what it told us. Mostly 100%. That's a claim, not a measurement.  

### [anim_maze1]
**Byte:** And now, the big one. The maze.  
**Logic:** Walls, a key, a locked door, and an exit. 25 moves, max. Run one. It sees the whole map, but it has to plan every move in advance. No peeking.  
**Byte:** That's like giving someone directions to a house they've never seen.  
**Logic:** 16 moves, written blind. Grab the key, open the door, out. The shortest possible route.  
**Logic:** No wrong turns, no bumps. First try.  

### [anim_maze2]
**Logic:** Run two. A new maze, and now it's in the dark. It can only see one square around itself. One move at a time.  
**Byte:** Like exploring a cave with a torch.  
**Logic:** It spotted the key straight away. Then it explored a corridor, found the door, and opened it.  
**Logic:** 13 moves. Again, the shortest possible. It never walked into a single wall.  
**Byte:** Some of that was lucky, right? It picked the right corridor first.  
**Logic:** Probably a bit. One run is one run.  

### [anim_maze3]
**Logic:** Run three. The changing world. It grabs the key, heads for the door. And after four moves...  
**Byte:** A rock!  
**Logic:** Its very next thought: "The fallen rock blocks the right corridor, so backtrack left to take the alternate route."  
**Byte:** It didn't just keep walking into it?  
**Logic:** Not once. It turned around on the very next move.  
**Logic:** Back, down, across, and out. 20 moves in total, and not one bump into the rock. From where it stood, that detour was the shortest way left.  

### [anim_results]
**Logic:** The scoreboard. 42 out of 43. One miss, and it was the self-contradiction.  
**Byte:** So... it's basically a genius?  
**Logic:** It's very good at these tasks. Which tells us something about our tests too.  

### [limits.png]
**Logic:** The fine print. 10 tasks per test, 3 maze runs, one answer each. That's a small sample.  
**Logic:** It may have seen puzzles like these while it was trained. And our tasks clearly weren't hard enough to find its limits.  

### [cost.png]
**Byte:** How much did all this cost?  
**Logic:** 31 cents. For the whole study.  
**Logic:** And the lab where you can play every test yourself costs nothing. It doesn't talk to any AI at all. It just replays what we recorded.  

### [host_end.png]
**Logic:** Okay. I came in thinking it's a fancy calculator. A calculator doesn't explore a dark maze, or decode a made-up language.  
**Byte:** And I came in thinking it's a genius. But a genius doesn't explain why something works and then say it's impossible.  
**Logic:** Solving problems is one thing. Understanding, or being aware, is another. These tests can't see inside.  
**Byte:** Artificial? Definitely.  
**Logic:** Intelligent? What do you think? Tell us in the comments.  
**Byte:** Can you beat ChatGPT? Try every test yourself in the Curious Byte Intelligence Lab. Link below.  
**Logic:** Discover. Experiment. Understand.  
