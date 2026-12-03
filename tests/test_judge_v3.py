"""Regression tests for the Dec 3 judge fixes, each from a real failing example.

The fixtures hold the real notes, rules and recorded model answers (tests/fixtures/
judge_regressions.json; TREC 2021 notes are public, the demo note is made up). No network.
"""
import hashlib
import json
from pathlib import Path

import pytest

from trialsieve.criteria import is_negative_rule, is_routine_check, split_trial
from trialsieve.judge import LLMJudge
from trialsieve.quotes import check_consistency, enforce_quotes
from trialsieve.schema import Group, Kind, Label, Rule, Verdict
from trialsieve.screen import Policy, decide, screen_trial
from trialsieve.trial import Trial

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


def _trial(case):
    return Trial(case["nct_id"], case["title"], case["conditions"],
                 inclusion_text=case["inclusion_text"], exclusion_text=case["exclusion_text"])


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


def test_two_step_check_overrules_an_undated_history_and_logs_both_calls():
    # Patient trec-202119: "Hearth infarction or cardiac surgery in last 3 months" was met from
    # "history of CAD and prior MI" (v2). The v3 check sees only that rule and says unknown.
    case = FX["mi_time_window_two_step"]
    trial = _trial(case)
    prompts = []

    def client(prompt):
        prompts.append(prompt)
        return json.dumps(case["check_answer"] if "Rules to judge:" in prompt else case["first_answer"])

    judge = LLMJudge(client, model="recorded", prompt_version="judge_v3")
    screen = screen_trial(case["note"], trial, judge)
    assert len(prompts) == 2
    check_rules = prompts[1].split("Rules to judge:")[1].split("Patient note:")[0]
    assert "exc-5 (EXCLUSION)" in check_rules and "exc-4" not in check_rules  # only the excluding rule
    v = screen.verdict_for("exc-5")
    assert v.label == Label.UNKNOWN and v.original_label == Label.MET and "[first reading: met]" in v.reason
    assert screen.group == Group.NEEDS_INFO and screen.to_check[0].startswith("Hearth infarction")
    assert [t.step for t in judge.traces] == ["judge", "check"]
    assert [t.prompt_version for t in judge.traces] == ["judge_v2", "judge_v3_check"]
    # With v2 alone the same first answer excludes the trial.
    v2 = LLMJudge(lambda p: json.dumps(case["first_answer"]), model="recorded", prompt_version="judge_v2")
    assert screen_trial(case["note"], trial, v2).group == Group.EXCLUDED


def test_negative_rules_are_marked_for_v3_only_and_the_v2_prompt_is_unchanged():
    case = FX["astrocytoma_v2_prompt"]
    trial = _trial(case)
    rules = split_trial(trial).rules
    by_text = {r.text: r for r in rules}
    assert is_negative_rule(by_text["No brain stem tumors"].text)
    assert not is_negative_rule("Non-small cell lung cancer") and not is_negative_rule("Nodal stage N0-N1")
    check = LLMJudge(lambda p: "{}", prompt_version="judge_v3_check").build_prompt(case["note"], trial, rules)
    assert "(INCLUSION) [negative]: No brain stem tumors" in check
    # The v2 prompt must stay byte for byte the same, or every cached v2 answer is lost
    # (about $1 to redo dev patients 1-20). This hash matches the cached answer.
    v2 = LLMJudge(lambda p: "{}", prompt_version="judge_v2").build_prompt(case["note"], trial, rules)
    assert "[negative]" not in v2
    assert hashlib.sha256(v2.encode()).hexdigest() == (
        "1380f8630207438b7ecab23f0627f1527f3637c6029514b33b3d80545caa25fe")


def test_v3_check_has_its_own_answer_schema_without_touching_the_shared_client():
    class Client:
        schema = {"default": True}

        def __call__(self, prompt):
            return "{}"

    shared = Client()
    judge = LLMJudge(shared, prompt_version="judge_v3")
    assert judge.client is shared and shared.schema == {"default": True}
    order = list(judge.checker.client.schema["properties"]["verdicts"]["items"]["properties"])
    assert order == ["rule_id", "reason", "label", "quote"]  # reason first, then the label


