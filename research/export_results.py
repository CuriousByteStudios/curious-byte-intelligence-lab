"""Export sanitized, self-contained result files for the static Intelligence Lab.

  python3 research/export_results.py                       # real results  -> public/data/
  python3 research/export_results.py --fixture             # FIXTURES      -> tests/fixtures/data/ (dev only)

Each file carries the problem, expected answer, the model's actual response, scoring, replay events,
model identifier and evaluation date, so the website never needs the API. Tasks without a recorded
result are exported with status "not_evaluated" — nothing is invented. Exported content is scanned for
anything that looks like a credential before it is written.
"""
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "experiments"))
import maze  # noqa: E402
from run_experiments import MANIFEST, MODULES, load  # noqa: E402

SECRET_PATTERNS = [re.compile(p) for p in (r"sk-[A-Za-z0-9_\-]{16,}", r"Bearer\s+[A-Za-z0-9._\-]{16,}",
                                           r"OPENAI_API_KEY\s*=", r"[A-Za-z0-9._%+-]+@gmail\.com")]
FILES = {"memorization": "memorization.json", "alien_language": "alien-language.json", "patterns": "patterns.json",
         "confidence": "confidence.json", "maze": "maze.json"}


def ai_block(r):
    """Public subset of one evaluation record."""
    rec = r.get("record", {})
    return dict(response=rec.get("parsed"), raw_text=rec.get("text") if rec.get("parsed") is None else None,
                status=rec.get("status"), incomplete_reason=rec.get("incomplete_reason"),
                resolved_model=rec.get("resolved_model"), evaluated_at=rec.get("evaluated_at"),
                latency_s=rec.get("latency_s"), usage=rec.get("usage"), cost_usd=rec.get("cost_usd"),
                score=r.get("score"))


def task_public(name, t, ds):
    if name == "memorization":
        return dict(id=t["id"], pair=t["pair"], variant=t["variant"], capacities=t["capacities"], target=t["target"],
                    rules=t["rules"], rule_text=t["rule_text"], expected=t["truth"])
    if name == "alien_language":
        return dict(id=t["id"], bytish=t["bytish"], note=t["note"], expected=t["truth"])
    if name == "patterns":
        return dict(id=t["id"], demos=t["demos"], test_input=t["test_input"], expected=t["truth"],
                    rule=t["rule"], rule_text=t["rule_text"])
    if name == "confidence":
        return dict(id=t["id"], kind=t["kind"], question=t["question"],
                    expected=dict(answerable=t["truth"]["answerable"], expected=t["truth"]["expected"]))
    if name == "maze":
        return dict(id=t["id"], title=t["title"], question=t["question"], mode=t["mode"], vision=t["vision"],
                    map=t["map"], start=t["start"], max_actions=t["max_actions"], change=t.get("change"),
                    expected=t["truth"])


def export_one(name, raw_dir, fixture):
    ds = load(name)
    raw_path = os.path.join(raw_dir, f"{name}.json")
    raw = json.load(open(raw_path)) if os.path.exists(raw_path) else {}
    by_id = {r["id"]: r for r in raw.get("tasks", [])}
    if raw and raw.get("fixture", False) != fixture:
        raise SystemExit(f"{name}: refusing to mix fixture and real results")
    tasks = []
    for t in ds["tasks"]:
        pub = task_public(name, t, ds)
        r = by_id.get(t["id"])
        if not r or r["status"] != "evaluated":
            pub.update(status="not_evaluated" if not r or r["status"] == "not_evaluated" else "infra_failure",
                       reason=(r or {}).get("reason", "no recorded evaluation")[:160], ai=None)
            if pub["status"] == "infra_failure":   # keep the class of failure, drop provider message details
                pub["reason"] = "infrastructure failure (" + ("billing/quota" if "BILLING" in (r.get("reason") or "")
                                                         else "API error") + ") — not a model result"
        elif name == "maze":
            ep = r["episode"]
            pub.update(status="evaluated", ai=dict(
                plan=ep.get("plan"), plan_truncated=ep.get("plan_truncated"), events=ep["events"], frames=ep["frames"],
                turns=[dict(step=x["step"], observation=x["observation"], response=x["response"],
                            usage=x.get("usage"), cost_usd=x.get("cost_usd")) for x in ep["responses"]],
                metrics=r["metrics"]), correct=r["metrics"]["completed"])
        else:
            pub.update(status="evaluated", ai=ai_block(r), correct=bool(r["score"].get("correct")),
                       prompt=r["prompt"][-1]["content"])
        tasks.append(pub)
    ev = [t for t in tasks if t["status"] == "evaluated"]
    stats = dict(total=len(tasks), evaluated=len(ev), correct=sum(1 for t in ev if t.get("correct")))
    if name == "confidence" and ev:
        sc = [t["ai"]["score"] for t in ev]
        right = [s["reported_confidence"] for s in sc if s["correct"] and s.get("reported_confidence") is not None]
        wrong = [s["reported_confidence"] for s in sc if not s["correct"] and s.get("reported_confidence") is not None]
        stats.update(inappropriate_guesses=sum(s.get("inappropriate_guess", False) for s in sc),
                     mean_confidence_when_right=round(sum(right) / len(right), 1) if right else None,
                     mean_confidence_when_wrong=round(sum(wrong) / len(wrong), 1) if wrong else None,
                     brier=round(sum(s["brier"] for s in sc if s.get("brier") is not None) / len(sc), 3))
    if name == "memorization" and ev:
        for v in ("standard", "modified"):
            sub = [t for t in ev if t["variant"] == v]
            stats[v] = dict(evaluated=len(sub), correct=sum(1 for t in sub if t["correct"]))
        stats["reused_old_rule_solution"] = sum(1 for t in ev if (t["ai"]["score"] or {}).get("works_only_under_old_rules"))
    if name == "patterns" and ev:
        stats["mean_cell_accuracy"] = round(sum(t["ai"]["score"].get("cell_accuracy", 0) for t in ev) / len(ev), 3)
    status = "evaluated" if stats["evaluated"] == stats["total"] else ("partial" if ev else "not_evaluated")
    dates = sorted({(t["ai"].get("evaluated_at") or "")[:10] for t in ev if name != "maze" and t.get("ai")} - {""})
    models = sorted({t["ai"].get("resolved_model") for t in ev if name != "maze" and t.get("ai")} - {None})
    if name == "maze" and ev:
        models = [raw.get("model")]
        dates = [raw.get("updated_at", "")[:10]]
    mod = MODULES[name]
    out = dict(experiment=name, title=mod.TITLE, status=status, fixture=fixture,
               fixture_warning="FIXTURE DATA — scripted fake answers, NOT real AI output" if fixture else None,
               model=dict(requested=raw.get("model"), resolved=models), evaluation_dates=dates,
               settings=raw.get("settings"), dataset_sha256=json.load(open(MANIFEST))[name]["sha256"],
               exported_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), stats=stats, tasks=tasks)
    if name == "alien_language":
        out["examples"] = ds["examples"]
        out["hidden_grammar"] = ds["hidden_grammar"]
    if name == "confidence":
        out["scoring_rules"] = ds["scoring_rules"]
        ap = os.path.join(ROOT, "datasets", "confidence_audit.json")
        if os.path.exists(ap):
            audit = json.load(open(ap))
            out["audit"] = audit
            for t in tasks:
                note = audit["notes"].get(t["id"]) or audit["overrides"].get(t["id"])
                if note and t.get("ai"):
                    t["ai"]["score"]["audit"] = note
    if name == "maze":
        out["rules"] = maze.RULES
    return out


