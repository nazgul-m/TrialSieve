"""The panel (`python -m app --panel`): every example patient through the page's own code, offline.

ClinicalTrials.gov answers are made up per query and the ZIP lookups come from a small cache;
the judge is the mock, or a fake Gemini behind the panel's spending guard. No network, no key.
"""
from __future__ import annotations

import json
import re
import urllib.parse
from pathlib import Path

import pytest

from app import geo, panel, replay, search
from app.examples import load as load_examples
from app.extract import extract_by_rules
from app.ranker import NearestFirst
from app.serve import main as app_main
from trialsieve import calllog

EXAMPLES = load_examples()[:2]  # Brooklyn NY 11215 and Los Angeles CA 90034
POINTS = {  # every example patient's ZIP code, so any of them can be screened offline
    "11215": (40.6669, -73.9828, "Brooklyn", "NY"), "90034": (34.0303, -118.3995, "Los Angeles", "CA"),
    "77005": (29.7179, -95.4263, "Houston", "TX"), "20011": (38.9518, -77.0203, "Washington", "DC"),
    "60637": (41.7811, -87.6046, "Chicago", "IL"), "33133": (25.7343, -80.2541, "Miami", "FL"),
    "75214": (32.8247, -96.7498, "Dallas", "TX"), "02118": (42.3362, -71.0725, "Boston", "MA"),
}
CRITERIA = ("Inclusion Criteria:\n\n* Adults with the disease\n* ECOG 0 or 1\n\n"
            "Exclusion Criteria:\n\n* Pregnancy\n* Active hepatitis B")


def study(nct: str, lat: float, lon: float, sex: str = "ALL") -> dict:
    return {"protocolSection": {
        "identificationModule": {"nctId": nct, "briefTitle": f"Trial {nct}"},
        "statusModule": {"overallStatus": "RECRUITING", "lastUpdatePostDateStruct": {"date": "2026-11-01"}},
        "conditionsModule": {"conditions": ["Cancer"]},
        "eligibilityModule": {"eligibilityCriteria": CRITERIA, "minimumAge": "18 Years", "sex": sex},
        "descriptionModule": {"briefSummary": "A made-up study."},
        "contactsLocationsModule": {"locations": [
            {"facility": f"Hospital {nct[-2:]}", "city": "Town", "state": "XX", "geoPoint": {"lat": lat, "lon": lon}}]}}}


@pytest.fixture
def offline(monkeypatch, tmp_path, no_network, no_key):
    """Twelve nearby trials per search, one too far, one for the other sex; a ZIP cache for both places."""
    asked: list[dict] = []

    def ctgov(url: str, *args, **kwargs) -> dict:
        query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
        asked.append(query)
        lat, lon = map(float, re.match(r"distance\(([-\d.]+),([-\d.]+),", query["filter.geo"]).groups())
        studies = [study(f"NCT000000{n:02d}", lat + 0.01 * n, lon) for n in range(1, 13)]
        studies.append(study("NCT00000099", lat + 3.0, lon))  # about 200 miles away: the distance check drops it
        studies.append(study("NCT00000098", lat, lon, sex="MALE"))  # both examples here are women
        return {"studies": studies, "totalCount": len(studies)}

    monkeypatch.setattr(search, "_get", ctgov)
    zips = tmp_path / "zips.json"
    zips.write_text(json.dumps({z: {"city": c, "state": s, "lat": la, "lon": lo}
                                for z, (la, lo, c, s) in POINTS.items()}))
    monkeypatch.setattr(geo, "CACHE", zips)
    monkeypatch.setenv("TRIALSIEVE_WORKERS", "1")  # one call at a time, so the budget test is exact
    return asked


def quiet(*_args, **_kwargs) -> None:
    pass


