"""The per-call log: every model call leaves one JSON line with cost, time, cache hit and outcome."""
import json
from argparse import Namespace

import pytest

from trialsieve import calllog, cli
from trialsieve.criteria import split_trial
from trialsieve.gemini import GeminiClient, ModelError, make_judge
from trialsieve.schema import Label
from trialsieve.screen import screen_patient
from trialsieve.trial import Trial
from trialsieve.judge import DEFAULT_PROMPT

PRICE_IN, PRICE_OUT = calllog.PRICES["gemini-3.5-flash-lite"]["standard"]
TRIAL = Trial("NCT00000001", "Example", ["Breast cancer"], criteria_text=(
    "Inclusion Criteria:\n\n* HER2-positive breast cancer\n\nExclusion Criteria:\n\n* Prior trastuzumab\n"))
NOTE = "A 58-year-old woman with HER2-positive breast cancer. She has never received trastuzumab."
GOOD = {"verdicts": [
    {"rule_id": "inc-1", "label": "met", "quote": "HER2-positive breast cancer", "reason": "stated"},
    {"rule_id": "exc-1", "label": "not_met", "quote": "She has never received trastuzumab", "reason": "stated"},
]}


class FakeTransport:
    """Plays back canned HTTP answers in order and keeps the requests."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, url, headers, body, timeout):
        self.calls.append(json.loads(body))
        return self.responses.pop(0)


def answer(usage=(900, 120, 30), finish="STOP"):
    return json.dumps({
        "candidates": [{"content": {"parts": [{"text": json.dumps(GOOD)}]}, "finishReason": finish}],
        "usageMetadata": {"promptTokenCount": usage[0], "candidatesTokenCount": usage[1],
                          "thoughtsTokenCount": usage[2]},
        "modelVersion": "gemini-3.5-flash-lite",
    }).encode()


def client(transport, log, tmp_path=None, **kw):
    return GeminiClient(model="gemini-3.5-flash-lite", api_key="test-key", transport=transport,
                        cache_dir=tmp_path, sleep=lambda s: None, call_log=log, **kw)


def test_a_call_appends_one_line_with_tokens_cost_and_time(tmp_path):
    path = tmp_path / "logs" / "model_calls.jsonl"
    log = calllog.CallLog(path)
    c = client(FakeTransport((200, answer(), {})), log, trace_id="screen-1", prompt_version="judge_v2")
    c("a prompt")
    lines = path.read_text().splitlines()
    assert len(lines) == 1
    rec = json.loads(lines[0])
    assert tuple(rec) == calllog.FIELDS
    assert rec["trace_id"] == "screen-1" and rec["prompt_version"] == "judge_v2" and rec["step"] == "judge"
    assert (rec["input_tokens"], rec["output_tokens"], rec["thinking_tokens"]) == (900, 120, 30)
    # thinking tokens are billed as output
    assert rec["cost_usd"] == pytest.approx((900 * PRICE_IN + 150 * PRICE_OUT) / 1e6)
    assert rec["outcome"] == "ok" and rec["error_code"] is None and rec["cache_hit"] is False
    assert rec["ts"].endswith("Z") and isinstance(rec["latency_ms"], int)


def test_a_cache_hit_is_logged_as_free_with_the_original_tokens(tmp_path):
    log = calllog.CallLog()
    t = FakeTransport((200, answer(), {}))
    c = client(t, log, tmp_path)
    c("same prompt")
    c("same prompt")
    assert len(t.calls) == 1
    first, second = log.records
    assert second["cache_hit"] and second["cost_usd"] == 0.0
    assert second["input_tokens"] == first["input_tokens"] == 900
    assert calllog.list_cost(second) == pytest.approx(first["cost_usd"])


def test_a_failed_call_is_logged_with_its_code_and_still_fails():
    log = calllog.CallLog()
    broke = json.dumps({"error": {"code": 402, "message": "prepayment credits are depleted"}}).encode()
    c = client(FakeTransport((402, broke, {})), log, trace_id="t")
    with pytest.raises(ModelError):
        c("x")
    rec = log.records[0]
    assert (rec["outcome"], rec["error_code"], rec["cost_usd"]) == ("error", "http_402", 0.0)
    assert "depleted" in rec["error"]


def test_network_errors_and_cut_off_answers_have_their_own_codes():
    log = calllog.CallLog()

    def offline(url, headers, body, timeout):
        raise OSError("no route to host")

    with pytest.raises(ModelError):
        client(offline, log, max_attempts=2)("x")
    client(FakeTransport((200, answer(finish="MAX_TOKENS"), {})), log)("y")
    assert [r["error_code"] for r in log.records] == ["network", "finish_max_tokens"]
    assert [r["outcome"] for r in log.records] == ["error", "incomplete"]


def test_prices_come_from_one_table():
    assert calllog.token_cost("gemini-3.5-flash-lite", 1_000_000, 0) == PRICE_IN
    assert calllog.token_cost("gemini-3.5-flash-lite-001", 0, 1_000_000) == PRICE_OUT  # a pinned version
    assert calllog.token_cost("some-new-model", 10, 10) is None  # unknown: no made-up price


def test_batch_mode_is_half_price_and_says_so_in_the_log():
    # Google's pricing page, Dec 3, 2026: Flash-Lite in Batch Mode is $0.15 in and $1.25 out.
    assert calllog.price_for("gemini-3.5-flash-lite", "batch") == (0.15, 1.25)
    for model in calllog.PRICES:
        assert calllog.token_cost(model, 1000, 300, 50, tier="batch") == pytest.approx(
            calllog.token_cost(model, 1000, 300, 50) / 2)
    with pytest.raises(ValueError, match="flex"):
        calllog.price_for("gemini-3.5-flash-lite", "flex")  # not a tier we use
    common = dict(trace_id="t", model="gemini-3.5-flash-lite", prompt_version="judge_v2", step="judge",
                  ts="2026-12-03T17:00:00.000Z", input_tokens=2000, output_tokens=700, thinking_tokens=0)
    standard = calllog.record(latency_ms=900, **common)
    batch = calllog.record(latency_ms=None, tier="batch", attempts=1, **common)
    assert tuple(batch) == calllog.FIELDS and (standard["tier"], batch["tier"]) == ("standard", "batch")
    assert batch["cost_usd"] == pytest.approx(standard["cost_usd"] / 2)
    assert calllog.list_cost(batch) == pytest.approx(standard["cost_usd"])  # list price is the standard price
    old = {k: v for k, v in standard.items() if k != "tier"}  # a line written before Dec 3
    t = calllog.totals([old, batch])
    assert t["by_tier"]["standard"]["calls"] == t["by_tier"]["batch"]["calls"] == 1
    assert t["cost_usd"] == pytest.approx(1.5 * standard["cost_usd"])
    assert "1 in Batch Mode" in calllog.summary_line([old, batch])


def test_one_screen_shares_one_trace_and_a_failure_still_marks_rules_unknown():
    log = calllog.CallLog()
    broke = json.dumps({"error": {"code": 500, "message": "boom"}}).encode()
    t = FakeTransport((200, answer(), {}), (500, broke, {}))
    judge = make_judge("gemini", api_key="k", transport=t, cache_dir=None, call_log=log,
                       sleep=lambda s: None, max_attempts=1, model="gemini-3.5-flash-lite")
    judge.client.trace_id = "patient-screen"
    trials = [TRIAL, Trial("NCT00000002", "Second", ["Breast cancer"], criteria_text=TRIAL.criteria_text)]
    run = screen_patient(NOTE, trials, judge, workers=1)
    assert [r["trace_id"] for r in log.records] == ["patient-screen"] * 2
    assert {r["prompt_version"] for r in log.records} == {DEFAULT_PROMPT}
    assert sorted(r["outcome"] for r in log.records) == ["error", "ok"]
    failed = [s for s in run.screens if s.nct_id == "NCT00000002"][0]
    assert {v.label for v in failed.verdicts if v.source.startswith("model")} == {Label.UNKNOWN}


def test_the_evals_write_the_same_fields_with_one_trace_per_patient(tmp_path, monkeypatch):
    t = FakeTransport((200, answer(), {}), (200, answer(usage=(500, 50, 0)), {}))
    real = cli.make_judge
    monkeypatch.setattr(cli, "make_judge", lambda *a, **kw: real(*a, api_key="k", transport=t, **kw))
    monkeypatch.setattr(cli, "_MODEL_JUDGE", None)
    args = Namespace(judge="gemini", prompt="judge_v2", no_cache=True, labels=None)
    rules = split_trial(TRIAL).rules
    for patient in ("trec-20211", "trec-20212"):
        cli._judge(args, patient).judge(NOTE, TRIAL, rules)
    cli._write_traces(tmp_path, cli._MODEL_JUDGE)
    recs = [json.loads(x) for x in (tmp_path / "model_calls.jsonl").read_text().splitlines()]
    assert [tuple(r) for r in recs] == [calllog.FIELDS] * 2
    assert [r["patient_id"] for r in recs] == ["trec-20211", "trec-20212"]
    assert recs[0]["trace_id"] != recs[1]["trace_id"]
