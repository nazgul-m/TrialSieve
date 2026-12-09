"""A screen runs in the background, so its page can show how far it is and a second click joins it.

    POST /                   starts the screen (or finds the one this click belongs to) and
                             sends the browser to /screen/<trace>
    GET /screen/<trace>      the screen's progress while it runs, then its results (or what
                             went wrong, with the form)
    GET /api/screen/<trace>  the same as JSON: state, stage, trials checked, seconds so far;
                             the page asks for it about every 0.7 seconds

Dec 8, the TA: a first run took minutes with no sign of progress, so he kept clicking, and
every click started another screen. Now one click is one screen, on the server as well as
in the page (whose script disables the button after the first click):

- the same form sent twice (a double click, a reload of the POST) carries the same trace,
  so it goes to the screen that trace started, running or done;
- a form with the same inputs as a screen still running (another tab, the form sent again)
  joins that screen instead of starting a second one;
- a trace whose screen failed, or that comes back with other inputs, starts a new screen
  under a new trace, so trying again after an error works.

The last KEEP finished screens stay in memory, so their pages keep working while the server
runs; a screen still running is never dropped.
"""
from __future__ import annotations

import threading
import time
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Callable

from trialsieve import calllog

KEEP = 50  # finished screens kept, so their pages keep working while the server runs


def screen_key(values: dict, radius_miles: float, top_k: int) -> tuple:
    """What makes two screens the same: the note (spacing aside), the condition, the place, the
    radius and top_k as numbers, and every other field of the form except its trace and the
    example picker (so a field added later, such as the patient's age, counts too)."""
    rest = tuple(sorted((k, " ".join(str(v or "").split())) for k, v in values.items()
                        if k not in ("trace", "example", "radius", "top_k")))
    return (("radius_miles", float(radius_miles)), ("top_k", int(top_k))) + rest


@dataclass
class Job:
    """One screen: its form, what it is doing now, and its result or the error it stopped on."""

    trace: str
    key: tuple
    values: dict  # the form as sent, with this screen's trace
    state: str = "running"  # "running", "done" or "error"
    progress: tuple = ("Starting", 0, 0)  # (stage in plain words, trials checked, trials to check)
    started: float = field(default_factory=time.monotonic)
    finished: float | None = None
    result: object = None  # the pipeline's Result, once done
    error: BaseException | None = None
    clicks: int = 1  # forms sent that reached this screen: 2 after a double click

    def update(self, stage: str, done: int = 0, total: int = 0) -> None:
        """The pipeline's progress callback."""
        self.progress = (stage, done, total)  # one assignment: a reader never sees half of it

    def seconds(self) -> float:
        return (self.finished if self.finished is not None else time.monotonic()) - self.started


class Jobs:
    """The screens this server has run: every one still running, and the last `keep` finished."""

    def __init__(self, keep: int = KEEP):
        self.keep = keep
        self._jobs: OrderedDict[str, Job] = OrderedDict()
        self._used: set[str] = set()  # every trace a screen has had: a trace is one screen
        self._lock = threading.Lock()

    def get(self, trace: str) -> Job | None:
        with self._lock:
            return self._jobs.get(trace)

    def running(self) -> int:
        with self._lock:
            return sum(1 for j in self._jobs.values() if j.state == "running")

    def start(self, trace: str, key: tuple, values: dict, work: Callable[[Job], object]) -> tuple[Job, bool]:
        """The screen for this click, and whether it is new: the trace's own screen when the
        inputs match and it did not fail; else a running screen with the same inputs; else a
        new screen that runs `work(job)` in a thread of its own."""
        with self._lock:
            job = self._jobs.get(trace)
            if job is not None and job.key == key and job.state != "error":
                job.clicks += 1
                return job, False
            twin = next((j for j in self._jobs.values() if j.state == "running" and j.key == key), None)
            if twin is not None:
                twin.clicks += 1
                return twin, False
            if not trace or trace in self._used:
                trace = calllog.new_id()
            self._used.add(trace)
            job = Job(trace, key, dict(values, trace=trace))
            self._jobs[trace] = job
            self._trim()
        threading.Thread(target=self._run, args=(job, work), name=f"screen-{trace}", daemon=True).start()
        return job, True

    def _run(self, job: Job, work: Callable[[Job], object]) -> None:
        try:
            job.result, state = work(job), "done"
        except BaseException as problem:  # noqa: BLE001 - the screen's page says what went wrong
            job.error, state = problem, "error"
        job.finished = time.monotonic()
        with self._lock:
            job.state = state  # last: whoever sees the screen finished also sees its result
            self._trim()

    def _trim(self) -> None:
        """Drop the oldest finished screens past `keep` (the lock is held)."""
        finished = [t for t, j in self._jobs.items() if j.state != "running"]
        for t in finished[:max(0, len(finished) - self.keep)]:
            del self._jobs[t]
