"""Demo safety: the replay serves the recorded demo patient with no network and no key."""
from __future__ import annotations

import json
import threading

import pytest

from app import replay
from app.pipeline import Result
from app.serve import EXAMPLE, make_server

from test_smoke import get, post, tiles

RECORDING = replay.load()


@pytest.fixture
def replay_server(no_network, no_key):
    server = make_server("127.0.0.1", 0, replay=RECORDING)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()
    assert server.call_log.records == []


def test_the_replay_shows_the_recorded_screen_and_says_so(replay_server, no_network):
    home = get(replay_server + "/")
    assert "<b>REPLAY</b>" in home and "<title>TrialSieve (replay)</title>" in home
    assert "ET." in home  # when it was recorded, in Eastern time
    assert RECORDING.note in home

    read = json.loads(post(replay_server + "/api/extract", note=RECORDING.note, trace=""))
    assert read["condition"] == RECORDING.extraction.condition
    assert read["source"] == RECORDING.extraction.source

    page = post(replay_server + "/", note=RECORDING.note, condition=RECORDING.inputs["condition"],
                location=RECORDING.inputs["location"], radius="50", top_k=str(RECORDING.inputs["top_k"]))
    result = RECORDING.result
    counts = result.counts()
    t = tiles(page)
    assert "<b>REPLAY</b>" in page
    assert int(t["screened"]) == len(result.screens) > 0
    assert (int(t["likely eligible"]), int(t["needs information"]), int(t["excluded"])) == (
        counts["likely_eligible"], counts["needs_info"], counts["excluded"])
    calls = next(value for label, value in t.items() if label.startswith("recorded model calls"))
    assert int(calls) == result.model_calls and "recorded time" in t
    for s in result.screens:
        assert s.nct_id in page
    assert no_network == []


def test_another_note_still_gets_the_recorded_patient(replay_server):
    page = post(replay_server + "/", note="70-year-old man with prostate cancer, Austin, TX 78701.",
                condition="prostate cancer", location="78701")
    assert "one recorded patient" in page
    assert int(tiles(page)["screened"]) == len(RECORDING.result.screens)
    read = json.loads(post(replay_server + "/api/extract", note="70-year-old man with prostate cancer, "
                                                                 "Austin, TX 78701.", trace=""))
    assert (read["condition"], read["location"], read["source"]) == ("prostate cancer", "78701", "rules")


def test_the_recording_keeps_everything_the_page_and_worksheet_show():
    result = RECORDING.result
    again = Result.from_dict(json.loads(json.dumps(result.to_dict())))
    assert again.worksheet() == result.worksheet()
    assert [(s.nct_id, s.group, len(s.verdicts)) for s in again.screens] == [
        (s.nct_id, s.group, len(s.verdicts)) for s in result.screens]
    assert again.cost_usd == result.cost_usd and again.model_calls == result.model_calls
    assert RECORDING.note == EXAMPLE
    assert {r["trace_id"] for r in result.calls} == {result.trace_id}
