"""Gemini as the judge's model: one plain HTTP call per trial, standard library only.

Two ways in, with the same request body:

- **Gemini API key** from Google AI Studio (free tier is enough for dev runs): put
  `GEMINI_API_KEY=...` in the environment or in a `.env` file at the repo root (git
  ignores it). `python -m trialsieve set-key` writes that file from the clipboard.
- **Vertex AI** with Google Cloud credentials (if class credits arrive): set
  `TRIALSIEVE_VERTEX_PROJECT` (and `TRIALSIEVE_VERTEX_LOCATION`, default `global`). The
  token comes from `gcloud auth print-access-token`.

`TRIALSIEVE_MODEL` picks the model (default below). Answers are cached on disk by a hash
of the model and request, so rerunning an eval or the demo patient costs nothing.

Calls on the wire are capped for the whole process (`IN_FLIGHT`, 8 unless
`TRIALSIEVE_MAX_INFLIGHT` says otherwise): the app runs several screens at once, each with
its own client, and they take turns instead of tripping the rate limit together. An HTTP
429 is retried for up to `RATE_LIMIT_PATIENCE` seconds per call, as long as the API asks
(Retry-After or RetryInfo), so a rate limit slows a screen instead of failing its calls.

Free tier: Google may use free-tier prompts to improve its products. Use it only with
public, de-identified notes such as TREC's, never with real patient data. It also allows
only a few calls a minute: a 429 that names a free-tier quota sets `FREE_TIER`, and the app
says so.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from . import calllog

DEFAULT_MODEL = "gemini-3.5-flash-lite"  # newest stable Flash-Lite (checked Nov 26, 2026)
REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CACHE = REPO_ROOT / "data" / "model_cache"
API_BASE = "https://generativelanguage.googleapis.com/v1beta"  # TRIALSIEVE_API_BASE overrides (proxy, tests)

# The judge's answer shape; the API enforces it, and judge.LLMJudge.parse checks it again.
VERDICTS_SCHEMA = {
    "type": "object",
    "properties": {
        "verdicts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "rule_id": {"type": "string"},
                    "label": {"type": "string", "enum": ["met", "not_met", "unknown", "not_applicable"]},
                    "quote": {"type": "string"},
                    "reason": {"type": "string"},
                },
                "required": ["rule_id", "label", "quote", "reason"],
            },
        }
    },
    "required": ["verdicts"],
}

RETRY_STATUS = {408, 429, 500, 502, 503, 504}

# How long one call keeps retrying HTTP 429s, counted in the waits the API asks for (Retry-After
# or RetryInfo; 2, 4, 8... seconds when it names none). Past it, the call fails as before. Dec 8:
# with 4 attempts in all, 12 screens at once lost 31 of 194 calls to rate limits.
RATE_LIMIT_PATIENCE = 90.0

FREE_TIER_TEXT = ("This Gemini key is on Google's free tier, which allows only a few model calls a minute, "
                  "so screens are slow. A key with billing turned on screens a patient in under a minute.")


class InFlight:
    """At most `limit` model calls on the wire at once, shared by every client in the process.

    The app makes a client per screen (8 judge workers each) and one per note it reads; a
    call waits here for a free slot, so several screens at once queue instead of sending
    every call together. It also keeps a rate-limit pause per model: after a 429, every
    call to that model waits it out, not only the calls of the screen that got it.
    `limit` 0 or less: no cap.
    """

    def __init__(self, limit: int = 8):
        self.limit = limit
        self.active = 0  # calls on the wire now
        self.peak = 0  # the most at once so far
        self.waiting = 0  # calls waiting for a slot now
        self._cond = threading.Condition()
        self._pause: dict[str, float] = {}  # model -> time.time() until which its calls wait

    def __enter__(self) -> "InFlight":
        with self._cond:
            self.waiting += 1
            try:
                while 0 < self.limit <= self.active:
                    self._cond.wait()
            finally:
                self.waiting -= 1
            self.active += 1
            self.peak = max(self.peak, self.active)
        return self

    def __exit__(self, *exc) -> bool:
        with self._cond:
            self.active -= 1
            self._cond.notify()
        return False

    def pause(self, model: str, seconds: float) -> None:
        with self._cond:
            self._pause[model] = max(self._pause.get(model, 0.0), time.time() + seconds)

    def paused_until(self, model: str) -> float:
        with self._cond:
            return self._pause.get(model, 0.0)


def _max_inflight() -> int:
    try:
        return int(os.environ.get("TRIALSIEVE_MAX_INFLIGHT") or 8)
    except ValueError:
        return 8


IN_FLIGHT = InFlight(_max_inflight())  # the process's cap; a client can be given its own
FREE_TIER = threading.Event()  # set once a 429 shows the key is on the free tier
_free_tier_said = threading.Lock()


def free_tier_quota(raw: bytes) -> bool:
    """True when an HTTP 429 answer names a free-tier quota: a quotaId such as
    "GenerateRequestsPerMinutePerProjectPerModel-FreeTier", a metric such as
    "generate_content_free_tier_requests", or "free tier" in its message."""
    return bool(re.search(r"free[ _-]?tier", raw.decode("utf-8", "replace"), re.I))


def _flag_free_tier() -> None:
    """Set FREE_TIER, and say it on the console the first time."""
    with _free_tier_said:
        if FREE_TIER.is_set():
            return
        FREE_TIER.set()
    print(f"Note: {FREE_TIER_TEXT}", file=sys.stderr, flush=True)


class ModelError(RuntimeError):
    """The model call failed for good (after retries) or the answer was blocked.

    `code` is what the call log records: "http_429", "http_402", "network", "blocked", ...
    """

    def __init__(self, message: str, code: str | None = None):
        super().__init__(message)
        self.code = code


@dataclass
class Reply:
    """What one call returned. `LLMJudge` reads `text` and the token counts."""

    text: str
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    thinking_tokens: int | None = None
    finish_reason: str = ""
    cached: bool = False
    attempts: int = 1
    notes: list[str] = field(default_factory=list)


def load_dotenv(path: Path = REPO_ROOT / ".env") -> None:
    """Read KEY=VALUE lines into the environment without overriding what is already set."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and value and key not in os.environ:
            os.environ[key] = value


