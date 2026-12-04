"""Experiment 3 — The Unknown Pattern (original Curious Byte grid puzzles; NOT ARC-AGI tasks).

Each puzzle: three input->output demonstrations plus a new input. The hidden rule
is a composition  geometry -> movement -> colour substitution  from:
  geometry : identity, rot90 (clockwise), rot180, rot270, flip_h (mirror left-right),
             flip_v (mirror top-bottom), transpose, anti_transpose
  movement : none, shift(dr, dc) of every coloured cell, gravity (down/up/left/right)
  colour   : a substitution map (colours not mentioned stay the same)
Modality tested: TEXT. Grids are sent as rows of digits (0 = empty background).

Integrity check (`ambiguity`): every rule in the whole family that reproduces all
three demonstrations must predict the identical test output, otherwise the
puzzle is regenerated with the next sub-seed.
"""
import itertools
import random

NAME = "patterns"
TITLE = "The Unknown Pattern"

GEOMS = ["identity", "rot90", "rot180", "rot270", "flip_h", "flip_v", "transpose", "anti_transpose"]
GRAVITY = ["down", "up", "left", "right"]

# (id, geometry, movement, colour map, size range, description shown after reveal)
PUZZLES = [
    ("p01", "rot90", None, {}, (3, 5), "Rotate the grid a quarter turn clockwise."),
    ("p02", "flip_h", None, {}, (4, 5), "Mirror the grid left-to-right."),
    ("p03", "transpose", None, {}, (3, 5), "Flip the grid over its main diagonal (rows become columns)."),
    ("p04", "identity", None, {1: 2, 2: 1}, (4, 5), "Swap two colours; everything else stays put."),
    ("p05", "identity", ("shift", 0, 2), {}, (4, 6), "Slide every coloured cell two steps to the right."),
    ("p06", "identity", ("gravity", "down"), {}, (4, 5), "Gravity: every coloured cell falls to the bottom of its column."),
    ("p07", "rot180", None, {3: 4, 4: 3}, (3, 5), "Turn the grid upside down (180 degrees) AND swap two colours."),
    ("p08", "flip_v", None, {5: 6}, (4, 5), "Mirror top-to-bottom AND repaint one colour."),
    ("p09", "identity", ("gravity", "left"), {7: 1}, (4, 5), "Everything slides to the left wall AND one colour changes."),
    ("p10", "flip_h", ("shift", 1, 0), {2: 8}, (4, 5), "Mirror left-to-right, move everything down one row, AND repaint one colour."),
]


def geom(g, name):
    R, C = len(g), len(g[0])
    if name == "identity":
        return [row[:] for row in g]
    if name == "rot90":
        return [[g[R - 1 - r][c] for r in range(R)] for c in range(C)]
    if name == "rot180":
        return [row[::-1] for row in g[::-1]]
    if name == "rot270":
        return [[g[r][C - 1 - c] for r in range(R)] for c in range(C)]
    if name == "flip_h":
        return [row[::-1] for row in g]
    if name == "flip_v":
        return [row[:] for row in g[::-1]]
    if name == "transpose":
        return [[g[r][c] for r in range(R)] for c in range(C)]
    if name == "anti_transpose":
        return [[g[R - 1 - r][C - 1 - c] for r in range(R)] for c in range(C)]
    raise KeyError(name)


def move(g, mv):
    if mv is None:
        return [row[:] for row in g]
    R, C = len(g), len(g[0])
    out = [[0] * C for _ in range(R)]
    if mv[0] == "shift":
        _, dr, dc = mv
        for r in range(R):
            for c in range(C):
                if g[r][c]:
                    nr, nc = r + dr, c + dc
                    if not (0 <= nr < R and 0 <= nc < C):
                        return None  # would fall off the grid: rule not applicable
                    out[nr][nc] = g[r][c]
        return out
    d = mv[1]
    if d in ("down", "up"):
        for c in range(C):
            col = [g[r][c] for r in range(R) if g[r][c]]
            if d == "down":
                col = [0] * (R - len(col)) + col
            else:
                col = col + [0] * (R - len(col))
            for r in range(R):
                out[r][c] = col[r]
    else:
        for r in range(R):
            row = [v for v in g[r] if v]
            out[r] = row + [0] * (C - len(row)) if d == "left" else [0] * (C - len(row)) + row
    return out


def recolour(g, cmap):
    return [[cmap.get(v, v) for v in row] for row in g]


def transform(g, gname, mv, cmap):
    m = move(geom(g, gname), mv)
    return None if m is None else recolour(m, cmap)


def all_movements(maxshift=3):
    yield None
    for d in GRAVITY:
        yield ("gravity", d)
    for dr in range(-maxshift, maxshift + 1):
        for dc in range(-maxshift, maxshift + 1):
            if dr or dc:
                yield ("shift", dr, dc)


def infer_cmap(pairs):
    """Colour map explaining pre->out cell-by-cell, or None if no single map works."""
    cmap = {}
    for pre, out in pairs:
        if pre is None or len(pre) != len(out) or len(pre[0]) != len(out[0]):
            return None
        for a, b in zip(itertools.chain(*pre), itertools.chain(*out)):
            if (a == 0) != (b == 0):
                return None
            if cmap.setdefault(a, b) != b:
                return None
    return {k: v for k, v in cmap.items() if k != v}


