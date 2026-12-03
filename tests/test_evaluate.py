"""The evaluate command's guarantees: the held-out guard, where each eligible pair ends,
NDCG, rankings built without labels, and the spending limits. Fixture data only: no
TREC 2022 patient is ever loaded here."""
import json

import pytest

from trialsieve import cli, heldout
from trialsieve.costs import MeteredClient
from trialsieve.criteria import split_trial
from trialsieve.evaluate import evaluate_patient
from trialsieve.gemini import GeminiClient, ModelError
from trialsieve.judge import LLMJudge
from trialsieve.metrics import ndcg_at_k
from trialsieve.screen import SplitCache
from trialsieve.trial import Trial

from conftest import CRITERIA, NOTE



def trial(nct, sex="ALL"):
    return Trial(nct, f"Trial {nct}", ["Breast cancer"], min_age="18 Years", sex=sex, criteria_text=CRITERIA)


class ExcludeOne:
    """Judges every rule met, except that it rules the patient out of one trial."""

    name = "model:fake"

    def __init__(self, exclude_nct):
        self.exclude_nct = exclude_nct

    def judge(self, note, t, rules):
        from trialsieve.schema import Kind, Label, Verdict

        out = []
        for r in rules:
            if t.nct_id == self.exclude_nct and r.kind == Kind.EXCLUSION:
                # Quote words that do not negate the rule: a verdict whose own quote says the
                # opposite ("No prior chemotherapy" for "Prior chemotherapy") becomes unknown.
                out.append(Verdict(r.id, Label.MET, "metastatic breast cancer", "fake", self.name))
            elif r.kind == Kind.INCLUSION:
                out.append(Verdict(r.id, Label.MET, "metastatic breast cancer", "fake", self.name))
            else:
                out.append(Verdict(r.id, Label.NOT_MET, "No prior chemotherapy", "fake", self.name))
        return out


def funnel_case(order):
    # Ranked best first. NCT1 is male-only (the patient is a woman), so a hard rule drops it.
    ranking = ["NCT1", "NCT2", "NCT3", "NCT4", "NCT5", "NCT6"]
    trials = {n: trial(n, sex="MALE" if n == "NCT1" else "ALL") for n in ranking}
    qrels = {("p1", n): 2 for n in ranking}
    return evaluate_patient("p1", NOTE, ranking, list(reversed(ranking)), qrels, trials, ExcludeOne("NCT3"),
                            top_k=2, rank_cutoff=3, order=order, cache=SplitCache())


def test_rules_first_funnel_puts_each_eligible_pair_where_it_ends():
    pr = funnel_case("rules-first")
    stage = {f["nct_id"]: f["stage"] for f in pr.funnel}
    assert stage == {"NCT1": "dropped_by_hard_rules", "NCT2": "likely_eligible", "NCT3": "excluded_by_judge",
                     "NCT4": "outside_screened_top_k", "NCT5": "outside_ranker_top_n", "NCT6": "outside_ranker_top_n"}
    assert [p.nct_id for p in pr.pairs] == ["NCT2", "NCT3"]  # the dropped trial takes no screened slot
    assert pr.eligible_excluded and {e["nct_id"] for e in pr.eligible_excluded} == {"NCT3"}


def test_rank_first_matches_the_app_order():
    pr = funnel_case("rank-first")
    stage = {f["nct_id"]: f["stage"] for f in pr.funnel}
    assert [p.nct_id for p in pr.pairs] == ["NCT1", "NCT2"]  # as app/pipeline.py: rank, then hard rules
    assert pr.pairs[0].code_excluded and stage["NCT1"] == "dropped_by_hard_rules"
    assert stage["NCT3"] == "outside_screened_top_k" and stage["NCT4"] == "outside_ranker_top_n"


def test_ndcg_at_10():
    assert ndcg_at_k([2, 0, 1]) == pytest.approx((2 + 1 / 2) / (2 + 1 / 1.5849625007211562))
    assert ndcg_at_k([0, 0, 0]) is None
    assert ndcg_at_k([0, 2], ideal_labels=[2, 2]) == pytest.approx((2 / 1.5849625007211562) / (2 + 2 / 1.5849625007211562))


def run_test_split(d, out, *extra):
    cli.main(["evaluate", "--split", "test", "--trec-dir", str(d), "--ranking", str(d / "rank.csv"),
              "--keyword-ranking", str(d / "rank.csv"), "--cache", str(d / "no_cache"), "--offline",
              "--boot", "50", "--out", str(out), *extra])


