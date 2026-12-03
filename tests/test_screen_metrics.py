import json
from pathlib import Path

import pytest

from trialsieve import ctgov
from trialsieve.judge import LLMJudge, MockJudge
from trialsieve.metrics import PairResult, auroc, rule_agreement, screening_metrics
from trialsieve.schema import Group, Label, TrialScreen
from trialsieve.screen import Policy, screen_patient, screen_trial
from trialsieve.trial import Trial

FIXTURES = Path(__file__).parent / "fixtures"
NOTE = "A 58-year-old woman with stage IV breast cancer. No history of diabetes. ECOG 1."


def trial(**kw):
    base = dict(nct_id="NCT00000001", title="Test", criteria_text=(
        "Inclusion Criteria:\n\n* Metastatic breast cancer\n* ECOG 0-1\n\nExclusion Criteria:\n\n* Diabetes"))
    base.update(kw)
    return Trial(**base)


class CountingJudge(MockJudge):
    def __init__(self):
        self.calls = 0

    def judge(self, note, t, rules):
        self.calls += 1
        return super().judge(note, t, rules)


def answer(*rows):
    return LLMJudge(lambda p: json.dumps({"verdicts": [dict(zip(("rule_id", "label", "quote"), r)) for r in rows]}),
                    model="fake")


def test_unknown_never_excludes():
    s = screen_trial(NOTE, trial(), MockJudge())
    assert s.group == Group.NEEDS_INFO and len(s.to_check) == 3 and s.why == []


def test_code_rule_excludes_without_calling_the_model():
    judge = CountingJudge()
    s = screen_trial(NOTE, trial(sex="MALE"), judge)
    assert s.group == Group.EXCLUDED and judge.calls == 0
    assert s.why == ["Sex: male only (trial's field)"]
    assert s.verdict_for("code-sex").quote == "woman"


def test_all_inclusion_met_is_likely_eligible():
    judge = answer(("inc-1", "met", "stage IV breast cancer"), ("inc-2", "met", "ECOG 1"),
                   ("exc-1", "not_met", "No history of diabetes"))
    s = screen_trial(NOTE, trial(min_age="18 Years"), judge)
    assert s.group == Group.LIKELY_ELIGIBLE and s.to_check == []


def test_open_exclusion_is_listed_but_does_not_block_by_default():
    judge = answer(("inc-1", "met", "stage IV breast cancer"), ("inc-2", "met", "ECOG 1"), ("exc-1", "unknown", None))
    assert screen_trial(NOTE, trial(), judge).group == Group.LIKELY_ELIGIBLE
    strict = Policy(open_exclusion_blocks=True)
    assert screen_trial(NOTE, trial(), judge, strict).group == Group.NEEDS_INFO


def test_made_up_quote_cannot_exclude():
    judge = answer(("inc-1", "met", "stage IV breast cancer"), ("inc-2", "met", "ECOG 1"),
                   ("exc-1", "met", "long history of diabetes"))  # the note says the opposite
    s = screen_trial(NOTE, trial(), judge)
    v = s.verdict_for("exc-1")
    assert v.label == Label.UNKNOWN and v.original_label == Label.MET
    # It cannot exclude, and the doubt keeps the trial out of "likely eligible": check it first.
    assert s.group == Group.NEEDS_INFO and s.to_check[0] == "Diabetes"


def test_screen_patient_orders_groups_and_round_trips_json():
    trials = [trial(nct_id="NCT1", sex="MALE"), trial(nct_id="NCT2")]
    run = screen_patient(NOTE, trials, MockJudge())
    assert [s.group for s in run.screens] == [Group.NEEDS_INFO, Group.EXCLUDED]
    assert run.model_calls == 1
    d = json.loads(json.dumps(run.screens[1].to_dict()))
    assert TrialScreen.from_dict(d) == run.screens[1]


def test_real_api_fixture_parses_and_screens():
    study = json.loads((FIXTURES / "NCT06220214.json").read_text())
    t = ctgov.parse_study(study)
    assert t.nct_id == "NCT06220214" and t.criteria_text
    s = screen_trial(NOTE, t, MockJudge())
    assert s.group in (Group.NEEDS_INFO, Group.EXCLUDED) and len(s.rules) >= 4


def test_fetch_reads_the_cache_without_network(tmp_path, monkeypatch):
    for f in FIXTURES.glob("NCT*.json"):
        (tmp_path / f.name).write_text(f.read_text())
    monkeypatch.setattr(ctgov, "_get", lambda url: pytest.fail("network used"))
    got = ctgov.fetch_trials(["nct03548207", "NCT06220214"], cache_dir=tmp_path)
    assert sorted(got) == ["NCT03548207", "NCT06220214"]


def test_auroc():
    assert auroc([0.9, 0.8, 0.1, 0.2], [True, True, False, False]) == 1.0
    assert auroc([0.1, 0.2, 0.9, 0.8], [True, True, False, False]) == 0.0
    assert auroc([1, 1, 1, 1], [True, False, True, False]) == 0.5
    assert auroc([1, 0], [True, True]) is None


def test_screening_metrics_counts_and_intervals():
    pairs = [
        PairResult("p1", "a", Group.EXCLUDED, 2, code_excluded=True),
        PairResult("p1", "b", Group.NEEDS_INFO, 2),
        PairResult("p1", "c", Group.LIKELY_ELIGIBLE, 1),
        PairResult("p2", "d", Group.EXCLUDED, 1),
        PairResult("p2", "e", Group.NEEDS_INFO, 0),
    ]
    m = screening_metrics(pairs, n_boot=200)
    r = m["rates"]
    assert (r["missed_eligible"]["count"], r["missed_eligible"]["of"]) == (1, 2)
    assert r["code_dropped_eligible"]["rate"] == 0.5
    assert r["excluded_shown_likely"]["rate"] == 0.5
    assert m["pairs_by_label"] == {"2": 2, "1": 2, "0": 1}
    lo, hi = r["excluded_caught"]["ci95"]
    assert 0 <= lo <= hi <= 1


def test_rule_agreement():
    gold = {1: Label.MET, 2: Label.UNKNOWN, 3: Label.NOT_MET, 4: Label.UNKNOWN}
    pred = {1: Label.MET, 2: Label.UNKNOWN, 3: Label.MET, 4: Label.MET}
    m = rule_agreement(pred, gold)
    assert m["n"] == 4 and m["accuracy"] == 0.5 and m["unknown_kept"] == 0.5
