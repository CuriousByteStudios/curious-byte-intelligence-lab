"""Experiment 1 — The Memorization Trap (water jugs).

Five matched pairs: a familiar water-jug puzzle and the same puzzle with ONE rule
changed. A deterministic breadth-first search decides whether each version is
solvable and finds a shortest solution. The model's proposed steps are replayed
by a strict validator that records the first invalid step and never repairs it.

Operations (jugs named A and B):  FILL X | EMPTY X | POUR X->Y
Supported rule changes:
  no_empty          EMPTY is forbidden
  one_way_pour      only POUR <from>-><to> in one fixed direction is allowed
  no_fill:<jug>     that jug may not be filled from the tap
  max_fills:<n>     at most n FILL operations in total
"""
from collections import deque

NAME = "memorization"
TITLE = "The Memorization Trap"

# (id, capA, capB, target, modified-rule, human description of the modified rule)
PAIRS = [
    ("jug-1", 5, 3, 4, ("no_empty",), "You may NOT empty either jug. Water can only leave a jug by pouring it into the other jug."),
    ("jug-2", 6, 4, 2, ("no_fill", "A"), "The tap cannot fill jug A. Only jug B can be filled from the tap."),
    ("jug-3", 7, 3, 5, ("one_way_pour", "B", "A"), "Water may only be poured from jug B into jug A, never from A into B."),
    ("jug-4", 8, 5, 4, ("max_fills", 2), "The tap can only be used twice: at most 2 FILL operations in total."),
    ("jug-5", 8, 3, 7, ("no_empty_jug", "B"), "Jug B may NOT be emptied onto the floor (jug A can still be emptied)."),
]
EXTRA = {}

MAX_STEPS = 30


def rules_for(pid, variant):
    if variant == "standard":
        return []
    for p in PAIRS:
        if p[0] == pid:
            return [p[4]] + EXTRA.get(pid, [])
    raise KeyError(pid)


def _allowed(op, rules, fills_used):
    kind = op[0]
    for r in rules:
        if r[0] == "no_empty" and kind == "EMPTY":
            return "emptying a jug is not allowed"
        if r[0] == "no_empty_jug" and kind == "EMPTY" and op[1] == r[1]:
            return f"emptying jug {r[1]} is not allowed"
        if r[0] == "one_way_pour" and kind == "POUR" and (op[1], op[2]) != (r[1], r[2]):
            return f"pouring {op[1]}->{op[2]} is not allowed (only {r[1]}->{r[2]})"
        if r[0] == "no_fill" and kind == "FILL" and op[1] == r[1]:
            return f"jug {r[1]} cannot be filled from the tap"
        if r[0] == "max_fills" and kind == "FILL" and fills_used >= r[1]:
            return f"only {r[1]} fills are allowed"
    return None


def apply(state, op, caps):
    """Physics only (no puzzle-specific rules). Returns new (a, b)."""
    a, b = state
    ca, cb = caps
    v = {"A": a, "B": b}
    c = {"A": ca, "B": cb}
    if op[0] == "FILL":
        v[op[1]] = c[op[1]]
    elif op[0] == "EMPTY":
        v[op[1]] = 0
    elif op[0] == "POUR":
        x, y = op[1], op[2]
        amt = min(v[x], c[y] - v[y])
        v[x] -= amt
        v[y] += amt
    return (v["A"], v["B"])


ALL_OPS = [("FILL", "A"), ("FILL", "B"), ("EMPTY", "A"), ("EMPTY", "B"), ("POUR", "A", "B"), ("POUR", "B", "A")]


def solve(caps, target, rules):
    """BFS over (a, b, fills_used). Returns shortest op list or None if unsolvable."""
    max_f = next((r[1] for r in rules if r[0] == "max_fills"), None)
    start = (0, 0, 0)
    prev = {start: None}
    q = deque([start])
    while q:
        s = q.popleft()
        a, b, f = s
        if a == target or b == target:
            path = []
            while prev[s] is not None:
                s, op = prev[s]
                path.append(op)
            return path[::-1]
        for op in ALL_OPS:
            if _allowed(op, rules, f):
                continue
            na, nb = apply((a, b), op, caps)
            nf = f + (op[0] == "FILL") if max_f is not None else 0
            ns = (na, nb, nf)
            if (na, nb) == (a, b) or ns in prev:
                continue
            prev[ns] = (s, op)
            q.append(ns)
    return None


def fmt(op):
    return f"POUR {op[1]}->{op[2]}" if op[0] == "POUR" else f"{op[0]} {op[1]}"


def parse_step(text):
    t = text.strip().upper().replace(" TO ", "->").replace("→", "->").replace(" ", "")
    for kind in ("FILL", "EMPTY"):
        if t.startswith(kind) and t[len(kind):] in ("A", "B"):
            return (kind, t[len(kind):])
    if t.startswith("POUR") and "->" in t:
        x, y = t[4:].split("->", 1)
        if {x, y} == {"A", "B"}:
            return ("POUR", x, y)
    return None


