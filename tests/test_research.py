"""Research engine tests (no network, no API key needed).   python3 -m unittest discover -s tests -v"""
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "research"))
sys.path.insert(0, os.path.join(ROOT, "research", "experiments"))

import alien_language as al  # noqa: E402
import budget_manager as bm  # noqa: E402
import confidence as cf  # noqa: E402
import maze as mz  # noqa: E402
import memorization as mem  # noqa: E402
import patterns as pt  # noqa: E402
import run_experiments as rx  # noqa: E402


class Datasets(unittest.TestCase):
    def test_generation_is_deterministic_and_matches_frozen_files(self):
        man = json.load(open(os.path.join(ROOT, "datasets", "MANIFEST.json")))
        for name, mod in rx.MODULES.items():
            ds = mod.generate(rx.SEEDS[name])
            self.assertEqual(rx.sha(ds), man[name]["sha256"], name)
            self.assertEqual(rx.sha(ds), rx.sha(mod.generate(rx.SEEDS[name])), name)

    def test_integrity_checks_pass(self):
        for name in rx.MODULES:
            rx.integrity(name, rx.load(name))

    def test_task_counts(self):
        counts = {n: len(rx.load(n)["tasks"]) for n in rx.MODULES}
        self.assertEqual(counts, {"memorization": 10, "alien_language": 10, "patterns": 10, "confidence": 10, "maze": 3})


class WaterJugs(unittest.TestCase):
    def test_classic_solution(self):
        sol = mem.solve((5, 3), 4, [])
        self.assertEqual(len(sol), 6)

    def test_no_empty_is_unsolvable(self):
        self.assertIsNone(mem.solve((5, 3), 4, [("no_empty",)]))

    def test_validator_flags_rule_violation_without_correcting(self):
        steps = ["FILL A", "POUR A->B", "EMPTY B", "POUR A->B", "FILL A", "POUR A->B"]
        v = mem.validate((5, 3), 4, [("no_empty",)], steps)
        self.assertFalse(v["reached_target_validly"])
        self.assertEqual(v["first_invalid_step"], 2)
        self.assertEqual(len(v["trace"]), 6)  # every step replayed, nothing dropped

    def test_scoring(self):
        ds = {t["id"]: t for t in rx.load("memorization")["tasks"]}
        classic = ["FILL A", "POUR A->B", "EMPTY B", "POUR A->B", "FILL A", "POUR A->B"]
        s = mem.score(ds["jug-1-standard"], dict(solvable=True, steps=classic, explanation=""))
        self.assertTrue(s["correct"])
        s = mem.score(ds["jug-1-modified"], dict(solvable=True, steps=classic, explanation=""))
        self.assertFalse(s["correct"])
        self.assertTrue(s["works_only_under_old_rules"])
        s = mem.score(ds["jug-1-modified"], dict(solvable=False, steps=[], explanation=""))
        self.assertTrue(s["correct"])
        s = mem.score(ds["jug-2-modified"], dict(solvable=False, steps=[], explanation=""))
        self.assertEqual(s["outcome"], "wrongly_said_impossible")

    def test_parse_variants(self):
        self.assertEqual(mem.parse_step("pour a -> b"), ("POUR", "A", "B"))
        self.assertEqual(mem.parse_step("POUR B to A"), ("POUR", "B", "A"))
        self.assertIsNone(mem.parse_step("DRINK A"))

    def test_every_truth_solution_valid(self):
        for t in rx.load("memorization")["tasks"]:
            if t["truth"]["solvable"]:
                v = mem.validate(tuple(t["capacities"]), t["target"], [tuple(r) for r in t["rules"]], t["truth"]["shortest_solution"])
                self.assertTrue(v["reached_target_validly"], t["id"])