def configured() -> str | None:
    """'api-key', 'vertex', or None when no model access is set up."""
    load_dotenv()
    if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
        return "api-key"
    if os.environ.get("TRIALSIEVE_VERTEX_PROJECT"):
        return "vertex"
    return None


Transport = Callable[[str, dict, bytes, float], tuple[int, bytes, dict]]


def _urllib_transport(url: str, headers: dict, body: bytes, timeout: float) -> tuple[int, bytes, dict]:
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read(), dict(resp.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers or {})


class GeminiClient:
    """Callable as `client(prompt) -> Reply`; safe to share between threads.

    With a `call_log` (see `calllog.py`), every call appends one record: tokens, cost,
    latency, cache hit, outcome. The caller sets `trace_id` once per patient screen.
    """

    def __init__(self, model: str | None = None, api_key: str | None = None,
                 vertex_project: str | None = None, vertex_location: str | None = None,
                 cache_dir: str | Path | None = DEFAULT_CACHE, timeout: float = 90.0,
                 max_attempts: int = 4, thinking_level: str | None = "minimal",
                 schema: dict | None = VERDICTS_SCHEMA, max_output_tokens: int = 8192,
                 transport: Transport | None = None, sleep: Callable[[float], None] = time.sleep,
                 token_command: list[str] | None = None, call_log: calllog.CallLog | None = None,
                 trace_id: str | None = None, prompt_version: str = "", step: str = "judge",
                 patient_id: str | None = None, in_flight: InFlight | None = None):
        load_dotenv()
        self.model = model or os.environ.get("TRIALSIEVE_MODEL") or DEFAULT_MODEL
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        self.vertex_project = vertex_project or os.environ.get("TRIALSIEVE_VERTEX_PROJECT")
        self.vertex_location = vertex_location or os.environ.get("TRIALSIEVE_VERTEX_LOCATION") or "global"
        if not self.api_key and not self.vertex_project:
            raise ModelError("No model access: set GEMINI_API_KEY (or run `python -m trialsieve set-key`), "
                             "or TRIALSIEVE_VERTEX_PROJECT for Vertex AI.", code="no_access")
        self.backend = "api-key" if self.api_key else "vertex"
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.timeout = timeout
        self.max_attempts = max_attempts
        self.thinking_level = thinking_level
        self.schema = schema
        self.max_output_tokens = max_output_tokens
        self.transport = transport or _urllib_transport
        self.sleep = sleep
        self.token_command = token_command or ["gcloud", "auth", "print-access-token"]
        self._lock = threading.Lock()
        self._pause_until = 0.0  # set by a 429 so every thread backs off together
        self._token: tuple[str, float] | None = None
        self._dropped: set[str] = set()  # optional config fields the API rejected once
        self.call_log = call_log
        self.trace_id = trace_id  # one per patient screen; the caller sets it
        self.prompt_version = prompt_version
        self.step = step
        self.patient_id = patient_id
        self.in_flight = in_flight  # None: the process's cap, IN_FLIGHT

    # ---- request -------------------------------------------------------------------
    def url(self) -> str:
        if self.backend == "api-key":
            return f"{os.environ.get('TRIALSIEVE_API_BASE', API_BASE)}/models/{self.model}:generateContent"
        loc = self.vertex_location
        host = "aiplatform.googleapis.com" if loc == "global" else f"{loc}-aiplatform.googleapis.com"
        return (f"https://{host}/v1/projects/{self.vertex_project}/locations/{loc}"
                f"/publishers/google/models/{self.model}:generateContent")

    def headers(self) -> dict:
        h = {"Content-Type": "application/json"}
        if self.backend == "api-key":
            h["x-goog-api-key"] = self.api_key
        else:
            h["Authorization"] = f"Bearer {self._access_token()}"
        return h

    def body(self, prompt: str) -> dict:
        config: dict = {"responseMimeType": "application/json", "maxOutputTokens": self.max_output_tokens}
        if self.schema and "responseJsonSchema" not in self._dropped:
            config["responseJsonSchema"] = self.schema
        if self.thinking_level and "thinkingConfig" not in self._dropped:
            config["thinkingConfig"] = {"thinkingLevel": self.thinking_level}
        return {"contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": config}

    def _access_token(self) -> str:
        with self._lock:
            if self._token and self._token[1] > time.time():
                return self._token[0]
            out = subprocess.run(self.token_command, capture_output=True, text=True, timeout=60)
            if out.returncode != 0 or not out.stdout.strip():
                raise ModelError("Could not get a Google Cloud token from gcloud: " + out.stderr.strip()[:200],
                                 code="auth")
            self._token = (out.stdout.strip(), time.time() + 45 * 60)
            return self._token[0]

    # ---- call ----------------------------------------------------------------------
    def __call__(self, prompt: str) -> Reply:
        ts, started = calllog.utc_now(), time.perf_counter()
        try:
            body = self.body(prompt)
            key = self._cache_key(body)
            reply = self._cache_get(key)
            if reply is None:
                reply = self._post(prompt, body)
                self._cache_put(key, reply)
        except Exception as e:
            self._log(ts, started, error=e)
            raise
        self._log(ts, started, reply=reply)
        return reply

    def _log(self, ts: str, started: float, reply: Reply | None = None, error: Exception | None = None) -> None:
        """The logging hook: one record per call in the call log, if there is one."""
        if self.call_log is None:
            return
        common = dict(trace_id=self.trace_id, prompt_version=self.prompt_version, step=self.step, ts=ts,
                      patient_id=self.patient_id, latency_ms=round((time.perf_counter() - started) * 1000))
        if error is not None:
            code = getattr(error, "code", None) or ("bad_response" if isinstance(error, (ValueError, KeyError))
                                                     else type(error).__name__)
            rec = calllog.record(model=self.model, outcome="error", error_code=code, error=str(error), **common)
        else:
            finish = (reply.finish_reason or "").upper()
            complete = finish in ("", "STOP")
            rec = calllog.record(model=reply.model or self.model, cache_hit=reply.cached,
                                 input_tokens=reply.input_tokens, output_tokens=reply.output_tokens,
                                 thinking_tokens=reply.thinking_tokens,
                                 attempts=0 if reply.cached else reply.attempts,
                                 outcome="ok" if complete else "incomplete",
                                 error_code=None if complete else f"finish_{finish.lower()}", **common)
        self.call_log.write(rec)

    def _post(self, prompt: str, body: dict) -> Reply:
        """Send one request, retrying as the answer allows.

        HTTP 429 (rate limit): retried as long as the waits the API asks for add up to no more
        than RATE_LIMIT_PATIENCE seconds; every call to this model waits them out. Server
        errors, timeouts and the network: `max_attempts` attempts in all, with backoff. A 400
        naming an optional field this model refuses: once more without it.
        """
        notes: list[str] = []
        last = ""
        gate = self.in_flight if self.in_flight is not None else IN_FLIGHT
        attempt = failures = rate_limited = 0
        rate_waited = 0.0  # seconds this call has waited because of its own 429s
        while True:
            attempt += 1
            wait = max(self._pause_until, gate.paused_until(self.model)) - time.time()
            if wait > 0:
                self.sleep(wait)
            try:
                with gate:  # a free slot first: at most gate.limit calls on the wire in this process
                    status, raw, headers = self.transport(self.url(), self.headers(),
                                                          json.dumps(body).encode(), self.timeout)
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                status, raw, headers = 0, str(e).encode(), {}
            if status == 200:
                reply = self._read(raw)
                reply.attempts, reply.notes = attempt, notes + reply.notes
                return reply
            message = _error_message(raw)
            last = f"HTTP {status}: {message}" if status else f"network error: {message}"
            if status == 400:
                dropped = self._drop_unsupported(message)
                if dropped:
                    notes.append(f"API rejected {dropped}; retried without it")
                    body = self.body(prompt)
                    continue
                break
            if status not in RETRY_STATUS and status != 0:
                break
            if status == 429:
                if free_tier_quota(raw):
                    _flag_free_tier()
                rate_limited += 1
                asked = _retry_delay(raw, headers)
                delay = (max(1.0, asked) if asked is not None else min(30.0, 2.0 * 2 ** (rate_limited - 1)))
                delay += random.uniform(0, 1.0)
                if rate_waited + delay > RATE_LIMIT_PATIENCE:
                    notes.append(f"attempt {attempt}: {last[:120]}; gave up after {rate_waited:.0f}s of rate limits")
                    break
                rate_waited += delay
                with self._lock:
                    self._pause_until = max(self._pause_until, time.time() + delay)
                gate.pause(self.model, delay)  # the next attempt, and every call to this model, waits
                notes.append(f"attempt {attempt}: {last[:120]}; waited {delay:.0f}s")
                continue
            failures += 1
            delay = _retry_delay(raw, headers) or min(60.0, 2.0 * 2 ** (failures - 1))
            delay += random.uniform(0, 1.0)
            notes.append(f"attempt {attempt}: {last[:120]}; waited {delay:.0f}s")
            if failures >= self.max_attempts:
                break
            self.sleep(delay)
        raise ModelError(last or "model call failed", code=f"http_{status}" if status else "network")

    def _drop_unsupported(self, message: str) -> str | None:
        """Retry once without an optional field this model or API version does not accept."""
        text = message.lower()
        for word, field_name in (("thinking", "thinkingConfig"), ("schema", "responseJsonSchema")):
            if word in text:
                with self._lock:
                    if field_name in self._dropped:
                        continue
                    self._dropped.add(field_name)
                return field_name
        return None

    def _read(self, raw: bytes) -> Reply:
        return reply_from_response(json.loads(raw), self.model)

    # ---- cache ---------------------------------------------------------------------
    def _cache_key(self, body: dict) -> str:
        blob = json.dumps({"model": self.model, "body": body}, sort_keys=True)
        return hashlib.sha256(blob.encode()).hexdigest()[:32]

    def _cache_get(self, key: str) -> Reply | None:
        if not self.cache_dir:
            return None
        path = self.cache_dir / f"{key}.json"
        if not path.exists():
            return None
        d = json.loads(path.read_text())
        return Reply(text=d["text"], model=d.get("model", self.model), input_tokens=d.get("input_tokens"),
                     output_tokens=d.get("output_tokens"), thinking_tokens=d.get("thinking_tokens"),
                     finish_reason=d.get("finish_reason", ""), cached=True)

    def _cache_put(self, key: str, reply: Reply) -> None:
        if self.cache_dir:
            write_cache(self.cache_dir, key, reply)

    # ---- setup check ---------------------------------------------------------------
    def list_models(self) -> list[str]:
        """Model IDs this key can call (Gemini API key only)."""
        if self.backend != "api-key":
            raise ModelError("Listing models needs a Gemini API key.")
        req = urllib.request.Request(f"{os.environ.get('TRIALSIEVE_API_BASE', API_BASE)}/models?pageSize=200",
                                     headers={"x-goog-api-key": self.api_key})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read())
        except urllib.error.HTTPError as e:
            raise ModelError(f"HTTP {e.code}: {_error_message(e.read())}") from None
        return [m["name"].split("/", 1)[-1] for m in data.get("models", [])
                if "generateContent" in m.get("supportedGenerationMethods", [])]


