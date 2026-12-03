"""evaluate --batch: every model call through Gemini Batch Mode, then the normal run from the cache.

A fake Google plays Batch Mode, the Files API and the list call (no network, no key). The
fixture split is made up (conftest.make_split); no TREC 2022 patient is ever loaded.
"""
import json

import pytest

from trialsieve import batch, calllog, cli, gemini, heldout, trec

MODEL = "gemini-3.5-flash-lite"


def response(verdicts, prompt, finish="STOP"):
    text = verdicts if isinstance(verdicts, str) else json.dumps({"verdicts": verdicts})
    return {"candidates": [{"content": {"role": "model", "parts": [{"text": text}]}, "finishReason": finish}],
            "usageMetadata": {"promptTokenCount": len(prompt) // 4, "candidatesTokenCount": 40,
                              "thoughtsTokenCount": 3},
            "modelVersion": MODEL}


def answer(body):
    """The fake model, the same for standard calls and batch jobs. Every v2 answer excludes the
    patient with a real quote, so prompt v3 sends a check; one trial's answers are cut off
    (never cached) and one is blocked."""
    prompt = body["contents"][0]["parts"][0]["text"]
    if "Rules to judge:" in prompt:  # the v3 check does not confirm the exclusion
        return response([{"rule_id": "exc-1", "reason": "The note does not say.", "label": "unknown",
                          "quote": ""}], prompt)
    if "Trial NCT00000013" in prompt:
        return response('{"verdicts": [{"rule_id": "inc-1"', prompt, finish="MAX_TOKENS")
    if "Trial NCT00000012" in prompt and "lung cancer" in prompt:
        return {"promptFeedback": {"blockReason": "SAFETY"}, "usageMetadata": {"promptTokenCount": 10}}
    return response([{"rule_id": "inc-1", "label": "met", "quote": "cancer", "reason": "Stated."},
                     {"rule_id": "exc-1", "label": "met", "quote": "cancer", "reason": "Stated."}], prompt)


def standard_transport(sent):
    def call(url, headers, body, timeout):
        b = json.loads(body)
        sent.append(b)
        return 200, json.dumps(answer(b)).encode(), {}
    return call


