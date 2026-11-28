import json

from trialsieve.judge import LLMJudge, MockJudge, RecordedJudge
from trialsieve.quotes import enforce_quotes, quote_in_note
from trialsieve.schema import Kind, Label, Rule, Verdict
from trialsieve.trial import Trial

NOTE = "A 58-year-old woman with “stage IV” breast cancer. No history of diabetes. ECOG 1."
RULES = [
    Rule("inc-1", Kind.INCLUSION, "Metastatic breast cancer"),
    Rule("inc-2", Kind.INCLUSION, "ECOG 0-1"),
    Rule("exc-1", Kind.EXCLUSION, "Diabetes"),
]
TRIAL = Trial("NCT00000001", title="Test trial", conditions=["Breast Cancer"])


def test_quote_matching_rules():
    assert quote_in_note("stage IV breast cancer", NOTE.replace("“", "").replace("”", ""))
    assert quote_in_note('"stage IV" breast cancer', NOTE)  # curly vs straight quotes
    assert quote_in_note("A 58-YEAR-OLD   woman", NOTE)  # case and spacing
    assert quote_in_note("58-year-old woman ... ECOG 1", NOTE)  # skipped words, in order
    assert not quote_in_note("ECOG 1 ... 58-year-old woman", NOTE)  # out of order
    assert not quote_in_note("stage III breast cancer", NOTE)  # one word changed
    assert not quote_in_note("", NOTE) and not quote_in_note(None, NOTE)


def test_enforce_turns_unsupported_decisions_into_unknown():
    verdicts = [
        Verdict("inc-1", Label.MET, "stage IV” breast cancer", "", "model:x"),
        Verdict("inc-2", Label.MET, "ECOG 0", "", "model:x"),  # not in the note
        Verdict("exc-1", Label.NOT_MET, None, "", "model:x"),  # no quote
        Verdict("code-status", Label.NOT_MET, None, "", "code"),  # trial field, no quote needed
        Verdict("exc-2", Label.NOT_APPLICABLE, None, "", "model:x"),
    ]
    out, failures = enforce_quotes(verdicts, NOTE)
    assert out[0].label == Label.MET and out[0].quote_ok is True
    assert out[1].label == Label.UNKNOWN and out[1].original_label == Label.MET and out[1].quote_ok is False
    assert out[2].label == Label.UNKNOWN and "no quote given" in out[2].reason
    assert out[3].label == Label.NOT_MET
    assert out[4].label == Label.NOT_APPLICABLE
    assert [f.rule_id for f in failures] == ["inc-2", "exc-1"]  # logged before the fallback


def test_mock_judge_says_unknown_to_everything():
    out = MockJudge().judge(NOTE, TRIAL, RULES)
    assert [v.label for v in out] == [Label.UNKNOWN] * 3


def test_recorded_judge_replays_saved_verdicts(tmp_path):
    f = tmp_path / "labels.jsonl"
    rows = [
        {"patient_id": "p1", "nct_id": "NCT00000001", "rule_id": "inc-2", "label": "met", "quote": "ECOG 1"},
        {"patient_id": "p2", "nct_id": "NCT00000001", "rule_id": "inc-1", "label": "not_met", "quote": "x"},
    ]
    f.write_text("\n".join(json.dumps(r) for r in rows))
    out = RecordedJudge.from_jsonl(f, "p1").judge(NOTE, TRIAL, RULES)
    assert [v.label for v in out] == [Label.UNKNOWN, Label.MET, Label.UNKNOWN]


def _llm(answer):
    return LLMJudge(lambda prompt: answer, model="fake")


def test_llm_prompt_holds_rules_and_note():
    prompt = _llm("{}").build_prompt(NOTE, TRIAL, RULES + [Rule("inc-3", Kind.INCLUSION, "Stage III or IV", group="any")])
    assert "inc-1 (INCLUSION): Metastatic breast cancer" in prompt
    assert "exc-1 (EXCLUSION): Diabetes" in prompt
    assert "[alternatives: one is enough]" in prompt
    assert NOTE in prompt and "{{" not in prompt


def test_v2_prompt_shows_the_original_criteria_text():
    trial = Trial("NCT00000002", title="Lymphoma trial", conditions=["Lymphoma"],
                  inclusion_text="inclusion criteria: \n\n Diagnosis of \n\n Burkitt's lymphoma, \n\n Mantle cell lymphoma.",
                  exclusion_text="exclusion criteria: \n\n Pregnancy")
    judge = LLMJudge(lambda prompt: "{}", model="fake", prompt_version="judge_v2")
    prompt = judge.build_prompt(NOTE, trial, RULES)
    assert "Diagnosis of\nBurkitt's lymphoma,\nMantle cell lymphoma." in prompt  # blank lines and indents dropped
    assert "Exclusion criteria:\nexclusion criteria:\nPregnancy" in prompt
    assert "inc-1 (INCLUSION): Metastatic breast cancer" in prompt
    assert NOTE in prompt and "{{" not in prompt
    long = Trial("NCT00000003", criteria_text="x" * 20000)
    assert judge.build_prompt(NOTE, long, RULES).count("x") < 12100  # capped


def test_llm_parse_good_answer_in_code_fence():
    answer = "```json\n" + json.dumps({"verdicts": [
        {"rule_id": "inc-1", "label": "met", "quote": "stage IV", "reason": "metastatic"},
        {"rule_id": "inc-2", "label": "Not Met", "quote": "ECOG 1", "reason": ""},
        {"rule_id": "exc-1", "label": "not_met", "quote": "No history of diabetes", "reason": ""},
    ]}) + "\n```"
    judge = _llm(answer)
    out = judge.judge(NOTE, TRIAL, RULES)
    assert [v.label for v in out] == [Label.MET, Label.NOT_MET, Label.NOT_MET]
    assert judge.traces[0].parse_problems == [] and judge.traces[0].nct_id == "NCT00000001"


def test_llm_parse_survives_bad_answers():
    answer = json.dumps([
        {"rule_id": "inc-1", "label": "probably", "quote": "x"},  # bad label
        {"rule_id": "inc-9", "label": "met"},  # rule that does not exist
    ])
    out, problems = _llm("").parse(answer, RULES)
    assert [v.label for v in out] == [Label.UNKNOWN] * 3
    assert any("bad label" in p for p in problems)
    assert any("inc-9" in p for p in problems)
    assert any("no verdict for exc-1" in p for p in problems)
    out, problems = _llm("").parse("I cannot help with that.", RULES)
    assert [v.label for v in out] == [Label.UNKNOWN] * 3 and problems


def test_recorded_judge_reads_a_filled_label_sheet(tmp_path):
    f = tmp_path / "sheet.csv"
    f.write_text(
        "patient_id,nct_id,rule_id,kind,context,rule,label,quote,comment\n"
        "p1,NCT00000001,inc-1,inclusion,,Metastatic breast cancer,met,stage IV,\n"
        "p1,NCT00000001,inc-2,inclusion,,ECOG 0-1,Not Met,ECOG 1,typo on purpose\n"
        "p1,NCT00000001,exc-1,exclusion,,Diabetes,,,left blank\n"
    )
    out = RecordedJudge.from_csv(f, "p1").judge(NOTE, TRIAL, RULES)
    assert [v.label for v in out] == [Label.MET, Label.NOT_MET, Label.UNKNOWN]
    assert out[1].reason == "typo on purpose"
