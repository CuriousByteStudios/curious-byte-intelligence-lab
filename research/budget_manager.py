"""Conservative local budget manager for the Intelligence Lab research engine.

Provider-side budget settings are NOT treated as a hard limit. Every request must
reserve its worst-case cost here *before* it is dispatched; the reservation is
settled with the real billed usage afterwards. New requests are refused once
spent + reserved + the new reservation would cross (cap - contingency).

Prices: USD per 1M tokens, standard tier, short context, verified on
https://developers.openai.com/api/docs/pricing (redirect target of
platform.openai.com/docs/pricing) on 2026-12-04. Reasoning tokens are counted
inside `output_tokens` by the Responses API and are billed at the output rate,
so they are charged here as output.
"""
import json
import os
import threading
import time

PRICING_SOURCE = "https://developers.openai.com/api/docs/pricing"
PRICING_VERIFIED = "2026-12-04"
PRICES = {  # model: (input, cached_input, output)  USD / 1M tokens
    "chat-latest": (5.00, 0.50, 30.00),
    "gpt-5.4-mini": (0.75, 0.075, 4.50),
    "gpt-5.4-nano": (0.20, 0.02, 1.25),
    "gpt-5-mini": (0.25, 0.025, 2.00),
    "gpt-5.4": (2.50, 0.25, 15.00),
    "gpt-5.5": (5.00, 0.50, 30.00),
    "gpt-6-luna": (0.10, 0.01, 0.50),
    "gpt-6.1-terra": (1.00, 0.05, 5.00),
    "gpt-6.2-sol": (2.00, 0.10, 10.00),
}

HARD_CAP_USD = 10.00          # application-level maximum, never exceeded
DEFAULT_TARGET_USD = 5.00     # what a normal run is allowed to use
CONTINGENCY_USD = 0.50        # head-room for in-flight requests / estimate error


class BudgetExceeded(RuntimeError):
    pass


def price_for(model):
    base = model
    if base not in PRICES:  # dated snapshot ids, e.g. gpt-5.4-mini-2026-03-17
        for k in sorted(PRICES, key=len, reverse=True):
            if model.startswith(k + "-"):
                base = k
                break
    if base not in PRICES:
        raise BudgetExceeded(f"No verified price for model '{model}'. Add it to PRICES after checking {PRICING_SOURCE}.")
    return PRICES[base]


def estimate_tokens(text):
    """Deliberately pessimistic: ~3 characters per token (English averages ~4)."""
    return int(len(text) / 3) + 50


def cost_usd(model, input_tokens, output_tokens, cached_tokens=0):
    pin, pcache, pout = price_for(model)
    fresh = max(0, input_tokens - cached_tokens)
    return (fresh * pin + cached_tokens * pcache + output_tokens * pout) / 1e6


class BudgetManager:
    def __init__(self, ledger_path, limit_usd=DEFAULT_TARGET_USD, contingency=CONTINGENCY_USD):
        self.path = ledger_path
        self.limit = min(float(limit_usd), HARD_CAP_USD)
        self.contingency = min(contingency, 0.1 * self.limit)  # scales down for tiny pilot limits
        self.lock = threading.Lock()
        self.reserved = {}
        self.spent = 0.0
        self.entries = []
        if os.path.exists(ledger_path):
            with open(ledger_path) as f:
                for line in f:
                    if line.strip():
                        e = json.loads(line)
                        self.entries.append(e)
                        self.spent += e.get("cost_usd", 0.0)

    # ------------------------------------------------------------------
    def headroom(self):
        return self.limit - self.contingency - self.spent - sum(self.reserved.values())

    def reserve(self, key, model, prompt_text, max_output_tokens):
        worst = cost_usd(model, estimate_tokens(prompt_text), max_output_tokens)
        with self.lock:
            if worst > self.headroom():
                raise BudgetExceeded(
                    f"Refusing request {key}: worst case ${worst:.4f} > headroom ${self.headroom():.4f} "
                    f"(spent ${self.spent:.4f}, limit ${self.limit:.2f}, contingency ${self.contingency:.2f})")
            self.reserved[key] = worst
        return worst

    def settle(self, key, model, usage, meta=None):
        """usage: dict(input_tokens, output_tokens, cached_tokens, reasoning_tokens). Records real cost."""
        c = cost_usd(model, usage.get("input_tokens", 0), usage.get("output_tokens", 0), usage.get("cached_tokens", 0))
        entry = dict(key=key, model=model, time=time.strftime("%Y-%m-%dT%H:%M:%S"), cost_usd=round(c, 6), **usage)
        if meta:
            entry.update(meta)
        with self.lock:
            self.reserved.pop(key, None)
            self.spent += c
            self.entries.append(entry)
            os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
            with open(self.path, "a") as f:
                f.write(json.dumps(entry) + "\n")
        return c

    def release(self, key):
        """Request failed before anything was billed (e.g. connection error)."""
        with self.lock:
            self.reserved.pop(key, None)

    def report(self):
        by_exp = {}
        for e in self.entries:
            k = e["key"].split(":")[0]
            d = by_exp.setdefault(k, dict(requests=0, input_tokens=0, output_tokens=0, reasoning_tokens=0, cost_usd=0.0))
            d["requests"] += 1
            for f in ("input_tokens", "output_tokens", "reasoning_tokens"):
                d[f] += e.get(f, 0) or 0
            d["cost_usd"] = round(d["cost_usd"] + e["cost_usd"], 6)
        return dict(spent_usd=round(self.spent, 4), limit_usd=self.limit, hard_cap_usd=HARD_CAP_USD,
                    contingency_usd=self.contingency, pricing_source=PRICING_SOURCE,
                    pricing_verified=PRICING_VERIFIED, by_experiment=by_exp, requests=len(self.entries))
