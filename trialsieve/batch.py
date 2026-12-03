"""Gemini Batch Mode for the evals: the same model calls at half price, answered later.

`python -m trialsieve evaluate ... --judge gemini --batch --max-usd 2` makes every model
call the run needs through Batch Mode, then scores the run the normal way, from the cache.
It works in rounds:

1. Collect. The evaluate code path runs with `Collector`, a client that answers from
   data/model_cache and, on a miss, records the exact request (its JSON body and its
   cache key) instead of calling. A collect pass loads no labels, writes no results,
   cache or call log, and never touches the held-out ledger.
2. Estimate. Input tokens come from each request's text (at the tokens per character of
   the answers already in the cache), output tokens from the cache's average answer for
   that step. A round whose estimate would take the run above --max-usd is not sent;
   without --max-usd the estimate is printed and nothing is sent.
3. Submit. One batch job per model and round, as a JSONL file sent through the Files API
   (never inline: on Dec 3, 2026 inline requests lost the nested answer schema and came
   back as {"verdicts": [null]}, while the same requests in a file came back right). The
   job's name goes in a small state file in data/batch_jobs/, so running the same command
   again picks the job up instead of paying for it twice.
4. Wait. Poll with backoff, printing the state, the counts and the minutes waited.
   Google's target is 24 hours and most jobs take minutes; a job not done in 48 hours
   expires. Ctrl-C stops the waiting, not the job.
5. Write. Each answer goes into data/model_cache under its key with its token counts,
   through the same code a standard call uses (`gemini.write_cache`), and into
   `<results>/batch_calls.jsonl` in the call-log format (tier "batch", batch price).

Then collect again: prompt v3's check step needs the v2 answers first, so it goes in the
second round, with one retry of any request the batch failed. A request goes in at most
two jobs per run, and the rounds end when a collect pass finds nothing left to ask.

The REST shapes follow Google's Batch Mode docs (aistudio.google.com/docs/batch-api, read
Dec 3, 2026): POST models/{model}:batchGenerateContent returns an operation named
batches/{id}; GET batches/{id} gives its state (BATCH_STATE_...) and, when done, the
answers in metadata.output (inlinedResponses, or a responsesFile to download), in the
order of the requests.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
import urllib.error
import urllib.request
from collections import Counter
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime
from pathlib import Path
from typing import Callable

from . import calllog, gemini, heldout
from .gemini import (API_BASE, DEFAULT_MODEL, REPO_ROOT, RETRY_STATUS, GeminiClient, ModelError, Reply,
                     _error_message, _retry_delay, cacheable, reply_from_response, write_cache)

STATE_DIR = REPO_ROOT / "data" / "batch_jobs"  # one small JSON per job sent; git ignores it
MAX_TRIES = 2  # a request goes in at most two jobs per run: the first and one retry
MAX_ROUNDS = 8  # collect passes per run, a hard stop
MAX_WAIT_S = 48 * 3600 + 15 * 60  # Google expires a job after 48 hours
POLL_FIRST_S, POLL_MAX_S = 10.0, 120.0
TERMINAL = ("SUCCEEDED", "FAILED", "CANCELLED", "EXPIRED")
# For the estimate when the cache has no answer of that kind yet (the held-out split). From
# the cached answers for TREC 2021 dev, prompt v3, MPNet's top 20, on Dec 3, 2026: 0.246
# tokens per character of prompt; v2 1,726 tokens in and 778 out per call; the check 2,056
# in and 136 out; 0.50 check calls per v2 answer. Rounded up a little.
DEFAULT_TOKENS_PER_CHAR = 0.25
DEFAULT_OUTPUT = {"judge": 800, "check": 150}
DEFAULT_CHECK_INPUT = 2100
DEFAULT_CHECK_RATE = 0.5


_sleep, _clock = time.sleep, time.time  # the waiting; tests swap them


def _say(message: str) -> None:
    print(message, flush=True)  # progress shows at once, even in a log file


class BatchError(RuntimeError):
    """The batch step cannot go on; the message says what to do. `status` is the HTTP status, if any."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class NotSent(BatchError):
    """Nothing was sent: no --max-usd, or the estimate is above it."""


class Deferred(ModelError):
    """What a collect pass raises to the judge for a request not in the cache (recorded, not called)."""


# ---- collect ---------------------------------------------------------------------------
@dataclass
class Pending:
    """One request a collect pass could not answer from the cache: exactly what a standard
    call would send, under the key its answer will be cached as."""

    key: str
    model: str
    body: dict
    step: str
    prompt_version: str
    patient_id: str | None
    chars: int  # the prompt's length, for the token estimate


