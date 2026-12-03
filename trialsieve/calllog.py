"""The per-call log: one JSON line for every model call, from the app and the evals.

`gemini.GeminiClient` writes a record here after each call (a cache hit is a call too, at
no cost). The app appends to `logs/model_calls.jsonl` (git ignores it); the evals keep
their records in memory and write them next to their results as `model_calls.jsonl`.
`evaluate --batch` writes one record per Batch Mode answer to `batch_calls.jsonl` in its
results folder (`batch.py`). `python -m trialsieve cost-report` reads any of them.

One record:

    trace_id         one patient screen (all of its calls share it)
    call_id          this call
    ts               when the call started, UTC, ISO 8601 ("2026-12-03T01:05:09.512Z")
    step             "judge" (one call per trial) or "extract" (reading the note)
    patient_id       the TREC patient in the evals; null in the app (no identifiers there)
    model            the model that answered, as the API reported it
    prompt_version   e.g. "judge_v2", "extract_v1"
    input_tokens, output_tokens, thinking_tokens
    cost_usd         what the call cost: tokens times the price below; 0 for a cache hit
                     or a failed call; null when the model is not in the price table
    tier             "standard" (one call, answered at once) or "batch" (Gemini Batch Mode:
                     half price, answered within 24 hours; `evaluate --batch`, batch.py)
    latency_ms       the whole call as the caller saw it, retries included; null in Batch Mode
    cache_hit        true when the answer came from data/model_cache (free)
    attempts         HTTP attempts (retries after rate limits or server errors); in Batch
                     Mode, the batch job the answer came in (1, or 2 for the one retry)
    outcome          "ok", "incomplete" (the answer was cut off) or "error"
    error_code       null, or "http_429", "http_402", "network", "blocked", "finish_max_tokens", ...
    error            a short message (never the prompt or the note)

`judge.Trace` still keeps the judge's own parse details per call; this log is the record
of cost and time.
"""
from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

# USD per million tokens: (input, output), by model and tier. Output includes thinking
# tokens. Paid tier, text input, from https://aistudio.google.com/docs/pricing: standard
# checked Dec 2, 2026, batch Dec 3, 2026 (Batch Mode is half the standard price). This is
# the only price table; change prices here.
TIERS = ("standard", "batch")
PRICES: dict[str, dict[str, tuple[float, float]]] = {
    "gemini-3.5-flash-lite": {"standard": (0.30, 2.50), "batch": (0.15, 1.25)},
    # The next model up, for the check step's comparison (results/2026-12-03/judge): these
    # prices hold until Dec 31, 2026, then they double.
    "gemini-3.8-flash": {"standard": (0.75, 3.75), "batch": (0.375, 1.875)},
    "gemini-3.1-flash-lite": {"standard": (0.25, 1.50), "batch": (0.125, 0.75)},
    "gemini-2.5-flash-lite": {"standard": (0.10, 0.40), "batch": (0.05, 0.20)},
}

FIELDS = ("trace_id", "call_id", "ts", "step", "patient_id", "model", "prompt_version",
          "input_tokens", "output_tokens", "thinking_tokens", "cost_usd", "tier", "latency_ms",
          "cache_hit", "attempts", "outcome", "error_code", "error")


def new_id() -> str:
    """A short random ID for a trace or a call."""
    return uuid.uuid4().hex[:16]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def price_for(model: str | None, tier: str = "standard") -> tuple[float, float] | None:
    """The price for a model ID and tier, matching versioned IDs ("...-001") by their longest
    known prefix."""
    if tier not in TIERS:
        raise ValueError(f"unknown price tier {tier!r}; one of {', '.join(TIERS)}")
    if not model:
        return None
    name = model.split("/")[-1]
    known = [k for k in PRICES if name == k or name.startswith(k)]
    return PRICES[max(known, key=len)].get(tier) if known else None


def token_cost(model: str | None, input_tokens: int | None, output_tokens: int | None,
               thinking_tokens: int | None = None, tier: str = "standard") -> float | None:
    """Price of these tokens in USD at this tier, or None when the model has no price here."""
    price = price_for(model, tier)
    if price is None:
        return None
    out = (output_tokens or 0) + (thinking_tokens or 0)
    return round(((input_tokens or 0) * price[0] + out * price[1]) / 1e6, 8)


def list_cost(rec: dict) -> float | None:
    """What a logged call costs at the standard price, even when it came from the cache or
    from Batch Mode (0 if it failed)."""
    if rec.get("outcome") == "error":
        return 0.0
    return token_cost(rec.get("model"), rec.get("input_tokens"), rec.get("output_tokens"),
                      rec.get("thinking_tokens"))