class FakeGoogle:
    """Batch Mode as the docs describe it: an operation per job, BATCH_STATE_ names, the answers
    in metadata.output when done (inline, or a responses file), in the order of the requests."""

    def __init__(self, polls=1, fail=lambda body: False, answer=answer):
        self.polls, self.fail, self.answer = polls, fail, answer
        self.jobs, self.files, self.creates, self.calls = {}, {}, [], []
        self.on_create = None

    def __call__(self, method, url, headers, body, timeout):
        self.calls.append((method, url))
        assert headers.get("x-goog-api-key") == "test-key"
        if url.endswith(":batchGenerateContent"):
            payload = json.loads(body)
            self.creates.append(payload)
            if self.on_create:
                self.on_create(payload)
            cfg = payload["batch"]["inputConfig"]
            if "fileName" in cfg:
                rows = [json.loads(x) for x in self.files[cfg["fileName"]].decode().splitlines()]
                reqs = [(r["key"], r["request"]) for r in rows]
            else:
                reqs = [(r["metadata"]["key"], r["request"]) for r in cfg["requests"]["requests"]]
            name = f"batches/job{len(self.jobs) + 1}"
            self.jobs[name] = {"requests": reqs, "polls": 0, "display": payload["batch"]["displayName"],
                               "file": "fileName" in cfg, "created": calllog.utc_now()}
            return 200, json.dumps(self.op(name)).encode(), {}
        if method == "GET" and "/batches?" in url:
            return 200, json.dumps({"operations": [self.op(n) for n in self.jobs]}).encode(), {}
        if method == "GET" and "/batches/" in url:
            name = url.split("/v1beta/", 1)[1]
            self.jobs[name]["polls"] += 1
            return 200, json.dumps(self.op(name)).encode(), {}
        if url.endswith("/upload/v1beta/files"):
            assert headers["X-Goog-Upload-Protocol"] == "resumable" and headers["X-Goog-Upload-Command"] == "start"
            return 200, b"{}", {"X-Goog-Upload-URL": "https://generativelanguage.googleapis.com/upload/s1"}
        if "/upload/s1" in url:
            assert headers["X-Goog-Upload-Command"] == "upload, finalize"
            name = f"files/in{len(self.files) + 1}"
            self.files[name] = body
            return 200, json.dumps({"file": {"name": name}}).encode(), {}
        if url.endswith(":download?alt=media"):
            return 200, self.files[url.split("/download/v1beta/", 1)[1].split(":download")[0]], {}
        raise AssertionError(f"unexpected call {method} {url}")

    def op(self, name):
        job = self.jobs[name]
        n, done = len(job["requests"]), job["polls"] >= self.polls
        meta = {"@type": "type.googleapis.com/google.ai.generativelanguage.v1main.GenerateContentBatch",
                "model": f"models/{MODEL}", "displayName": job["display"], "name": name,
                "createTime": job["created"], "state": "BATCH_STATE_SUCCEEDED" if done else "BATCH_STATE_RUNNING",
                "batchStats": {"requestCount": str(n), "pendingRequestCount": str(0 if done else n)}}
        op = {"name": name, "metadata": meta}
        if done:
            items = [{"metadata": {"key": key}, "error": {"code": 13, "message": "internal error"}}
                     if self.fail(body) else {"metadata": {"key": key}, "response": self.answer(body)}
                     for key, body in job["requests"]]
            if job["file"]:
                out = f"files/out-{name.split('/')[-1]}"
                self.files[out] = "".join(json.dumps({"key": i["metadata"]["key"],
                                                      **{k: v for k, v in i.items() if k != "metadata"}}) + "\n"
                                          for i in items).encode()
                output = {"responsesFile": out}
            else:
                output = {"inlinedResponses": {"inlinedResponses": items}}
            meta["output"] = output
            meta["batchStats"]["successfulRequestCount"] = str(sum("response" in i for i in items))
            meta["batchStats"]["failedRequestCount"] = str(sum("error" in i for i in items))
            op.update(done=True, response={"@type": "type.googleapis.com/google.ai.generativelanguage.v1main."
                                                    "GenerateContentBatchOutput", **output})
        return op


