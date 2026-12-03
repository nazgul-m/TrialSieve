"""Long trials are judged in parts (judge.MAX_RULES_PER_CALL), with the real client and a temporary cache.

Dec 3 panel: NCT04802759 has about 150 rules; its one answer hit the 8,192-token output limit, so
every rule stayed unknown, and a cut-off answer is never cached, so each screen paid for it again.
No network: a fake transport answers every rule a prompt lists.
"""
import json
import re

from trialsieve.gemini import GeminiClient
from trialsieve.judge import MAX_RULES_PER_CALL, LLMJudge, chunk_rules
from trialsieve.schema import Kind, Label, Rule
from trialsieve.trial import Trial

NOTE = "A 45-year-old woman with HER2-positive metastatic breast cancer. Brain MRI: two brain metastases."
TRIAL = Trial("NCT00000001", "Example", ["Breast cancer"], criteria_text="Inclusion Criteria:\n\n* Adults")


def rules(inclusion: int, exclusion: int) -> list[Rule]:
    return ([Rule(f"inc-{i}", Kind.INCLUSION, f"Inclusion condition {i}") for i in range(1, inclusion + 1)]
            + [Rule(f"exc-{i}", Kind.EXCLUSION, f"Exclusion condition {i}") for i in range(1, exclusion + 1)])


class Model:
    """Answers every rule a prompt lists; exc-5 and exc-60 exclude on the first reading. Prompts
    listing more than `cut_over` rules come back cut off at the output limit."""

    def __init__(self, cut_over: int | None = None):
        self.cut_over = cut_over
        self.calls = []  # (step, rule ids listed)

    def __call__(self, url, headers, body, timeout):
        prompt = json.loads(body)["contents"][0]["parts"][0]["text"]
        step = "check" if "Rules to judge:" in prompt else "judge"
        block = prompt.split("Rules to judge:" if step == "check" else "\nRules:\n")[1].split("Patient note:")[0]
        ids = re.findall(r"^- (\S+) \((?:INCLUSION|EXCLUSION)\)", block, re.M)
        self.calls.append((step, ids))
        verdicts = []
        for rid in ids:
            if rid in ("exc-5", "exc-60"):
                label = "unknown" if step == "check" and rid == "exc-5" else "met"
                quote = "" if label == "unknown" else "two brain metastases"
            else:
                label, quote = "unknown", ""
            verdicts.append({"rule_id": rid, "label": label, "quote": quote, "reason": "From the note."})
        text, finish = json.dumps({"verdicts": verdicts}), "STOP"
        if self.cut_over is not None and len(ids) > self.cut_over:
            text, finish = text[: len(text) // 2], "MAX_TOKENS"
        reply = {"candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": finish}],
                 "usageMetadata": {"promptTokenCount": 2000, "candidatesTokenCount": 60 * len(ids)}}
        return 200, json.dumps(reply).encode(), {}


def judge_with(model, tmp_path, prompt_version="judge_v3"):
    client = GeminiClient(api_key="test-key", cache_dir=tmp_path, transport=model, sleep=lambda s: None)
    return LLMJudge(client, model=client.model, prompt_version=prompt_version)


def test_parts_are_as_even_as_possible_and_short_lists_stay_whole():
    assert MAX_RULES_PER_CALL == 80
    assert [len(p) for p in chunk_rules(rules(60, 87))] == [74, 73]
    assert [len(p) for p in chunk_rules(rules(60, 101))] == [54, 54, 53]  # 161 rules: three parts
    assert chunk_rules(rules(50, 30)) == [rules(50, 30)]
    assert chunk_rules([]) == [[]]


def test_a_long_trial_is_judged_in_parts_merged_and_checked_once(tmp_path):
    model = Model()
    judge = judge_with(model, tmp_path)
    long = rules(60, 87)  # 147 rules, as NCT04802759
    verdicts = judge.judge(NOTE, TRIAL, long)
    assert [step for step, _ in model.calls] == ["judge", "judge", "check"]
    assert [len(ids) for _, ids in model.calls[:2]] == [74, 73]
    assert model.calls[0][1] + model.calls[1][1] == [r.id for r in long]  # every rule asked once, in order
    assert model.calls[2][1] == ["exc-5", "exc-60"]  # one check call over the merged verdicts of both parts
    assert [v.rule_id for v in verdicts] == [r.id for r in long]
    assert not any("no verdict" in v.reason for v in verdicts)
    by_id = {v.rule_id: v for v in verdicts}
    assert by_id["exc-60"].label == Label.MET  # confirmed by the check: excludes
    assert by_id["exc-5"].label == Label.UNKNOWN and by_id["exc-5"].original_label == Label.MET
    assert [(t.step, t.rules) for t in judge.traces] == [("judge", 74), ("judge", 73), ("check", 2)]
    # Each part's answer is cached on its own: the same screen again makes no call.
    again = judge_with(model, tmp_path).judge(NOTE, TRIAL, long)
    assert len(model.calls) == 3 and [v.label for v in again] == [v.label for v in verdicts]


def test_a_trial_within_the_limit_keeps_its_single_call_and_request(tmp_path):
    model = Model()
    judge = judge_with(model, tmp_path, prompt_version="judge_v2")
    short = rules(50, 30)  # 80 rules: one call, the same prompt as before parts existed
    judge.judge(NOTE, TRIAL, short)
    assert [len(ids) for _, ids in model.calls] == [80]
    body = judge.client.body(judge.build_prompt(NOTE, TRIAL, short))
    assert [f.name for f in tmp_path.glob("*.json")] == [f"{judge.client._cache_key(body)}.json"]


def test_a_part_cut_off_at_the_output_limit_leaves_only_its_own_rules_unknown(tmp_path):
    model = Model(cut_over=73)  # the first part (74 rules) is cut off, the second (73) is not
    judge = judge_with(model, tmp_path)
    verdicts = judge.judge(NOTE, TRIAL, rules(60, 87))
    lost = [v.rule_id for v in verdicts if "no verdict" in v.reason]
    assert lost == model.calls[0][1] and len(lost) == 74
    assert model.calls[2] == ("check", ["exc-60"])  # the second part's exclusion is still checked
    assert {v.rule_id: v.label for v in verdicts}["exc-60"] == Label.MET
    assert len(list(tmp_path.glob("*.json"))) == 2  # the cut-off answer is never cached