def record(*, trace_id: str | None, model: str, prompt_version: str, step: str, ts: str,
           latency_ms: int | None, cache_hit: bool = False, input_tokens: int | None = None,
           output_tokens: int | None = None, thinking_tokens: int | None = None,
           attempts: int | None = None, outcome: str = "ok", error_code: str | None = None,
           error: str | None = None, patient_id: str | None = None, call_id: str | None = None,
           tier: str = "standard") -> dict:
    """One log line. Cost is worked out here, from the one price table, at the call's tier."""
    if outcome == "error" or cache_hit:
        cost: float | None = 0.0  # a failed call is not billed; a cache hit makes no call
    else:
        cost = token_cost(model, input_tokens, output_tokens, thinking_tokens, tier=tier)
    return {
        "trace_id": trace_id or "untraced", "call_id": call_id or new_id(), "ts": ts, "step": step,
        "patient_id": patient_id, "model": model, "prompt_version": prompt_version,
        "input_tokens": input_tokens, "output_tokens": output_tokens, "thinking_tokens": thinking_tokens,
        "cost_usd": cost, "tier": tier, "latency_ms": latency_ms, "cache_hit": cache_hit,
        "attempts": attempts, "outcome": outcome, "error_code": error_code,
        "error": (error or "")[:200] or None,
    }


class CallLog:
    """Where model calls are recorded: in memory, and appended to `path` when one is given.

    Safe to share between threads. `for_trace()` gives one screen's calls, so the app can
    show what that screen cost.
    """

    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path else None
        self.records: list[dict] = []
        self._lock = threading.Lock()

    def write(self, rec: dict) -> None:
        line = json.dumps(rec) + "\n"
        with self._lock:
            self.records.append(rec)
            if self.path:
                try:
                    self.path.parent.mkdir(parents=True, exist_ok=True)
                    with open(self.path, "a", encoding="utf-8") as f:
                        f.write(line)
                except OSError:
                    pass  # a full disk must not stop a screen; the record stays in memory

    def for_trace(self, trace_id: str) -> list[dict]:
        with self._lock:
            return [r for r in self.records if r["trace_id"] == trace_id]


def totals(records: list[dict]) -> dict:
    """Calls, cache hits, errors, tokens and cost of some records (one screen, say).

    `by_tier` splits the calls and the spend by price tier; a record written before tiers
    existed (Dec 3, 2026) is a standard call.
    """
    costs = [r.get("cost_usd") for r in records]
    by_tier: dict[str, dict] = {}
    for r in records:
        t = by_tier.setdefault(r.get("tier") or "standard", {"calls": 0, "cost_usd": 0.0, "list_cost_usd": 0.0})
        t["calls"] += 1
        t["cost_usd"] = round(t["cost_usd"] + (r.get("cost_usd") or 0.0), 6)
        t["list_cost_usd"] = round(t["list_cost_usd"] + (list_cost(r) or 0.0), 6)
    return {
        "calls": len(records),
        "cache_hits": sum(1 for r in records if r.get("cache_hit")),
        "errors": sum(1 for r in records if r.get("outcome") == "error"),
        "input_tokens": sum(r.get("input_tokens") or 0 for r in records),
        "output_tokens": sum(r.get("output_tokens") or 0 for r in records),
        "thinking_tokens": sum(r.get("thinking_tokens") or 0 for r in records),
        "cost_usd": round(sum(c for c in costs if c is not None), 6),
        "unpriced": sum(1 for c in costs if c is None),
        "list_cost_usd": round(sum(list_cost(r) or 0.0 for r in records), 6),
        "by_tier": by_tier,
    }


def summary_line(records: list[dict]) -> str:
    """One line for the console at the end of a run."""
    t = totals(records)
    batch = t["by_tier"].get("batch")
    return (f"model calls: {t['calls']} ({t['cache_hits']} from cache), failed {t['errors']}, "
            f"tokens in {t['input_tokens']:,}, out {t['output_tokens']:,}, thinking {t['thinking_tokens']:,}, "
            f"cost ${t['cost_usd']:.4f}"
            + (f" (${t['list_cost_usd']:.4f} at list price without the cache)" if t["cache_hits"] else "")
            + (f"; {batch['calls']} in Batch Mode, ${batch['cost_usd']:.4f}" if batch else "")
            + (f"; {t['unpriced']} calls used a model with no price" if t["unpriced"] else ""))
