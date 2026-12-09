"""The Gemini client and the real judge, with a fake HTTP transport (no network, no key needed)."""
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from trialsieve import gemini
from trialsieve.criteria import split_trial
from trialsieve.gemini import GeminiClient, ModelError, Reply, make_judge
from trialsieve.judge import LLMJudge, MockJudge
from trialsieve.schema import Group, Label
from trialsieve.screen import screen_patient
from trialsieve.trial import Trial

TRIAL = Trial("NCT00000001", "Example", ["Breast cancer"], criteria_text=(
    "Inclusion Criteria:\n\n* HER2-positive breast cancer\n* ECOG performance status 0 or 1\n\n"
    "Exclusion Criteria:\n\n* Prior treatment with trastuzumab\n"))
NOTE = "A 58-year-old woman with HER2-positive metastatic breast cancer. ECOG 1. She has never received trastuzumab."
GOOD = {"verdicts": [
    {"rule_id": "inc-1", "label": "met", "quote": "HER2-positive metastatic breast cancer", "reason": "stated"},
    {"rule_id": "inc-2", "label": "met", "quote": "ECOG 1", "reason": "stated"},
    {"rule_id": "exc-1", "label": "not_met", "quote": "She has never received trastuzumab", "reason": "stated"},
]}


def api_answer(obj, finish="STOP", usage=(900, 120, 30)):
    return json.dumps({
        "candidates": [{"content": {"role": "model", "parts": [
            {"text": "thinking...", "thought": True}, {"text": json.dumps(obj)}]}, "finishReason": finish}],
        "usageMetadata": {"promptTokenCount": usage[0], "candidatesTokenCount": usage[1], "thoughtsTokenCount": usage[2]},
        "modelVersion": "gemini-test",
    }).encode()


class FakeTransport:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, url, headers, body, timeout):
        self.calls.append((url, headers, json.loads(body)))
        return self.responses.pop(0)


def client(transport, tmp_path=None, **kw):
    return GeminiClient(model="gemini-test", api_key="test-key", transport=transport,
                        cache_dir=tmp_path, sleep=lambda s: None, **kw)


def test_request_shape_and_reply(monkeypatch):
    t = FakeTransport((200, api_answer(GOOD), {}))
    reply = client(t)("hello")
    url, headers, body = t.calls[0]
    assert url.endswith("/models/gemini-test:generateContent")
    assert headers["x-goog-api-key"] == "test-key"
    cfg = body["generationConfig"]
    assert cfg["responseMimeType"] == "application/json" and "responseJsonSchema" in cfg
    assert cfg["thinkingConfig"] == {"thinkingLevel": "minimal"}
    assert body["contents"][0]["parts"][0]["text"] == "hello"
    assert json.loads(reply.text) == GOOD  # thought parts are left out
    assert (reply.input_tokens, reply.output_tokens, reply.thinking_tokens) == (900, 120, 30)
    assert reply.model == "gemini-test" and not reply.cached


def test_vertex_url_and_token():
    t = FakeTransport((200, api_answer(GOOD), {}))
    c = GeminiClient(model="gemini-test", vertex_project="proj-1", transport=t, cache_dir=None,
                     token_command=["echo", "tok123"])
    c.api_key = None
    c.backend = "vertex"
    c("hi")
    url, headers, _ = t.calls[0]
    assert url == ("https://aiplatform.googleapis.com/v1/projects/proj-1/locations/global"
                   "/publishers/google/models/gemini-test:generateContent")
    assert headers["Authorization"] == "Bearer tok123"


def test_retries_on_429_then_succeeds():
    busy = json.dumps({"error": {"code": 429, "message": "quota", "details": [{"retryDelay": "2s"}]}}).encode()
    t = FakeTransport((429, busy, {}), (503, b"{}", {}), (200, api_answer(GOOD), {}))
    reply = client(t)("x")
    assert len(t.calls) == 3 and reply.attempts == 3
    assert any("HTTP 429" in n for n in reply.notes)


def test_gives_up_on_bad_key_without_retrying():
    bad = json.dumps({"error": {"code": 400, "message": "API key not valid. Please pass a valid API key."}}).encode()
    t = FakeTransport((400, bad, {}))
    with pytest.raises(ModelError, match="API key not valid"):
        client(t)("x")
    assert len(t.calls) == 1


def test_drops_an_optional_field_the_api_rejects():
    rejected = json.dumps({"error": {"code": 400, "message": 'Invalid JSON payload received. Unknown name '
                                     '"thinkingLevel" at \'generation_config.thinking_config\''}}).encode()
    t = FakeTransport((400, rejected, {}), (200, api_answer(GOOD), {}))
    c = client(t)
    c("x")
    assert "thinkingConfig" not in t.calls[1][2]["generationConfig"]
    assert "responseJsonSchema" in t.calls[1][2]["generationConfig"]


def test_disk_cache_skips_the_second_call(tmp_path):
    t = FakeTransport((200, api_answer(GOOD), {}))
    c = client(t, tmp_path)
    first, second = c("same prompt"), c("same prompt")
    assert len(t.calls) == 1 and second.cached and second.text == first.text


def test_truncated_answers_are_not_cached(tmp_path):
    t = FakeTransport((200, api_answer({"verdicts": []}, finish="MAX_TOKENS"), {}),
                      (200, api_answer(GOOD), {}))
    c = client(t, tmp_path)
    assert c("p").notes == ["finish reason MAX_TOKENS"]
    assert not c("p").cached and len(t.calls) == 2


def test_blocked_prompt_is_an_error():
    t = FakeTransport((200, json.dumps({"promptFeedback": {"blockReason": "SAFETY"}}).encode(), {}))
    with pytest.raises(ModelError, match="SAFETY"):
        client(t)("x")