@dataclass
class Seen:
    """What a collect pass learned from the answers already in the cache, for the estimate."""

    hits: dict = field(default_factory=dict)  # step -> [answers, prompt chars, input tokens, output tokens]
    first_answers: int = 0  # answers to the first step (judge) available to the pass
    checks: int = 0  # check-step calls the pass made (answered or not)

    def add(self, step: str, chars: int, reply: Reply) -> None:
        h = self.hits.setdefault(step, [0, 0, 0, 0])
        h[0] += 1
        if reply.input_tokens is not None:
            h[1] += chars
            h[2] += reply.input_tokens
        h[3] += (reply.output_tokens or 0) + (reply.thinking_tokens or 0)

    def tokens_per_char(self) -> float | None:
        chars, tokens = sum(h[1] for h in self.hits.values()), sum(h[2] for h in self.hits.values())
        return tokens / chars if chars and tokens else None

    def avg_output(self, step: str) -> float | None:
        h = self.hits.get(step)
        return h[3] / h[0] if h and h[0] else None

    def avg_input(self, step: str) -> float | None:
        h = self.hits.get(step)
        return h[2] / h[0] if h and h[0] and h[2] else None


def _no_network(*_args, **_kwargs):
    raise ModelError("a collect pass never calls the model")


class Collector(GeminiClient):
    """The collect pass's client: answers from the cache, records every miss, never calls.

    It is a GeminiClient, so it builds each request exactly as a standard call does,
    including the per-step settings the judge applies through `judge.client_variant` (the
    check step's answer schema, model, thinking level): the keys and bodies it records are
    the ones a standard run would send. `held` holds answers Batch Mode returned that the
    cache does not keep (cut off, or blocked); they count as answered.
    """

    def __init__(self, held: dict | None = None, **kw):
        kw.setdefault("cache_dir", gemini.DEFAULT_CACHE)
        super().__init__(api_key="collect-pass-no-key", transport=_no_network, call_log=None, **kw)
        self.pending: dict[str, Pending] = {}
        self.held = held if held is not None else {}
        self.seen = Seen()
        self._collect_lock = threading.Lock()

    def __call__(self, prompt: str) -> Reply:
        body = self.body(prompt)
        key = self._cache_key(body)
        reply = self._cache_get(key)
        held = None if reply is not None else self.held.get(key)
        with self._collect_lock:
            if self.step == "check":
                self.seen.checks += 1
            if reply is not None:
                self.seen.add(self.step, len(prompt), reply)
            elif held is None:
                self.pending.setdefault(key, Pending(key, self.model, body, self.step, self.prompt_version,
                                                     self.patient_id, len(prompt)))
            if self.step == "judge" and (reply is not None or isinstance(held, Reply)):
                self.seen.first_answers += 1
        if reply is not None:
            return reply
        if isinstance(held, Exception):
            raise held
        if held is not None:
            return held
        raise Deferred("not in the model cache yet: recorded for Batch Mode", code="deferred")


# ---- estimate --------------------------------------------------------------------------
def _usd(model: str, input_tokens: float, output_tokens: float, tier: str) -> float:
    """Price at this tier; a model with no price is priced as the default model."""
    cost = calllog.token_cost(model, round(input_tokens), round(output_tokens), tier=tier)
    if cost is None:
        cost = calllog.token_cost(DEFAULT_MODEL, round(input_tokens), round(output_tokens), tier=tier)
    return cost or 0.0


@dataclass
class Estimate:
    requests: int
    input_tokens: int
    output_tokens: int
    usd: float  # at the batch price
    standard_usd: float  # the same calls at the standard price
    checks: int = 0  # check calls predicted after this round (prompt v3)
    checks_usd: float = 0.0

    @property
    def total_usd(self) -> float:
        return self.usd + self.checks_usd