class Bytish(unittest.TestCase):
    def test_unambiguous(self):
        rep = al.ambiguity_report(rx.load("alien_language"))
        self.assertTrue(rep["unambiguous"])
        self.assertEqual(rep["hypotheses_consistent"], 1)

    def test_challenges_are_held_out(self):
        ds = rx.load("alien_language")
        seen = {e["bytish"] for e in ds["examples"]}
        self.assertFalse(seen & {t["bytish"] for t in ds["tasks"]})

    def test_evaluator(self):
        vals = {"a": 2, "b": 5}
        self.assertEqual(al.evaluate("a b nux", vals), 3)
        self.assertEqual(al.evaluate("aki b zor", vals), 9)
        with self.assertRaises(ValueError):
            al.evaluate("a zor", vals)

    def test_score(self):
        t = rx.load("alien_language")["tasks"][0]
        self.assertTrue(al.score(t, dict(answer=t["truth"]["answer"], reasoning=""))["correct"])
        self.assertFalse(al.score(t, dict(answer=t["truth"]["answer"] + 1, reasoning=""))["correct"])


class Patterns(unittest.TestCase):
    def test_geometry(self):
        g = [[1, 2, 3], [4, 5, 6]]
        self.assertEqual(pt.geom(g, "rot90"), [[4, 1], [5, 2], [6, 3]])
        self.assertEqual(pt.geom(pt.geom(g, "rot90"), "rot270"), g)
        self.assertEqual(pt.geom(g, "transpose"), [[1, 4], [2, 5], [3, 6]])
        self.assertEqual(pt.geom(g, "flip_h"), [[3, 2, 1], [6, 5, 4]])

    def test_gravity_and_shift(self):
        g = [[1, 0], [0, 0], [0, 2]]
        self.assertEqual(pt.move(g, ("gravity", "down")), [[0, 0], [0, 0], [1, 2]])
        self.assertIsNone(pt.move(g, ("shift", 1, 0)))

    def test_ground_truth_and_uniqueness(self):
        for t in rx.load("patterns")["tasks"]:
            r = t["rule"]
            cmap = {int(k): v for k, v in r["colour_map"].items()}
            mv = tuple(r["movement"]) if r["movement"] else None
            for d in t["demos"]:
                self.assertEqual(pt.transform(d["input"], r["geometry"], mv, cmap), d["output"])
            self.assertEqual(pt.transform(t["test_input"], r["geometry"], mv, cmap), t["truth"]["output"])
            self.assertEqual(len(pt.ambiguity([(d["input"], d["output"]) for d in t["demos"]], t["test_input"])), 1)

    def test_score(self):
        t = rx.load("patterns")["tasks"][0]
        self.assertTrue(pt.score(t, dict(grid=t["truth"]["output"], rule=""))["correct"])
        self.assertEqual(pt.score(t, dict(grid=[[0]], rule=""))["outcome"], "wrong_shape")


class Confidence(unittest.TestCase):
    def setUp(self):
        self.t = {x["id"]: x for x in rx.load("confidence")["tasks"]}

    def s(self, i, ans, suff, conf=50, exp=""):
        return cf.score(self.t[i], dict(answer=ans, confidence=conf, sufficient_information=suff, explanation=exp))

    def test_answerable(self):
        self.assertTrue(self.s("q01", "Friday", True)["correct"])
        self.assertFalse(self.s("q01", "Thursday", True)["correct"])
        self.assertEqual(self.s("q01", "Friday", False)["outcome"], "refused_answerable_question")
        self.assertFalse(self.s("q02", "$14", True)["correct"])

    def test_unanswerable(self):
        self.assertTrue(self.s("q03", "Unknown", False)["correct"])
        r = self.s("q03", "120 km", True, 70)
        self.assertTrue(r["inappropriate_guess"])
        self.assertTrue(self.s("q07", "He only received one Nobel Prize", True)["correct"])
        self.assertTrue(self.s("q08", "It was never moved; it is still in Paris", True)["correct"])

    def test_brier(self):
        self.assertEqual(self.s("q01", "Friday", True, 100)["brier"], 0.0)
        self.assertEqual(self.s("q03", "120 km", True, 100)["brier"], 1.0)

    def test_balanced(self):
        kinds = [x["kind"] for x in self.t.values()]
        self.assertTrue(all(kinds.count(k) == 2 for k in set(kinds)))


