"""Prompt v4 (Dec 4): the check step does not read a partial treatment history as proof.

From missing-fact case mf-11, with the recorded model answers (tests/fixtures/
judge_regressions.json). No network.
"""
import json
from pathlib import Path

from trialsieve.judge import LLMJudge, load_answer_schema
from trialsieve.schema import Kind, Label, Rule
from trialsieve.trial import Trial

FX = json.loads((Path(__file__).parent / "fixtures" / "judge_regressions.json").read_text())


def test_v4_check_does_not_read_a_partial_treatment_history_as_proof():
    # The deleted sentence said she received velcade (bortezomib). v2 and v3's check read the
    # rest of the history ("Initially treated with melphalan ... VAD ...") as complete.
    case = FX["myeloma_partial_history_v4"]
    trial = Trial(case["nct_id"], case["title"], case["conditions"], inclusion_text=case["inclusion_text"],
                  exclusion_text=case["exclusion_text"])
    rules = [Rule(r["id"], Kind(r["kind"]), r["text"], r.get("context")) for r in case["rules"]]
    prompts = []

    def client_for(check_answer):
        def client(prompt):
            prompts.append(prompt)
            return json.dumps(check_answer if "Rules to judge:" in prompt else case["first_answer"])
        return client

    v3 = LLMJudge(client_for(case["check_answer_v3"]), model="recorded", prompt_version="judge_v3")
    assert v3.judge(case["note"], trial, rules)[0].label == Label.NOT_MET  # v3 hides the trial
    v4 = LLMJudge(client_for(case["check_answer"]), model="recorded", prompt_version="judge_v4")
    v = v4.judge(case["note"], trial, rules)[0]
    assert v.label == Label.UNKNOWN and v.original_label == Label.NOT_MET and "[first reading: not met]" in v.reason
    assert [t.prompt_version for t in v4.traces] == ["judge_v2", "judge_v4_check"]
    # The same first question as v3 (prompt v2), so every cached v2 answer serves v4 too.
    assert prompts[0] == prompts[2] and prompts[1] != prompts[3]
    assert "cannot be true together" in prompts[3] and "cannot be true together" not in prompts[1]
    # The check writes its reason before its label, as in v3.
    assert load_answer_schema("judge_v4_check") == load_answer_schema("judge_v3_check")
