"""Demo safety: the replay serves recorded screens with no network and no key.

Several recordings: made here by the panel (mock judge, made-up ClinicalTrials.gov answers),
then served together, as `python -m app --replay` serves every recorded example patient.
One recording: the Dec 2 file, served as before.
"""
from __future__ import annotations

import json
import re
import threading

import pytest

from app import panel, replay
from app.examples import load as load_examples
from app.examples import load_outside
from app.pipeline import Result
from app.ranker import NearestFirst
from app.serve import DEFAULT_TOP_K, load_replays, make_server

from test_panel import offline  # noqa: F401 - the fixture: made-up ClinicalTrials.gov answers, no network
from test_smoke import field, get, post, tiles

DEC2 = replay.load()  # the Dec 2 recording of the old five-sentence note
CHOSEN = load_examples()[:3]


@pytest.fixture
def recorded(offline, tmp_path):  # noqa: F811
    """Three example patients screened by the panel and recorded, as `python -m app --panel` does."""
    folder = tmp_path / "recordings"
    panel.run(CHOSEN, panel.Settings(judge_pref="mock", top_k=4, record_dir=folder), NearestFirst(), None,
              echo=lambda *a: None)
    return folder


@pytest.fixture
def serve_replays(no_network, no_key):
    started = []

    def start(recordings):
        server = make_server("127.0.0.1", 0, replay=recordings)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        started.append(server)
        return f"http://127.0.0.1:{server.server_address[1]}"

    yield start
    for server in started:
        server.shutdown()
        server.server_close()
        assert server.call_log.records == []  # a replay makes no model call


def test_the_replay_offers_every_recorded_example_and_marks_each_page(recorded, serve_replays, no_network):
    recordings = load_replays(str(recorded))
    assert [r.example_id for r in recordings] == [e.id for e in CHOSEN]
    base = serve_replays(recordings)

    home = get(base + "/")
    assert "<b>REPLAY</b>" in home and "3 example patients" in home and " ET" in home
    assert "<title>TrialSieve (replay)</title>" in home and "Example patients (made up)" in home
    assert re.findall(r'<option value="([^"]+)" data-note=', home) == [e.id for e in CHOSEN]
    assert "<div class=bar>" not in home  # nothing chosen yet

    for rec in recordings:
        read = json.loads(post(base + "/api/extract", note=rec.note, trace=""))
        assert (read["condition"], read["location"]) == (rec.extraction.condition, rec.extraction.location())
        page = post(base + "/", note=rec.note, condition=rec.inputs["condition"], location=rec.inputs["location"],
                    radius="50", top_k=str(rec.inputs["top_k"]))
        assert "<b>REPLAY</b>" in page and rec.title in page
        assert replay.eastern(rec.recorded_at) in page  # when it was recorded, in Eastern time
        t, counts = tiles(page), rec.result.counts()
        assert int(t["screened"]) == len(rec.result.screens) == 4
        assert (int(t["likely eligible"]), int(t["needs information"]), int(t["excluded"])) == (
            counts["likely_eligible"], counts["needs_info"], counts["excluded"])
        assert all(s.nct_id in page for s in rec.result.screens)
        # choosing it in the picker without JavaScript shows the recorded note and reading
        chosen = get(base + f"/?example={rec.example_id}")
        assert field(chosen, "condition") == rec.inputs["condition"] and "the recorded run" in chosen
    assert no_network == []


def test_a_note_that_was_not_recorded_is_told_so(recorded, serve_replays):
    base = serve_replays(load_replays(str(recorded)))
    page = post(base + "/", note="70-year-old man with prostate cancer, Austin, TX 78701.",
                condition="prostate cancer", location="78701")
    assert "This note was not recorded" in page and "<div class=bar>" not in page
    read = json.loads(post(base + "/api/extract", note="70-year-old man with prostate cancer, Austin, TX 78701.",
                           trace=""))
    assert (read["condition"], read["location"], read["source"]) == ("prostate cancer", "78701", "rules")


def test_one_recording_is_served_as_before(serve_replays):
    """`python -m app --replay FILE`: the one recording at once, and for any note, with a line saying so."""
    base = serve_replays(load_replays(str(replay.DEMO)))
    home = get(base + "/")
    assert "<b>REPLAY</b>" in home and "a screen recorded on" in home and DEC2.note in home
    page = post(base + "/", note="70-year-old man with prostate cancer, Austin, TX 78701.",
                condition="prostate cancer", location="78701")
    assert "one recorded patient" in page
    assert int(tiles(page)["screened"]) == len(DEC2.result.screens)


def test_a_recording_keeps_everything_the_page_and_worksheet_show(recorded):
    for rec in [DEC2] + replay.load_all(recorded):
        result = rec.result
        again = Result.from_dict(json.loads(json.dumps(result.to_dict())))
        assert again.worksheet() == result.worksheet()
        assert [(s.nct_id, s.group, len(s.verdicts)) for s in again.screens] == [
            (s.nct_id, s.group, len(s.verdicts)) for s in result.screens]
        assert again.cost_usd == result.cost_usd and again.model_calls == result.model_calls
        assert {r["trace_id"] for r in result.calls} <= {result.trace_id}
    assert replay.load_all(recorded)[0].example_id == CHOSEN[0].id
    assert DEC2.example_id == ""  # the old file loads, and belongs to no example


def test_every_example_patient_has_a_recording_for_demo_day(serve_replays, no_network):
    """The Demo Day backup: each example patient screened live with the final setup, complete, and served.
    The notes written outside the team may be recorded too (`--panel --outside`)."""
    recordings = replay.load_all()
    made_up, outside = [e.id for e in load_examples()], load_outside()
    assert [r.example_id for r in recordings if r.example_id in made_up] == made_up
    assert all(r.example_id in {e.id for e in outside} for r in recordings if r.example_id not in made_up)
    for rec in recordings:
        result = rec.result
        assert result.judge_name == "model:gemini-3.5-flash-lite" and result.ranker_name == "embeddings-mpnet"
        # every screen used prompt v3; the second look (judge_v3_check) runs only when a first reading
        # excludes, so a one-trial screen may have none (Langerhans, Dec 9)
        versions = {c["prompt_version"] for c in result.calls if c["step"] != "extract"}
        assert "judge_v3" in versions and versions <= {"judge_v3", "judge_v3_check"}
        assert result.model_errors == 0 and len(result.screens) <= rec.inputs["top_k"] == DEFAULT_TOP_K
        assert rec.title == next(e.title for e in load_examples() + outside if e.id == rec.example_id)
        assert result.patient["age"]["text"]  # the age and sex used, recorded or read again from the note
    base = serve_replays(recordings)
    assert f"{len(recordings)} example patients" in get(base + "/")
    for rec in recordings:
        page = post(base + "/", note=rec.note, condition=rec.inputs["condition"], location=rec.inputs["location"],
                    radius="50", top_k=str(rec.inputs["top_k"]))
        assert "<b>REPLAY</b>" in page and int(tiles(page)["screened"]) == len(rec.result.screens)
    brooklyn = post(base + "/", note=recordings[0].note)
    # the Dec 9 recording: the next step, with a recruiting site to contact, and the age and sex used
    assert "Contact this site" in brooklyn and "Age and sex used by the code rules" in brooklyn
    assert no_network == []