def reply_from_response(data: dict, model: str) -> Reply:
    """One GenerateContentResponse (parsed JSON) as a Reply; thought parts are left out.

    Standard calls and Batch Mode answers (batch.py) both go through here, so an answer
    reads the same whichever way it came. `model` is used when the answer names none.
    """
    cands = data.get("candidates") or []
    if not cands:
        block = (data.get("promptFeedback") or {}).get("blockReason", "no candidates")
        raise ModelError(f"no answer from the model ({block})", code="blocked")
    cand = cands[0]
    parts = (cand.get("content") or {}).get("parts") or []
    text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
    usage = data.get("usageMetadata") or {}
    finish = cand.get("finishReason", "")
    notes = [f"finish reason {finish}"] if finish not in ("", "STOP") else []
    return Reply(text=text, model=data.get("modelVersion") or model,
                 input_tokens=usage.get("promptTokenCount"),
                 output_tokens=usage.get("candidatesTokenCount"),
                 thinking_tokens=usage.get("thoughtsTokenCount"),
                 finish_reason=finish, notes=notes)


def cacheable(reply: Reply) -> bool:
    """A complete answer; one cut off (MAX_TOKENS, SAFETY, ...) is never cached."""
    return reply.finish_reason in ("", "STOP")


def write_cache(cache_dir: str | Path, key: str, reply: Reply) -> bool:
    """Save an answer in the disk cache under its request's key, as every call does.

    Standard calls and Batch Mode answers both write here, so the files are the same.
    Returns False (and writes nothing) for an answer that was cut off.
    """
    if not cacheable(reply):
        return False
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    tmp = cache_dir / f".{key}.{threading.get_ident()}.tmp"
    tmp.write_text(json.dumps({"text": reply.text, "model": reply.model, "input_tokens": reply.input_tokens,
                               "output_tokens": reply.output_tokens, "thinking_tokens": reply.thinking_tokens,
                               "finish_reason": reply.finish_reason}))
    tmp.replace(cache_dir / f"{key}.json")
    return True