def test_likely_eligible_settings():
    # Live demo trial NCT07612215: labs left open; the note confirms the diagnosis rules.
    rules = [
        Rule("inc-1", Kind.INCLUSION, "Female patients aged 18 years or older."),
        Rule("inc-2", Kind.INCLUSION, "Hemoglobin ≥9.0 g/dL, without transfusion or growth factors within 1 week",
             context="Patient has adequate organ function, as defined by the following laboratory values:"),
        Rule("inc-3", Kind.INCLUSION, "Platelets ≥100×103/μL"),
        Rule("inc-4", Kind.INCLUSION, "Disease progression on or after at least one line of prior therapy"),
    ]
    met = Verdict("inc-1", Label.MET, "45-year-old woman", "", "model:x")
    open_ = [Verdict(r.id, Label.UNKNOWN, None, "Not stated.", "model:x") for r in rules[1:]]
    assert is_routine_check(rules[1].display()) and is_routine_check(rules[2].display())
    assert not is_routine_check(rules[3].display())
    labs_only = [met, open_[0], open_[1], Verdict("inc-4", Label.MET, "x", "", "model:x")]
    assert decide(rules, labs_only, Policy.likely("strict"))[0] == Group.NEEDS_INFO
    assert decide(rules, labs_only, Policy.likely("routine"))[0] == Group.LIKELY_ELIGIBLE
    assert decide(rules, labs_only, Policy.likely("one_open"))[0] == Group.NEEDS_INFO  # two open
    one_left = [met, open_[2], Verdict("inc-2", Label.MET, "x", "", "model:x"),
                Verdict("inc-3", Label.MET, "x", "", "model:x")]
    assert decide(rules, one_left, Policy.likely("one_open"))[0] == Group.LIKELY_ELIGIBLE
    assert decide(rules, one_left, Policy.likely("routine"))[0] == Group.NEEDS_INFO  # not a routine check


def test_check_step_can_run_on_another_model(monkeypatch):
    class Client:
        model = "gemini-3.5-flash-lite"
        schema = None

        def __call__(self, prompt):
            return "{}"

    shared = Client()
    monkeypatch.setenv("TRIALSIEVE_CHECK_MODEL", "gemini-3.8-flash")
    judge = LLMJudge(shared, model=shared.model, prompt_version="judge_v3")
    assert judge.client is shared and shared.model == "gemini-3.5-flash-lite"
    assert judge.checker.client.model == judge.checker.model == "gemini-3.8-flash"
    monkeypatch.delenv("TRIALSIEVE_CHECK_MODEL")
    assert LLMJudge(shared, model=shared.model, prompt_version="judge_v3").checker.model == "gemini-3.5-flash-lite"


def test_two_step_rechecks_a_self_contradicting_verdict():
    # Dec 2 demo, ShortStop-HER2 (early-stage patients only). v2 excluded it for the wrong
    # reason (a metastatic cancer read as "severe, uncontrolled systemic disease") and marked
    # "No stage IV (metastatic) breast cancer" met while its reason said NOT met.
    case = FX["shortstop_flipped_negation"]
    trial = Trial(case["nct_id"], case["title"], case["conditions"], criteria_text=case["criteria_text"])

    def client(prompt):
        return json.dumps(case["check_answer"] if "Rules to judge:" in prompt else case["first_answer"])

    v2 = screen_trial(case["note"], trial, LLMJudge(lambda p: json.dumps(case["first_answer"]),
                                                    prompt_version="judge_v2"))
    assert v2.group == Group.EXCLUDED and v2.why[0].startswith("No patients with severe, uncontrolled")
    assert v2.verdict_for("inc-20").label == Label.UNKNOWN  # caught by the code check, but not re-judged
    v3 = screen_trial(case["note"], trial, LLMJudge(client, prompt_version="judge_v3"))
    assert v3.group == Group.EXCLUDED and v3.why == ["No stage IV (metastatic) breast cancer"]
    stage = v3.verdict_for("inc-20")
    assert stage.label == Label.NOT_MET and "[first reading: met]" in stage.reason
    assert v3.verdict_for("inc-28").label == Label.UNKNOWN


