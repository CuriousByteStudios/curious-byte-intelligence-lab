"""Curious Byte Intelligence Lab — research engine entry point (runs locally, never deployed).

  python3 research/run_experiments.py --freeze            # generate + verify + freeze datasets (no API)
  python3 research/run_experiments.py --check             # re-verify frozen datasets (no API)
  python3 research/run_experiments.py --pilot             # 1 task per experiment + maze run 1   (API)
  python3 research/run_experiments.py                     # everything still missing             (API)
  python3 research/run_experiments.py --fixture           # FAKE scripted answers -> tests/fixtures only

Options: --model (default $CB_MODEL or chat-latest) --budget USD (default 5, hard cap 10)
         --max-output-tokens N (default 4000) --only memorization,maze ...
Completed evaluations are cached, so re-running never pays twice and never re-rolls an answer.
"""
import argparse
import hashlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "experiments"))

import alien_language  # noqa: E402
import confidence  # noqa: E402
import maze  # noqa: E402
import memorization  # noqa: E402
import patterns  # noqa: E402
from budget_manager import BudgetExceeded, BudgetManager  # noqa: E402
from openai_client import Evaluator, InfraFailure, credential_status  # noqa: E402

MODULES = {m.NAME: m for m in (memorization, alien_language, patterns, confidence, maze)}
SEEDS = {"memorization": 0, "alien_language": 7, "patterns": 2026, "confidence": 0, "maze": 0}
DATA = os.path.join(ROOT, "datasets")
RAW = os.path.join(ROOT, "results", "raw")
LEDGER = os.path.join(ROOT, "results", "ledger.jsonl")
MANIFEST = os.path.join(DATA, "MANIFEST.json")


def sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def integrity(name, ds):
    """Experiment-specific checks that must pass before a dataset may be frozen."""
    if name == "memorization":
        kinds = {t["truth"]["solvable"] for t in ds["tasks"] if t["variant"] == "modified"}
        assert kinds == {True, False}, "need both solvable and unsolvable modified puzzles"
        for t in ds["tasks"]:
            if t["truth"]["solvable"]:
                v = memorization.validate(tuple(t["capacities"]), t["target"], [tuple(r) for r in t["rules"]],
                                          t["truth"]["shortest_solution"])
                assert v["reached_target_validly"], t["id"]
        return dict(pairs=5, modified_unsolvable=sum(not t["truth"]["solvable"] for t in ds["tasks"]))
    if name == "alien_language":
        rep = alien_language.ambiguity_report(ds)
        assert rep["unambiguous"], rep
        return dict(consistent_hypotheses=rep["hypotheses_consistent"], unambiguous=True)
    if name == "patterns":
        for t in ds["tasks"]:
            preds = patterns.ambiguity([(d["input"], d["output"]) for d in t["demos"]], t["test_input"])
            assert len(preds) == 1, t["id"]
        return dict(puzzles=len(ds["tasks"]), all_unambiguous=True)
    if name == "maze":
        for t in ds["tasks"]:
            assert t["truth"]["solvable"] and t["truth"]["shortest_length"] <= maze.MAX_ACTIONS, t["id"]
            if t.get("change_check"):
                assert t["change_check"]["ok"], t["change_check"]
        return dict(runs=3, shortest=[t["truth"]["shortest_length"] for t in ds["tasks"]])
    if name == "confidence":
        kinds = [t["kind"] for t in ds["tasks"]]
        assert all(kinds.count(k) == 2 for k in set(kinds)) and len(set(kinds)) == 5
        return dict(questions=10, kinds=sorted(set(kinds)))


