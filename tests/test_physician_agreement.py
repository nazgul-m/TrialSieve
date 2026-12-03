"""Scoring against TrialGPT's physician labels: label polarity, 'not applicable', and
rows from test patients kept out of dev scoring."""
import pytest

from trialsieve.judge import MockJudge
from trialsieve.physician_agreement import build_pairs, fold, judge_pairs, map_label, score
from trialsieve.schema import Effect, Kind, Label, effect


def test_labels_keep_the_polarity_of_exclusion_criteria():
    assert map_label(Kind.EXCLUSION, "excluded") == Label.MET  # the exclusion applies: the patient is out
    assert map_label(Kind.EXCLUSION, "not excluded") == Label.NOT_MET
    assert map_label(Kind.INCLUSION, "included") == Label.MET
    assert map_label(Kind.INCLUSION, "Not included") == Label.NOT_MET
    assert map_label(Kind.EXCLUSION, "not enough information") == Label.UNKNOWN
    with pytest.raises(ValueError):
        map_label(Kind.INCLUSION, "excluded")


def test_not_applicable_does_not_stand_in_the_way_as_in_the_app():
    assert fold(Kind.INCLUSION, Label.NOT_APPLICABLE) == Label.MET
    assert fold(Kind.EXCLUSION, Label.NOT_APPLICABLE) == Label.NOT_MET
    for kind in Kind:
        assert effect(kind, fold(kind, Label.NOT_APPLICABLE)) == effect(kind, Label.NOT_APPLICABLE) == Effect.PASSES


def row(i, pid, kind, text, expert, gpt4=None):
    return {"annotation_id": i, "patient_id": pid, "note": "0. A 60-year-old man with COPD.", "trial_id": "NCT1",
            "trial_title": "T", "criterion_type": kind, "criterion_text": text, "expert_eligibility": expert,
            "gpt4_eligibility": gpt4 or expert}


def test_rows_from_test_patients_and_empty_criteria_are_set_aside():
    rows = [row(0, "sigir-1", "inclusion", "COPD", "included"),
            row(1, "sigir-1", "exclusion", "Asthma", "not excluded"),
            row(2, "sigir-1", "exclusion", None, "not excluded"),
            row(3, "trec-2022901", "inclusion", "COPD", "included")]
    pairs, aside = build_pairs(rows)
    assert aside["held_out_rows"] == 1 and aside["rows_without_criterion_text"] == [2]
    assert [(p["patient_id"], [r.id for r in p["rules"]]) for p in pairs] == [("sigir-1", ["inc-1", "exc-1"])]
    scored = judge_pairs(pairs, MockJudge())
    s = score(scored, boot=50)
    assert s["criteria"] == 2 and s["judge"]["three_labels"]["count"] == 0  # the mock says unknown to both
    assert s["gpt4_trialgpt"]["strict_four_labels"]["rate"] == 1.0
