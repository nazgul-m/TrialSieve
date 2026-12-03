"""Regression tests for the Dec 3 judge fixes, each from a real failing example.

The fixtures hold the real notes, rules and recorded model answers (tests/fixtures/
judge_regressions.json; TREC 2021 notes are public, the demo note is made up). No network.
"""
import json
from pathlib import Path

from trialsieve.judge import LLMJudge
from trialsieve.quotes import check_consistency, enforce_quotes
from trialsieve.schema import Group, Kind, Label, Rule, Verdict
from trialsieve.screen import Policy, decide

FX = json.loads((Path(__file__).parent / "fixtures" / "judge_regressions.json").read_text())


def _rules(case):
    return [Rule(r["id"], Kind(r["kind"]), r["text"], r.get("context")) for r in case["rules"]]


def _replay(case, prompt_version="judge_v2"):
    """Parse the recorded answer exactly as the judge does."""
    judge = LLMJudge(lambda p: json.dumps(case["answer"]), model="recorded", prompt_version=prompt_version)
    rules = _rules(case)
    verdicts, problems = judge.parse(json.dumps(case["answer"]), rules)
    assert problems == []
    return rules, verdicts


def test_reason_that_contradicts_its_label_cannot_decide():
    # Dec 2 demo: "No stage IV (metastatic) breast cancer" came back met, reason "... NOT met".
    case = FX["shortstop_flipped_negation"]
    rules, verdicts = _replay(case)
    checked, quote_failures = enforce_quotes(verdicts, case["note"])
    assert quote_failures == []  # the quote itself is real
    out, problems = check_consistency(checked, rules)
    flipped = out[0]
    assert flipped.label == Label.UNKNOWN and flipped.original_label == Label.MET
    assert [(p.rule_id, p.problem) for p in problems] == [("inc-20", "reason contradicts label")]
    assert out[1].label == Label.MET  # the consistent ECOG verdict is untouched


def test_quote_that_negates_the_rule_cannot_exclude():
    # Patient trec-202113: "Obstructing urolithiasis" marked met from "non-obstructing stone".
    case = FX["urolithiasis_negated_quote"]
    rules, verdicts = _replay(case)
    checked, _ = enforce_quotes(verdicts, case["note"])
    out, problems = check_consistency(checked, rules)
    assert out[0].label == Label.UNKNOWN and out[0].original_label == Label.MET
    assert problems[0].problem == "quote negates the rule"
    # A rule with a negation inside is left to the model ("Poor responders to interferon"
    # met from "no response" was right on patient trec-20217).
    poor = Rule("inc-3", Kind.INCLUSION, "Poor responders to, or unwilling to use interferon-based therapy")
    ok = Verdict("inc-3", Label.MET, "tx with interferon x2 with no response", "No response twice.", "model:x")
    assert check_consistency([ok], [poor])[0][0].label == Label.MET


def test_hedged_quote_cannot_exclude_and_keeps_the_trial_out_of_likely_eligible():
    # Patient trec-202115: "CT scan showing abscess" met from "likely diverticular abscess".
    case = FX["abscess_hedged_quote"]
    rules, verdicts = _replay(case)
    checked, quote_failures = enforce_quotes(verdicts, case["note"])
    assert quote_failures == []
    assert decide(rules, checked, Policy())[0] == Group.EXCLUDED  # what v2 did
    out, problems = check_consistency(checked, rules)
    assert [p.problem for p in problems] == ["hedged quote would exclude"]
    group, why, to_check = decide(rules, out, Policy())
    assert group == Group.NEEDS_INFO and why == []
    assert to_check[0] == "CT scan showing abscess"  # the doubted rule is listed first
