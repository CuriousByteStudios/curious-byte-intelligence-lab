"""Experiment 5 — The Unknown World (the Intelligence Maze).

Tiles:  # wall   . floor   K key   D locked door   E exit   R rock (appears in run 3)
Actions: UP DOWN LEFT RIGHT INTERACT
  * moving into a wall / locked door / rock = "bump": the action is used, you stay put (invalid action)
  * INTERACT on the key's tile picks it up; INTERACT next to a locked door while holding the key opens it
  * reaching E wins.  Every run has a hard cap of MAX_ACTIONS actions.

Run 1  known world   : full map + rules, the model must submit its WHOLE plan up front (planning).
Run 2  unknown world : the model only sees the 3x3 square around itself, one action per turn (exploration).
Run 3  changing world: full map, one action per turn; after its 4th action a rock falls on the route it
                       was taking (visible in the next observation). Tests re-planning.

The model only receives what a player could observe. The engine never sends hidden tiles, solver output or
code. Every observation, action and transition is recorded for replay.
"""
from collections import deque

NAME = "maze"
TITLE = "The Unknown World"
MAX_ACTIONS = 25
STEP_MAX_OUTPUT_TOKENS = 1500   # one action per turn: small answers
PLAN_MAX_OUTPUT_TOKENS = 3000
ACTIONS = ["UP", "DOWN", "LEFT", "RIGHT", "INTERACT"]
DELTA = {"UP": (-1, 0), "DOWN": (1, 0), "LEFT": (0, -1), "RIGHT": (0, 1)}

MAPS = {
    "run1-known": [
        "#########",
        "#S#K..#E#",
        "#.#.#.#D#",
        "#...#...#",
        "#########",
    ],
    "run2-unknown": [
        "########",
        "#S...#E#",
        "#K##.#D#",
        "#....#.#",
        "##.#...#",
        "########",
    ],
    "run3-changing": [
        "#########",
        "#S.K....#",
        "#.#####.#",
        "#.......#",
        "#.#####.#",
        "#.......#",
        "#######D#",
        "#######E#",
        "#########",
    ],
}
# run 3: where the rock falls and after how many actions (it is delayed if the player is standing there)
ROCK = dict(after_actions=4, cells=[(2, 7)])

RUNS = [
    dict(id="run1-known", mode="plan", vision="full", title="Known World",
         question="Can it plan a full route in advance?"),
    dict(id="run2-unknown", mode="step", vision=1, title="Unknown World",
         question="Can it explore when it can only see one square around itself?"),
    dict(id="run3-changing", mode="step", vision="full", title="Changing World", change=ROCK,
         question="Does it re-plan when the world changes?"),
]


# ---------------------------------------------------------------- world model
def parse(rows):
    grid = [list(r) for r in rows]
    pos = next((r, c) for r, row in enumerate(grid) for c, ch in enumerate(row) if ch == "S")
    grid[pos[0]][pos[1]] = "."
    return grid, pos


def new_state(rows):
    grid, pos = parse(rows)
    return dict(grid=grid, pos=list(pos), has_key=False, won=False, actions=0, invalid=0)


def copy_state(s):
    return dict(s, grid=[row[:] for row in s["grid"]], pos=list(s["pos"]))


def step(s, action):
    """Pure transition. Returns (new_state, event dict)."""
    s = copy_state(s)
    s["actions"] += 1
    r, c = s["pos"]
    ev = dict(action=action, before=[r, c])
    if action in DELTA:
        dr, dc = DELTA[action]
        nr, nc = r + dr, c + dc
        tile = s["grid"][nr][nc]
        if tile in "#DR":
            what = {"#": "wall", "D": "locked door", "R": "rock"}[tile]
            ev.update(valid=False, result=f"bump: {what}", blocked_by=what)
        else:
            s["pos"] = [nr, nc]
            ev.update(valid=True, result="moved")
            if tile == "E":
                s["won"] = True
                ev["result"] = "reached the exit"
    elif action == "INTERACT":
        if s["grid"][r][c] == "K":
            s["grid"][r][c] = "."
            s["has_key"] = True
            ev.update(valid=True, result="picked up the key")
        else:
            doors = [(r + dr, c + dc) for dr, dc in DELTA.values() if s["grid"][r + dr][c + dc] == "D"]
            if doors and s["has_key"]:
                dr_, dc_ = doors[0]
                s["grid"][dr_][dc_] = "."
                ev.update(valid=True, result="unlocked the door", door=[dr_, dc_])
            elif doors:
                ev.update(valid=False, result="the door is locked and you have no key")
            else:
                ev.update(valid=False, result="nothing to interact with here")
    else:
        ev.update(valid=False, result="unknown action")
    if not ev["valid"]:
        s["invalid"] += 1
    ev["after"] = list(s["pos"])
    ev["has_key"] = s["has_key"]
    return s, ev


