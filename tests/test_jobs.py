"""A screen in the background: progress on its own page, one screen per click, several screens at once.

Dec 8, the TA: a first run took minutes with no sign of progress, every click started another
screen, and 12 screens at once lost 31 of 194 model calls. Offline: made-up ClinicalTrials.gov
answers (test_panel's), a fake Gemini behind the real client, no network, no key.
"""
from __future__ import annotations

import html
import http.client
import json
import threading
import time
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import pytest

from app import serve
from app.examples import load as load_examples
from app.geo import Place
from app.jobs import Jobs
from app.ranker import NearestFirst
from app.serve import REFRESH, make_server
from trialsieve import calllog, gemini
from trialsieve.gemini import make_judge

from test_app import paged_answers
from test_panel import offline  # noqa: F401 - the fixture: made-up ClinicalTrials.gov answers, no network
from test_smoke import finished, get, running, tiles

NOTE = load_examples()[0].note  # Brooklyn NY 11215, a woman: 12 of test_panel's trials are open to her
FORM = {"note": NOTE, "condition": "breast cancer", "location": "11215", "radius": "50", "top_k": "5"}
NO_VERDICTS = json.dumps({  # every rule stays unknown, so nothing is checked twice: one call per trial
    "candidates": [{"content": {"parts": [{"text": '{"verdicts": []}'}]}, "finishReason": "STOP"}],
    "usageMetadata": {"promptTokenCount": 1000, "candidatesTokenCount": 200},
    "modelVersion": "gemini-3.5-flash-lite"}).encode()
FREE_TIER_429 = json.dumps({"error": {  # the shape of Gemini's answer when a free-tier quota runs out
    "code": 429, "status": "RESOURCE_EXHAUSTED",
    "message": "You exceeded your current quota, please check your plan and billing details. * Quota exceeded "
               "for metric: generativelanguage.googleapis.com/generate_content_free_tier_requests, limit: 15",
    "details": [
        {"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [{
            "quotaMetric": "generativelanguage.googleapis.com/generate_content_free_tier_requests",
            "quotaId": "GenerateRequestsPerMinutePerProjectPerModel-FreeTier", "quotaValue": "15"}]},
        {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "7s"}]}}).encode()


class FakeGemini:
    """Gemini's HTTP side for the judge: counts calls and how many are on the wire at once. It can
    hold every call until `release` is set, take `delay` seconds, and give `first` answers first."""

    def __init__(self, delay: float = 0.0, hold: bool = False, first=()):
        self.delay = delay
        self.release = threading.Event()
        if not hold:
            self.release.set()
        self.first = list(first)
        self.calls = self.now = self.peak = 0
        self._lock = threading.Lock()

    def __call__(self, url, headers, body, timeout):
        with self._lock:
            self.calls += 1
            self.now += 1
            self.peak = max(self.peak, self.now)
            early = self.first.pop(0) if self.first else None
        try:
            if early is not None:
                return early
            self.release.wait(30)
            time.sleep(self.delay)
            return 200, NO_VERDICTS, {}
        finally:
            with self._lock:
                self.now -= 1


@pytest.fixture
def web(offline, monkeypatch):  # noqa: F811
    monkeypatch.delenv("TRIALSIEVE_WORKERS", raising=False)  # the app's own 8 trials at a time
    return offline


def judge_with(monkeypatch, fake: FakeGemini) -> None:
    """The page's judge is the real Gemini client and judge, talking to `fake`."""
    monkeypatch.setattr(serve, "make_judge", lambda pref, **kw: make_judge("gemini", **{
        "api_key": "test-key", "transport": fake, "cache_dir": None, "sleep": lambda s: None, **kw}))


def send(base: str, **fields) -> tuple[int, str]:
    """POST the form as a browser does, without following the answer: (status, Location)."""
    where = urllib.parse.urlsplit(base)
    conn = http.client.HTTPConnection(where.hostname, where.port, timeout=30)
    try:
        conn.request("POST", "/", body=urllib.parse.urlencode(fields),
                     headers={"Content-Type": "application/x-www-form-urlencoded"})
        answer = conn.getresponse()
        answer.read()
        return answer.status, answer.getheader("Location") or ""
    finally:
        conn.close()


def status(base: str, trace: str) -> dict:
    return json.loads(get(f"{base}/api/screen/{trace}"))


def wait_for(base: str, trace: str, ready, timeout: float = 30.0) -> dict:
    deadline = time.monotonic() + timeout
    while not ready(state := status(base, trace)):
        assert time.monotonic() < deadline, f"screen {trace}: {state}"
        time.sleep(0.02)
    return state