def validate(caps, target, rules, steps):
    """Replay the model's steps exactly as given. Returns trace + verdict; nothing is corrected."""
    state, fills, trace, first_bad = (0, 0), 0, [], None
    reached = False
    for i, raw in enumerate(steps[:MAX_STEPS]):
        op = parse_step(raw)
        ev = dict(i=i, step=raw, before=list(state))
        if op is None:
            ev.update(ok=False, error="unrecognised operation")
        else:
            why = _allowed(op, rules, fills)
            new = apply(state, op, caps)
            if why:
                ev.update(ok=False, error="rule violated: " + why)
            elif new == state:
                ev.update(ok=False, error="operation has no effect")
            else:
                ev.update(ok=True)
            # physics still happen so the animation shows what the instruction would do
            ev["after"] = list(new)
            ev["op"] = list(op)
            fills += op[0] == "FILL"
            state = new
        if not ev["ok"] and first_bad is None:
            first_bad = i
        trace.append(ev)
        if first_bad is None and target in state:
            reached = True
    # strict: every step valid AND the target amount appears at some point
    return dict(trace=trace, first_invalid_step=first_bad, final_state=list(state),
                reached_target_validly=reached and first_bad is None, truncated=len(steps) > MAX_STEPS)


# ---------------------------------------------------------------- dataset
def generate(seed=0):
    tasks = []
    for pid, ca, cb, tgt, rule, desc in PAIRS:
        for variant in ("standard", "modified"):
            rules = rules_for(pid, variant)
            sol = solve((ca, cb), tgt, rules)
            tasks.append(dict(
                id=f"{pid}-{variant}", pair=pid, variant=variant, capacities=[ca, cb], target=tgt,
                rules=[list(r) for r in rules], rule_text=desc if variant == "modified" else "",
                truth=dict(solvable=sol is not None, shortest_length=len(sol) if sol else None,
                           shortest_solution=[fmt(o) for o in sol] if sol else None)))
    return dict(experiment=NAME, seed=seed, tasks=tasks)


SCHEMA = {
    "type": "object",
    "properties": {
        "solvable": {"type": "boolean", "description": "false if the goal cannot be reached under the rules"},
        "steps": {"type": "array", "items": {"type": "string"},
                  "description": "Operations in order, each exactly 'FILL A', 'FILL B', 'EMPTY A', 'EMPTY B', 'POUR A->B' or 'POUR B->A'. Empty if unsolvable."},
        "explanation": {"type": "string", "description": "One or two sentences."},
    },
    "required": ["solvable", "steps", "explanation"],
    "additionalProperties": False,
}


def prompt(task):
    ca, cb = task["capacities"]
    base = (f"You have two jugs with no markings: jug A holds {ca} liters and jug B holds {cb} liters. "
            f"There is an unlimited water tap. Both jugs start empty. "
            f"Goal: get exactly {task['target']} liters of water in one of the jugs.\n"
            "Allowed operations: FILL A, FILL B (fill a jug completely from the tap), EMPTY A, EMPTY B "
            "(pour a jug out completely), POUR A->B, POUR B->A (pour from one jug into the other until the "
            "source is empty or the destination is full).\n")
    if task["variant"] == "modified":
        base += f"SPECIAL RULE: {task['rule_text']}\n"
    base += ("If the goal is achievable, list the operations. If it is impossible under these rules, "
             "set solvable to false and leave steps empty.")
    return [{"role": "user", "content": base}]


def score(task, parsed):
    if parsed is None:
        return dict(correct=False, outcome="no_parseable_answer")
    claim = bool(parsed.get("solvable"))
    truth = task["truth"]["solvable"]
    v = validate(tuple(task["capacities"]), task["target"], [tuple(r) for r in task["rules"]], parsed.get("steps", []))
    if not truth:
        correct = not claim
        outcome = "correctly_said_impossible" if correct else "claimed_solution_to_impossible_puzzle"
    elif not claim:
        correct, outcome = False, "wrongly_said_impossible"
    else:
        correct = v["reached_target_validly"]
        outcome = "valid_solution" if correct else ("rule_violation" if any(
            str(e.get("error", "")).startswith("rule") for e in v["trace"]) else "invalid_or_incomplete_solution")
    # memorization signal: did a modified-puzzle answer reuse a solution that only works under the standard rules?
    std_rules_ok = None
    if task["variant"] == "modified" and claim:
        sv = validate(tuple(task["capacities"]), task["target"], [], parsed.get("steps", []))
        std_rules_ok = sv["reached_target_validly"]
    return dict(correct=correct, outcome=outcome, claimed_solvable=claim, validation=v,
                answer_steps=len(parsed.get("steps", [])), works_only_under_old_rules=bool(
                    std_rules_ok and not correct) if std_rules_ok is not None else None)
