"""The made-up example patients (app/examples.json), the notes written outside the team
(app/outside_notes.json) and the page's picker. No network, no key."""
from __future__ import annotations

import html
import re

import pytest

from app import examples
from app.extract import extract_by_rules
from app.ranker import NearestFirst
from app.serve import make_server
from trialsieve import calllog
from trialsieve.patient import age_text, extract_age, extract_sex, read_patient, sex_text

from test_smoke import field, get, running

EXAMPLES = examples.load()
OUTSIDE = examples.load_outside()
# The age and sex each made-up note gives its patient (from its first words, as written on Dec 3)
MADE_UP = {"breast-her2-brooklyn": ("45", "female"), "lung-egfr-los-angeles": ("61", "female"),
           "colorectal-houston": ("58", "male"), "diabetes-ckd-washington": ("62", "female"),
           "heart-failure-chicago": ("67", "male"), "alzheimers-miami": ("74", "male"),
           "rheumatoid-dallas": ("49", "female"), "depression-boston": ("36", "male")}


def test_eight_made_up_patients_with_full_notes():
    assert len(EXAMPLES) == 8 and len({e.id for e in EXAMPLES}) == 8
    for e in EXAMPLES:
        assert e.made_up and e.title and re.fullmatch(r"[a-z0-9-]+", e.id)
        assert 300 <= len(e.note.split()) <= 600, e.id  # a referral or consult summary, not five sentences
        assert not re.search(r"\b(MRN|DOB|date of birth|born on)\b", e.note, re.I), e.id  # no identifiers


@pytest.mark.parametrize("example", EXAMPLES, ids=[e.id for e in EXAMPLES])
def test_the_offline_rules_read_each_note(example):
    """With no key the page still fills the condition and the ZIP code, and the code rules get age and sex."""
    got = extract_by_rules(example.note)
    assert got.condition and re.fullmatch(r"\d{5}", got.zip_code) and got.state
    assert got.city in example.title  # the place in the title is the one in the note
    assert extract_age(example.note) is not None and extract_sex(example.note) is not None


@pytest.fixture
def live_page(tmp_path, no_network, no_key):
    log = calllog.CallLog(tmp_path / "model_calls.jsonl")
    with running(make_server("127.0.0.1", 0, judge_pref="mock", ranker=NearestFirst(), call_log=log)) as base:
        yield base


def test_five_notes_written_outside_the_team_with_their_source():
    """Dec 8 (Vinod): test on 5 notes written by someone outside the team. PMC-Patients case reports, chosen
    by a fixed rule (the file's "about"), used unchanged."""
    assert len(OUTSIDE) == 5 and len({e.id for e in EXAMPLES + OUTSIDE}) == 13
    for e in OUTSIDE:
        assert not e.made_up and re.fullmatch(r"[a-z0-9-]+", e.id) and e.title and e.condition
        assert "PMC-Patients" in e.source and "CC BY-NC-SA 4.0" in e.source and "PMID" in e.source
        assert re.fullmatch(r"\d{5}", e.place) and e.place not in e.note  # the ZIP code is the coordinator's
        assert 150 <= len(e.note.split()) <= 600


@pytest.mark.parametrize("example", EXAMPLES + OUTSIDE, ids=[e.id for e in EXAMPLES + OUTSIDE])
def test_the_age_and_sex_are_read_right_on_every_note(example):
    """The code rules' age and sex, on the 8 made-up notes and the 5 written by others."""
    expected = MADE_UP.get(example.id) or (example.age, example.sex)
    reading = read_patient(example.note)
    assert (age_text(reading.age), sex_text(reading.sex)) == expected
    assert reading.problems == () and reading.age.quote in example.note and reading.sex.quote in example.note


def test_the_page_offers_every_example_in_a_picker_in_two_groups(live_page):
    home = get(live_page + "/")
    assert "Example patients" in home
    assert '<optgroup label="Made up by the team">' in home
    assert '<optgroup label="Written by others (published case reports)">' in home and "CC BY-NC-SA 4.0" in home
    options = re.findall(r'<option value="([^"]+)" data-note="([^"]*)"[^>]*>([^<]+)</option>', home)
    assert [o[0] for o in options] == [e.id for e in EXAMPLES + OUTSIDE]
    for (cid, note, title), e in zip(options, EXAMPLES + OUTSIDE):
        assert html.unescape(note) == e.note and html.unescape(title) == e.title
    assert all(f'data-place="{e.place}"' in home for e in OUTSIDE)  # the ZIP code the coordinator types
    assert "<textarea id=note name=note rows=12" in home and "use the example note" not in home


def test_choosing_a_note_written_by_others_fills_its_place_age_and_sex(live_page):
    chosen = OUTSIDE[0]
    page = get(live_page + f"/?example={chosen.id}")
    assert field(page, "location") == chosen.place and field(page, "condition") == "breast cancer"
    assert (field(page, "age"), field(page, "age_read")) == (chosen.age, chosen.age)
    assert re.search(r'<option value="female" selected>Female</option>', page)


def test_choosing_an_example_without_javascript_fills_the_note_and_reads_it(live_page):
    chosen = examples.by_id(EXAMPLES, "diabetes-ckd-washington")
    page = get(live_page + f"/?example={chosen.id}")
    note = re.search(r"<textarea[^>]*>(.*?)</textarea>", page, re.S).group(1)
    assert html.unescape(note) == chosen.note
    assert (field(page, "condition"), field(page, "location")) == ("type 2 diabetes", "20011")
    assert f'<option value="{chosen.id}" data-note=' in page and re.search(
        rf'<option value="{chosen.id}" data-note="[^"]*" selected>', page)
    assert "Read from the note by simple rules" in page  # the mock judge: no model reads it
    assert get(live_page + "/?example=no-such-patient").count("<textarea") == 1  # an unknown id: an empty form