def test_the_panel_screens_every_example_and_writes_a_summary_and_readme(offline, tmp_path):
    settings = panel.Settings(judge_pref="mock", top_k=5, record_dir=tmp_path / "rec")
    out = tmp_path / "out"
    summary = panel.run(EXAMPLES, settings, NearestFirst(), out, echo=quiet)

    assert [p["id"] for p in summary["patients"]] == [e.id for e in EXAMPLES]
    first = summary["patients"][0]
    assert first["condition"] == "breast cancer" and first["place"] == "Brooklyn, NY 11215"
    # 14 answered, 1 too far; the men-only trial is ruled out by code before ranking
    assert (first["searched"], first["ruled_out_by_code"], first["judged"]) == (13, 1, 5)
    assert (first["likely_eligible"], first["needs_info"], first["excluded"]) == (0, 5, 0)  # the mock: all open
    assert (first["model_calls"], first["cost_usd"], first["search_total"], first["search_pages"]) == (0, 0.0, 14, 1)
    assert [t["rank"] for t in first["trials"]] == [1, 2, 3, 4, 5]
    assert {t["group"] for t in first["trials"]} == {"needs_info"}
    assert summary["totals"]["judged"] == 10 and summary["averages"]["judged"] == 5.0
    assert summary["totals"]["searched"] == 26 and summary["averages"]["searched"] == 13.0
    assert [row["k"] for row in summary["by_top_k"]] == [5]
    assert summary["settings"]["top_k"] == 5 and summary["settings"]["judges"] == ["mock"]

    written = json.loads((out / "summary.json").read_text())
    assert written["totals"] == summary["totals"]
    readme = (out / "README.md").read_text()
    assert panel.START in readme and panel.END in readme
    assert "| Total | 26 | 0 | 2 | 10 | 0 | 10 | 0 | 0 |" in readme  # searched, no recruiting site near, by code...
    assert f"| {EXAMPLES[0].title} | none | 1, 2, 3, 4, 5 | none |" in readme

    # each screen is recorded for the replay, with its ClinicalTrials.gov answers
    recorded = replay.load_all(tmp_path / "rec")
    assert [r.example_id for r in recorded] == [e.id for e in EXAMPLES]
    assert recorded[0].note == EXAMPLES[0].note and recorded[0].title == EXAMPLES[0].title
    assert recorded[0].result.ranked == [t["nct_id"] for t in first["trials"]]
    answers = replay.load_ctgov(replay.ctgov_path(EXAMPLES[0].id, tmp_path / "rec"))
    assert len(answers["pages"]) == 1 and "countTotal" in answers["pages"][0]["url"]


def test_a_second_run_keeps_notes_written_around_the_numbers(offline, tmp_path):
    out = tmp_path / "out"
    settings = panel.Settings(judge_pref="mock", top_k=3, record_dir=None)
    panel.run(EXAMPLES[:1], settings, NearestFirst(), out, echo=quiet)
    readme = out / "README.md"
    _, _, block = readme.read_text().partition("\n\n")
    readme.write_text(f"# Panel\n\nWhat it shows, by hand.\n\n{block.strip()}\n\nMore by hand.\n")
    panel.run(EXAMPLES[:1], panel.Settings(judge_pref="mock", top_k=4, record_dir=None), NearestFirst(), out,
              echo=quiet)
    text = readme.read_text()
    assert text.startswith("# Panel\n\nWhat it shows, by hand.\n\n") and text.endswith("\n\nMore by hand.\n")
    assert "--top-k 4" in text and "--top-k 3" not in text and text.count(panel.START) == 1
    assert not (tmp_path / "rec").exists()  # record_dir None: nothing recorded


def gemini_reply(input_tokens: int = 1000, output_tokens: int = 400):
    """A fake Gemini: reads the note like the offline rules, and leaves every trial's rules open."""
    def send(url, headers, body, timeout):
        request = json.loads(body)
        if "condition" in json.dumps(request["generationConfig"].get("responseJsonSchema", {})):
            got = extract_by_rules(request["contents"][0]["parts"][0]["text"])
            text = json.dumps({"condition": got.condition, "zip": got.zip_code, "city": got.city, "state": got.state})
        else:
            text = '{"verdicts": []}'
        return 200, json.dumps({
            "candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": "STOP"}],
            "usageMetadata": {"promptTokenCount": input_tokens, "candidatesTokenCount": output_tokens},
            "modelVersion": "gemini-3.5-flash-lite"}).encode(), {}
    return send


