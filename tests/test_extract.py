"""Reading the condition and the place from a pasted note: the model step, and the offline rules."""
import json
from pathlib import Path

import pytest

from app import extract
from trialsieve import calllog
from trialsieve.gemini import GeminiClient

FIXTURES = Path(__file__).parent / "fixtures"
# The app's example note until Dec 3, and the real answer Gemini Flash-Lite gave for it (Dec 2, 2026;
# 342 tokens). The eight example patients that replaced it are in app/examples.json.
EXAMPLE = ("45-year-old woman with HER2-positive metastatic breast cancer, diagnosed 2024. "
           "ECOG performance status 1. Prior treatment with trastuzumab and pertuzumab. "
           "No brain metastases. Lives in Brooklyn, NY 11215.")
DEMO_ANSWER = (FIXTURES / "gemini_extract_demo_note.json").read_bytes()


class Replies:
    def __init__(self, *answers):
        self.answers = list(answers)
        self.bodies = []

    def __call__(self, url, headers, body, timeout):
        self.bodies.append(json.loads(body))
        return self.answers.pop(0)


def model(transport, log=None, cache=None):
    return GeminiClient(api_key="test-key", transport=transport, cache_dir=cache, sleep=lambda s: None,
                        schema=extract.SCHEMA, max_output_tokens=256, call_log=log, trace_id="screen-1",
                        prompt_version=extract.PROMPT_VERSION, step="extract")


def gemini_says(**fields):
    return json.dumps({"candidates": [{"content": {"parts": [{"text": json.dumps(fields)}]},
                                       "finishReason": "STOP"}],
                       "usageMetadata": {"promptTokenCount": 300, "candidatesTokenCount": 40}}).encode()


# ---- the model step ---------------------------------------------------------------------
def test_the_demo_note_through_the_model_with_its_recorded_answer(tmp_path):
    log = calllog.CallLog()
    t = Replies((200, DEMO_ANSWER, {}))
    first = extract.extract(EXAMPLE, model(t, log, tmp_path))
    assert (first.condition, first.location(), first.city, first.state) == ("breast cancer", "11215", "Brooklyn", "NY")
    assert first.source == "model:gemini-3.5-flash-lite" and not first.problem
    config = t.bodies[0]["generationConfig"]
    assert config["responseJsonSchema"] == extract.SCHEMA
    assert EXAMPLE in t.bodies[0]["contents"][0]["parts"][0]["text"]
    # cached like the judge's calls: the second reading makes no request and costs nothing
    again = extract.extract(EXAMPLE, model(t, log, tmp_path))
    assert again == first and len(t.bodies) == 1
    assert [(r["step"], r["prompt_version"], r["cache_hit"]) for r in log.records] == [
        ("extract", "extract_v1", False), ("extract", "extract_v1", True)]
    assert log.records[0]["cost_usd"] < 0.01  # under a cent


def test_a_place_the_note_does_not_state_is_dropped():
    note = "61-year-old man with metastatic colorectal cancer. Lives in Queens."
    got = extract.extract(note, model(Replies((200, gemini_says(
        condition="colorectal cancer", zip="11375", city="Queens", state="NY"), {}))))
    assert got.condition == "colorectal cancer"
    assert got.zip_code == "" and "11375" in got.problem  # invented ZIP: not in the note
    assert got.location() == "Queens, NY"


def test_a_failed_model_call_falls_back_to_the_rules():
    broke = json.dumps({"error": {"code": 402, "message": "prepayment credits are depleted"}}).encode()
    got = extract.extract(EXAMPLE, model(Replies((402, broke, {}))))
    assert got.source == "rules" and "could not read" in got.problem
    assert (got.condition, got.location()) == ("breast cancer", "11215")


def test_without_model_access_there_is_no_client(no_key):
    assert extract.model_client() is None


# ---- the offline rules ------------------------------------------------------------------
@pytest.mark.parametrize("note, condition, location", [
    (EXAMPLE, "breast cancer", "11215"),
    ("62-year-old man with stage IV non-small cell lung cancer, EGFR exon 19. Lives in Boston, MA.",
     "non-small cell lung cancer", "Boston, MA"),
    ("70 yo M with mCRPC on enzalutamide; WBC 11500/uL. Resides in Austin, Texas.", "prostate cancer",
     "Austin, TX"),
    ("58F with relapsed DLBCL after R-CHOP. ZIP code: 10032.", "diffuse large B-cell lymphoma", "10032"),
    ("History of hypertension, now newly diagnosed pancreatic adenocarcinoma. Chicago, IL 60611.",
     "pancreatic cancer", "60611"),
    ("54-year-old woman with type 2 diabetes. Lives in Brooklyn.", "type 2 diabetes", "Brooklyn"),
    ("A 64-year-old man with non-Hodgkin's lymphoma.", "non-Hodgkin lymphoma", ""),
    ("Platelets 150000, ANC 12000 cells/uL, creatinine 1.1.", "", ""),
])
def test_rules_read_common_notes(note, condition, location):
    got = extract.extract_by_rules(note)
    assert (got.condition, got.location()) == (condition, location)
    assert got.source == "rules"
