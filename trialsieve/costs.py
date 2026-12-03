"""What model calls cost, and a client wrapper that keeps an eval inside its budget.

Prices come from the one price table, `calllog.PRICES` (US dollars per million tokens,
by model); thinking tokens are billed as output. A model missing from that table is
priced as the default model, so the budget still counts it. Cached answers cost nothing,
but their token counts are kept, so a run can also report what it would cost without the
cache ("list price").

`MeteredClient` wraps `gemini.GeminiClient` for the evals:
- `cache_only`: answer from data/model_cache and never call the API (no key needed);
- `max_usd`: stop calling once this run's spend reaches the cap;
- an HTTP 402 (prepaid credits used up) stops every later call at once;
- `refuse` and `held`, for the scoring pass of `evaluate --batch` (batch.py): every
  standard call is refused with that reason, and answers Batch Mode got that the cache
  does not keep (cut off, or blocked) are served as they came.
A refused call raises `ModelError`; `LLMJudge` records it and marks that trial's rules
unknown, and the eval reports the run as incomplete.
"""
from __future__ import annotations

import threading

from . import calllog
from .gemini import DEFAULT_MODEL, ModelError

_DEFAULT_PRICE = calllog.price_for(DEFAULT_MODEL)
assert _DEFAULT_PRICE is not None, f"{DEFAULT_MODEL} needs a price in calllog.PRICES"
# The default model's price, as the eval reports print it.
PRICES_PER_MILLION = {"input": _DEFAULT_PRICE[0], "output": _DEFAULT_PRICE[1]}


def cost_usd(input_tokens: int | None, output_tokens: int | None, thinking_tokens: int | None = None,
             model: str | None = None) -> float:
    """List price in USD; a model with no price in calllog.PRICES is priced as the default model."""
    cost = calllog.token_cost(model or DEFAULT_MODEL, input_tokens, output_tokens, thinking_tokens)
    if cost is None:
        cost = calllog.token_cost(DEFAULT_MODEL, input_tokens, output_tokens, thinking_tokens)
    return cost or 0.0


def trace_cost(trace) -> tuple[float, float]:
    """(list price of this call, dollars actually spent on it); a cache hit spent nothing."""
    price = cost_usd(trace.input_tokens, trace.output_tokens, trace.thinking_tokens, model=getattr(trace, "model", None))
    return price, 0.0 if trace.cached else price


class MeteredClient:
    """Callable like GeminiClient: client(prompt) -> Reply. Safe to share between threads."""

    def __init__(self, client, max_usd: float | None = None, cache_only: bool = False,
                 reserve_usd: float = 0.005, refuse: str | None = None, held: dict | None = None):
        self.client = client
        self.model = client.model
        self.max_usd = max_usd
        self.cache_only = cache_only
        self.refuse = refuse  # why every standard call is refused (evaluate --batch), or None
        self.held = held or {}  # cache key -> Batch Mode answer the cache does not keep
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
        if hit is None and self.held:
            from .batch import held_reply

            c = self.client
            answer = self.held.get(c._cache_key(c.body(prompt)))
            hit = held_reply(answer) if answer is not None else None  # a blocked answer raises, as it did
        if hit is not None:
            with self._lock:
                self.cache_hits += 1
            return hit
        with self._lock:
            if self.cache_only:
                self.refused += 1
                raise ModelError("not in the model cache, and --cache-only forbids a real call")
            if self.refuse:
                self.refused += 1
                raise ModelError(self.refuse, code="refused")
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
                self.spent += cost_usd(reply.input_tokens, reply.output_tokens, reply.thinking_tokens,
                                       model=getattr(reply, "model", None))
            else:
                self.cache_hits += 1
        return reply

    def summary(self) -> dict:
        return {"spent_usd": round(self.spent, 4), "real_calls": self.real_calls, "cache_hits": self.cache_hits,
                "refused_calls": self.refused, "stopped": self.stopped, "max_usd": self.max_usd,
                "cache_only": self.cache_only, "standard_calls_refused": bool(self.refuse)}


def make_metered_judge(prompt_version: str | None = None, cache_only: bool = False, max_usd: float | None = None,
                       no_cache: bool = False, refuse: str | None = None, held: dict | None = None):
    """The Gemini judge the CLI uses, wrapped for the evals. With cache_only or refuse no key is needed."""
    from .gemini import DEFAULT_CACHE, GeminiClient
    from .judge import DEFAULT_PROMPT, LLMJudge

    prompt_version = prompt_version or DEFAULT_PROMPT

    def no_call(*_args, **_kwargs):
        raise ModelError("network call attempted where real calls are not allowed")

    if cache_only or refuse:
        client = GeminiClient(api_key="cache-only-no-key", cache_dir=DEFAULT_CACHE, transport=no_call)
    else:
        client = GeminiClient(cache_dir=None if no_cache else DEFAULT_CACHE)
    metered = MeteredClient(client, max_usd=max_usd, cache_only=cache_only, refuse=refuse, held=held)
    return LLMJudge(metered, model=client.model, prompt_version=prompt_version), metered
