import csv
import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from trialsieve.judge import RecordedJudge
from trialsieve.label_tool import (DEFINITIONS, EVIDENCE, OLD_LABEL, PARTS, RELABEL_COLUMNS, Sheet, handler_for,
                                   make_relabel_sheet, read_notes)

NOTES = """# Label sheet: how to fill it

text

# Patient notes

## trec-1

A 60-year-old man with COPD.
Second line.

## trec-2

A woman.

# Trials

- NCT00000001: First trial
"""


def make(tmp_path):
    path = tmp_path / "s.csv"
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["patient_id", "nct_id", "rule_id", "kind", "context", "rule", "label", "quote", "comment"])
        w.writerow(["trec-1", "NCT00000001", "code-age", "inclusion", "", "Age 40 to 80", "", "", "code rule"])
        w.writerow(["trec-1", "NCT00000001", "inc-1", "inclusion", "", "COPD", "", "", ""])
    (tmp_path / "s.notes.md").write_text(NOTES)
    return path


def test_read_notes_and_titles(tmp_path):
    notes, titles = read_notes(make(tmp_path).with_suffix(".notes.md"))
    assert notes["trec-1"] == "A 60-year-old man with COPD.\nSecond line."
    assert notes["trec-2"] == "A woman."
    assert titles == {"NCT00000001": "First trial"}


def test_save_writes_the_csv_that_the_recorded_judge_reads(tmp_path):
    path = make(tmp_path)
    sheet = Sheet(path)
    sheet.save(1, "met", "with COPD", "")
    assert sheet.filled() == 1
    judge = RecordedJudge.from_csv(path, "trec-1")
    v = judge.rows[("NCT00000001", "inc-1")]
    assert v.label.value == "met" and v.quote == "with COPD"


def test_save_rejects_unknown_labels(tmp_path):
    sheet = Sheet(make(tmp_path))
    try:
        sheet.save(0, "maybe", "", "")
    except ValueError:
        pass
    else:
        raise AssertionError("bad label accepted")


# ---- Relabel mode (Dec 9): the rules a labeler marked unknown, labeled again in a new sheet ----

def make_labeled(tmp_path):
    path = tmp_path / "s.csv"
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["patient_id", "nct_id", "rule_id", "kind", "context", "rule", "label", "quote", "comment"])
        w.writerow(["trec-1", "NCT00000001", "code-age", "inclusion", "", "Age 40 to 80", "met", "60-year-old",
                    "code rule"])
        w.writerow(["trec-1", "NCT00000001", "inc-1", "inclusion", "", "COPD", "unknown", "", ""])
        w.writerow(["trec-1", "NCT00000001", "exc-1", "exclusion", "", "Asthma", "not_met", "with COPD", ""])
        w.writerow(["trec-1", "NCT00000001", "exc-2", "exclusion", "", "Smoker", "unknown", "", "odd split"])
    (tmp_path / "s.notes.md").write_text(NOTES)
    return path


def test_relabel_sheet_holds_only_the_unknown_rules_and_keeps_the_old_label(tmp_path):
    path = make_labeled(tmp_path)
    before = path.read_bytes()
    out = make_relabel_sheet(path)
    assert out == tmp_path / "s_relabel.csv"
    rows = list(csv.DictReader(open(out, newline="")))
    assert [r["rule_id"] for r in rows] == ["inc-1", "exc-2"]
    assert all(r["label"] == "" and r["quote"] == "" and r[OLD_LABEL] == "unknown" for r in rows)
    assert rows[1]["comment"] == "odd split" and rows[1]["rule"] == "Smoker"
    assert path.read_bytes() == before  # the hand labels are only read


def test_relabels_save_to_the_new_sheet_and_resume(tmp_path):
    path = make_labeled(tmp_path)
    before = path.read_bytes()
    out = make_relabel_sheet(path)
    sheet = Sheet(out)
    assert sheet.relabel and sheet.notes["trec-1"].startswith("A 60-year-old man")  # the first sheet's notes
    sheet.save(0, "met", "with COPD", "")
    assert make_relabel_sheet(path) == out  # a second start keeps what was saved
    rows = list(csv.DictReader(open(out, newline="")))
    assert (rows[0]["label"], rows[0]["quote"], rows[0][OLD_LABEL]) == ("met", "with COPD", "unknown")
    assert (rows[1]["label"], rows[1][OLD_LABEL]) == ("", "unknown")
    assert path.read_bytes() == before
    v = RecordedJudge.from_csv(out, "trec-1").rows[("NCT00000001", "inc-1")]
    assert v.label.value == "met"


def test_relabel_needs_an_unknown_rule(tmp_path):
    path = make(tmp_path)  # nothing labeled yet
    try:
        make_relabel_sheet(path)
    except ValueError as e:
        assert "no rule labeled unknown" in str(e)
    else:
        raise AssertionError("made a relabel sheet with nothing to relabel")
    assert not (tmp_path / "s_relabel.csv").exists()


def test_relabel_page_shows_the_definitions_and_nothing_from_a_model(tmp_path):
    sheet = Sheet(make_relabel_sheet(make_labeled(tmp_path)))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_for(sheet))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    http = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # straight to the local server
    try:
        with http.open(base + "/data") as r:
            d = json.load(r)
        assert set(d) == {"sheet", "rows", "notes", "titles", "relabel", "definitions", "evidence", "parts"}
        assert d["relabel"] is True and d["sheet"] == "s_relabel.csv"
        assert [x["rule_id"] for x in d["rows"]] == ["inc-1", "exc-2"]
        assert all(set(x) == set(RELABEL_COLUMNS) for x in d["rows"])  # the sheet's own columns only
        unknown = {x["label"]: x["text"] for x in d["definitions"]}["unknown"]
        assert "nothing in the note bears on the rule" in unknown
        with http.open(base + "/") as r:
            page = r.read().decode()
        assert "How to label (definitions)" in page and "Relabel" in page
        req = urllib.request.Request(base + "/save", method="POST", headers={"Content-Type": "application/json"},
                                     data=json.dumps({"index": 1, "label": "not_applicable", "quote": "",
                                                      "comment": ""}).encode())
        with http.open(req) as r:
            assert json.load(r) == {"ok": True, "filled": 1, "total": 2}
    finally:
        server.shutdown()
        server.server_close()
    rows = list(csv.DictReader(open(tmp_path / "s_relabel.csv", newline="")))
    assert (rows[1]["label"], rows[1][OLD_LABEL]) == ("not_applicable", "unknown")


def test_the_guide_and_the_page_give_the_same_definitions():
    guide = " ".join((Path(__file__).resolve().parents[1] / "labels" / "README.md").read_text().split())
    for text in [t for _, t in DEFINITIONS] + EVIDENCE + [PARTS]:
        assert " ".join(text.split()) in guide, text[:60]
