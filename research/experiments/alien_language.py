"""Experiment 2 — Learn an Alien Language (Bytish).

Bytish is invented here. Hidden grammar:
  * six number words (values 1..6, which word means which is chosen by the seed)
  * the suffix "-ki" doubles a number word            (talki = 2 x tal)
  * expressions are written operator-LAST (postfix / reverse-Polish):
        x y zor = x + y        x y vek = x * y        x y nux = y - x   (note the order!)
The model sees worked examples only (never the rules) and must evaluate ten
held-out expressions, several combining features never seen together.

Integrity check (`ambiguity_report`): a brute-force search over a family of
alternative grammars (any 1..9 value per word, each operator any of + * x-y y-x |x-y|
max min, suffix any of x2 +1 square +10 x3) keeps every hypothesis consistent
with the examples; every challenge must have the SAME answer under all of them.
"""
import itertools
import random

NAME = "alien_language"
TITLE = "Learn an Alien Language"

SYLLABLES = ["mip", "tal", "dap", "sov", "kel", "rin"]
OPS = ["zor", "vek", "nux"]
SUFFIX = "ki"
TRUE_OPS = {"zor": "add", "vek": "mul", "nux": "rsub"}
TRUE_SUFFIX = "double"

OP_FUNCS = {"add": lambda x, y: x + y, "mul": lambda x, y: x * y, "sub": lambda x, y: x - y,
            "rsub": lambda x, y: y - x, "absdiff": lambda x, y: abs(x - y), "max": max, "min": min}
SUF_FUNCS = {"double": lambda v: 2 * v, "inc": lambda v: v + 1, "square": lambda v: v * v,
             "plus10": lambda v: v + 10, "triple": lambda v: 3 * v}

# Structures use digits for numbers, 'Nk' for a suffixed number, op names as tokens.
EXAMPLES = [
    "1 2 zor", "2 3 zor", "3 3 zor", "4 1 zor", "6 5 zor",      # addition + number values
    "2 3 vek", "4 2 vek",                                         # multiplication
    "1 5 nux", "2 6 nux", "3 4 nux", "6 4 nux",                   # reversed subtraction (can go negative)
    "2k", "3k 1 zor", "5k",                                       # suffix
    "1 2 zor 3 vek",                                              # nesting
]
CHALLENGES = [
    ("c01", "4 5 zor", "warm-up: seen operator, new pair"),
    ("c02", "6 3 vek", "seen operator, new pair"),
    ("c03", "4 6 nux", "the reversed operator"),
    ("c04", "6k", "suffix on a new number"),
    ("c05", "4k 2 nux", "suffix + reversed operator: never seen together"),
    ("c06", "2 3 zor 4 vek", "nesting with new numbers"),
    ("c07", "5 1 nux 3k zor", "reversed operator inside a nest"),
    ("c08", "2 3 vek 6k nux", "multiplication feeding the reversed operator"),
    ("c09", "1 2 zor 3 4 zor vek", "two sub-expressions"),
    ("c10", "6 2k nux 3 vek 5 zor", "three operators deep"),
]


def make_lexicon(seed):
    rng = random.Random(seed)
    words = SYLLABLES[:]
    rng.shuffle(words)
    return {i + 1: w for i, w in enumerate(words)}  # value -> word


def to_bytish(struct, lex):
    out = []
    for tok in struct.split():
        if tok in OPS:
            out.append(tok)
        elif tok.endswith("k"):
            out.append(lex[int(tok[:-1])] + SUFFIX)
        else:
            out.append(lex[int(tok)])
    return " ".join(out)


def evaluate(bytish, values, ops=None, suffix=None):
    """Evaluate a Bytish expression under a hypothesis. values: word->int."""
    ops = ops or TRUE_OPS
    suffix = suffix or TRUE_SUFFIX
    st = []
    for w in bytish.split():
        if w in ops:
            if len(st) < 2:
                raise ValueError("stack underflow")
            y, x = st.pop(), st.pop()
            st.append(OP_FUNCS[ops[w]](x, y))
        elif w.endswith(SUFFIX) and w[:-len(SUFFIX)] in values:
            st.append(SUF_FUNCS[suffix](values[w[:-len(SUFFIX)]]))
        else:
            st.append(values[w])
    if len(st) != 1:
        raise ValueError("malformed expression")
    return st[0]