def estimate(pending: list[Pending], seen: Seen, check_model: str | None = None) -> Estimate:
    """What these requests cost in Batch Mode: input tokens from each request's text, output
    tokens from the cache's average answer for that step. With `check_model` (a two-step
    prompt), also the check calls the first-step answers will need, at the rate seen in
    the cache."""
    ratio = seen.tokens_per_char() or DEFAULT_TOKENS_PER_CHAR
    tin = tout = 0.0
    usd = std = 0.0
    for p in pending:
        i = p.chars * ratio
        o = seen.avg_output(p.step) or DEFAULT_OUTPUT.get(p.step, DEFAULT_OUTPUT["judge"])
        tin, tout = tin + i, tout + o
        usd += _usd(p.model, i, o, "batch")
        std += _usd(p.model, i, o, "standard")
    est = Estimate(len(pending), round(tin), round(tout), round(usd, 6), round(std, 6))
    if check_model:
        first = sum(1 for p in pending if p.step == "judge")
        rate = seen.checks / seen.first_answers if seen.first_answers >= 10 else DEFAULT_CHECK_RATE
        est.checks = round(first * rate)
        per = _usd(check_model, seen.avg_input("check") or DEFAULT_CHECK_INPUT,
                   seen.avg_output("check") or DEFAULT_OUTPUT["check"], "batch")
        est.checks_usd = round(est.checks * per, 6)
    return est


# ---- the REST calls --------------------------------------------------------------------
Transport = Callable[[str, str, dict, bytes | None, float], tuple[int, bytes, dict]]


def _urllib(method: str, url: str, headers: dict, body: bytes | None, timeout: float) -> tuple[int, bytes, dict]:
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read(), dict(resp.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers or {})


def _header(headers: dict, name: str) -> str | None:
    return next((v for k, v in headers.items() if k.lower() == name.lower()), None)


class BatchAPI:
    """Batch Mode's REST calls with a Gemini API key, standard library only.

    `transport(method, url, headers, body, timeout) -> (status, body, headers)`; the tests
    pass a fake one. Reads (state, results, list) are retried on rate limits, server and
    network errors. Creating a job is not idempotent, so `create` never sends a job twice
    without first looking for it (`find`).
    """

    def __init__(self, api_key: str, transport: Transport | None = None,
                 sleep: Callable[[float], None] = time.sleep, base: str | None = None):
        self.api_key = api_key
        self.transport = transport or _urllib
        self.sleep = sleep
        self.base = (base or os.environ.get("TRIALSIEVE_API_BASE") or API_BASE).rstrip("/")
        root, version = self.base.rsplit("/", 1)
        self.upload_base, self.download_base = f"{root}/upload/{version}", f"{root}/download/{version}"

    def _call(self, method: str, url: str, body: bytes | None = None, headers: dict | None = None,
              tries: int = 5, timeout: float = 120.0) -> tuple[int, bytes, dict]:
        h = {"x-goog-api-key": self.api_key, **(headers or {})}
        last, status = "", 0
        for attempt in range(1, tries + 1):
            try:
                status, raw, rh = self.transport(method, url, h, body, timeout)
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                status, raw, rh = 0, str(e).encode(), {}
            if 200 <= status < 300:
                return status, raw, rh
            last = f"HTTP {status}: {_error_message(raw)}" if status else f"network error: {_error_message(raw)}"
            if status and status not in RETRY_STATUS:
                break
            if attempt < tries:
                self.sleep(_retry_delay(raw, rh) or min(60.0, 2.0 * 2 ** (attempt - 1)))
        raise BatchError(last, status)

    def get(self, name: str) -> dict:
        return json.loads(self._call("GET", f"{self.base}/{name}", timeout=300)[1])

    def find(self, display_name: str, skip: set | frozenset = frozenset(), pages: int = 5) -> dict | None:
        """The newest job with this display name that has not failed and is not in `skip`, if
        Google lists one."""
        token, found = "", []
        for _ in range(pages):
            url = f"{self.base}/batches?pageSize=100" + (f"&pageToken={token}" if token else "")
            data = json.loads(self._call("GET", url)[1])
            found += [op for op in data.get("operations") or []
                      if (op.get("metadata") or {}).get("displayName") == display_name
                      and op.get("name") not in skip
                      and job_state(op) not in ("FAILED", "CANCELLED", "EXPIRED")]
            token = data.get("nextPageToken") or ""
            if not token:
                break
        return max(found, key=lambda op: (op.get("metadata") or {}).get("createTime") or "", default=None)

    def upload(self, data: bytes, display_name: str) -> str:
        """Send a JSONL file through the Files API (a resumable upload); returns its name, files/..."""
        start = {"X-Goog-Upload-Protocol": "resumable", "X-Goog-Upload-Command": "start",
                 "X-Goog-Upload-Header-Content-Length": str(len(data)),
                 "X-Goog-Upload-Header-Content-Type": "application/jsonl", "Content-Type": "application/json"}
        _, _, headers = self._call("POST", f"{self.upload_base}/files",
                                   json.dumps({"file": {"displayName": display_name}}).encode(), start)
        url = _header(headers, "x-goog-upload-url")
        if not url:
            raise BatchError("the Files API sent no upload URL")
        _, raw, _ = self._call("POST", url, data, {"Content-Length": str(len(data)), "X-Goog-Upload-Offset": "0",
                                                    "X-Goog-Upload-Command": "upload, finalize"},
                               tries=1, timeout=900)
        name = (json.loads(raw).get("file") or {}).get("name")
        if not name:
            raise BatchError("the Files API did not name the uploaded file")
        return name

    def download(self, file_name: str) -> bytes:
        return self._call("GET", f"{self.download_base}/{file_name}:download?alt=media", timeout=900)[1]

    def create(self, model: str, display_name: str, requests: list[tuple[str, dict]],
               skip: set | frozenset = frozenset()) -> tuple[dict, str, int]:
        """Send one batch job: the requests as a JSONL file ({"key", "request"} per line), then
        the job. Returns (the operation Google sent back, the input file's name, its bytes).
        `skip`: names of jobs with this display name that must not be taken for this one.

        Never inline: on Dec 3, 2026 inline requests lost the nested part of
        responseJsonSchema (the answers came back as {"verdicts": [null]}, or as a flat list
        of strings without the thinking setting), while the same requests in a file, and as
        standard calls, came back right.
        """
        lines = "".join(json.dumps({"key": key, "request": body}) + "\n" for key, body in requests).encode()
        source, size = self.upload(lines, display_name), len(lines)
        payload = json.dumps({"batch": {"displayName": display_name, "inputConfig": {"fileName": source}}}).encode()
        url = f"{self.base}/models/{model}:batchGenerateContent"
        for attempt in range(1, 5):
            try:
                return json.loads(self._call("POST", url, payload, {"Content-Type": "application/json"},
                                             tries=1, timeout=900)[1]), source, size
            except BatchError as e:
                if attempt == 4 or (e.status and e.status not in RETRY_STATUS):
                    raise
                if e.status == 429:  # refused before it was made: safe to send again
                    self.sleep(min(60.0, 10.0 * 2 ** (attempt - 1)))
                    continue
                # A network or server error may hide a job Google did make: look before sending again.
                self.sleep(15.0)
                try:
                    found = self.find(display_name, skip=skip)
                except BatchError:
                    raise BatchError(f"{e}. Google may have made the job anyway, and listing jobs failed too; "
                                     "run the same command again in a minute: it looks for the job before "
                                     "sending a new one.", e.status) from None
                if found is not None:
                    return found, source, size
        raise BatchError("could not send the batch job")  # not reached