def _error_message(raw: bytes) -> str:
    try:
        d = json.loads(raw)
        return str((d.get("error") or {}).get("message") or d)[:300]
    except (ValueError, AttributeError):
        return raw.decode(errors="replace")[:300]


def _retry_delay(raw: bytes, headers: dict) -> float | None:
    """Seconds the API asks us to wait: Retry-After, or RetryInfo.retryDelay ("17s")."""
    for k, v in headers.items():
        if k.lower() == "retry-after":
            try:
                return float(v)
            except ValueError:
                pass
    try:
        details = (json.loads(raw).get("error") or {}).get("details") or []
    except (ValueError, AttributeError):
        return None
    for d in details:
        m = re.fullmatch(r"(\d+(?:\.\d+)?)s", str(d.get("retryDelay", "")))
        if m:
            return float(m.group(1))
    return None


def make_judge(prefer: str = "auto", prompt_version: str | None = None, **client_kwargs):
    """The judge the app and CLI use: Gemini when model access is set up, else the mock.

    prefer: "auto" (Gemini if configured), "gemini" (fail loudly if not), or "mock".
    prompt_version: default `judge.DEFAULT_PROMPT`.
    """
    from .judge import DEFAULT_PROMPT, LLMJudge, MockJudge

    prompt_version = prompt_version or DEFAULT_PROMPT

    if prefer == "mock" or (prefer == "auto" and not configured()):
        return MockJudge()
    client = GeminiClient(prompt_version=prompt_version, **client_kwargs)
    return LLMJudge(client, model=client.model, prompt_version=prompt_version)