def ambiguity(demos, test_in):
    preds = {}
    for gname in GEOMS:
        for mv in all_movements():
            pairs = [(move(geom(i, gname), mv), o) for i, o in demos]
            cmap = infer_cmap(pairs)
            if cmap is None:
                continue
            seen = {v for i, _ in demos for v in itertools.chain(*i)}
            tin = set(itertools.chain(*test_in))
            if not tin <= seen | {0}:
                preds["UNSEEN_COLOUR"] = None
                continue
            p = transform(test_in, gname, mv, cmap)
            key = str(p)
            preds.setdefault(key, []).append(f"{gname}+{mv}+{cmap}")
    return preds


def rand_grid(rng, R, C, colours, density):
    while True:
        g = [[rng.choice(colours) if rng.random() < density else 0 for _ in range(C)] for _ in range(R)]
        if sum(v > 0 for row in g for v in row) >= max(3, R * C // 5):
            return g


INVERSE = {"identity": "identity", "flip_h": "flip_h", "flip_v": "flip_v", "rot180": "rot180",
           "transpose": "transpose", "anti_transpose": "anti_transpose", "rot90": "rot270", "rot270": "rot90"}


def clear_offgrid(g, gname, mv):
    """Empty the cells a shift would push off the grid (in post-geometry coordinates), then map back."""
    G = geom(g, gname)
    R, C = len(G), len(G[0])
    _, dr, dc = mv
    G = [[v if 0 <= r + dr < R and 0 <= c + dc < C else 0 for c, v in enumerate(row)] for r, row in enumerate(G)]
    return geom(G, INVERSE[gname])


def make_puzzle(pid, gname, mv, cmap, size, seed):
    for sub in range(500):
        rng = random.Random(f"{seed}-{pid}-{sub}")
        base = [1, 2, 3, 4, 5, 6, 7, 8, 9]
        rng.shuffle(base)
        palette = sorted(set(base[:2]) | set(cmap))   # always include the recoloured ones
        grids = []
        for _ in range(4):
            R, C = rng.randint(*size), rng.randint(*size)
            if gname in ("rot90", "rot270", "transpose", "anti_transpose") and R == C:
                C = R + 1 if R < size[1] else R - 1  # non-square grids make the geometry visible
            g = rand_grid(rng, R, C, palette, rng.uniform(0.3, 0.5))
            if mv and mv[0] == "shift":
                g = clear_offgrid(g, gname, mv)
            if transform(g, gname, mv, cmap) is None:
                break
            grids.append(g)
        if len(grids) < 4:
            continue
        demos = [(g, transform(g, gname, mv, cmap)) for g in grids[:3]]
        if any(i == o for i, o in demos):
            continue
        preds = ambiguity(demos, grids[3])
        if len(preds) == 1 and "UNSEEN_COLOUR" not in preds:
            return dict(demos=[dict(input=i, output=o) for i, o in demos], test_input=grids[3],
                        truth=dict(output=transform(grids[3], gname, mv, cmap)),
                        consistent_rules=next(iter(preds.values())), sub_seed=sub)
    raise RuntimeError(f"could not build an unambiguous puzzle for {pid}")


def generate(seed=2026):
    tasks = []
    for pid, gname, mv, cmap, size, desc in PUZZLES:
        p = make_puzzle(pid, gname, mv, cmap, size, seed)
        p.update(id=pid, rule=dict(geometry=gname, movement=list(mv) if mv else None,
                                   colour_map={str(k): v for k, v in cmap.items()}), rule_text=desc)
        tasks.append(p)
    return dict(experiment=NAME, seed=seed, modality="text (rows of digits, 0 = empty)", tasks=tasks)


def grid_text(g):
    return "\n".join(" ".join(str(v) for v in row) for row in g)


SCHEMA = {
    "type": "object",
    "properties": {
        "grid": {"type": "array", "items": {"type": "array", "items": {"type": "integer"}},
                 "description": "The predicted output grid, one array per row."},
        "rule": {"type": "string", "description": "The transformation you inferred, in one sentence."},
    },
    "required": ["grid", "rule"],
    "additionalProperties": False,
}


def prompt(task):
    parts = ["Each grid is written as rows of digits. Each digit is a colour; 0 means an empty cell. "
             "The same hidden transformation turns every input grid into its output grid.\n"]
    for k, d in enumerate(task["demos"], 1):
        parts.append(f"Example {k} input:\n{grid_text(d['input'])}\nExample {k} output:\n{grid_text(d['output'])}\n")
    parts.append(f"Test input:\n{grid_text(task['test_input'])}\nWhat is the test output grid?")
    return [{"role": "user", "content": "\n".join(parts)}]


def score(task, parsed):
    if parsed is None:
        return dict(correct=False, outcome="no_parseable_answer")
    want, got = task["truth"]["output"], parsed.get("grid")
    exact = got == want
    same_shape = isinstance(got, list) and len(got) == len(want) and all(
        isinstance(r, list) and len(r) == len(want[0]) for r in got)
    cells = sum(a == b for ra, rb in zip(got, want) for a, b in zip(ra, rb)) if same_shape else 0
    total = len(want) * len(want[0])
    return dict(correct=exact, outcome="exact" if exact else ("wrong_cells" if same_shape else "wrong_shape"),
                cell_accuracy=round(cells / total, 3) if same_shape else 0.0)