def test_llm_judge_with_gemini_end_to_end():
    t = FakeTransport((200, api_answer(GOOD), {}))
    judge = LLMJudge(client(t), model="gemini-test")
    run = screen_patient(NOTE, [TRIAL], judge)
    s = run.screens[0]
    assert s.group == Group.LIKELY_ELIGIBLE
    assert all(v.quote_ok for v in s.verdicts if v.source.startswith("model"))
    tr = judge.traces[0]
    assert (tr.input_tokens, tr.output_tokens, tr.thinking_tokens, tr.rules) == (900, 120, 30, 3)
    assert tr.error is None and not tr.cached


def test_failed_call_marks_rules_unknown_and_records_the_error():
    def broken(prompt):
        raise ModelError("HTTP 403: permission denied")

    judge = LLMJudge(broken, model="gemini-test")
    verdicts = judge.judge(NOTE, TRIAL, split_trial(TRIAL).rules)
    assert {v.label for v in verdicts} == {Label.UNKNOWN}
    assert "403" in judge.traces[0].error


def test_parallel_screen_matches_sequential():
    trials = [Trial(f"NCT0000000{i}", f"T{i}", ["Breast cancer"], criteria_text=TRIAL.criteria_text) for i in range(6)]

    def answer(prompt):
        return Reply(text=json.dumps(GOOD), model="m", input_tokens=10, output_tokens=5)

    seq = screen_patient(NOTE, trials, LLMJudge(answer), workers=1)
    par_judge = LLMJudge(answer)
    par = screen_patient(NOTE, trials, par_judge, workers=4)
    assert [s.nct_id for s in seq.screens] == [s.nct_id for s in par.screens]
    assert [s.group for s in seq.screens] == [s.group for s in par.screens]
    assert par.model_calls == seq.model_calls == 6 and len(par_judge.traces) == 6


def test_make_judge_falls_back_to_mock_without_access(monkeypatch, tmp_path):
    for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "TRIALSIEVE_VERTEX_PROJECT"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr("trialsieve.gemini.load_dotenv", lambda *a, **k: None)
    assert isinstance(make_judge(), MockJudge)
    with pytest.raises(ModelError):
        make_judge("gemini")


# ---- rate limits, the free tier, and the cap on calls in flight (Dec 8: 12 screens at once lost 31 of 194 calls)
RATE_LIMITED = json.dumps({"error": {"code": 429, "status": "RESOURCE_EXHAUSTED",
                                     "message": "Resource has been exhausted (e.g. check quota)."}}).encode()


def test_a_rate_limit_slows_a_call_as_the_api_asks_instead_of_failing_it():
    t = FakeTransport(*[(429, RATE_LIMITED, {"Retry-After": "12"})] * 6, (200, api_answer(GOOD), {}))
    slept = []
    reply = GeminiClient(model="gemini-test", api_key="test-key", transport=t, cache_dir=None, sleep=slept.append)("x")
    assert len(t.calls) == 7 and reply.attempts == 7  # 4 attempts in all was the limit before
    assert len(slept) == 6 and all(s > 11.9 for s in slept)  # each wait is the one Retry-After asked for
    assert not gemini.FREE_TIER.is_set()  # a paid key's rate limit says nothing about the free tier


def test_a_rate_limit_past_90_seconds_fails_the_call():
    t = FakeTransport(*[(429, RATE_LIMITED, {"Retry-After": "40"})] * 3)
    with pytest.raises(ModelError) as failed:
        client(t)("x")
    assert failed.value.code == "http_429" and len(t.calls) == 3  # 40 + 40 waited; a third 40 would pass 90


def test_server_errors_still_stop_after_four_attempts():
    t = FakeTransport(*[(503, b"{}", {})] * 4)
    with pytest.raises(ModelError) as failed:
        client(t)("x")
    assert failed.value.code == "http_503" and len(t.calls) == 4


def test_a_free_tier_rate_limit_sets_the_flag_and_the_console_says_it_once(capsys):
    free = json.dumps({"error": {"code": 429, "message": "Quota exceeded.", "details": [
        {"@type": "type.googleapis.com/google.rpc.QuotaFailure",
         "violations": [{"quotaId": "GenerateRequestsPerMinutePerProjectPerModel-FreeTier"}]},
        {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "7s"}]}}).encode()
    assert gemini.free_tier_quota(free) and not gemini.free_tier_quota(RATE_LIMITED)
    assert gemini.free_tier_quota(b'{"error": {"message": "metric generate_content_free_tier_requests"}}')
    t = FakeTransport((429, free, {}), (429, free, {}), (200, api_answer(GOOD), {}))
    assert client(t)("x").attempts == 3 and gemini.FREE_TIER.is_set()
    assert capsys.readouterr().err.count("free tier") == 1


def test_every_client_in_the_process_shares_one_cap_on_calls_in_flight(monkeypatch):
    """The judge's clients of every screen and the client that reads the note take turns."""
    gate = gemini.InFlight(2)
    monkeypatch.setattr(gemini, "IN_FLIGHT", gate)
    lock, now, peak = threading.Lock(), [0], [0]

    def slow(url, headers, body, timeout):
        with lock:
            now[0] += 1
            peak[0] = max(peak[0], now[0])
        time.sleep(0.02)
        with lock:
            now[0] -= 1
        return 200, api_answer(GOOD), {}

    clients = [client(slow, step=step) for step in ("extract", "judge", "judge", "check")]
    with ThreadPoolExecutor(8) as pool:
        replies = list(pool.map(lambda i: clients[i % 4](f"prompt {i}"), range(16)))
    assert len(replies) == 16 and peak[0] == gate.peak == 2 and gate.active == 0
