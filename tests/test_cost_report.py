"""`python -m trialsieve cost-report`: cost and time per patient screen, from call logs."""
import json
from pathlib import Path

import pytest

from trialsieve import calllog
from trialsieve.cli import main
from trialsieve.cost_report import percentile, report

REPO = Path(__file__).resolve().parent.parent


def call(trace, ts, latency_ms, input_tokens=1000, output_tokens=400, cache_hit=False, outcome="ok",
         error_code=None, step="judge"):
    return calllog.record(trace_id=trace, ts=ts, latency_ms=latency_ms, model="gemini-3.5-flash-lite",
                          prompt_version="judge_v2", step=step, input_tokens=input_tokens,
                          output_tokens=output_tokens, cache_hit=cache_hit, outcome=outcome,
                          error_code=error_code)


def write(path, records):
    path.write_text("".join(json.dumps(r) + "\n" for r in records))
    return path


def test_percentiles_interpolate_between_ranks():
    assert percentile([1, 2, 3, 4], 0.5) == 2.5
    assert percentile([10.0], 0.95) == 10.0
    assert percentile([0, 100], 0.95) == pytest.approx(95.0)
    assert percentile([], 0.5) is None


def test_two_app_screens(tmp_path, capsys):
    one = calllog.token_cost("gemini-3.5-flash-lite", 1000, 400)
    log = write(tmp_path / "model_calls.jsonl", [
        # screen A: reading the note a minute before, then two judge calls side by side, 2 s apart at most
        call("A", "2026-12-03T15:00:00.000Z", 600, 300, 40, step="extract"),
        call("A", "2026-12-03T15:01:00.000Z", 1500),
        call("A", "2026-12-03T15:01:00.500Z", 1500),
        # screen B: one judge answer from the cache, one call that failed
        call("B", "2026-12-03T15:05:00.000Z", 5, cache_hit=True),
        call("B", "2026-12-03T15:05:00.000Z", 4000, None, None, outcome="error", error_code="http_429"),
    ])
    text, data = report([str(log)])
    s = data["logs"][str(log)]
    assert s["screens"] == 2 and s["calls"] == 5 and s["cache_hits"] == 1
    assert s["errors_by_code"] == {"http_429": 1}
    rows = {r["trace_id"]: r for r in s["screen_rows"]}
    # time is the span of the judge calls, not the note reading before them
    assert rows["A"]["seconds"] == pytest.approx(2.0)
    assert rows["B"]["seconds"] == pytest.approx(4.0)
    assert rows["A"]["cost_usd"] == pytest.approx(2 * one + calllog.token_cost("gemini-3.5-flash-lite", 300, 40))
    assert rows["B"]["cost_usd"] == 0.0 and rows["B"]["list_cost_usd"] == pytest.approx(one)
    assert s["per_screen"]["seconds"]["p50"] == pytest.approx(3.0)
    assert "2 screens, 5 calls" in text and "http_429 1" in text

    main(["cost-report", str(log), "--screens"])
    out = capsys.readouterr().out
    assert "without cache" in out and "p95" in out


def test_a_batch_runs_log_shows_standard_and_batch_spend(tmp_path):
    folder = tmp_path / "run"
    folder.mkdir()
    batch = [calllog.record(trace_id="p1", ts="2026-12-03T17:00:00.000Z", latency_ms=None, tier="batch",
                            model="gemini-3.5-flash-lite", prompt_version="judge_v3", step=step,
                            input_tokens=2000, output_tokens=700) for step in ("judge", "check")]
    standard = call("p1", "2026-12-03T18:00:00.000Z", 1200, input_tokens=2000, output_tokens=700)
    write(folder / "batch_calls.jsonl", batch + [standard])  # one leftover made as a standard call
    text, data = report([str(folder)])  # a results folder finds the batch log too
    s = data["logs"][str(folder / "batch_calls.jsonl")]
    one = calllog.token_cost("gemini-3.5-flash-lite", 2000, 700)
    assert s["by_tier"]["batch"]["calls"] == 2 and s["by_tier"]["batch"]["cost_usd"] == pytest.approx(one)
    assert s["by_tier"]["standard"]["cost_usd"] == pytest.approx(one) and s["cost_usd"] == pytest.approx(2 * one)
    assert f"by tier: standard ${one:.4f} (1 call), batch ${one:.4f} (2 calls, ${2 * one:.4f} at the standard price)" \
        in text
    assert s["screens"] == 1 and s["per_screen"]["seconds"]["p50"] is None  # batch answers have no latency


def test_old_logs_are_split_by_patient_with_the_runs_metrics(tmp_path):
    old = {"trace_id": "x", "nct_id": "N", "prompt_version": "judge_v2", "model": "gemini-3.5-flash-lite",
           "seconds": 1.0, "input_tokens": 1000, "output_tokens": 400, "thinking_tokens": None,
           "cached": False, "error": None}
    log = write(tmp_path / "run_model_calls.jsonl", [old] * 3 + [{**old, "error": "HTTP 503: busy"}])
    no_metrics, _ = report([str(log)])
    assert "no metrics file" in no_metrics
    (tmp_path / "run_metrics.json").write_text(json.dumps(
        {"per_patient": {"p1": {"model_calls": 1}, "p2": {"model_calls": 3}}}))
    _, data = report([str(log)])
    s = data["logs"][str(log)]
    assert s["screens"] == 2 and s["errors_by_code"] == {"http_503": 1}
    assert sorted(r["calls"] for r in s["screen_rows"]) == [1, 3]
    assert s["per_screen"]["seconds"]["p50"] is None  # old logs have no timestamps


def test_the_nov_28_logs_give_the_costs_published_with_them():
    """results/2026-11-28/README.md: v2 cost $0.56 for patients 1-10 and $0.45 for 11-20."""
    folder = REPO / "results" / "2026-11-28"
    _, data = report([str(folder / "judge_v2_patients01-10_model_calls.jsonl"),
                      str(folder / "judge_v2_patients11-20_model_calls.jsonl")])
    first, second = data["logs"].values()
    assert (first["screens"], round(first["cost_usd"], 2)) == (10, 0.56)
    assert (second["screens"], round(second["cost_usd"], 2)) == (10, 0.45)
    assert data["all"]["per_screen"]["cost_usd"]["p95"] < 0.40  # the plan's target per patient


def test_a_missing_log_is_a_clear_error(tmp_path, capsys):
    with pytest.raises(SystemExit) as stop:
        main(["cost-report", str(tmp_path / "nothing.jsonl")])
    assert "no such log" in str(stop.value)
