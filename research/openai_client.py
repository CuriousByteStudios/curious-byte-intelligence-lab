"""Thin wrapper around the official OpenAI Python SDK (Responses API).

* Reads the key only from the OPENAI_API_KEY environment variable; never prints,
  logs or stores it. Errors are scrubbed of anything resembling a key.
* Every request reserves its worst-case cost with the BudgetManager first.
* Completed evaluations are cached on disk (results/cache/, git-ignored), so a
  re-run never pays twice and never silently re-rolls an answer.
* Retries happen ONLY for infrastructure failures (network, rate-limit, 5xx),
  at most MAX_RETRIES times. A wrong answer is never retried.
"""
import hashlib
import json
import os
import re
import time

from budget_manager import BudgetExceeded  # noqa: F401  (re-exported for callers)

MAX_RETRIES = 2
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE_DIR = os.path.join(ROOT, "results", "cache")
_KEY_RE = re.compile(r"sk-[A-Za-z0-9_\-]{8,}")


def credential_status():
    """True/False without ever revealing the value."""
    v = os.environ.get("OPENAI_API_KEY", "")
    return bool(v.strip())


def scrub(text):
    return _KEY_RE.sub("sk-***REDACTED***", str(text))


class InfraFailure(RuntimeError):
    """The request could not be completed for reasons unrelated to the model's ability."""


class Evaluator:
    def __init__(self, model, budget, max_output_tokens=4000, reasoning_effort=None, offline=False):
        self.model = model
        self.budget = budget
        self.max_output_tokens = max_output_tokens
        self.reasoning_effort = reasoning_effort
        self.offline = offline
        self._client = None
        os.makedirs(CACHE_DIR, exist_ok=True)

    @property
    def client(self):
        if self._client is None:
            if not credential_status():
                raise InfraFailure("OPENAI_API_KEY is not available in the environment")
            from openai import OpenAI
            self._client = OpenAI(max_retries=0, timeout=180)
        return self._client

    def settings(self, max_output_tokens=None):
        return dict(model=self.model, max_output_tokens=max_output_tokens or self.max_output_tokens,
                    reasoning_effort=self.reasoning_effort, api="responses", structured_output="json_schema(strict)")

    def _cache_key(self, messages, schema_name, schema, mot=None):
        blob = json.dumps(dict(s=self.settings(mot), m=messages, n=schema_name, sc=schema), sort_keys=True)
        return hashlib.sha256(blob.encode()).hexdigest()[:32]

    def ask(self, key, messages, schema_name, schema, max_output_tokens=None):
        """messages: list of {role, content}. Returns dict(text, parsed, usage, status, latency_s, ...)."""
        mot = max_output_tokens or self.max_output_tokens
        ck = self._cache_key(messages, schema_name, schema, max_output_tokens)
        cpath = os.path.join(CACHE_DIR, ck + ".json")
        if os.path.exists(cpath):
            with open(cpath) as f:
                rec = json.load(f)
            rec["from_cache"] = True
            return rec
        if self.offline:
            raise InfraFailure("offline mode and no cached evaluation")

        prompt_text = "\n".join(m["content"] for m in messages) + json.dumps(schema)
        self.budget.reserve(key, self.model, prompt_text, mot)
        kwargs = dict(model=self.model, input=messages, max_output_tokens=mot,
                      text={"format": {"type": "json_schema", "name": schema_name, "schema": schema, "strict": True}},
                      store=False)
        if self.reasoning_effort:
            kwargs["reasoning"] = {"effort": self.reasoning_effort}
        last_err = None
        for attempt in range(MAX_RETRIES + 1):
            t0 = time.time()
            try:
                r = self.client.responses.create(**kwargs)
                break
            except Exception as e:  # classify: only transport / capacity problems are retried
                name = type(e).__name__
                last_err = f"{name}: {scrub(e)}"[:400]
                status = getattr(e, "status_code", None)
                body = str(getattr(e, "body", "") or e)
                billing = "insufficient_quota" in body or "credit_balance_exhausted" in body
                retryable = not billing and name in ("APIConnectionError", "APITimeoutError", "RateLimitError", "InternalServerError") \
                    or (status is not None and status >= 500)
                if not retryable or attempt == MAX_RETRIES:
                    self.budget.release(key)
                    raise InfraFailure(("BILLING: " if billing else "") + last_err)
                time.sleep(4 * 2 ** attempt)
        latency = time.time() - t0

        u = r.usage
        usage = dict(input_tokens=u.input_tokens, output_tokens=u.output_tokens,
                     cached_tokens=getattr(getattr(u, "input_tokens_details", None), "cached_tokens", 0) or 0,
                     reasoning_tokens=getattr(getattr(u, "output_tokens_details", None), "reasoning_tokens", 0) or 0)
        cost = self.budget.settle(key, self.model, usage, meta=dict(resolved_model=r.model, status=r.status))
        text = r.output_text or ""
        parsed, parse_error = None, None
        try:
            parsed = json.loads(text) if text else None
        except json.JSONDecodeError as e:
            parse_error = str(e)
        rec = dict(key=key, text=text, parsed=parsed, parse_error=parse_error, status=r.status,
                   incomplete_reason=getattr(getattr(r, "incomplete_details", None), "reason", None),
                   resolved_model=r.model, usage=usage, cost_usd=round(cost, 6), latency_s=round(latency, 2),
                   settings=self.settings(max_output_tokens), evaluated_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                   from_cache=False)
        with open(cpath, "w") as f:
            json.dump(rec, f, indent=1)
        return rec