def test_a_screen_runs_in_the_background_with_its_progress_on_its_own_page(web, monkeypatch):
    fake = FakeGemini(hold=True)
    judge_with(monkeypatch, fake)
    log = calllog.CallLog(None)
    with running(make_server("127.0.0.1", 0, judge_pref="gemini", ranker=NearestFirst(), call_log=log)) as base:
        trace = calllog.new_id()
        assert send(base, **FORM, trace=trace) == (303, f"/screen/{trace}")

        held = wait_for(base, trace, lambda d: d["total"] == 5)  # the judge's calls are held
        assert (held["state"], held["stage"], held["done"], held["total"]) == ("running", "0 of 5 trials checked", 0, 5)
        assert held["seconds"] >= 0 and held["error"] == "" and held["free_tier"] is False
        page = get(f"{base}/screen/{trace}")
        assert f"id=job data-trace={trace}" in page and "0 of 5 trials checked" in page
        assert REFRESH in page  # without JavaScript the page reloads itself every 2 seconds
        assert "<div class=bar>" not in page and "Screening for <b>breast cancer</b> near <b>11215</b>" in page

        fake.release.set()
        done = finished(base, trace)
        last = status(base, trace)
    assert (last["state"], last["stage"], last["done"], last["total"]) == ("done", "Done", 5, 5)
    assert int(tiles(done)["screened"]) == 5 and int(tiles(done)["model calls"]) == 5
    assert "id=job" not in done and REFRESH not in done and "<div id=results>" in done
    assert 'name=trace value="' in done and f'name=trace value="{trace}"' not in done  # the next screen's trace
    assert {r["trace_id"] for r in log.records} == {trace} and fake.calls == 5


def test_progress_says_each_step_in_plain_words_and_reaches_m_of_m(monkeypatch):
    import app.pipeline as pipeline
    import app.search as search

    fetch, _ = paged_answers(450)  # three pages of ClinicalTrials.gov answers
    monkeypatch.setattr(search, "_get", fetch)
    monkeypatch.setattr(pipeline, "find_place", lambda text: Place("11215", "Brooklyn", "NY", 40.6669, -73.9828))

    class FirstTime(NearestFirst):
        def new_trials(self, candidates):
            return 3  # three trials the ranker has not embedded yet

    heard = []
    result = pipeline.screen("A 45-year-old woman with breast cancer.", "breast cancer", "11215", top_k=6,
                             ranker=FirstTime(), progress=lambda *step: heard.append(step))
    assert [step[0] for step in heard[:6]] == [
        "Finding the place", "Searching ClinicalTrials.gov", "Searching ClinicalTrials.gov (page 2)",
        "Searching ClinicalTrials.gov (page 3)", "Checking age, sex and status for 450 trials",
        "Ranking 450 trials (the first time for 3 of them, which is slow on a laptop CPU)"]
    judging = heard[6:]
    assert [(done, total) for _, done, total in judging] == [(n, 6) for n in range(7)]
    assert [stage for stage, _, _ in judging][-1] == "6 of 6 trials checked" and len(result.screens) == 6


def test_a_double_click_and_the_same_inputs_join_the_running_screen(web, monkeypatch, capsys):
    fake = FakeGemini(hold=True)
    judge_with(monkeypatch, fake)
    log = calllog.CallLog(None)
    server = make_server("127.0.0.1", 0, judge_pref="gemini", ranker=NearestFirst(), call_log=log)
    with running(server) as base:
        trace = calllog.new_id()
        first = send(base, **FORM, trace=trace)
        second = send(base, **FORM, trace=trace)  # the double click: the same form again
        other_tab = send(base, **FORM, trace=calllog.new_id())  # the same inputs from another form
        respaced = send(base, **dict(FORM, note="  " + NOTE.replace(". ", ".  ")), trace=calllog.new_id())
        assert first == second == other_tab == respaced == (303, f"/screen/{trace}")
        assert wait_for(base, trace, lambda d: d["total"] == 5)["clicks"] == 4

        _, moved = send(base, **dict(FORM, top_k="4"), trace=trace)  # the form changed: a screen of its own
        changed = moved.removeprefix("/screen/")
        assert changed != trace and server.jobs.running() == 2
        fake.release.set()
        done = finished(base, trace)
        finished(base, changed)
        assert send(base, **FORM, trace=trace) == (303, f"/screen/{trace}")  # done: its page, no new screen
    assert Counter(r["trace_id"] for r in log.records) == {trace: 5, changed: 4}  # one screen each
    assert fake.calls == 9 and int(tiles(done)["model calls"]) == 5
    assert "asked for again (4 times); it runs once" in capsys.readouterr().out


def test_twelve_screens_at_once_queue_under_the_cap_and_no_call_fails(web, monkeypatch):
    """The TA's test: 12 screens at once. Calls on the wire never pass the cap of 8; none fails."""
    fake = FakeGemini(delay=0.03)
    judge_with(monkeypatch, fake)
    gate = gemini.InFlight(8)
    monkeypatch.setattr(gemini, "IN_FLIGHT", gate)
    log = calllog.CallLog(None)
    with running(make_server("127.0.0.1", 0, judge_pref="gemini", ranker=NearestFirst(), call_log=log)) as base:
        forms = [dict(FORM, note=f"{NOTE} Seen in clinic, visit {i + 1}.", top_k="10") for i in range(12)]
        with ThreadPoolExecutor(12) as pool:
            sent = list(pool.map(lambda form: send(base, **form), forms))
        traces = [where.removeprefix("/screen/") for _, where in sent]
        assert {code for code, _ in sent} == {303} and len(set(traces)) == 12
        pages = [finished(base, trace) for trace in traces]
        states = [status(base, trace) for trace in traces]
    assert fake.peak == gate.peak == 8  # the cap was reached and never passed
    assert fake.calls == len(log.records) == 120 and {r["outcome"] for r in log.records} == {"ok"}
    assert {(s["state"], s["done"], s["total"]) for s in states} == {("done", 10, 10)}
    assert {tiles(page)["model calls"] for page in pages} == {"10"}
    assert not any("model calls failed" in page for page in pages)