def test_check_step_shares_the_real_client_and_keeps_its_cache_keys(tmp_path, monkeypatch):
    from trialsieve.gemini import GeminiClient

    sent = []

    def transport(url, headers, body, timeout):
        sent.append((url, json.loads(body)))
        reply = {"candidates": [{"content": {"parts": [{"text": '{"verdicts": []}'}]}, "finishReason": "STOP"}],
                 "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 2}}
        return 200, json.dumps(reply).encode(), {}

    client = GeminiClient(api_key="test-key", cache_dir=tmp_path, transport=transport, sleep=lambda s: None)
    judge = LLMJudge(client, model=client.model, prompt_version="judge_v3")
    check = judge.checker.client
    check("a check prompt")
    first_schema = list(client.body("x")["generationConfig"]["responseJsonSchema"]["properties"]["verdicts"]
                        ["items"]["properties"])
    check_schema = list(sent[0][1]["generationConfig"]["responseJsonSchema"]["properties"]["verdicts"]
                        ["items"]["properties"])
    assert first_schema == ["rule_id", "label", "quote", "reason"] and check_schema[1] == "reason"
    check._pause_until = 42.0  # retry pauses are shared with the original client
    assert client._pause_until == 42.0
    check("a check prompt")  # the second time it comes from the shared disk cache
    assert len(sent) == 1 and len(list(tmp_path.glob("*.json"))) == 1


def test_v3_under_the_evals_budget_wrapper_and_call_log(tmp_path):
    # The evals wrap the client in costs.MeteredClient; the app sets the screen's trace id
    # on the client after the judge is made. Both steps must go through one budget and one
    # log, under that trace id, each with its own answer schema and step label.
    from trialsieve import calllog
    from trialsieve.costs import MeteredClient
    from trialsieve.gemini import GeminiClient

    trial = Trial("NCT00000001", "Example", ["Breast cancer"], criteria_text=(
        "Inclusion Criteria:\n\n* HER2-positive breast cancer\n\nExclusion Criteria:\n\n* Prior trastuzumab\n"))
    note = "A 58-year-old woman with HER2-positive breast cancer. She received trastuzumab in 2023."
    first = {"verdicts": [
        {"rule_id": "inc-1", "label": "met", "quote": "HER2-positive breast cancer", "reason": "Stated."},
        {"rule_id": "exc-1", "label": "met", "quote": "She received trastuzumab in 2023", "reason": "Stated."}]}
    check = {"verdicts": [{"rule_id": "exc-1", "reason": "She received trastuzumab.", "label": "met",
                           "quote": "She received trastuzumab in 2023"}]}
    bodies = []

    def transport(url, headers, body, timeout):
        bodies.append(json.loads(body))
        text = json.dumps(check if len(bodies) == 2 else first)
        reply = {"candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": "STOP"}],
                 "usageMetadata": {"promptTokenCount": 1000, "candidatesTokenCount": 100}}
        return 200, json.dumps(reply).encode(), {}

    log = calllog.CallLog()
    client = GeminiClient(api_key="test-key", cache_dir=tmp_path, transport=transport, call_log=log,
                          prompt_version="judge_v3")
    metered = MeteredClient(client, max_usd=1.0)
    judge = LLMJudge(metered, model=client.model, prompt_version="judge_v3")
    client.trace_id = "screen-1"  # set after the judge is made, as app/pipeline.py does
    screen = screen_trial(note, trial, judge)
    assert screen.group == Group.EXCLUDED and screen.why == ["Prior trastuzumab"]
    assert [list(b["generationConfig"]["responseJsonSchema"]["properties"]["verdicts"]["items"]["properties"])[1]
            for b in bodies] == ["label", "reason"]  # v2's answer format, then the check's
    assert [(r["trace_id"], r["step"], r["prompt_version"]) for r in log.records] == [
        ("screen-1", "judge", "judge_v3"), ("screen-1", "check", "judge_v3_check")]
    assert metered.real_calls == 2 and metered.spent == pytest.approx(sum(r["cost_usd"] for r in log.records))


def test_another_check_model_keeps_its_own_refusals(tmp_path, monkeypatch):
    # Gemini 3.8 Flash refuses thinking level "minimal" (HTTP 400). The client then drops the
    # thinking setting; that must not leak into the Flash-Lite client of the first step.
    from trialsieve.gemini import GeminiClient

    def transport(url, headers, body, timeout):
        if "gemini-3.8-flash" in url and "thinkingConfig" in json.loads(body)["generationConfig"]:
            return 400, b'{"error": {"message": "Thinking level MINIMAL is not supported for this model."}}', {}
        reply = {"candidates": [{"content": {"parts": [{"text": '{"verdicts": []}'}]}, "finishReason": "STOP"}],
                 "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 2}}
        return 200, json.dumps(reply).encode(), {}

    client = GeminiClient(api_key="test-key", cache_dir=tmp_path, transport=transport, sleep=lambda s: None)
    monkeypatch.setenv("TRIALSIEVE_CHECK_MODEL", "gemini-3.8-flash")
    judge = LLMJudge(client, model=client.model, prompt_version="judge_v3")
    judge.checker.client("a check prompt")
    assert "thinkingConfig" in client.body("x")["generationConfig"]  # the first step is untouched
    monkeypatch.setenv("TRIALSIEVE_CHECK_THINKING", "low")
    low = LLMJudge(client, model=client.model, prompt_version="judge_v3").checker.client
    assert low.body("x")["generationConfig"]["thinkingConfig"] == {"thinkingLevel": "low"}
    # Both steps on Flash: TRIALSIEVE_THINKING sets the first step too; the shared client is untouched.
    monkeypatch.delenv("TRIALSIEVE_CHECK_THINKING")
    monkeypatch.setenv("TRIALSIEVE_THINKING", "low")
    both = LLMJudge(client, model=client.model, prompt_version="judge_v3")
    for c in (both.client, both.checker.client):
        assert c.body("x")["generationConfig"]["thinkingConfig"] == {"thinkingLevel": "low"}
    assert client.body("x")["generationConfig"]["thinkingConfig"] == {"thinkingLevel": "minimal"}
