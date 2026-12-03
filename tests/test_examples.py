"""The made-up example patients (app/examples.json) and the page's picker. No network, no key."""
from __future__ import annotations

import html
import re

import pytest

from app import examples
from app.extract import extract_by_rules
from app.ranker import NearestFirst
from app.serve import make_server
from trialsieve import calllog
from trialsieve.patient import extract_age, extract_sex

from test_smoke import field, get, running

EXAMPLES = examples.load()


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


def test_the_page_offers_every_example_in_a_picker_marked_made_up(live_page):
    home = get(live_page + "/")
    assert "Example patients (made up)" in home
    options = re.findall(r'<option value="([^"]+)" data-note="([^"]*)"[^>]*>([^<]+)</option>', home)
    assert [o[0] for o in options] == [e.id for e in EXAMPLES]
    for (cid, note, title), e in zip(options, EXAMPLES):
        assert html.unescape(note) == e.note and html.unescape(title) == e.title
    assert "<textarea id=note name=note rows=12" in home and "use the example note" not in home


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