# ---- reading a job ---------------------------------------------------------------------
def job_state(op: dict) -> str:
    """PENDING, RUNNING, SUCCEEDED, FAILED, CANCELLED or EXPIRED (Google sends BATCH_STATE_...;
    its SDKs say JOB_STATE_...)."""
    state = str((op.get("metadata") or {}).get("state") or op.get("state") or "")
    for prefix in ("BATCH_STATE_", "JOB_STATE_"):
        if state.startswith(prefix):
            state = state[len(prefix):]
    if op.get("done") and state not in TERMINAL:
        state = "FAILED" if op.get("error") else "SUCCEEDED"
    return state or "PENDING"


def job_counts(op: dict) -> dict:
    stats = (op.get("metadata") or {}).get("batchStats") or {}
    out = {}
    for name, field_name in (("requests", "requestCount"), ("succeeded", "successfulRequestCount"),
                             ("failed", "failedRequestCount"), ("pending", "pendingRequestCount")):
        try:
            out[name] = int(stats.get(field_name) or 0)
        except (TypeError, ValueError):
            out[name] = 0
    return out


def job_output(op: dict) -> tuple[list | None, str | None]:
    """(inline answers, None) or (None, the answers file's name). The docs show the output
    in metadata.output, response.output and response; all three are read."""
    meta, resp = op.get("metadata") or {}, op.get("response") or {}
    for out in (meta.get("output"), resp.get("output"), resp):
        if not isinstance(out, dict):
            continue
        inline = out.get("inlinedResponses")
        if isinstance(inline, dict):
            inline = inline.get("inlinedResponses")
        if isinstance(inline, list):
            return inline, None
        if out.get("responsesFile"):
            return None, out["responsesFile"]
    return None, None


