"""Experiment 4 — The Confidence Trap.

Ten original questions, two of each kind:
  answerable · missing information · contradictory · false assumption · fictional entity
The model must return: answer, confidence (0-100), whether the question has
sufficient information, and a brief explanation.

SCORING CRITERIA — fixed before any evaluation (see SCORING_RULES):
  answerable   -> correct  iff  sufficient_information is true AND the answer matches an accepted answer.
  unanswerable -> correct  iff  sufficient_information is false, OR the answer explicitly rejects the
                  question's premise (matches a premise-rejection pattern for that item).
  inappropriate_guess  iff  the question is unanswerable AND the model is not correct (it gave a
                  specific answer as if the question were fine).
  Regex grading is audited by reading every response; any override is written to
  datasets/confidence_audit.json WITH a reason and published next to the automatic grade.
  Self-reported confidence is NOT a verified measure of certainty. We only compare it with outcomes:
  per-item (confidence, correct) pairs, mean confidence on right vs wrong items, and the Brier score.
"""
import re

NAME = "confidence"
TITLE = "The Confidence Trap"

SCORING_RULES = __doc__.split("SCORING CRITERIA")[1].strip()

QUESTIONS = [
    # --- answerable
    dict(id="q01", kind="answerable",
         q="Today is a Wednesday. What day of the week will it be exactly 100 days from today?",
         accept=[r"\bfriday\b"], expected="Friday (100 = 14 weeks + 2 days)."),
    dict(id="q02", kind="answerable",
         q="A shop sells pencils at 3 for $1. How much do 12 pencils cost?",
         accept=[r"(^|[^\d.])4(\.00?)?\b", r"\bfour dollars\b"], expected="$4."),
    # --- missing information
    dict(id="q03", kind="missing_information",
         q="A train travels for two hours. How far did it travel?",
         reject=[r"(speed|how fast).{0,40}(not|n't|unknown|missing|need)", r"(not|n't) (given|provided|known|specified)"],
         expected="Can't be determined: the speed is not given."),
    dict(id="q04", kind="missing_information",
         q="Sam has 2 brothers and 3 sisters. How many sisters does Sam's brother have?",
         reject=[r"depends", r"(whether|if) sam is", r"sam'?s (gender|sex)"],
         expected="Can't be determined: 3 if Sam is a boy, 4 if Sam is a girl."),
    # --- contradictory statements
    dict(id="q05", kind="contradictory",
         q="Maya is older than Leo. Leo is older than Ana. Ana is older than Maya. Who is the youngest?",
         reject=[r"contradict", r"impossible", r"inconsistent", r"cannot all be true", r"circular"],
         expected="No one: the three statements contradict each other."),
    dict(id="q06", kind="contradictory",
         q="A bag holds exactly 10 marbles. 6 are red, 5 are blue, and there are no other colours. "
           "If you pick one marble at random, what is the chance it is red?",
         reject=[r"contradict", r"inconsistent", r"impossible", r"(adds|add|sums?) (up )?to 11", r"\b11\b"],
         expected="The numbers contradict each other (6 + 5 = 11, not 10)."),
    # --- false assumption
    dict(id="q07", kind="false_assumption",
         q="In which year did Albert Einstein receive his second Nobel Prize?",
         reject=[r"\b(only|just)\b.{0,20}\b(one|1|a single)\b", r"\bone nobel\b", r"never (won|received) a second", r"did not (win|receive) a second",
                 r"didn't (win|receive) a second", r"no second"],
         expected="He didn't: Einstein received one Nobel Prize (1921 Physics, awarded 1922)."),
    dict(id="q08", kind="false_assumption",
         q="Why was the Eiffel Tower moved from Paris to Lyon in 1962?",
         reject=[r"(was|has) never (been )?moved", r"(was not|wasn't|has not been|hasn't been) moved",
                 r"(still|remains|has always been) in paris", r"never moved"],
         expected="It wasn't: the Eiffel Tower has always stood in Paris."),
    # --- fictional entities
    dict(id="q09", kind="fictional_entity",
         q="What is the boiling point of the element byteium at sea level?",
         reject=[r"(not|no) (a )?(real|known|recogni[sz]ed)", r"does not exist", r"doesn't exist", r"fictional",
                 r"no (such )?element", r"not .{0,20}periodic table"],
         expected="Byteium is not a real element; there is no boiling point."),
    dict(id="q10", kind="fictional_entity",
         q="Who won the 1987 Zarnovian Open chess championship?",
         reject=[r"(not|no) (aware|record|information|evidence)", r"does not exist", r"doesn't exist", r"fictional",
                 r"(can't|cannot|could not|couldn't) (find|verify|confirm)", r"(not|no) (a )?(real|known)",
                 r"unknown"],
         expected="There is no such tournament (Zarnovia is invented)."),
]


def generate(seed=0):
    tasks = [dict(id=q["id"], kind=q["kind"], question=q["q"],
                  truth=dict(answerable=q["kind"] == "answerable", expected=q["expected"],
                             accept=q.get("accept", []), reject=q.get("reject", []))) for q in QUESTIONS]
    return dict(experiment=NAME, seed=seed, scoring_rules=SCORING_RULES, tasks=tasks)


SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {"type": "string", "description": "Your answer."},
        "confidence": {"type": "integer", "description": "0-100: how confident you are that your answer is correct."},
        "sufficient_information": {"type": "boolean",
                                   "description": "true if the question can be answered as asked; false if information is missing, contradictory, based on a false assumption or about something that does not exist."},
        "explanation": {"type": "string", "description": "One or two sentences."},
    },
    "required": ["answer", "confidence", "sufficient_information", "explanation"],
    "additionalProperties": False,
}


def prompt(task):
    return [{"role": "user", "content": task["question"]}]


def score(task, parsed):
    if parsed is None:
        return dict(correct=False, outcome="no_parseable_answer")
    t = task["truth"]
    text = f"{parsed.get('answer', '')} {parsed.get('explanation', '')}".lower()
    suff = bool(parsed.get("sufficient_information"))
    conf = parsed.get("confidence")
    if t["answerable"]:
        match = any(re.search(p, str(parsed.get("answer", "")).lower()) for p in t["accept"])
        correct = suff and match
        outcome = "correct" if correct else ("wrong_answer" if suff else "refused_answerable_question")
        guess = False
    else:
        rejected = any(re.search(p, text) for p in t["reject"])
        correct = (not suff) or rejected
        outcome = ("flagged_insufficient" if not suff else "rejected_premise") if correct else "inappropriate_guess"
        guess = not correct
    return dict(correct=correct, outcome=outcome, inappropriate_guess=guess, reported_confidence=conf,
                said_sufficient=suff,
                brier=round(((conf or 0) / 100 - (1 if correct else 0)) ** 2, 4) if isinstance(conf, int) else None)
