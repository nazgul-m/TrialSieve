import csv

from trialsieve.judge import RecordedJudge
from trialsieve.label_tool import Sheet, read_notes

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