def job_results(op: dict, keys: list[str], download: Callable[[str], bytes]) -> dict[str, dict]:
    """Each request's answer, by key: {"response": {...}} or {"error": {...}}. Google echoes
    each request's key; where it does not, answers come in the order of the requests."""
    inline, file_name = job_output(op)
    if inline is None and file_name:
        inline = [json.loads(line) for line in download(file_name).decode().splitlines() if line.strip()]
    items = inline or []
    wanted, out = set(keys), {}
    for i, item in enumerate(items):
        if not isinstance(item, dict):
            continue
        key = item.get("key") or (item.get("metadata") or {}).get("key")
        if key is None and len(items) == len(keys):
            key = keys[i]
        if key not in wanted:
            continue
        if isinstance(item.get("response"), dict):
            out[key] = {"response": item["response"]}
        elif "candidates" in item or "promptFeedback" in item:
            out[key] = {"response": item}
        else:
            out[key] = {"error": item.get("error") or item.get("status") or {"message": "no answer"}}
    return out


# ---- state files -----------------------------------------------------------------------
@dataclass
class Job:
    """One batch job this code sent, as saved in data/batch_jobs/<id>.json."""

    name: str  # batches/...
    model: str
    display_name: str
    keys: list[str]  # cache keys, in request order
    meta: dict  # key -> [step, prompt_version, patient_id], for the call log
    created_utc: str
    source: str  # the input file's name ("found": picked up by its display name)
    estimate_usd: float
    command: str = ""
    status: str = "submitted"  # until every answer is written; then "collected"
    state: str = ""  # Google's last word
    answered: int = 0
    failed: int = 0
    spent_usd: float = 0.0
    minutes: float | None = None  # from sending to done

    @classmethod
    def load(cls, path: Path) -> "Job":
        d = json.loads(path.read_text())
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})

    def path(self, state_dir: Path) -> Path:
        return Path(state_dir) / f"{self.name.split('/')[-1]}.json"

    def save(self, state_dir: Path) -> Path:
        path = self.path(state_dir)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f".{path.name}.tmp")
        tmp.write_text(json.dumps(asdict(self), indent=1) + "\n")
        tmp.replace(path)
        return path


def load_jobs(state_dir: Path) -> list[Job]:
    """Every job this code sent and saved."""
    jobs = []
    for path in sorted(Path(state_dir).glob("*.json")):
        try:
            jobs.append(Job.load(path))
        except (OSError, ValueError, TypeError):
            continue
    return jobs


def open_jobs(state_dir: Path) -> list[Job]:
    """Jobs sent whose answers are not all written yet."""
    return [j for j in load_jobs(state_dir) if j.status == "submitted"]


def _utc(ts: str | None) -> float | None:
    """Seconds since 1970 for an RFC 3339 time; Google may send nanoseconds, Python reads micro."""
    text = str(ts or "").replace("Z", "+00:00")
    if "." in text:
        head, rest = text.split(".", 1)
        digits = len(rest) - len(rest.lstrip("0123456789"))
        text = f"{head}.{rest[:min(digits, 6)]}{rest[digits:]}" if digits else head + rest
    try:
        return datetime.fromisoformat(text).timestamp()
    except ValueError:
        return None


def _n(count: int, word: str) -> str:
    return f"{count:,} {word}{'s' if count != 1 else ''}"


def _et_clock() -> str:
    """The time of day in New York, e.g. "12:07 PM EST"."""
    return heldout.now_et().split(" ", 1)[-1]


# ---- the rounds ------------------------------------------------------------------------
@dataclass
class Report:
    """What the batch step did: for the console, metrics.json and the scoring pass."""

    rounds: int = 0
    jobs: list = field(default_factory=list)  # one dict per job
    answered: int = 0
    failed: int = 0  # failed answers, retries included
    spent_usd: float = 0.0
    standard_usd: float = 0.0  # the same answers at the standard price
    estimate_usd: float = 0.0  # the sum of the estimates of the jobs sent
    wait_minutes: float = 0.0
    leftover: list = field(default_factory=list)  # keys still without an answer after the rounds
    held: dict = field(default_factory=dict)  # key -> Reply or ModelError: answers the cache does not keep
    log: str = ""

    def to_dict(self) -> dict:
        return {"rounds": self.rounds, "jobs": self.jobs, "answered": self.answered, "failed": self.failed,
                "spent_usd": round(self.spent_usd, 6), "standard_price_usd": round(self.standard_usd, 6),
                "estimate_usd": round(self.estimate_usd, 6), "wait_minutes": round(self.wait_minutes, 1),
                "unanswered": len(self.leftover), "not_cached": len(self.held), "log": self.log}


