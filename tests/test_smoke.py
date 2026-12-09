"""End to end, offline: the real server and pipeline with the mock judge, on ClinicalTrials.gov answers
recorded for the Brooklyn example patient (app/recordings/breast-her2-brooklyn_ctgov.json.gz: every
page the search read, sites near the patient only, each with its own status and contacts; refreshed
on Dec 9). No network, no key.

CI runs this file on its own as the smoke test; `python -m pytest -q tests/test_smoke.py`.
"""
from __future__ import annotations

import contextlib
import html
import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

import pytest

from app import geo, search, serve
from app.examples import by_id
from app.examples import load as load_examples
from app.geo import miles_between
from app.ranker import NearestFirst
from app.replay import ctgov_path, load_ctgov
from app.serve import make_server
from trialsieve import calllog
from trialsieve.gemini import make_judge
from trialsieve.judge import DEFAULT_PROMPT

EXAMPLE = by_id(load_examples(), "breast-her2-brooklyn").note
RECORDED = load_ctgov(ctgov_path("breast-her2-brooklyn"))
PLACE = RECORDED["place"]


@pytest.fixture
def recorded_web(monkeypatch, tmp_path, no_network, no_key):
    """ClinicalTrials.gov and the ZIP lookup answered from the recording; anything else fails."""
    asked: list[dict] = []

    def ctgov(url: str, *args, **kwargs) -> dict:
        query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
        asked.append(query)
        for page in RECORDED["pages"]:
            if dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(page["url"]).query)) == query:
                return page["answer"]
        raise AssertionError(f"no recorded answer for {url}")

    monkeypatch.setattr(search, "_get", ctgov)
    zips = tmp_path / "zip_cache.json"
    place = RECORDED["place"]
    zips.write_text(json.dumps({place["zip_code"]: {k: place[k] for k in ("city", "state", "lat", "lon")}}))
    monkeypatch.setattr(geo, "CACHE", zips)
    return asked


@contextlib.contextmanager
def running(server):
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture
def app_server(recorded_web, tmp_path):
    log = calllog.CallLog(tmp_path / "logs" / "model_calls.jsonl")
    with running(make_server("127.0.0.1", 0, judge_pref="mock", ranker=NearestFirst(), call_log=log)) as base:
        yield base, log


def get(url: str) -> str:
    with urllib.request.urlopen(url, timeout=30) as r:
        return r.read().decode()


def post(url: str, **fields) -> str:
    """Send a form and return the page it ends on. A screen sends the browser to its own page
    (/screen/<trace>), which shows progress until it is done: this waits for that, as the page's
    script does, and returns the results (or the error)."""
    with urllib.request.urlopen(url, data=urllib.parse.urlencode(fields).encode(), timeout=60) as r:
        page, final = r.read().decode(), r.geturl()
    where = urllib.parse.urlsplit(final)
    job = re.fullmatch(r"/screen/([0-9a-f]{16})", where.path)
    if job and "id=job" in page:
        page = finished(f"{where.scheme}://{where.netloc}", job.group(1))
    return page


def finished(base: str, trace: str, timeout: float = 60.0) -> str:
    """A screen's page once it is no longer running."""
    deadline = time.monotonic() + timeout
    while json.loads(get(f"{base}/api/screen/{trace}"))["state"] == "running":
        assert time.monotonic() < deadline, f"screen {trace} still running after {timeout:.0f} s"
        time.sleep(0.02)
    try:
        return get(f"{base}/screen/{trace}")
    except urllib.error.HTTPError as stopped:  # a screen that failed: its page says why (HTTP 500)
        return stopped.read().decode()


def field(page: str, name: str) -> str:
    return re.search(rf'name={name} value="([^"]*)"', page).group(1)


def tiles(page: str) -> dict[str, str]:
    """The numbers in the results bar, by their label."""
    bar = re.search(r"<div class=bar>(.*?)</div></div>", page, re.S).group(1)  # the Next step panel follows it
    return {label.strip(): value for value, label in re.findall(r"<b>([^<]+)</b><span>([^<]+)", bar)}