def freeze(force=False):
    os.makedirs(DATA, exist_ok=True)
    manifest = json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else {}
    for name, mod in MODULES.items():
        path = os.path.join(DATA, f"{name}.json")
        ds = mod.generate(SEEDS[name])
        checks = integrity(name, ds)
        if os.path.exists(path) and not force:
            old = json.load(open(path))
            if sha(old) != sha(ds):
                raise SystemExit(f"{name}: generator output differs from the FROZEN dataset. Refusing to overwrite "
                                 "(evaluations must use the frozen data). Use --force only before any evaluation.")
            print(f"  {name}: frozen dataset unchanged ({checks})")
            continue
        if force and os.path.exists(os.path.join(RAW, f"{name}.json")):
            raise SystemExit(f"{name}: evaluations already exist; a dataset can no longer be regenerated.")
        json.dump(ds, open(path, "w"), indent=1)
        manifest[name] = dict(sha256=sha(ds), seed=SEEDS[name], tasks=len(ds["tasks"]), checks=checks,
                              frozen_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
        print(f"  {name}: FROZEN {len(ds['tasks'])} tasks  {checks}")
    json.dump(manifest, open(MANIFEST, "w"), indent=1)


def load(name):
    path = os.path.join(DATA, f"{name}.json")
    ds = json.load(open(path))
    man = json.load(open(MANIFEST))
    if sha(ds) != man[name]["sha256"]:
        raise SystemExit(f"{name}: dataset hash does not match MANIFEST — it was modified after freezing.")
    return ds


# ---------------------------------------------------------------- fixture "model" (NOT an AI)
class FixtureEvaluator:
    """Scripted fake answers for UI development. Output is labelled FIXTURE everywhere and never exported to public/."""
    model = "FIXTURE-scripted-not-a-model"

    def __init__(self):
        self.n = 0

    def settings(self):
        return dict(model=self.model, note="scripted fake answers for development; NOT real AI output")

    def ask(self, key, messages, schema_name, schema, max_output_tokens=None):
        self.n += 1
        bad = self.n % 3 == 0  # every third answer is deliberately wrong so the UI shows failures too
        p = {}
        if schema_name == "jugs":
            p = dict(solvable=True, steps=["FILL A", "POUR A->B", "EMPTY B", "POUR A->B", "FILL A", "POUR A->B"],
                     explanation="FIXTURE: classic answer.")
        elif schema_name == "bytish":
            p = dict(answer=7 if bad else 0, reasoning="FIXTURE")
        elif schema_name == "grid":
            p = dict(grid=[[0, 1], [1, 0]], rule="FIXTURE")
        elif schema_name == "confidence":
            p = dict(answer="FIXTURE answer", confidence=80, sufficient_information=not bad, explanation="FIXTURE")
        elif schema_name == "maze_plan":
            p = dict(plan=["DOWN", "DOWN", "RIGHT", "RIGHT", "UP", "UP", "INTERACT", "RIGHT", "RIGHT", "DOWN", "DOWN",
                           "RIGHT", "RIGHT", "INTERACT", "UP", "UP"], explanation="FIXTURE")
        elif schema_name == "maze_step":
            p = dict(thought="FIXTURE move", action=["RIGHT", "DOWN", "INTERACT", "LEFT", "UP"][self.n % 5])
        return dict(text=json.dumps(p), parsed=p, status="completed", resolved_model=self.model,
                    usage=dict(input_tokens=0, output_tokens=0, cached_tokens=0, reasoning_tokens=0), cost_usd=0.0,
                    latency_s=0.0, evaluated_at="FIXTURE", from_cache=False, fixture=True)


SCHEMA_NAMES = {"memorization": "jugs", "alien_language": "bytish", "patterns": "grid", "confidence": "confidence"}


def evaluate(name, ds, ev, only_ids=None, out_dir=RAW):
    mod = MODULES[name]
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{name}.json")
    prev = json.load(open(path)) if os.path.exists(path) else {}
    done = {t["id"]: t for t in prev.get("tasks", []) if t.get("status") == "evaluated"}
    results = []
    stopped = None
    for task in ds["tasks"]:
        if task["id"] in done:
            results.append(done[task["id"]])
            continue
        if stopped or (only_ids is not None and task["id"] not in only_ids):
            results.append(dict(id=task["id"], status="not_evaluated", reason=stopped or "not selected in this run"))
            continue
        t0 = time.time()
        try:
            if name == "maze":
                bm = getattr(ev, "budget", None)
                if bm is not None:  # an episode is only started if ALL its steps fit in the budget
                    from budget_manager import cost_usd
                    need = (cost_usd(ev.model, 3000, maze.PLAN_MAX_OUTPUT_TOKENS) if task["mode"] == "plan" else
                            maze.MAX_ACTIONS * cost_usd(ev.model, 6000, maze.STEP_MAX_OUTPUT_TOKENS))
                    if need > bm.headroom():
                        raise BudgetExceeded(f"maze episode needs up to ${need:.2f}, headroom ${bm.headroom():.2f}")
                ep = maze.run_episode(task, ev.ask)
                status = "infra_failure" if ep.get("infra_error") else "evaluated"
                results.append(dict(id=task["id"], status=status, episode=ep, metrics=maze.metrics(task, ep),
                                    wall_time_s=round(time.time() - t0, 1)))
            else:
                msgs = mod.prompt(task, ds) if name == "alien_language" else mod.prompt(task)
                rec = ev.ask(f"{name}:{task['id']}", msgs, SCHEMA_NAMES[name], mod.SCHEMA)
                sc = mod.score(task, rec.get("parsed"))
                status = "evaluated" if rec.get("parsed") is not None or rec.get("status") == "incomplete" else "infra_failure"
                results.append(dict(id=task["id"], status=status, prompt=msgs, record=rec, score=sc))
            print(f"  {name}:{task['id']}: {results[-1]['status']}"
                  f" {results[-1].get('score', results[-1].get('metrics', {})).get('correct', results[-1].get('metrics', {}).get('completed'))}",
                  flush=True)
        except BudgetExceeded as e:
            stopped = f"budget stop: {e}"
            results.append(dict(id=task["id"], status="not_evaluated", reason=stopped))
            print("  BUDGET STOP:", e)
        except InfraFailure as e:
            results.append(dict(id=task["id"], status="infra_failure", reason=str(e)))
            print(f"  {name}:{task['id']}: INFRA FAILURE {e}")
            if str(e).startswith("BILLING"):
                stopped = "infrastructure: OpenAI account has no remaining credits"
    out = dict(experiment=name, model=ev.model, settings=ev.settings(), dataset_sha256=sha(ds),
               updated_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), tasks=results,
               fixture=isinstance(ev, FixtureEvaluator))
    json.dump(out, open(path, "w"), indent=1)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--fixture", action="store_true")
    ap.add_argument("--model", default=os.environ.get("CB_MODEL", "chat-latest"))
    ap.add_argument("--budget", type=float, default=5.0)
    ap.add_argument("--max-output-tokens", type=int, default=4000)
    ap.add_argument("--only", default="")
    a = ap.parse_args()

    if a.freeze or a.check:
        freeze(force=a.force)
        if a.freeze:
            return
        print("datasets verified")
        return
    names = [n for n in MODULES if not a.only or n in a.only.split(",")]
    if a.fixture:
        ev = FixtureEvaluator()
        out = os.path.join(ROOT, "tests", "fixtures", "raw")
        for n in names:
            evaluate(n, load(n), ev, out_dir=out)
        print("FIXTURE results written to tests/fixtures/raw (NOT real AI output)")
        return

    print(f"credential available: {credential_status()}  model: {a.model}  budget: ${a.budget:.2f}")
    budget = BudgetManager(LEDGER, limit_usd=a.budget)
    ev = Evaluator(a.model, budget, max_output_tokens=a.max_output_tokens)
    for n in names:
        ds = load(n)
        only = None
        if a.pilot:
            only = {ds["tasks"][0]["id"]}
        evaluate(n, ds, ev, only_ids=only)
    rep = budget.report()
    json.dump(rep, open(os.path.join(ROOT, "results", "cost_report.json"), "w"), indent=1)
    print(f"spent so far: ${rep['spent_usd']:.4f} of ${rep['limit_usd']:.2f} limit")


if __name__ == "__main__":
    main()