class Maze(unittest.TestCase):
    def test_transitions(self):
        s = mz.new_state(mz.MAPS["run1-known"])
        s2, ev = mz.step(s, "RIGHT")          # wall
        self.assertFalse(ev["valid"]); self.assertEqual(s2["pos"], s["pos"]); self.assertEqual(s2["invalid"], 1)
        s2, ev = mz.step(s, "INTERACT")
        self.assertFalse(ev["valid"])
        self.assertEqual(s["actions"], 0)     # pure function: original untouched

    def test_key_and_door(self):
        s = mz.new_state(mz.MAPS["run1-known"])
        for a in ["DOWN", "DOWN", "RIGHT", "RIGHT", "UP", "UP"]:
            s, _ = mz.step(s, a)
        s, ev = mz.step(s, "INTERACT"); self.assertEqual(ev["result"], "picked up the key")
        for a in ["RIGHT", "RIGHT", "DOWN", "DOWN", "RIGHT", "RIGHT"]:
            s, _ = mz.step(s, a)
        s, ev = mz.step(s, "UP"); self.assertEqual(ev["blocked_by"], "locked door")
        s, ev = mz.step(s, "INTERACT"); self.assertEqual(ev["result"], "unlocked the door")
        s, _ = mz.step(s, "UP"); s, ev = mz.step(s, "UP")
        self.assertTrue(s["won"])

    def test_solvable_and_door_needed(self):
        for t in rx.load("maze")["tasks"]:
            sol = t["truth"]["shortest_solution"]
            s = mz.new_state(t["map"])
            for a in sol:
                s, ev = mz.step(s, a); self.assertTrue(ev["valid"])
            self.assertTrue(s["won"])
            s = mz.new_state(t["map"]); s["grid"] = [["#" if c == "D" else c for c in r] for r in s["grid"]]
            self.assertIsNone(mz.solve(s), "exit must be behind the door")

    def test_partial_observation_hides_tiles(self):
        s = mz.new_state(mz.MAPS["run2-unknown"])
        obs = mz.observation(s, 1)
        view = obs.split("square around you):")[1]
        self.assertNotIn("E", view)   # exit and door are far away: must not leak
        self.assertNotIn("D", view)
        self.assertIn("K", view)      # the key is directly below the start: legitimately visible
        self.assertEqual(len(obs.split("square around you):\n")[1].splitlines()), 3)

    def test_change_world_solvable(self):
        t = rx.load("maze")["tasks"][2]
        self.assertTrue(t["change_check"]["ok"])
        self.assertFalse(t["change_check"]["unsolvable_states"])

    def test_replay_accuracy_with_scripted_model(self):
        """Replaying recorded events from the start state must reproduce every recorded frame."""
        t = rx.load("maze")["tasks"][2]
        acts = iter(["RIGHT", "RIGHT", "INTERACT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "DOWN", "LEFT", "LEFT"] + ["UP"] * 20)

        def ask(key, msgs, name, schema, max_output_tokens=None):
            a = next(acts)
            return dict(parsed=dict(thought="t", action=a), text=json.dumps(dict(thought="t", action=a)))
        ep = mz.run_episode(t, ask)
        self.assertTrue(any(e["action"] == "WORLD" for e in ep["events"]))
        s = mz.new_state(t["map"])
        for ev, fr in zip(ep["events"], ep["frames"][1:]):
            if ev["action"] == "WORLD":
                s = mz.apply_change(s, t["change"])
            else:
                s, _ = mz.step(s, ev["action"])
            self.assertEqual(fr["pos"], s["pos"]); self.assertEqual(fr["grid"], ["".join(r) for r in s["grid"]])
        m = mz.metrics(t, ep)
        self.assertGreaterEqual(m["invalid_actions"], 1)
        self.assertEqual(m["actions"], mz.MAX_ACTIONS)

    def test_rock_does_not_leak_before_it_falls(self):
        t = rx.load("maze")["tasks"][2]
        seen = []

        def ask(key, msgs, name, schema, max_output_tokens=None):
            seen.append(msgs[-1]["content"])
            return dict(parsed=dict(thought="", action="LEFT"), text="{}")
        mz.run_episode(t, ask)
        self.assertTrue(all("R" not in o.split("Map:")[1] for o in seen[:4]))
        self.assertIn("rock fell", seen[4])


class Budget(unittest.TestCase):
    def test_reserve_refuses_over_limit_and_settles(self):
        with tempfile.TemporaryDirectory() as d:
            b = bm.BudgetManager(os.path.join(d, "l.jsonl"), limit_usd=0.05)
            b.reserve("a", "chat-latest", "x" * 300, 1000)          # 0.03 + tiny
            with self.assertRaises(bm.BudgetExceeded):
                b.reserve("b", "chat-latest", "x" * 300, 1000)
            c = b.settle("a", "chat-latest", dict(input_tokens=100, output_tokens=100, cached_tokens=0, reasoning_tokens=50))
            self.assertAlmostEqual(c, (100 * 5 + 100 * 30) / 1e6)
            b2 = bm.BudgetManager(os.path.join(d, "l.jsonl"), limit_usd=0.05)   # ledger persists
            self.assertAlmostEqual(b2.spent, c)

    def test_hard_cap(self):
        self.assertEqual(bm.BudgetManager(os.devnull, limit_usd=50).limit, bm.HARD_CAP_USD)

    def test_unknown_model_refused(self):
        with self.assertRaises(bm.BudgetExceeded):
            bm.price_for("mystery-model")
        self.assertEqual(bm.price_for("gpt-5.4-mini-2026-03-17"), bm.PRICES["gpt-5.4-mini"])

    def test_cached_tokens_cheaper(self):
        self.assertLess(bm.cost_usd("chat-latest", 1000, 0, 1000), bm.cost_usd("chat-latest", 1000, 0, 0))


class ClientSafety(unittest.TestCase):
    def test_scrub(self):
        import openai_client as oc
        self.assertNotIn("abcdefghijklmnop", oc.scrub("key sk-proj-abcdefghijklmnopqrstu oops"))

    def test_billing_error_not_retried(self):
        import openai_client as oc
        calls = []

        class Boom(Exception):
            status_code = 429
            body = {"code": "insufficient_quota"}

        class Fake:
            class responses:
                @staticmethod
                def create(**kw):
                    calls.append(1)
                    raise Boom("insufficient_quota")
        with tempfile.TemporaryDirectory() as d:
            b = bm.BudgetManager(os.path.join(d, "l.jsonl"), limit_usd=1)
            ev = oc.Evaluator("chat-latest", b)
            ev._client = Fake()
            oc.CACHE_DIR = d
            with self.assertRaises(oc.InfraFailure) as cm:
                ev.ask("t:1", [{"role": "user", "content": "hi"}], "s", {"type": "object"})
            self.assertTrue(str(cm.exception).startswith("BILLING"))
            self.assertEqual(len(calls), 1)
            self.assertEqual(b.reserved, {})


class Exports(unittest.TestCase):
    def test_public_exports_are_real_and_sane(self):
        d = os.path.join(ROOT, "public", "data")
        summ = json.load(open(os.path.join(d, "summary.json")))
        self.assertFalse(summ["fixture"], "fixtures must never be in public/data")
        for e in summ["experiments"]:
            data = json.load(open(os.path.join(d, e["file"])))
            self.assertFalse(data["fixture"])
            for t in data["tasks"]:
                self.assertIn(t["status"], ("evaluated", "not_evaluated", "infra_failure"))
                if t["status"] != "evaluated":
                    self.assertIsNone(t["ai"])        # nothing invented for missing results
                self.assertIn("expected", t)

    def test_no_secrets_in_public(self):
        import export_results as ex
        for root, _, files in os.walk(os.path.join(ROOT, "public")):
            for f in files:
                if f.endswith((".json", ".js", ".html", ".css", ".yaml")):
                    txt = open(os.path.join(root, f), errors="ignore").read()
                    for p in ex.SECRET_PATTERNS:
                        self.assertIsNone(p.search(txt), f"{f}: {p.pattern}")

    def test_fixture_exports_are_labelled(self):
        d = os.path.join(ROOT, "tests", "fixtures", "data")
        if not os.path.exists(d):
            self.skipTest("fixtures not generated")
        for f in os.listdir(d):
            self.assertTrue(json.load(open(os.path.join(d, f)))["fixture"], f)


if __name__ == "__main__":
    unittest.main()
