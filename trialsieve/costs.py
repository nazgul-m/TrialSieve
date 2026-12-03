"""What model calls cost, and a client wrapper that keeps an eval inside its budget.

Prices are Google's list prices for Gemini Flash-Lite in US dollars per million tokens
(results/2026-11-28/README.md); thinking tokens are billed as output. Cached answers
cost nothing, but their token counts are kept, so a run can also report what it would
cost without the cache ("list price").

`MeteredClient` wraps `gemini.GeminiClient` for the evals:
- `cache_only`: answer from data/model_cache and never call the API (no key needed);
- `max_usd`: stop calling once this run's spend reaches the cap;
- an HTTP 402 (prepaid credits used up) stops every later call at once.
A refused call raises `ModelError`; `LLMJudge` records it and marks that trial's rules
unknown, and the eval reports the run as incomplete.
"""
from __future__ import annotations

import threading

from .gemini import ModelError

PRICES_PER_MILLION = {"input": 0.30, "output": 2.50}  # Gemini Flash-Lite list price


def cost_usd(input_tokens: int | None, output_tokens: int | None, thinking_tokens: int | None = None) -> float:
    return ((input_tokens or 0) * PRICES_PER_MILLION["input"]
            + ((output_tokens or 0) + (thinking_tokens or 0)) * PRICES_PER_MILLION["output"]) / 1e6


def trace_cost(trace) -> tuple[float, float]:
    """(list price of this call, dollars actually spent on it); a cache hit spent nothing."""
    price = cost_usd(trace.input_tokens, trace.output_tokens, trace.thinking_tokens)
    return price, 0.0 if trace.cached else price


class MeteredClient:
    """Callable like GeminiClient: client(prompt) -> Reply. Safe to share between threads."""

    def __init__(self, client, max_usd: float | None = None, cache_only: bool = False,
                 reserve_usd: float = 0.005):
        self.client = client
        self.model = client.model
        self.max_usd = max_usd
        self.cache_only = cache_only
        self.reserve_usd = reserve_usd  # set aside per call in flight, so parallel calls cannot overshoot much
        self.spent = 0.0
        self.real_calls = 0
        self.cache_hits = 0
        self.refused = 0
        self.stopped: str | None = None
        self._in_flight = 0
        self._lock = threading.Lock()

    def _cached(self, prompt: str):
        c = self.client
        if not getattr(c, "cache_dir", None):
            return None
        return c._cache_get(c._cache_key(c.body(prompt)))

    def __call__(self, prompt: str):
        hit = self._cached(prompt)
        if hit is not None:
            with self._lock:
                self.cache_hits += 1
            return hit
        with self._lock:
            if self.cache_only:
                self.refused += 1
                raise ModelError("not in the model cache, and --cache-only forbids a real call")
            if self.stopped:
                self.refused += 1
                raise ModelError(f"not called: {self.stopped}")
            if self.max_usd is not None and self.spent + self._in_flight * self.reserve_usd >= self.max_usd:
                self.stopped = f"this run's budget of ${self.max_usd:.2f} is used up"
                self.refused += 1
                raise ModelError(f"not called: {self.stopped}")
            self._in_flight += 1
        try:
            reply = self.client(prompt)
        except ModelError as e:
            if "HTTP 402" in str(e):
                with self._lock:
                    self.stopped = "HTTP 402: the project's prepaid credits are used up"
            raise
        finally:
            with self._lock:
                self._in_flight -= 1
        with self._lock:
            if not getattr(reply, "cached", False):
                self.real_calls += 1
                self.spent += cost_usd(reply.input_tokens, reply.output_tokens, reply.thinking_tokens)
            else:
                self.cache_hits += 1
        return reply

    def summary(self) -> dict:
        return {"spent_usd": round(self.spent, 4), "real_calls": self.real_calls, "cache_hits": self.cache_hits,
                "refused_calls": self.refused, "stopped": self.stopped, "max_usd": self.max_usd,
                "cache_only": self.cache_only}


def make_metered_judge(prompt_version: str = "judge_v2", cache_only: bool = False, max_usd: float | None = None,
                       no_cache: bool = False):
    """The Gemini judge the CLI uses, wrapped for the evals. With cache_only no key is needed."""
    from .gemini import DEFAULT_CACHE, GeminiClient
    from .judge import LLMJudge

    def refuse(*_args, **_kwargs):
        raise ModelError("network call attempted in --cache-only mode")

    if cache_only:
        client = GeminiClient(api_key="cache-only-no-key", cache_dir=DEFAULT_CACHE, transport=refuse)
    else:
        client = GeminiClient(cache_dir=None if no_cache else DEFAULT_CACHE)
    metered = MeteredClient(client, max_usd=max_usd, cache_only=cache_only)
    return LLMJudge(metered, model=client.model, prompt_version=prompt_version), metered