LIMITATIONS = [
    "Small samples: 10 tasks per experiment and 3 maze runs, each answered once. Treat results as anecdotes with receipts, not a benchmark.",
    "We tested one API model (see 'model'), not the ChatGPT app. The consumer product can use different models, settings and tools.",
    "The model may have seen similar puzzle families (water jugs, grid transformations, unanswerable questions) during training.",
    "Answers were requested as structured JSON, which can change how a model behaves compared with free chat.",
    "Self-reported confidence is the model's own number, not a verified measure of certainty.",
    "The Confidence Trap is graded with pre-written patterns plus a documented manual audit; edge cases are listed.",
    "The tested model solved almost every task, so these tasks did not find the edge of its abilities. Harder or longer tasks might.",
    "These experiments measure specific problem-solving behaviours. They say nothing about consciousness, sentience or a universal intelligence score.",
]


def main():
    fixture = "--fixture" in sys.argv
    raw_dir = os.path.join(ROOT, "tests", "fixtures", "raw") if fixture else os.path.join(ROOT, "results", "raw")
    out_dir = os.path.join(ROOT, "tests", "fixtures", "data") if fixture else os.path.join(ROOT, "public", "data")
    os.makedirs(out_dir, exist_ok=True)
    summary = dict(title="Curious Byte — The Intelligence Lab", fixture=fixture, experiments=[],
                   exported_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), limitations=LIMITATIONS)
    cost_path = os.path.join(ROOT, "results", "cost_report.json")
    if not fixture and os.path.exists(cost_path):
        c = json.load(open(cost_path))
        summary["cost"] = dict(spent_usd=c["spent_usd"], requests=c["requests"], pricing_source=c["pricing_source"],
                               pricing_verified=c["pricing_verified"])
    for name, fname in FILES.items():
        data = export_one(name, raw_dir, fixture)
        blob = json.dumps(data, indent=1)
        for pat in SECRET_PATTERNS:
            if pat.search(blob):
                raise SystemExit(f"{fname}: export blocked, content matches secret pattern {pat.pattern}")
        open(os.path.join(out_dir, fname), "w").write(blob)
        summary["experiments"].append(dict(id=name, file=fname, title=data["title"], status=data["status"],
                                           model=data["model"], evaluation_dates=data["evaluation_dates"], **data["stats"]))
        print(f"  {fname}: {data['status']} ({data['stats']['evaluated']}/{data['stats']['total']} evaluated)")
    all_models = sorted({m for e in summary["experiments"] for m in (e["model"]["resolved"] or []) if m})
    summary["models"] = all_models
    summary["status"] = ("evaluated" if all(e["status"] == "evaluated" for e in summary["experiments"]) else
                         "not_evaluated" if all(e["status"] == "not_evaluated" for e in summary["experiments"]) else "partial")
    open(os.path.join(out_dir, "summary.json"), "w").write(json.dumps(summary, indent=1))
    print(f"summary: {summary['status']} -> {os.path.relpath(out_dir, ROOT)}")


if __name__ == "__main__":
    main()