@pytest.fixture
def env(tmp_path, monkeypatch, no_network):
    """A fresh model cache, batch state folder and ledger; a fake key; no real waiting."""
    for name in ("TRIALSIEVE_CHECK_MODEL", "TRIALSIEVE_THINKING", "TRIALSIEVE_CHECK_THINKING",
                 "TRIALSIEVE_MODEL", "TRIALSIEVE_BATCH_INLINE_MAX", "TRIALSIEVE_WORKERS"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(gemini, "load_dotenv", lambda *a, **k: None)
    monkeypatch.setattr(gemini, "DEFAULT_CACHE", tmp_path / "model_cache")
    monkeypatch.setattr(batch, "STATE_DIR", tmp_path / "batch_jobs")
    monkeypatch.setattr(batch, "_sleep", lambda s: None)
    monkeypatch.setattr(heldout, "LEDGER", tmp_path / "ledger.jsonl")

    def no_standard_call(*args, **kwargs):
        raise AssertionError("a standard model call was made")

    monkeypatch.setattr(gemini, "_urllib_transport", no_standard_call)
    return tmp_path


def use(monkeypatch, google):
    monkeypatch.setattr(batch, "_urllib", google)
    return google


def sent(google):
    """The requests of each job sent, in order: [[{"key", "request"}, ...], ...]."""
    jobs = []
    for c in google.creates:
        cfg = c["batch"]["inputConfig"]
        assert set(cfg) == {"fileName"}  # always a JSONL file, never inline (see batch.py)
        jobs.append([json.loads(x) for x in google.files[cfg["fileName"]].decode().splitlines()])
    return jobs


def prompt_of(row):
    return row["request"]["contents"][0]["parts"][0]["text"]


def evaluate(d, out, *extra, split="dev"):
    cli.main(["evaluate", "--split", split, "--trec-dir", str(d), "--ranking", str(d / "rank.csv"),
              "--keyword-ranking", str(d / "rank.csv"), "--cache", str(d / "no_cache"), "--offline",
              "--boot", "20", "--judge", "gemini", "--out", str(out), *extra])
    return json.loads((out / "metrics.json").read_text())


def records(path):
    return [json.loads(x) for x in path.read_text().splitlines()]


def test_batch_gives_the_standard_runs_results_caches_and_keys(env, make_split, monkeypatch):
    d = make_split(env / "split", prefix="trec-2021")
    # The standard run: one call at a time, through the fake model.
    standard = []
    monkeypatch.setattr(gemini, "_urllib_transport", standard_transport(standard))
    std = evaluate(d, env / "std", "--max-usd", "1")
    std_cache = {p.name: p.read_bytes() for p in (env / "model_cache").glob("*.json")}

    # The same run in Batch Mode, from an empty cache, with standard calls forbidden.
    monkeypatch.setattr(gemini, "DEFAULT_CACHE", env / "batch_cache")
    monkeypatch.setattr(gemini, "_urllib_transport", lambda *a: (_ for _ in ()).throw(AssertionError("standard")))
    google = use(monkeypatch, FakeGoogle(polls=2))
    out = env / "bat"
    bat = evaluate(d, out, "--batch", "--max-usd", "1")

    # Two rounds: every v2 request first, then the v3 checks its answers call for.
    assert [len(job) for job in sent(google)] == [6, 3]
    batch_bodies = sorted(json.dumps(r["request"], sort_keys=True) for job in sent(google) for r in job)
    assert batch_bodies == sorted(json.dumps(b, sort_keys=True) for b in standard)  # the standard run's requests
    # The cache: the same keys and the same bytes (cut-off and blocked answers are not cached either way).
    bat_cache = {p.name: p.read_bytes() for p in (env / "batch_cache").glob("*.json")}
    assert bat_cache == std_cache and len(bat_cache) == 6
    # The scores are the same, and so is every screened pair.
    for part in ("headline", "screening_top_k", "missed_patients_funnel", "quotes"):
        assert bat[part] == std[part], part
    assert (out / "screened_pairs.csv").read_text() == (env / "std" / "screened_pairs.csv").read_text()
    def calls(path):
        return sorted(json.dumps([r["nct_id"], r["step"], r["prompt_version"], r["input_tokens"], r["parse_problems"],
                                  r["error"]]) for r in records(path))

    assert calls(out / "model_calls.jsonl") == calls(env / "std" / "model_calls.jsonl")
    # The scoring pass made no standard call; the blocked answer fails as it did in the standard run.
    ct = bat["cost_and_time"]
    assert ct["budget"]["real_calls"] == 0 and ct["budget"]["standard_calls_refused"]
    assert ct["failed_calls"] == std["cost_and_time"]["failed_calls"] == 1
    # The batch call log: one line per answer, tier batch, at half the standard price.
    log = records(out / "batch_calls.jsonl")
    assert len(log) == 9 and {tuple(r) for r in log} == {calllog.FIELDS} and {r["tier"] for r in log} == {"batch"}
    assert sorted(r["outcome"] for r in log) == ["error"] + ["incomplete"] * 2 + ["ok"] * 6
    for r in log:
        full = calllog.token_cost(MODEL, r["input_tokens"], r["output_tokens"], r["thinking_tokens"])
        assert r["cost_usd"] == (0.0 if r["outcome"] == "error" else pytest.approx(full / 2))
    assert {(r["step"], r["prompt_version"]) for r in log} == {("judge", "judge_v3"), ("check", "judge_v3_check")}
    assert ct["batch"]["spent_usd"] == pytest.approx(sum(r["cost_usd"] for r in log), abs=1e-6)
    assert ct["batch"]["answered"] == 9 and ct["batch"]["unanswered"] == 0 and ct["batch"]["not_cached"] == 3
    assert "Batch Mode, before this pass" in (out / "summary.md").read_text()
    # Rerunning the same command asks again only for the 3 answers the cache does not keep, as a
    # standard rerun would call them again.
    evaluate(d, out, "--batch", "--max-usd", "1")
    assert [len(job) for job in sent(google)] == [6, 3, 3]


def test_a_stopped_run_picks_up_its_job_instead_of_sending_it_again(env, make_split, monkeypatch):
    d = make_split(env / "split", prefix="trec-2021")
    google = use(monkeypatch, FakeGoogle(polls=2))

    def ctrl_c(seconds):
        raise KeyboardInterrupt

    monkeypatch.setattr(batch, "_sleep", ctrl_c)
    with pytest.raises(SystemExit, match="run the same command again"):
        evaluate(d, env / "r", "--batch", "--max-usd", "1")
    saved = [json.loads(p.read_text()) for p in (env / "batch_jobs").glob("*.json")]
    assert len(google.creates) == 1 and [j["status"] for j in saved] == ["submitted"]
    assert saved[0]["name"] == "batches/job1" and len(saved[0]["keys"]) == 6 and not (env / "model_cache").exists()

    monkeypatch.setattr(batch, "_sleep", lambda s: None)
    m = evaluate(d, env / "r", "--batch", "--max-usd", "1")
    assert len(google.creates) == 2  # round 1 picked up, not sent again; round 2 sent once
    assert google.jobs["batches/job1"]["polls"] == 2
    assert json.loads((env / "batch_jobs" / "job1.json").read_text())["status"] == "collected"
    assert m["cost_and_time"]["batch"]["answered"] == 9 and m["cost_and_time"]["budget"]["real_calls"] == 0


def test_a_failed_request_is_sent_once_more_then_reported(env, make_split, monkeypatch, capsys):
    d = make_split(env / "split", prefix="trec-2021")
    always = lambda body: "Trial NCT00000011" in json.dumps(body) and "58-year-old" in json.dumps(body)  # noqa: E731
    google = use(monkeypatch, FakeGoogle(fail=always))
    m = evaluate(d, env / "r", "--batch", "--max-usd", "1")
    jobs = sent(google)
    assert [len(job) for job in jobs] == [6, 3]  # round 2: the 2 checks the answered v2 calls need, and the one retry
    assert len([r for r in jobs[1] if "Rules to judge:" not in prompt_of(r)]) == 1  # once more, not a third time
    b, ct = m["cost_and_time"]["batch"], m["cost_and_time"]
    assert b["failed"] == 2 and b["unanswered"] == 1
    assert ct["budget"]["real_calls"] == 0 and ct["budget"]["refused_calls"] == 1  # no standard call
    assert not m["run"]["complete"] and "1 requests have no answer" in capsys.readouterr().err
    log = records(env / "r" / "batch_calls.jsonl")
    assert [(r["outcome"], r["error_code"], r["attempts"]) for r in log if r["outcome"] == "error"
            and r["error_code"] == "batch_13"] == [("error", "batch_13", 1), ("error", "batch_13", 2)]

    # Allowed, the leftover is made as one standard call, within the budget.
    standard = []
    monkeypatch.setattr(gemini, "_urllib_transport", standard_transport(standard))
    m = evaluate(d, env / "r2", "--batch", "--max-usd", "1", "--standard-fallback")
    assert len(standard) >= 1 and m["cost_and_time"]["budget"]["real_calls"] == len(standard)
    assert m["cost_and_time"]["budget"]["refused_calls"] == 0


def test_the_cost_cap_and_the_estimate_come_before_anything_is_sent(env, make_split, monkeypatch, capsys):
    d = make_split(env / "split", prefix="trec-2021")
    google = use(monkeypatch, FakeGoogle())
    with pytest.raises(SystemExit, match="add --max-usd"):
        evaluate(d, env / "r", "--batch")
    printed = capsys.readouterr().out
    assert "Batch round 1: 6 requests (judge 6)" in printed and "in Batch Mode" in printed
    with pytest.raises(SystemExit, match="above --max-usd"):
        evaluate(d, env / "r", "--batch", "--max-usd", "0.00001")
    assert google.calls == []  # nothing sent, nothing listed
    # A collect pass leaves nothing behind: no results, no cache, no call log, no ledger, no job.
    assert not (env / "r").exists() and not (env / "model_cache").exists()
    assert not (env / "batch_jobs").exists() and not (env / "ledger.jsonl").exists()


def test_the_held_out_run_is_recorded_only_by_the_scoring_pass(env, make_split, monkeypatch):
    d = make_split(env / "split")  # trec-2022 IDs: the held-out guard applies
    ledger = env / "ledger.jsonl"
    events = []
    real_qrels = trec.load_qrels

    def spy_qrels(*args, **kwargs):
        events.append(("labels", [e["event"] for e in heldout.read_ledger(ledger)]))
        return real_qrels(*args, **kwargs)

    monkeypatch.setattr(trec, "load_qrels", spy_qrels)
    google = use(monkeypatch, FakeGoogle(fail=lambda body: True))  # every request fails, twice
    google.on_create = lambda payload: events.append(("batch", ledger.exists()))
    args = ("--batch", "--max-usd", "1", "--held-out-reason", "fixture check of the batch guard")
    with pytest.raises(SystemExit, match="did not start and is not recorded"):
        evaluate(d, env / "t1", *args, split="test")
    assert events == [("batch", False), ("batch", False)] and not ledger.exists()

    google.fail = lambda body: False
    events.clear()
    evaluate(d, env / "t2", *args, split="test")
    assert events == [("batch", False), ("batch", False), ("labels", ["started"])]  # labels after the record
    assert [e["event"] for e in heldout.read_ledger(ledger)] == ["started", "finished"]

    # A run the ledger would refuse spends nothing first.
    events.clear()
    with pytest.raises(SystemExit, match="already ran"):
        evaluate(d, env / "t3", "--batch", "--max-usd", "1", "--held-out-reason", "another try, no reason",
                 split="test")
    assert events == []


def test_requests_go_as_a_jsonl_file_in_the_documented_shape():
    google = FakeGoogle()
    api = batch.BatchAPI("test-key", transport=google, sleep=lambda s: None)
    body = {"contents": [{"role": "user", "parts": [{"text": "Trial NCT00000011 Rules: x"}]}],
            "generationConfig": {"responseMimeType": "application/json", "responseJsonSchema": gemini.VERDICTS_SCHEMA}}
    op, source, size = api.create(MODEL, "trialsieve-test", [("k1", body), ("k2", body)])
    root = gemini.API_BASE.rsplit("/", 1)[0]
    assert [c[1] for c in google.calls] == [f"{root}/upload/v1beta/files", f"{root}/upload/s1",
                                            f"{gemini.API_BASE}/models/{MODEL}:batchGenerateContent"]
    assert google.creates == [{"batch": {"displayName": "trialsieve-test", "inputConfig": {"fileName": "files/in1"}}}]
    rows = [json.loads(x) for x in google.files["files/in1"].decode().splitlines()]
    assert rows == [{"key": "k1", "request": body}, {"key": "k2", "request": body}]  # the body as is, schema and all
    assert source == "files/in1" and size == len(google.files["files/in1"])
    assert op["name"] == "batches/job1" and batch.job_state(op) == "RUNNING"
    done = api.get(op["name"])
    assert batch.job_state(done) == "SUCCEEDED" and batch.job_output(done) == (None, "files/out-job1")
    got = batch.job_results(done, ["k1", "k2"], api.download)
    assert set(got) == {"k1", "k2"} and got["k1"]["response"]["candidates"]


def test_an_answer_with_no_verdict_is_not_cached_and_goes_again(env, make_split, monkeypatch):
    # Dec 3, 2026: inline batch requests came back as {"verdicts": [null]}. Should a file ever
    # do the same, the answer is kept out of the cache and sent once more.
    d = make_split(env / "split", prefix="trec-2021")
    seen = set()

    def first_time_broken(body):
        key = json.dumps(body, sort_keys=True)
        if key not in seen and "Rules to judge:" not in json.dumps(body):
            seen.add(key)
            return response('{"verdicts": [null]}', "x")
        return answer(body)

    google = use(monkeypatch, FakeGoogle(answer=first_time_broken))
    m = evaluate(d, env / "r", "--batch", "--max-usd", "1")
    assert [len(job) for job in sent(google)] == [6, 6, 3]  # the 6 again, then the checks their answers need
    bad = [r for r in records(env / "r" / "batch_calls.jsonl") if r["error_code"] == "bad_answer"]
    assert len(bad) == 6 and all(r["outcome"] == "incomplete" and r["cost_usd"] > 0 for r in bad)  # billed
    for path in (env / "model_cache").glob("*.json"):
        assert "null" not in json.loads(path.read_text())["text"]
    assert m["cost_and_time"]["batch"]["unanswered"] == 0 and m["cost_and_time"]["budget"]["real_calls"] == 0


def test_reading_jobs_accepts_each_shape_the_docs_show():
    item = {"response": {"candidates": []}}
    for op in ({"metadata": {"state": "BATCH_STATE_SUCCEEDED", "output": {"inlinedResponses": {"inlinedResponses": [item]}}}},
               {"metadata": {"state": "JOB_STATE_SUCCEEDED"}, "response": {"output": {"inlinedResponses": {"inlinedResponses": [item]}}}},
               {"done": True, "response": {"inlinedResponses": [item]}}):
        assert batch.job_state(op) == "SUCCEEDED" and batch.job_output(op) == ([item], None)
        assert batch.job_results(op, ["only"], lambda f: b"") == {"only": item}  # no key echoed: by order
    assert batch.job_state({"done": True, "error": {"message": "x"}}) == "FAILED"
    assert batch.job_state({"metadata": {"state": "BATCH_STATE_PENDING"}}) == "PENDING"
    assert batch.job_counts({"metadata": {"batchStats": {"requestCount": "3", "failedRequestCount": "1"}}}) == {
        "requests": 3, "succeeded": 0, "failed": 1, "pending": 0}
    lines = b'{"key": "b", "response": {"candidates": []}}\n{"key": "a", "error": {"code": 4}}\n'
    got = batch.job_results({"metadata": {"output": {"responsesFile": "files/o"}}}, ["a", "b"], lambda f: lines)
    assert got == {"b": {"response": {"candidates": []}}, "a": {"error": {"code": 4}}}
    assert batch._utc("2026-12-03T17:05:09.123456789Z") == pytest.approx(batch._utc("2026-12-03T17:05:09.123456Z"))


def test_a_job_google_made_despite_an_error_is_not_sent_twice():
    google = FakeGoogle()
    flaky = {"n": 0}

    def transport(method, url, headers, body, timeout):
        if url.endswith(":batchGenerateContent") and not flaky["n"]:
            flaky["n"] += 1
            google(method, url, headers, body, timeout)  # Google makes the job ...
            raise TimeoutError("timed out")  # ... but the answer never arrives
        return google(method, url, headers, body, timeout)

    api = batch.BatchAPI("test-key", transport=transport, sleep=lambda s: None)
    op, _, _ = api.create(MODEL, "trialsieve-once", [("k1", {"contents": []})])
    assert op["name"] == "batches/job1" and len(google.creates) == 1


def test_a_job_whose_name_was_never_saved_is_found_by_its_display_name(env, make_split, monkeypatch):
    d = make_split(env / "split", prefix="trec-2021")
    google = use(monkeypatch, FakeGoogle())
    real_save = batch.Job.save

    def killed(self, state_dir):  # the run dies right after Google made the job
        monkeypatch.setattr(batch.Job, "save", real_save)
        raise KeyboardInterrupt

    monkeypatch.setattr(batch.Job, "save", killed)
    with pytest.raises(KeyboardInterrupt):
        evaluate(d, env / "r", "--batch", "--max-usd", "1")
    assert len(google.creates) == 1 and not (env / "batch_jobs").exists()
    m = evaluate(d, env / "r", "--batch", "--max-usd", "1")
    assert len(google.creates) == 2  # round 1 found at Google by its display name; round 2 sent once
    assert m["cost_and_time"]["batch"]["answered"] == 9 and m["cost_and_time"]["budget"]["real_calls"] == 0