def test_with_a_model_each_trial_keeps_its_rank_and_cost_and_the_budget_stops_the_run(offline, tmp_path,
                                                                                       monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    per_call = calllog.token_cost("gemini-3.5-flash-lite", 1000, 400)  # $0.0013
    # room for the note's reading and two trials; the third call would pass the limit
    budget = panel.Budget(max_usd=3.5 * per_call, reserve_usd=per_call, transport=gemini_reply())
    settings = panel.Settings(judge_pref="gemini", top_k=5, record_dir=tmp_path / "rec", budget=budget,
                              cache_dir=tmp_path / "model_cache")  # never the real cache
    log = calllog.CallLog(tmp_path / "calls.jsonl")
    summary = panel.run(EXAMPLES, settings, NearestFirst(), tmp_path / "out", call_log=log, echo=quiet)

    first = summary["patients"][0]
    assert first["judge"] == "model:gemini-3.5-flash-lite"
    assert first["model_calls"] == 6 and first["model_errors"] == 3  # reading + 5 trials; 3 refused
    assert first["cost_usd"] == pytest.approx(3 * per_call, abs=1e-6)
    costs = [t["list_cost_usd"] for t in first["trials"]]
    assert costs == pytest.approx([per_call, per_call, 0, 0, 0], abs=1e-6)
    assert summary["by_top_k"][0]["list_cost_usd_per_patient"] == pytest.approx(3 * per_call, abs=1e-6)
    assert "budget" in summary["budget"]["stopped"] and summary["budget"]["refused_calls"] == 3
    assert len(summary["patients"]) == 1 and summary["problems"][0].startswith(EXAMPLES[1].id)
    codes = [json.loads(line)["error_code"] for line in (tmp_path / "calls.jsonl").read_text().splitlines()]
    assert codes.count("budget") == 3 and codes.count(None) == 3
    assert len(list((tmp_path / "model_cache").glob("*.json"))) == 3  # answers cached where told, nowhere else
    # a screen with refused calls is flagged, and is not recorded for the replay
    assert first["recorded"] is False and not (tmp_path / "rec").exists()
    readme = (tmp_path / "out" / "README.md").read_text()
    assert f"Incomplete screens (model calls failed or refused" in readme and f"{EXAMPLES[0].title}, 3 calls" in readme


def test_an_http_402_stops_every_later_call():
    sent = []

    def broke(url, headers, body, timeout):
        sent.append(url)
        return 402, b'{"error": {"code": 402, "message": "prepayment credits are depleted"}}', {}

    budget = panel.Budget(max_usd=1.0, transport=broke)
    assert budget.transport("u", {}, b"", 1)[0] == 402
    assert "402" in budget.stopped
    with pytest.raises(Exception, match="402"):
        budget.transport("u", {}, b"", 1)
    assert len(sent) == 1 and budget.refused == 1


def test_a_smaller_top_k_is_worked_out_from_the_ranks():
    def trial(rank, group, cost, secs):
        return {"rank": rank, "group": group, "list_cost_usd": cost, "call_seconds": secs}

    rows = [{"trials": [trial(1, "needs_info", 0.01, 4), trial(2, "likely_eligible", 0.02, 4),
                        trial(3, "excluded", 0.03, 8)],
             "timings": {"search": 1.0, "rank": 1.0, "judge": 8.0}, "reading_list_cost_usd": 0.001}]
    by_k = {row["k"]: row for row in panel.by_top_k(rows, 3)}
    assert list(by_k) == [3]
    rows[0]["trials"] += [trial(r, "needs_info", 0.01, 2) for r in range(4, 11)]
    by_k = {row["k"]: row for row in panel.by_top_k(rows, 10)}
    assert list(by_k) == [5, 10]
    assert (by_k[5]["likely_eligible"], by_k[5]["needs_info"], by_k[5]["excluded"]) == (1, 3, 1)
    assert by_k[5]["list_cost_usd_per_patient"] == pytest.approx(0.081)
    assert by_k[10]["needs_info"] == 8
    # judging time scales with the share of call time: 20 of 30 call-seconds by rank 5
    assert by_k[5]["seconds_per_patient"] == pytest.approx(2.0 + 8.0 * 20 / 30, abs=0.1)


@pytest.mark.parametrize("args, message", [
    (["--panel", "--only", "no-such-patient"], "No example patient no-such-patient"),
    (["--panel", "--top-k", "0"], "--top-k must be between 1 and 40"),
])
def test_the_command_refuses_what_it_cannot_do(args, message, no_network, no_key):
    with pytest.raises(SystemExit, match=message):
        app_main(args + ["--judge", "mock"])


def test_screening_one_patient_again_updates_its_row_and_keeps_the_others(offline, tmp_path):
    """`--only`: fix a note, screen that patient again; the folder's summary keeps the other patients."""
    out = tmp_path / "out"
    panel.run(EXAMPLES, panel.Settings(judge_pref="mock", top_k=4, record_dir=None), NearestFirst(), out, echo=quiet)
    first = json.loads((out / "summary.json").read_text())
    again = panel.run(EXAMPLES[1:], panel.Settings(judge_pref="mock", top_k=4, record_dir=None), NearestFirst(), out,
                      echo=quiet, merge=True)
    assert [p["id"] for p in again["patients"]] == [e.id for e in EXAMPLES]
    assert again["patients"][0] == first["patients"][0]  # untouched
    assert again["patients"][1]["rescreened_at"] and again["patients"][1]["trace_id"] != first["patients"][1]["trace_id"]
    assert again["totals"]["judged"] == 8 and again["made_at"] == first["made_at"]
    assert f"Screened again later with `--only`: {EXAMPLES[1].title}" in (out / "README.md").read_text()
    # another top_k: the folder's summary is replaced, not mixed
    other = panel.run(EXAMPLES[1:], panel.Settings(judge_pref="mock", top_k=3, record_dir=None), NearestFirst(), out,
                      echo=quiet, merge=True)
    assert [p["id"] for p in other["patients"]] == [EXAMPLES[1].id]


def test_no_time_is_estimated_from_answers_that_came_from_the_cache():
    rows = [{"trials": [{"rank": 1, "group": "needs_info", "list_cost_usd": 0.01, "call_seconds": 0.0,
                         "cached_calls": 1}],
             "timings": {"search": 1.0, "rank": 1.0, "judge": 0.1}}]
    (row,) = panel.by_top_k(rows, 1)
    assert row["seconds_per_patient"] is None and row["list_cost_usd_per_patient"] == pytest.approx(0.01)


def test_near_the_limit_calls_wait_for_those_in_flight_instead_of_being_refused():
    """Dec 3: with 4 calls at a time, each with 2 cents set aside, a 5-cent limit refused calls after
    spending 0.4 cents. Now a call waits until the calls in flight have finished and their real cost is known."""
    import threading
    import time

    per_call = calllog.token_cost("gemini-3.5-flash-lite", 1000, 400)  # $0.0013, far under the 2 cents set aside
    BODY = json.dumps({"generationConfig": {}}).encode()

    def slow(url, headers, body, timeout):
        time.sleep(0.05)
        return gemini_reply()(url, headers, body, timeout)

    budget = panel.Budget(max_usd=0.05, reserve_usd=0.02, transport=slow)
    statuses = []
    threads = [threading.Thread(target=lambda: statuses.append(budget.transport("u", {}, BODY, 1)[0]))
               for _ in range(6)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    assert statuses == [200] * 6 and budget.refused == 0 and not budget.stopped
    assert budget.spent == pytest.approx(6 * per_call)
    # a call that no longer fits even alone is refused, and so is every later one
    tight = panel.Budget(max_usd=0.025, reserve_usd=0.02, transport=gemini_reply())
    tight.spent = 0.01
    with pytest.raises(Exception, match="budget"):
        tight.transport("u", {}, BODY, 1)
    assert tight.refused == 1 and "used up" in tight.stopped


def test_the_summary_keeps_paths_from_the_repo_root():
    """No laptop's folders in a committed summary.json (Dec 3: the first one had the home folder in it)."""
    from trialsieve.gemini import REPO_ROOT

    assert panel.shown_path(REPO_ROOT / "results" / "x" / "model_calls.jsonl") == "results/x/model_calls.jsonl"
    assert panel.shown_path(Path("/elsewhere/model_calls.jsonl")) == "/elsewhere/model_calls.jsonl"


def test_the_demo_day_recordings_are_never_replaced_by_a_mock_or_nearest_first_screen(offline, tmp_path,
                                                                                       monkeypatch):
    """Dec 9: `python -m app --panel` on a laptop with no key fell back to the mock judge and recorded its
    "unknown to every rule" over the eight Gemini recordings (and with no ranker, nearest-first screens)."""
    demo = tmp_path / "recordings"
    monkeypatch.setattr(replay, "RECORDINGS", demo)
    settings = panel.Settings(judge_pref="mock", top_k=3, record_dir=demo)
    summary = panel.run(EXAMPLES[:1], settings, NearestFirst(), tmp_path / "out", echo=quiet)
    row = summary["patients"][0]
    assert row["recorded"] is False and row["not_recorded"] == "the mock judge answered, so every rule is unknown"
    assert not demo.exists()
    assert "Not recorded for the replay: " in (tmp_path / "out" / "README.md").read_text()

    class Done:  # a complete model screen, ranked nearest-first because the ranker is missing
        judge_name, model_errors, ranker_name = "model:gemini-3.5-flash-lite", 0, "nearest-first"

    assert "ranker is not installed" in panel.not_recordable(Done())
    assert panel.not_recordable(Done(), demo=False) == ""  # another folder (tests, tools): only failed calls count
    Done.ranker_name = "embeddings-mpnet"
    assert panel.not_recordable(Done()) == ""


def test_a_note_written_outside_the_team_is_screened_at_its_zip_code_for_its_condition(offline, tmp_path):
    from app.examples import load_outside

    case = load_outside()[0]  # breast cancer, ZIP 10032; the case report names no US place
    zips = json.loads(geo.CACHE.read_text())
    zips[case.place] = {"city": "New York City", "state": "NY", "lat": 40.8417, "lon": -73.9393}
    geo.CACHE.write_text(json.dumps(zips))
    summary = panel.run([case], panel.Settings(judge_pref="mock", top_k=3, record_dir=None), NearestFirst(),
                        tmp_path / "out", echo=quiet)
    (row,) = summary["patients"]
    assert (row["condition"], row["place"], row["made_up"]) == (case.condition, "New York City, NY 10032", False)
    assert "Age 36 and sex female" in row["patient"]
    readme = (tmp_path / "out" / "README.md").read_text()
    assert f"Written outside the team (published case reports, app/outside_notes.json): {case.title}" in readme


def test_the_numbers_add_up_with_trials_that_have_no_recruiting_site_near(offline, monkeypatch, tmp_path):
    """Searched = no recruiting site near + ruled out by code + the rest, from which the ranker picks."""
    def ctgov(url: str, *args, **kwargs) -> dict:
        query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
        lat, lon = map(float, re.match(r"distance\(([-\d.]+),([-\d.]+),", query["filter.geo"]).groups())
        studies = [study(f"NCT000000{n:02d}", lat + 0.01 * n, lon) for n in range(1, 6)]
        for s, status in zip(studies, ["RECRUITING", "RECRUITING", "COMPLETED", "WITHDRAWN", "RECRUITING"]):
            s["protocolSection"]["contactsLocationsModule"]["locations"][0]["status"] = status
        studies.append(study("NCT00000098", lat, lon, sex="MALE"))  # the patient is a woman
        return {"studies": studies, "totalCount": len(studies)}

    monkeypatch.setattr(search, "_get", ctgov)
    summary = panel.run(EXAMPLES[:1], panel.Settings(judge_pref="mock", top_k=2, record_dir=None), NearestFirst(),
                        tmp_path / "out", echo=quiet)
    row = summary["patients"][0]
    assert (row["searched"], row["no_open_site"], row["ruled_out_by_code"], row["judged"]) == (6, 2, 1, 2)
    assert row["no_open_site_ids"] == ["NCT00000003", "NCT00000004"]
    assert "| Total | 6 | 2 | 1 | 2 |" in (tmp_path / "out" / "README.md").read_text()


def test_only_takes_the_outside_notes_ids_too(no_network, no_key):
    with pytest.raises(SystemExit, match="case-breast-new-york"):
        app_main(["--panel", "--only", "no-such-patient", "--judge", "mock"])