def test_the_demo_patient_end_to_end_with_the_mock_judge(app_server, recorded_web, no_network):
    base, log = app_server
    home = get(base + "/")
    trace = field(home, "trace")
    assert "Screen this patient" in home and re.fullmatch(r"[0-9a-f]{16}", trace)

    # 1. Pasting the note fills the condition and the place (offline rules with the mock judge)
    read = json.loads(post(base + "/api/extract", note=EXAMPLE, trace=trace))
    assert (read["condition"], read["location"], read["source"]) == ("breast cancer", "11215", "rules")
    assert (read["age"], read["sex"]) == ("45", "female") and '"45-year-old woman"' in read["patient_hint"]

    # 2. Pressing Screen with no condition shows what was read, and searches nothing yet
    check = post(base + "/", note=EXAMPLE, condition="", location="", radius="50", top_k="15", trace=trace)
    assert (field(check, "condition"), field(check, "location")) == ("breast cancer", "11215")
    assert recorded_web == []

    # 3. The screen itself: every page of the search, not only the first 200 trials
    page = post(base + "/", note=EXAMPLE, condition="breast cancer", location="11215", radius="50",
                top_k="15", trace=trace)
    assert len(recorded_web) == len(RECORDED["pages"]) == 2
    assert [q.get("countTotal") for q in recorded_web] == ["true", None] and "pageToken" in recorded_web[1]
    assert recorded_web[0]["query.cond"] == "breast cancer"
    assert recorded_web[0]["filter.geo"] == f"distance({PLACE['lat']},{PLACE['lon']},50.0mi)"

    studies = [s for p in RECORDED["pages"] for s in p["answer"]["studies"]]
    near = sum(1 for s in studies if any(
        miles_between(PLACE["lat"], PLACE["lon"], loc["geoPoint"]["lat"], loc["geoPoint"]["lon"]) <= 50
        for loc in s["protocolSection"]["contactsLocationsModule"]["locations"]))
    t = tiles(page)
    assert int(t["found within 50 miles"]) == near > 200
    assert int(t["screened"]) == 15
    assert int(t["likely eligible"]) == 0  # the mock judge leaves every rule open
    assert int(t["needs information"]) + int(t["excluded"]) == 15
    assert (t["model calls"], t["model cost"]) == ("0", "$0.000")
    for heading in ("Likely eligible", "Needs information", "Excluded", "Screening worksheet"):
        assert f"<h2>{heading}</h2>" in page
    assert "This screen: 15 trials screened in" in page and "no model calls ($0)" in page
    assert field(page, "trace") != trace  # the next screen gets its own trace
    assert log.records == [] and no_network == []

    # 4. Trials whose sites near the patient are not recruiting are dropped, and the page says how many
    def open_near(study):
        near_sites = [loc for loc in study["protocolSection"]["contactsLocationsModule"]["locations"]
                      if miles_between(PLACE["lat"], PLACE["lon"], loc["geoPoint"]["lat"], loc["geoPoint"]["lon"]) <= 50]
        return bool(near_sites) and any(loc.get("status") == "RECRUITING" for loc in near_sites)

    closed = near - sum(1 for s in studies if open_near(s))
    assert closed > 0 and f"<b>{closed}</b> trials were dropped: no site within 50 miles is recruiting" in page

    # 5. The next step comes first, with the age and sex used; then the worksheet; then the groups
    places = [page.index(f"<h2>{h}</h2>") for h in ("Next step", "Screening worksheet", "Likely eligible")]
    assert places == sorted(places)
    text = html.unescape(page)
    assert 'Age and sex used by the code rules: Age 45 and sex female, read from the note: "45-year-old woman".' in text
    assert "No trial is likely eligible yet" in text  # the mock judge: start with the trials that need information
    assert "Then contact:" in text and re.search(r"href='(tel:|mailto:)", page)  # contacts from ClinicalTrials.gov
    assert (field(page, "age"), field(page, "age_read")) == ("45", "45")


def test_a_city_instead_of_a_zip_and_a_bad_place(app_server, monkeypatch):
    base, _ = app_server
    monkeypatch.setattr(geo, "lookup_city", lambda city, state, cache_path=None: (
        geo.Place("", city, state, PLACE["lat"], PLACE["lon"]) if (city, state) == ("Brooklyn", "NY") else None))
    page = post(base + "/", note=EXAMPLE, condition="breast cancer", location="Brooklyn, NY", radius="50",
                top_k="5", trace="")
    assert int(tiles(page)["screened"]) == 5
    page = post(base + "/", note="45-year-old woman with breast cancer.", condition="breast cancer",
                location="Brooklyn", radius="50", top_k="5", trace="")
    assert "Add the state" in page and "<div class=bar>" not in page


def test_a_screen_with_a_model_shows_its_calls_time_and_cost(recorded_web, tmp_path, monkeypatch, no_network):
    """The judge's calls (a fake Gemini here) reach the call log, the page and the worksheet."""
    def gemini(url, headers, body, timeout):  # every trial: no verdicts, so every rule stays unknown
        return 200, json.dumps({
            "candidates": [{"content": {"parts": [{"text": '{"verdicts": []}'}]}, "finishReason": "STOP"}],
            "usageMetadata": {"promptTokenCount": 1000, "candidatesTokenCount": 200},
            "modelVersion": "gemini-3.5-flash-lite"}).encode(), {}

    monkeypatch.setattr(serve, "make_judge", lambda pref: make_judge(
        "gemini", api_key="test-key", transport=gemini, cache_dir=None))
    path = tmp_path / "model_calls.jsonl"
    server = make_server("127.0.0.1", 0, judge_pref="gemini", ranker=NearestFirst(), call_log=calllog.CallLog(path))
    with running(server) as base:
        page = post(base + "/", note=EXAMPLE, condition="breast cancer", location="11215", radius="50",
                    top_k="5", trace="")
    calls = [json.loads(line) for line in path.read_text().splitlines()]
    assert calls and len({c["trace_id"] for c in calls}) == 1
    assert {(c["step"], c["prompt_version"], c["outcome"]) for c in calls} == {("judge", DEFAULT_PROMPT, "ok")}
    cost = len(calls) * calllog.token_cost("gemini-3.5-flash-lite", 1000, 200)
    t = tiles(page)
    assert int(t["model calls"]) == len(calls)
    assert t["model cost"] == f"${cost:.3f}"
    assert f"{len(calls)} model calls, ${cost:.3f}" in page  # the worksheet says it too
    assert no_network == []