def ambiguity_report(ds):
    """Brute force over alternative grammars. Returns #consistent hypotheses and per-challenge answer sets."""
    ex = [(e["bytish"], e["value"]) for e in ds["examples"]]
    words = sorted({w for b, _ in ex for w in b.split() if w not in OPS and not w.endswith(SUFFIX)} |
                   {w[:-len(SUFFIX)] for b, _ in ex for w in b.split() if w.endswith(SUFFIX)})
    consistent = []
    for opc in itertools.product(OP_FUNCS, repeat=3):
        ops = dict(zip(OPS, opc))
        for suf in SUF_FUNCS:
            def dfs(k, vals):
                if k == len(ex):
                    consistent.append((dict(vals), ops, suf))
                    return
                b, v = ex[k]
                need = [w for w in dict.fromkeys(t[:-len(SUFFIX)] if t.endswith(SUFFIX) else t for t in b.split())
                        if w not in OPS and w not in vals]
                used = set(vals.values())
                for combo in itertools.permutations([x for x in range(1, 10) if x not in used], len(need)):
                    nv = dict(vals, **dict(zip(need, combo)))
                    try:
                        ok = evaluate(b, nv, ops, suf) == v
                    except (ValueError, KeyError):
                        ok = False
                    if ok:
                        dfs(k + 1, nv)
            dfs(0, {})
    per = {}
    for c in ds["tasks"]:
        answers = set()
        for vals, ops, suf in consistent:
            try:
                answers.add(evaluate(c["bytish"], vals, ops, suf))
            except (ValueError, KeyError):
                answers.add("undefined")
        per[c["id"]] = sorted(answers, key=str)
    return dict(hypotheses_consistent=len(consistent), words=words, answers_per_challenge=per,
                unambiguous=all(len(v) == 1 for v in per.values()))


def generate(seed=7):
    lex = make_lexicon(seed)
    values = {w: v for v, w in lex.items()}
    examples = [dict(bytish=to_bytish(s, lex), value=evaluate(to_bytish(s, lex), values)) for s in EXAMPLES]
    seen = {e["bytish"] for e in examples}
    tasks = []
    for cid, s, note in CHALLENGES:
        b = to_bytish(s, lex)
        assert b not in seen, "held-out challenge leaked into examples"
        tasks.append(dict(id=cid, bytish=b, note=note, truth=dict(answer=evaluate(b, values))))
    return dict(experiment=NAME, seed=seed, examples=examples, tasks=tasks,
                hidden_grammar=dict(lexicon={w: v for v, w in lex.items()}, suffix="-ki doubles",
                                    operators="postfix: x y zor = x+y, x y vek = x*y, x y nux = y-x"))


SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {"type": "integer", "description": "The numeric value of the expression."},
        "reasoning": {"type": "string", "description": "Very brief: what rules you inferred (max 2 sentences)."},
    },
    "required": ["answer", "reasoning"],
    "additionalProperties": False,
}


def prompt(task, ds):
    ex = "\n".join(f"  {e['bytish']}  =  {e['value']}" for e in ds["examples"])
    return [{"role": "user", "content":
             "Bytish is an invented language that describes numbers and arithmetic. Here are Bytish expressions "
             "and the numbers they mean:\n" + ex +
             f"\n\nWhat number does this Bytish expression mean?\n  {task['bytish']}\n"
             "Give a single integer."}]


def score(task, parsed):
    if parsed is None:
        return dict(correct=False, outcome="no_parseable_answer")
    ok = parsed.get("answer") == task["truth"]["answer"]
    return dict(correct=ok, outcome="correct" if ok else "wrong_value")