def test_test_split_needs_a_reason_runs_once_and_is_recorded(tmp_path, monkeypatch, make_split):
    ledger = tmp_path / "ledger.jsonl"
    monkeypatch.setattr(heldout, "LEDGER", ledger)
    d = make_split(tmp_path / "t")

    with pytest.raises(SystemExit, match="held-out-reason"):
        run_test_split(d, tmp_path / "r0")
    with pytest.raises(SystemExit, match="held-out-reason"):
        run_test_split(d, tmp_path / "r0", "--held-out-reason", "x")  # a reason must be written out
    with pytest.raises(SystemExit, match="no note"):  # a typo in --patients does not use up the run
        run_test_split(d, tmp_path / "r0", "--held-out-reason", "fixture check of the guard", "--patients", "trec-2022999")
    assert not ledger.exists() and not (tmp_path / "r0").exists()

    run_test_split(d, tmp_path / "r1", "--held-out-reason", "fixture check of the guard")
    events = heldout.read_ledger(ledger)
    assert [e["event"] for e in events] == ["started", "finished"]
    assert events[0]["reason"] == "fixture check of the guard" and events[0]["commit"]
    assert "--split test" in events[0]["command"] and events[1]["results"] == str(tmp_path / "r1")
    assert (tmp_path / "r1" / "metrics.json").exists()

    with pytest.raises(SystemExit, match="already ran"):
        run_test_split(d, tmp_path / "r2", "--held-out-reason", "trying the same thing again")
    assert not (tmp_path / "r2").exists()
    with pytest.raises(SystemExit, match="rerun-reason"):
        run_test_split(d, tmp_path / "r2", "--held-out-reason", "trying the same thing again", "--rerun-reason", "oops")

    run_test_split(d, tmp_path / "r3", "--held-out-reason", "fixture check of the guard",
                   "--rerun-reason", "the first run crashed half way, fixture")
    started = [e for e in heldout.read_ledger(ledger) if e["event"] == "started"]
    assert [e["run_number"] for e in started] == [1, 2] and started[1]["rerun_reason"].startswith("the first run")


def test_dev_split_rejects_held_out_flags(tmp_path):
    with pytest.raises(SystemExit, match="only for --split test"):
        cli.main(["evaluate", "--split", "dev", "--held-out-reason", "not the right split at all"])


# ---- spending limits ------------------------------------------------------------------------

def gemini_reply(text='{"verdicts": []}', tokens=(1000, 1000)):
    return json.dumps({"candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": "STOP"}],
                       "usageMetadata": {"promptTokenCount": tokens[0], "candidatesTokenCount": tokens[1]}}).encode()


class Transport:
    def __init__(self, *responses):
        self.responses, self.calls = list(responses), 0

    def __call__(self, url, headers, body, timeout):
        self.calls += 1
        return self.responses.pop(0)


def metered(transport, tmp_path, **kw):
    client = GeminiClient(model="m", api_key="k", transport=transport, cache_dir=tmp_path, sleep=lambda s: None)
    return MeteredClient(client, **kw)


def test_budget_stops_real_calls_but_not_cached_ones(tmp_path):
    t = Transport((200, gemini_reply(), {}), (200, gemini_reply(), {}))
    m = metered(t, tmp_path, max_usd=0.001, reserve_usd=0)  # one call costs $0.0028
    m("prompt one")
    with pytest.raises(ModelError, match="budget"):
        m("prompt two")
    assert m("prompt one").cached and t.calls == 1 and m.spent == pytest.approx(0.0028)


def test_402_stops_every_later_call(tmp_path):
    t = Transport((402, b'{"error": {"message": "prepayment credits are depleted"}}', {}))
    m = metered(t, tmp_path)
    judge = LLMJudge(m, model="m", prompt_version="judge_v2")
    verdicts = judge.judge(NOTE, trial("NCT9"), split_trial(trial("NCT9")).rules)
    assert all(v.label.value == "unknown" for v in verdicts) and judge.traces[-1].error
    with pytest.raises(ModelError, match="402"):
        m("another prompt")
    assert t.calls == 1


def test_cache_only_never_calls_the_api(tmp_path):
    t = Transport()
    m = metered(t, tmp_path, cache_only=True)
    with pytest.raises(ModelError, match="cache"):
        m("never seen")
    assert t.calls == 0