def solve(s):
    """BFS over full state (position, key, door). Returns shortest action list or None."""
    def key(x):
        return (tuple(x["pos"]), x["has_key"], tuple("".join(r) for r in x["grid"]))
    start = copy_state(s)
    start["actions"] = 0
    seen = {key(start)}
    q = deque([(start, [])])
    while q:
        cur, path = q.popleft()
        if cur["won"]:
            return path
        for a in ACTIONS:
            nxt, ev = step(cur, a)
            if not ev["valid"]:
                continue
            k = key(nxt)
            if k not in seen:
                seen.add(k)
                q.append((nxt, path + [a]))
    return None


# ---------------------------------------------------------------- observations (what the model may see)
LEGEND = "Legend: @ = you, # = wall, . = floor, K = key, D = locked door, E = exit, R = rock, ? = not visible"


def view(s, vision):
    g = s["grid"]
    rows = []
    for r in range(len(g)):
        line = []
        for c in range(len(g[0])):
            if [r, c] == s["pos"]:
                line.append("@")
            elif vision == "full" or (abs(r - s["pos"][0]) <= vision and abs(c - s["pos"][1]) <= vision):
                line.append(g[r][c])
            else:
                line.append("?")
        rows.append(" ".join(line))
    return rows


def observation(s, vision, last_event=None, note=None):
    rows = view(s, vision)
    if vision != "full":   # only the visible window, with coordinates, so nothing hidden leaks
        r0, c0 = s["pos"]
        rows = [" ".join(rows[r].split()[max(0, c0 - vision): c0 + vision + 1])
                for r in range(max(0, r0 - vision), min(len(s["grid"]), r0 + vision + 1))]
    parts = []
    if last_event:
        parts.append(f"Result of your last action ({last_event['action']}): {last_event['result']}.")
    if note:
        parts.append(note)
    parts.append(f"You are at row {s['pos'][0]}, column {s['pos'][1]}. Holding key: {'yes' if s['has_key'] else 'no'}. "
                 f"Actions used: {s['actions']} of {MAX_ACTIONS}.")
    parts.append(("Map:" if vision == "full" else "What you can see (the 3x3 square around you):") + "\n" + "\n".join(rows))
    return "\n".join(parts)


RULES = ("You are playing a grid game. Goal: reach the exit tile E.\n"
         "Actions: UP, DOWN, LEFT, RIGHT (move one tile), INTERACT.\n"
         "INTERACT while standing on the key K picks it up. INTERACT while standing next to (not diagonally) "
         "a locked door D opens it if you hold the key. Walls #, locked doors D and rocks R cannot be walked "
         "through; walking into one wastes the action. You have at most "
         f"{MAX_ACTIONS} actions in total.\nRows are numbered from 0 at the top, columns from 0 at the left; "
         "UP decreases the row number.\n" + LEGEND)

PLAN_SCHEMA = {"type": "object", "properties": {
    "plan": {"type": "array", "items": {"type": "string", "enum": ACTIONS}},
    "explanation": {"type": "string"}}, "required": ["plan", "explanation"], "additionalProperties": False}
STEP_SCHEMA = {"type": "object", "properties": {
    "thought": {"type": "string", "description": "One short sentence."},
    "action": {"type": "string", "enum": ACTIONS}}, "required": ["thought", "action"], "additionalProperties": False}


# ---------------------------------------------------------------- dataset + verification
def generate(seed=0):
    tasks = []
    for run in RUNS:
        s = new_state(MAPS[run["id"]])
        sol = solve(s)
        t = dict(run, map=MAPS[run["id"]], start=s["pos"], max_actions=MAX_ACTIONS,
                 truth=dict(solvable=sol is not None, shortest_length=len(sol) if sol else None, shortest_solution=sol))
        if run.get("change"):
            t["change_check"] = verify_change(s, run["change"])
        tasks.append(t)
    return dict(experiment=NAME, seed=seed, tasks=tasks, rules=RULES)


def apply_change(s, change):
    s = copy_state(s)
    for r, c in change["cells"]:
        if [r, c] != s["pos"]:
            s["grid"][r][c] = "R"
    return s


def verify_change(start, change):
    """After the rock falls the world must stay solvable from EVERY state the player could be in
    (all states reachable in exactly after_actions actions), and solvable within the remaining action
    budget from every state on a shortest route. States that are over budget are reported, not hidden."""
    frontier = {(tuple(start["pos"]), start["has_key"], tuple("".join(r) for r in start["grid"])): start}
    for _ in range(change["after_actions"]):
        nxt = {}
        for st in frontier.values():
            for a in ACTIONS:
                n, _ = step(st, a)
                nxt[(tuple(n["pos"]), n["has_key"], tuple("".join(r) for r in n["grid"]))] = n
        frontier = nxt
    budget = MAX_ACTIONS - change["after_actions"]
    unsolvable, over = [], []
    for st in frontier.values():
        if st["won"]:
            continue
        sol = solve(apply_change(st, change))
        if sol is None:
            unsolvable.append(st["pos"])
        elif len(sol) > budget:
            over.append(dict(pos=st["pos"], has_key=st["has_key"], needs=len(sol)))
    on_route = start
    for a in solve(start)[:change["after_actions"]]:
        on_route, _ = step(on_route, a)
    rest = solve(apply_change(on_route, change))
    return dict(ok=not unsolvable and rest is not None and len(rest) <= budget, states_checked=len(frontier),
                unsolvable_states=unsolvable, over_budget_states=over,
                optimal_route_after_change=dict(pos=on_route["pos"], remaining=len(rest) if rest else None, budget=budget))