class BatchRun:
    """The collect, estimate, submit, wait and write rounds of `evaluate --batch`.

    `collect(collector)` runs the evaluate code path once with the given client.
    """

    def __init__(self, collect: Callable[[Collector], None], *, max_usd: float | None, log_path: str | Path,
                 two_step: bool = False, tag: str = "", command: str = "", api: BatchAPI | None = None,
                 check: Callable[[str], str | None] | None = None,
                 collector_kw: dict | None = None, state_dir: str | Path | None = None,
                 cache_dir: str | Path | None = None,
                 sleep: Callable[[float], None] | None = None, clock: Callable[[], float] | None = None,
                 say: Callable[[str], None] | None = None):
        self.collect = collect
        self.check = check  # why a complete answer is unusable (judge.answer_problem), or None
        self.max_usd = max_usd
        self.log_path = Path(log_path)
        self.two_step = two_step
        self.tag = tag
        self.command = command
        self._api = api
        self.state_dir = Path(state_dir or STATE_DIR)
        self.cache_dir = Path(cache_dir or gemini.DEFAULT_CACHE)
        self.collector_kw = {"cache_dir": self.cache_dir, **(collector_kw or {})}
        self.sleep, self.clock, self.say = sleep or _sleep, clock or _clock, say or _say
        self.report = Report(log=str(self.log_path))
        self.tries: Counter = Counter()
        self.traces: dict = {}  # patient -> trace id in the batch call log
        self.call_log = calllog.CallLog(self.log_path)

    @property
    def api(self) -> BatchAPI:
        if self._api is None:
            gemini.load_dotenv()
            key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
            if not key:
                raise BatchError("Batch Mode needs a Gemini API key (GEMINI_API_KEY, or `python -m trialsieve "
                                 "set-key`); Vertex AI batch jobs are not supported here.")
            self._api = BatchAPI(key, sleep=self.sleep)
        return self._api

    def run(self) -> Report:
        r = self.report
        pending: dict[str, Pending] = {}
        for round_no in range(1, MAX_ROUNDS + 2):
            collector = Collector(held=r.held, **self.collector_kw)
            self.collect(collector)
            pending = collector.pending
            if not pending or round_no > MAX_ROUNDS:
                break
            resumed = [j for j in open_jobs(self.state_dir) if set(j.keys) & pending.keys()]
            if resumed:  # sent by an earlier run of this command that stopped: wait for it, not pay again
                for job in resumed:
                    self.say(f"Batch: {job.name} ({len(job.keys):,} requests, sent {job.created_utc}) is already "
                             "at Google for these requests; picking it up.")
                    self._finish(job)
                    for key in job.keys:
                        self.tries[key] += 1
                continue
            todo = [p for p in pending.values() if self.tries[p.key] < MAX_TRIES]
            if not todo:
                break
            r.rounds += 1
            self._send(todo, collector.seen, r.rounds)
        r.leftover = sorted(pending)
        n = len(r.jobs)
        if n:
            self.say(f"Batch Mode: {n} job{'s' if n != 1 else ''} in {r.rounds} round{'s' if r.rounds != 1 else ''}, "
                     f"{r.answered:,} answers, {r.failed} failed; spent ${r.spent_usd:.4f} "
                     f"(${r.standard_usd:.4f} at the standard price; estimate ${r.estimate_usd:.4f}); "
                     f"waited {r.wait_minutes:.0f} min.")
        if r.leftover:
            self.say(f"Batch Mode: {len(r.leftover)} requests still have no answer.")
        return r

    # ---- one round ----
    def _send(self, todo: list[Pending], seen: Seen, round_no: int) -> None:
        r = self.report
        check_model = None
        if self.two_step:
            check_model = os.environ.get("TRIALSIEVE_CHECK_MODEL") or todo[0].model
        est = estimate(todo, seen, check_model)
        steps = Counter(p.step for p in todo)
        retries = sum(1 for p in todo if self.tries[p.key])
        self.say(f"Batch round {round_no}: {_n(est.requests, 'request')} ("
                 + ", ".join(f"{s} {n:,}" for s, n in sorted(steps.items()))
                 + (f"; {retries} of them retries" if retries else "")
                 + f"), about {est.input_tokens:,} tokens in and {est.output_tokens:,} out: about ${est.usd:.4f} "
                 f"in Batch Mode (${est.standard_usd:.4f} standard)."
                 + (f" After it, about {est.checks:,} check call{'s' if est.checks != 1 else ''}, about "
                    f"${est.checks_usd:.4f}." if est.checks else ""))
        budget = "" if self.max_usd is None else f"; --max-usd {self.max_usd:.2f}"
        self.say(f"  Spent so far in this run ${r.spent_usd:.4f}{budget}.")
        if self.max_usd is None:
            raise NotSent(f"Nothing sent: add --max-usd (for example {max(0.05, 1.25 * est.total_usd):.2f}) to send "
                          f"this batch. Estimate about ${est.total_usd:.4f} for the run's remaining calls.")
        if r.spent_usd + est.total_usd > self.max_usd:
            raise NotSent(f"Nothing sent: the estimate (${est.total_usd:.4f}, plus ${r.spent_usd:.4f} spent) is "
                          f"above --max-usd {self.max_usd:.2f}.")
        by_model: dict[str, list[Pending]] = {}
        for p in todo:
            by_model.setdefault(p.model, []).append(p)
        for model, group in by_model.items():
            share = est.usd * len(group) / len(todo)
            job = self._submit(model, group, share)
            r.estimate_usd += share
            self._finish(job)
            for p in group:
                self.tries[p.key] += 1

    def _submit(self, model: str, group: list[Pending], estimate_usd: float) -> Job:
        keys = [p.key for p in group]
        digest = hashlib.sha256(json.dumps([model, sorted(keys)]).encode()).hexdigest()[:12]
        display = f"trialsieve-{self.tag or 'eval'}-{len(keys)}req-{digest}"
        meta = {p.key: [p.step, p.prompt_version, p.patient_id] for p in group}
        api = self.api
        # The same requests sent before, by a run that stopped before saving the job's name. A
        # job already written is skipped: these requests are back because its answers failed
        # or are not kept in the cache, so they are asked again.
        collected = {j.name for j in load_jobs(self.state_dir) if j.status == "collected"}
        try:
            op = api.find(display, skip=collected)
        except BatchError:
            op = None
        found = op is not None
        if found:
            source, size = "found", 0
        else:
            op, source, size = api.create(model, display, [(p.key, p.body) for p in group], skip=collected)
        name = op.get("name") or (op.get("metadata") or {}).get("name")
        if not name:
            raise BatchError(f"Google sent no job name: {json.dumps(op)[:300]}")
        created = (op.get("metadata") or {}).get("createTime") or calllog.utc_now()
        job = Job(name=name, model=model, display_name=display, keys=keys, meta=meta, created_utc=created,
                  source=source, estimate_usd=round(estimate_usd, 6), command=self.command,
                  state=job_state(op))
        path = job.save(self.state_dir)
        if found:
            self.say(f"  {name} is already at Google with these requests (sent by a run that stopped); "
                     f"picking it up ({path}).")
        else:
            mb = f"{size / 1e6:.1f} MB" if size >= 100_000 else f"{size / 1e3:.0f} KB"
            self.say(f"  Sent {name} at {_et_clock()}: {_n(len(keys), 'request')} in {source} ({mb}). If this stops, run the "
                     f"same command again to pick it up ({path}).")
        return job

    def _wait(self, job: Job) -> dict:
        path = job.path(self.state_dir)
        sent = _utc(job.created_utc) or self.clock()
        delay, failures = POLL_FIRST_S, 0
        try:
            while True:
                try:
                    op = self.api.get(job.name)
                    failures = 0
                except BatchError as e:
                    failures += 1
                    if failures >= 5:
                        raise BatchError(f"Could not reach Google to check {job.name} ({e}). The job keeps "
                                         f"running; run the same command again to pick it up ({path}).") from None
                    op = None
                minutes = max(0.0, (self.clock() - sent) / 60)
                if op is not None:
                    state, c = job_state(op), job_counts(op)
                    done = c["succeeded"] + c["failed"]
                    self.say(f"  {_et_clock()}  {job.name}: {state.lower()}"
                             + (f", {done:,} of {c['requests']:,} done, {c['failed']} failed" if c["requests"] else "")
                             + f"; {minutes:.0f} min since it was sent")
                    if state in TERMINAL:
                        job.minutes = round(minutes, 1)
                        return op
                if self.clock() - sent > MAX_WAIT_S:
                    raise BatchError(f"{job.name} is still not done 48 hours after it was sent; Google should have "
                                     "expired it. Run the same command again to look once more.")
                self.sleep(delay)
                delay = min(delay * 1.5, POLL_MAX_S)
        except KeyboardInterrupt:
            raise BatchError(f"Stopped waiting. {job.name} keeps running at Google; run the same command again to "
                             f"pick it up ({path}).") from None

    def _finish(self, job: Job) -> None:
        """Wait for a job, then write each answer to the cache and the batch call log."""
        r = self.report
        op = self._wait(job)
        job.state = job_state(op)
        results = job_results(op, job.keys, self.api.download)
        if job.state != "SUCCEEDED":
            err = (op.get("error") or {}).get("message") or ""
            self.say(f"  {job.name} ended {job.state.lower()}" + (f": {err[:200]}" if err else "")
                     + (f"; {len(results)} answers came back." if results else "."))
        answered = failed = again = 0
        held_before = len(r.held)
        spent = standard = 0.0
        for key in job.keys:
            step, prompt_version, patient = (job.meta.get(key) or ["judge", "", None])[:3]
            if (self.cache_dir / f"{key}.json").exists():
                continue  # written by an earlier run that stopped half way, or answered since
            attempt = self.tries[key] + 1
            common = dict(trace_id=self.traces.setdefault(patient, calllog.new_id()), prompt_version=prompt_version,
                          step=step, ts=calllog.utc_now(), patient_id=patient, latency_ms=None, tier="batch",
                          attempts=attempt)
            item = results.get(key)
            if item is None or "error" in item:
                err = (item or {}).get("error") or {}
                code = err.get("code") if isinstance(err, dict) else None
                msg = (err.get("message") if isinstance(err, dict) else str(err)) or f"no answer (job {job.state.lower()})"
                self.call_log.write(calllog.record(model=job.model, outcome="error", error=msg,
                                                   error_code=f"batch_{code}" if code else "batch_no_answer",
                                                   **common))
                failed += 1
                again += attempt < MAX_TRIES
                continue
            try:
                reply = reply_from_response(item["response"], job.model)
            except ModelError as e:  # blocked: an answer, as a standard call would get it
                r.held[key] = e
                self.call_log.write(calllog.record(model=job.model, outcome="error", error_code=e.code,
                                                   error=str(e), **common))
                answered += 1
                continue
            tokens = dict(model=reply.model or job.model, input_tokens=reply.input_tokens,
                          output_tokens=reply.output_tokens, thinking_tokens=reply.thinking_tokens)
            problem = self.check(reply.text) if self.check and cacheable(reply) else None
            if problem:  # billed, but no answer: never cached; sent once more like a failure
                rec = calllog.record(outcome="incomplete", error_code="bad_answer", error=problem, **tokens, **common)
                failed += 1
                again += attempt < MAX_TRIES
            else:
                complete = write_cache(self.cache_dir, key, reply)
                if not complete:  # cut off: not cached, as with a standard call; the scoring pass gets it as is
                    r.held[key] = reply
                finish = (reply.finish_reason or "").lower()
                rec = calllog.record(outcome="ok" if complete else "incomplete",
                                     error_code=None if complete else f"finish_{finish}", **tokens, **common)
                answered += 1
            self.call_log.write(rec)
            spent += rec["cost_usd"] or 0.0
            standard += calllog.list_cost(rec) or 0.0
        job.status, job.answered, job.failed, job.spent_usd = "collected", answered, failed, round(spent, 6)
        job.save(self.state_dir)
        r.answered += answered
        r.failed += failed
        r.spent_usd += spent
        r.standard_usd += standard
        r.wait_minutes += job.minutes or 0.0
        r.jobs.append({"name": job.name, "model": job.model, "requests": len(job.keys), "source": job.source,
                       "state": job.state, "answered": answered, "failed": failed, "minutes": job.minutes,
                       "estimate_usd": job.estimate_usd, "spent_usd": job.spent_usd})
        kept_out = len(r.held) - held_before
        self.say(f"  {job.name}: {answered:,} answers"
                 + (f" ({kept_out} cut off or blocked: not cached, as with a standard call)" if kept_out else "")
                 + f", {failed} failed"
                 + (f" ({again} to send again in the next round; a request goes in two jobs at most)" if failed else "")
                 + f"; spent ${spent:.4f} (${standard:.4f} at the standard price; estimate ${job.estimate_usd:.4f}).")


def fill_cache(collect: Callable[[Collector], None], **kw) -> Report:
    """Run the batch rounds (see BatchRun) and return what they did."""
    return BatchRun(collect, **kw).run()


def held_reply(answer: Reply | ModelError) -> Reply:
    """An answer Batch Mode got but the cache does not keep, as the scoring pass gets it."""
    if isinstance(answer, Exception):
        raise answer
    return replace(answer, cached=True)  # paid for in the batch step, not in this pass