def test_the_page_says_when_the_key_is_on_the_free_tier(web, monkeypatch, capsys):
    fake = FakeGemini(hold=True, first=[(429, FREE_TIER_429, {})])
    judge_with(monkeypatch, fake)
    with running(make_server("127.0.0.1", 0, judge_pref="gemini", ranker=NearestFirst(),
                             call_log=calllog.CallLog(None))) as base:
        _, where = send(base, **FORM, trace=calllog.new_id())
        trace = where.removeprefix("/screen/")
        held = wait_for(base, trace, lambda d: d["free_tier"])
        assert held["state"] == "running" and held["free_tier_text"] == gemini.FREE_TIER_TEXT
        assert html.escape(gemini.FREE_TIER_TEXT) in get(base + where)  # the progress says it
        fake.release.set()
        page = finished(base, trace)
    assert html.escape(gemini.FREE_TIER_TEXT) in page  # and the results
    assert "under a minute" in gemini.FREE_TIER_TEXT and "a few model calls a minute" in gemini.FREE_TIER_TEXT
    assert int(tiles(page)["model calls"]) == 5 and "model calls failed" not in page  # the 429 was retried
    assert capsys.readouterr().err.count("free tier") == 1  # the console says it once


def test_a_screen_that_stops_shows_why_with_the_form_and_can_be_tried_again(web, monkeypatch):
    def offline_now(*args, **kwargs):
        raise OSError("network is down")

    monkeypatch.setattr(serve, "screen", offline_now)
    with running(make_server("127.0.0.1", 0, judge_pref="mock", ranker=NearestFirst(),
                             call_log=calllog.CallLog(None))) as base:
        trace = calllog.new_id()
        send(base, **FORM, trace=trace)
        page = finished(base, trace)
        state = status(base, trace)
        again = send(base, **FORM, trace=trace)[1]  # the same form, once the network is back
    assert "Search failed: network is down" in page and "<textarea" in page and "id=job" not in page
    assert (state["state"], state["error"]) == ("error", "network is down")
    assert again.startswith("/screen/") and again != f"/screen/{trace}"  # a new screen, not the failed one


def test_a_bad_place_shows_on_the_screens_page_with_the_form(web, monkeypatch):
    with running(make_server("127.0.0.1", 0, judge_pref="mock", ranker=NearestFirst(),
                             call_log=calllog.CallLog(None))) as base:
        _, where = send(base, **dict(FORM, location="Brooklyn"), trace=calllog.new_id())
        page = finished(base, where.removeprefix("/screen/"))
    assert "Add the state" in page and "<div class=bar>" not in page and "<textarea" in page


def test_finished_screens_are_kept_and_a_failed_one_is_tried_again_under_a_new_trace():
    jobs = Jobs(keep=2)

    def settle(job):
        deadline = time.monotonic() + 10
        while job.state == "running":
            assert time.monotonic() < deadline
            time.sleep(0.005)
        return job

    def no_zip(job):
        raise ValueError("no ZIP")

    failed, new = jobs.start("a" * 16, ("same",), {}, no_zip)
    assert new and settle(failed).state == "error" and str(failed.error) == "no ZIP"
    retry, new = jobs.start("a" * 16, ("same",), {}, lambda job: "ok")
    assert new and retry.trace != "a" * 16 and settle(retry).result == "ok"

    hold = threading.Event()
    slow, _ = jobs.start("b" * 16, ("slow",), {}, lambda job: hold.wait(10))
    for n in range(4):
        settle(jobs.start(f"{n:016x}", (n,), {}, lambda job: "ok")[0])
    assert jobs.get("b" * 16) is slow and jobs.running() == 1  # a running screen is never dropped
    kept = [t for t in (failed.trace, retry.trace) + tuple(f"{n:016x}" for n in range(4)) if jobs.get(t)]
    assert kept == [f"{2:016x}", f"{3:016x}"]  # the last 2 finished; the oldest went first
    hold.set()
    assert settle(slow).state == "done"


def test_the_replay_answers_at_once_with_no_screen_in_the_background(no_network, no_key):
    from app import replay

    server = make_server("127.0.0.1", 0, replay=replay.load())  # the Dec 2 recording
    with running(server) as base:
        data = urllib.parse.urlencode({"note": "a note", "condition": "breast cancer", "location": "11215"})
        with urllib.request.urlopen(base + "/", data=data.encode(), timeout=30) as answer:
            assert answer.geturl() == base + "/"  # no redirect: the recorded results come straight back
            page = answer.read().decode()
    assert "<b>REPLAY</b>" in page and "<div class=bar>" in page and server.jobs.running() == 0