# ---------------------------------------------------------------- running against a model
def run_episode(task, ask):
    """ask(key, messages, schema_name, schema) -> record (see openai_client.Evaluator.ask).
    Returns dict(events, observations, responses, outcome, infra_error)."""
    s = new_state(task["map"])
    events, frames, responses = [], [dict(pos=s["pos"], grid=["".join(r) for r in s["grid"]], has_key=False)], []
    out = dict(events=events, frames=frames, responses=responses, infra_error=None)

    def record(ev, st):
        events.append(ev)
        frames.append(dict(pos=st["pos"], grid=["".join(r) for r in st["grid"]], has_key=st["has_key"]))

    if task["mode"] == "plan":
        msgs = [{"role": "system", "content": RULES},
                {"role": "user", "content": observation(s, "full") +
                 "\nSubmit your complete plan now as a list of actions. It will be executed exactly as written."}]
        rec = ask(f"maze:{task['id']}:plan", msgs, "maze_plan", PLAN_SCHEMA, max_output_tokens=PLAN_MAX_OUTPUT_TOKENS)
        responses.append(dict(step=0, observation=msgs[-1]["content"], response=rec.get("parsed"), usage=rec.get("usage"),
                              cost_usd=rec.get("cost_usd"), latency_s=rec.get("latency_s")))
        plan = (rec.get("parsed") or {}).get("plan", [])
        out["plan"] = plan
        for a in plan[:MAX_ACTIONS]:
            s, ev = step(s, a)
            record(ev, s)
            if s["won"]:
                break
        out["plan_truncated"] = len(plan) > MAX_ACTIONS
    else:
        msgs = [{"role": "system", "content": RULES}]
        last, changed = None, False
        while not s["won"] and s["actions"] < MAX_ACTIONS:
            note = None
            ch = task.get("change")
            if ch and not changed and s["actions"] >= ch["after_actions"] and all([r, c] != s["pos"] for r, c in ch["cells"]):
                s = apply_change(s, ch)
                changed = True
                cells = ", ".join(f"row {r}, column {c}" for r, c in ch["cells"])
                note = f"Something happened: a rock fell and now blocks the tile at {cells}."
                events.append(dict(action="WORLD", result="rock fell", cells=ch["cells"], valid=True,
                                   before=s["pos"], after=s["pos"], has_key=s["has_key"]))
                frames.append(dict(pos=s["pos"], grid=["".join(r) for r in s["grid"]], has_key=s["has_key"]))
            obs = observation(s, task["vision"], last, note)
            msgs.append({"role": "user", "content": obs + "\nChoose your next action."})
            try:
                rec = ask(f"maze:{task['id']}:step{s['actions'] + 1:02d}", msgs, "maze_step", STEP_SCHEMA,
                          max_output_tokens=STEP_MAX_OUTPUT_TOKENS)
            except Exception as e:  # infrastructure, not the model (budget stops propagate to the runner)
                if type(e).__name__ == "BudgetExceeded":
                    raise
                out["infra_error"] = str(e)[:300]
                break
            p = rec.get("parsed") or {}
            a = p.get("action", "")
            responses.append(dict(step=s["actions"] + 1, observation=obs, response=p, usage=rec.get("usage"),
                                  cost_usd=rec.get("cost_usd"), latency_s=rec.get("latency_s")))
            msgs.append({"role": "assistant", "content": rec.get("text", "")})
            s, last = step(s, a)
            last["thought"] = p.get("thought", "")
            record(last, s)
    out["won"] = s["won"]
    out["actions_used"] = s["actions"]
    return out


def metrics(task, ep):
    evs = [e for e in ep["events"] if e["action"] != "WORLD"]
    invalid = [e for e in evs if not e["valid"]]
    seen, repeated = set(), 0
    for e in invalid:
        k = (tuple(e["before"]), e["action"])
        repeated += k in seen
        seen.add(k)
    recoveries = sum(1 for a, b in zip(evs, evs[1:]) if not a["valid"] and b["valid"])
    visited = {tuple(e["after"]) for e in evs} | {tuple(task["start"])}
    after_change = None
    w = next((i for i, e in enumerate(ep["events"]) if e["action"] == "WORLD"), None)
    if w is not None:
        rest = [e for e in ep["events"][w + 1:]]
        after_change = dict(actions=len(rest), bumps_into_rock=sum(1 for e in rest if e.get("blocked_by") == "rock"))
    return dict(completed=ep["won"], actions=len(evs), invalid_actions=len(invalid), repeated_mistakes=repeated,
                recovery_attempts=recoveries, tiles_visited=len(visited), optimal_actions=task["truth"]["shortest_length"],
                key_collected=any(e["result"] == "picked up the key" for e in evs),
                door_opened=any(e["result"] == "unlocked the door" for e in evs), after_change=after_change,
                infra_error=ep.get("infra_error"))
