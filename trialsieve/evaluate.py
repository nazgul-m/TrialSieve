"""One command scores any version of the pipeline on TREC: `python -m trialsieve evaluate`.

It runs what the app runs, on TREC patients, with the same code:

    every judged candidate trial of the patient
      -> hard rules in code: age and sex            hard_rules.py (status and distance do not
                                                    apply to the 2021 snapshot)
      -> the ranker's order                         a ranking file from `trec-rank`, made by
                                                    the app's ranker (app/ranker.py MPNetRanker)
      -> the top K go to the judge                  screen.screen_patient, as trec-screen
      -> three groups                               likely eligible, needs information, excluded

and scores it against the TREC experts' labels (2 eligible, 1 excluded, 0 not relevant):

- NDCG@10 of the ranker against keyword search (BM25) on the same patients, paired;
- on the top K: excluded shown as likely eligible, eligible we exclude, excluded we catch;
- quotes found word for word; cost and time per patient;
- missed patients: where every expert-eligible pair ends (dropped by hard rules,
  outside the ranker's top 100, outside the screened top K, excluded by the judge,
  needs information, likely eligible).

Every number has a 95% interval from bootstrap resamples of patients. `--order rank-first`
ranks before the hard rules instead, as app/pipeline.py did until Dec 2 (the app filters
first now, like the default here); with the mock judge it reproduces the Nov 26 numbers.

--split dev is TREC 2021 (75 patients). --split test is TREC 2022 (50 patients), held
out: it needs --held-out-reason, is recorded in results/held_out_ledger.jsonl, and runs
once (heldout.py).

--batch (with --judge gemini) makes every model call missing from the cache through
Gemini Batch Mode, at half price, before scoring (batch.py). Its collect passes run this
same code on every patient with no labels (an empty set of expert labels) and a client
that only records what it would ask; then the normal run scores from the cache with
standard calls refused. On --split test only that scoring run is recorded in the ledger,
and it starts only once every request has an answer.
"""
from __future__ import annotations

import csv
import json
import shlex
import sys
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from . import batch, ctgov, heldout, trec
from .costs import PRICES_PER_MILLION, make_metered_judge, trace_cost
from .hard_rules import run_hard_rules
from .judge import TWO_STEP, LLMJudge, MockJudge, answer_problem
from .metrics import (PairResult, category_shares, mean_with_ci, ndcg_at_k, paired_with_ci, rate_with_ci,
                      screening_metrics)
from .schema import Effect, Group, Label, effect
from .screen import Policy, SplitCache, screen_patient

SPLITS = {"dev": 2021, "test": 2022}
# The app's ranker's file (app/ranker.py MPNetRanker.TAG; `trec-rank` writes it). MiniLM's, the
# app's ranker until Dec 3, is trec<year>_embeddings.csv.
DEFAULT_RANKING = "data/shared/rankings/trec{year}_mpnet.csv"
STAGES = ["dropped_by_hard_rules", "outside_ranker_top_n", "outside_screened_top_k",
          "excluded_by_judge", "needs_information", "likely_eligible"]
GROUP_STAGE = {Group.EXCLUDED: "excluded_by_judge", Group.NEEDS_INFO: "needs_information",
               Group.LIKELY_ELIGIBLE: "likely_eligible"}
TARGETS = {
    "ndcg_ratio": "at least 1.10 (10% above keyword search)",
    "excluded_shown_likely": "under 5%",
    "missed_eligible": "under 10%",
    "quotes_found": "100%",
    "cost_per_patient": "under $0.40",
    "seconds_per_patient": "under 120 s",
    "dropped_by_hard_rules": "0",
}


# Why the scoring pass of --batch refuses a standard call (what the batch could not answer).
BATCH_REFUSAL = ("not answered in Batch Mode (it failed twice): run the same command again to send it again, "
                 "or add --standard-fallback to make it as a standard call")


class EvalError(RuntimeError):
    pass


@dataclass
class PatientRun:
    patient_id: str
    pairs: list = field(default_factory=list)  # PairResult for each screened trial
    funnel: list = field(default_factory=list)  # one dict per candidate with label 1 or 2
    ndcg: dict = field(default_factory=dict)
    seconds: float = 0.0
    traces: list = field(default_factory=list)
    quotes: list = field(default_factory=list)  # (nct, rule_id, "found" | "not_found" | "missing") per decisive model verdict
    quote_failures: list = field(default_factory=list)
    eligible_excluded: list = field(default_factory=list)
    model_calls: int = 0
    candidates: int = 0


def _api_records(ids: set[str], cache: str, offline: bool) -> dict:
    """Today's ClinicalTrials.gov record per trial, from the cache; fetch the rest unless offline."""
    have = {}
    missing = []
    for nct in sorted(ids):
        path = Path(cache) / f"{nct}.json"
        if path.exists():
            have[nct] = ctgov.parse_study(json.loads(path.read_text()))
        else:
            missing.append(nct)
    if missing and not offline:
        try:
            have.update(ctgov.fetch_trials(missing, cache_dir=cache))
        except Exception as e:  # noqa: BLE001 - offline or API down: fall back to TrialGPT 2.0 records
            print(f"warning: ClinicalTrials.gov lookup failed for {len(missing)} trials ({e}); "
                  "using TrialGPT 2.0 records for them", file=sys.stderr)
    return have


def _load_trials(ids: set[str], trec_dir: Path, a) -> dict:
    """The trial as the judge sees it, for every candidate (trec.trial_for). Reads no labels."""
    snap = trec.load_snapshot_trials(trec_dir)
    api = _api_records(ids, a.cache, a.offline)
    no_api = {n for n in ids if n not in api}
    records = trec.load_trial_records(trec_dir, no_api) if no_api else {}
    return {n: trec.trial_for(n, snap, api, records) for n in ids}


def _collect_pass(collector, wanted: list[str], notes: dict, ranking: dict, keyword: dict, trials: dict, a) -> None:
    """One collect pass of --batch: the evaluate path on every patient, with an empty set of
    labels and a client that answers from the cache and records each miss (batch.Collector).
    Nothing it makes is kept: no results, no cache, no call log, no ledger."""
    judge = LLMJudge(collector, model=collector.model, prompt_version=a.prompt)
    split_cache = SplitCache()
    for pid in wanted:
        collector.patient_id = pid
        evaluate_patient(pid, notes[pid], ranking[pid], keyword[pid], {}, trials, judge, a.top, a.rank_cutoff,
                         a.order, split_cache)


def _code_fails(note: str, trial) -> bool:
    return any(effect(r.kind, v.label) == Effect.FAILS for r, v in run_hard_rules(note, trial))


def evaluate_patient(pid: str, note: str, ranking: list[str], keyword: list[str], qrels: dict, trials: dict,
                     judge, top_k: int, rank_cutoff: int, order: str, cache: SplitCache) -> PatientRun:
    pr = PatientRun(pid, candidates=len(ranking))
    label = {n: qrels.get((pid, n), 0) for n in ranking}
    fails = {n: _code_fails(note, trials[n]) for n in ranking}
    ranked = [n for n in ranking if not fails[n]] if order == "rules-first" else list(ranking)
    position = {n: i + 1 for i, n in enumerate(ranked)}
    screened = ranked[:top_k]

    ideal = list(label.values())
    pr.ndcg = {
        "ranker_full": ndcg_at_k([label[n] for n in ranking], 10, ideal),
        "keyword_full": ndcg_at_k([label.get(n, 0) for n in keyword], 10, ideal),
        "ranker_pipeline": ndcg_at_k([label[n] for n in ranked], 10, ideal),
        "keyword_pipeline": ndcg_at_k([label.get(n, 0) for n in keyword if n in position], 10, ideal),
    }

    traces_before = len(getattr(judge, "traces", []))
    start = time.perf_counter()
    run = screen_patient(note, [trials[n] for n in screened], judge, Policy(), cache)
    pr.seconds = time.perf_counter() - start
    pr.traces = list(getattr(judge, "traces", [])[traces_before:])
    pr.model_calls = run.model_calls
    pr.quote_failures = [(nct, f) for nct, f in run.quote_failures]
    groups = {s.nct_id: s for s in run.screens}

    for n in screened:
        s = groups[n]
        code_excluded = any(r.source == "code" and effect(r.kind, s.verdict_for(r.id).label) == Effect.FAILS
                            for r in s.rules)
        pr.pairs.append(PairResult(pid, n, s.group, label[n], code_excluded))
        for r in s.rules:
            v = s.verdict_for(r.id)
            if v is None or not v.source.startswith("model:"):
                continue
            if (v.original_label or v.label) in (Label.MET, Label.NOT_MET):
                state = "found" if v.quote_ok is True else ("not_found" if v.quote else "missing")
                pr.quotes.append((n, r.id, state))
        if label[n] == 2 and s.group == Group.EXCLUDED and not code_excluded:
            for r in s.rules:
                v = s.verdict_for(r.id)
                if v is not None and effect(r.kind, v.label) == Effect.FAILS:
                    pr.eligible_excluded.append({"patient_id": pid, "nct_id": n, "position": position[n],
                                                 "rule_id": r.id, "kind": r.kind.value, "rule": r.display(),
                                                 "label": v.label.value, "quote": v.quote or "",
                                                 "reason": v.reason})

    for n in ranking:
        if label[n] not in (1, 2):
            continue
        if fails[n]:
            stage = "dropped_by_hard_rules"
        elif position[n] > rank_cutoff:
            stage = "outside_ranker_top_n"
        elif position[n] > top_k:
            stage = "outside_screened_top_k"
        else:
            stage = GROUP_STAGE[groups[n].group]
        pr.funnel.append({"patient_id": pid, "nct_id": n, "label": label[n],
                          "position": position.get(n, ""), "stage": stage})
    return pr


def _git_and_time() -> dict:
    return {"time_et": heldout.now_et(), **heldout.git_state()}


def _fmt_rate(x: dict) -> str:
    if not x or x.get("rate") is None:
        return "n/a | n/a"
    lo, hi = x["ci95"] or (None, None)
    ci = f"{lo:.1%} to {hi:.1%}" if lo is not None else "n/a"
    return f"{x['count']}/{x['of']} = {x['rate']:.1%} | {ci}"


def _fmt_mean(x: dict, fmt: str) -> str:
    if not x or x.get("mean") is None:
        return "n/a | n/a"
    lo, hi = x["ci95"] or (None, None)
    return f"{format(x['mean'], fmt)} | {format(lo, fmt)} to {format(hi, fmt)}" if lo is not None else \
        f"{format(x['mean'], fmt)} | n/a"


def run(a) -> dict:
    """The evaluate command. `a` is the argparse namespace (see cli.py)."""
    year = SPLITS[a.split]
    trec_dir = Path(a.trec_dir or f"data/trec_{year}")
    ranking_path = Path(a.ranking or DEFAULT_RANKING.format(year=year))
    keyword_path = Path(a.keyword_ranking or f"data/shared/rankings/trec{year}_bm25.csv")
    command = "python -m trialsieve " + " ".join(shlex.quote(x) for x in a.argv)
    if a.split == "dev" and (a.held_out_reason or a.rerun_reason):
        raise EvalError("--held-out-reason and --rerun-reason are only for --split test")
    if a.cache_only and a.judge != "gemini":
        raise EvalError("--cache-only applies to --judge gemini")
    if a.cache_only and a.split == "test":
        raise EvalError("--cache-only would leave the one held-out run incomplete: the cache has no test answers")
    if a.batch and a.judge != "gemini":
        raise EvalError("--batch applies to --judge gemini")
    if a.batch and (a.cache_only or a.no_cache):
        raise EvalError("--batch answers through the model cache: leave out --cache-only and --no-cache")
    if a.standard_fallback and not a.batch:
        raise EvalError("--standard-fallback goes with --batch")
    for path, what in ((ranking_path, "ranking"), (keyword_path, "keyword ranking")):
        if not path.exists():
            raise EvalError(f"no {what} file {path}: run `python -m trialsieve trec-rank --year {year}` first")
    files = trec.check_files(year, trec_dir)
    if any(state == "missing" for state in files.values()):
        raise EvalError(f"TREC {year} files missing in {trec_dir}: run `python -m trialsieve trec-download --year {year}`")
    for name, state in files.items():
        if state == "changed":
            print(f"warning: {trec_dir / name} differs from the pinned download (SHA-256)", file=sys.stderr)

    metered = None
    judge = MockJudge()
    if a.judge == "gemini" and not a.batch:  # before the held-out record, so a missing key does not use up the one run
        judge, metered = make_metered_judge(a.prompt, cache_only=a.cache_only, max_usd=a.max_usd,
                                            no_cache=a.no_cache)

    notes = trec.load_queries(trec_dir)
    ranking = trec.load_ranking(ranking_path)
    keyword = trec.load_ranking(keyword_path)
    if a.patients == "all":
        wanted = [p for p in notes if p in ranking]
    else:
        wanted = [p.strip() for p in a.patients.split(",") if p.strip()]
    if a.max_patients:
        wanted = wanted[:a.max_patients]
    for p in wanted:  # checked before the held-out record, so a typo does not use up the one run
        if p not in notes or p not in ranking or p not in keyword:
            raise EvalError(f"{p}: no note or no ranking")
    if not wanted:
        raise EvalError("no patients to score")

    out = Path(a.out or f"results/evals/{a.split}_{a.judge}_{a.order}_top{a.top}")
    ids = {n for p in wanted for n in ranking[p]}
    trials = None
    batch_report = None
    if a.batch:  # every request through Batch Mode first; no label is read and the ledger is not touched
        if a.split == "test":  # a run the ledger would refuse must not spend anything first
            heldout.check_run(a.held_out_reason, a.rerun_reason)
        trials = _load_trials(ids, trec_dir, a)
        batch_report = batch.fill_cache(
            lambda collector: _collect_pass(collector, wanted, notes, ranking, keyword, trials, a),
            max_usd=a.max_usd, log_path=out / "batch_calls.jsonl", two_step=a.prompt in TWO_STEP,
            tag=a.split, command=command, collector_kw={"prompt_version": a.prompt}, check=answer_problem)
        if batch_report.leftover and not a.standard_fallback:
            if a.split == "test":
                raise EvalError(f"{len(batch_report.leftover)} requests still have no answer, so the held-out run "
                                "did not start and is not recorded. Run the same command again to send them "
                                "again, or add --standard-fallback to make them as standard calls.")
            print(f"warning: {len(batch_report.leftover)} requests have no answer after Batch Mode; they count as "
                  "failed calls and the run will say incomplete", file=sys.stderr)
        left = None if a.max_usd is None else max(0.0, a.max_usd - batch_report.spent_usd)
        judge, metered = make_metered_judge(a.prompt, max_usd=left, held=batch_report.held,
                                            refuse=None if a.standard_fallback else BATCH_REFUSAL)

    ledger_entry = None
    if a.split == "test":
        ledger_entry = heldout.start_run(command, a.held_out_reason, a.rerun_reason,
                                         data={"files": files, "ranking": str(ranking_path),
                                               "keyword_ranking": str(keyword_path)})
        print(f"held-out run {ledger_entry['run_number']} recorded in {heldout.LEDGER}")

    qrels = trec.load_qrels(trec_dir, allow_held_out=(a.split == "test"))
    judged = defaultdict(set)
    for (p, n) in qrels:
        judged[p].add(n)
    for p in wanted:
        if set(ranking[p]) != judged[p] or set(keyword[p]) != judged[p]:
            raise EvalError(f"{p}: the ranking files do not hold exactly the judged trials of this patient")
    if trials is None:
        trials = _load_trials(ids, trec_dir, a)

    split_cache = SplitCache()
    started = time.perf_counter()
    runs: list[PatientRun] = []
    for i, pid in enumerate(wanted, 1):
        pr = evaluate_patient(pid, notes[pid], ranking[pid], keyword[pid], qrels, trials, judge,
                              a.top, a.rank_cutoff, a.order, split_cache)
        runs.append(pr)
        if a.judge == "gemini" or i % 10 == 0 or i == len(wanted):
            groups = Counter(p.group.value for p in pr.pairs)
            print(f"[{i}/{len(wanted)}] {pid}: {dict(groups)}, calls {pr.model_calls}, {pr.seconds:.1f}s"
                  + (f", spent ${metered.spent:.3f}" if metered else ""), flush=True)
    wall = time.perf_counter() - started

    m = summarize(runs, a, year, trec_dir, ranking_path, keyword_path, files, command, metered, wall,
                  batch_report=batch_report)
    write_outputs(out, runs, m)
    if ledger_entry:
        heldout.finish_run(ledger_entry, str(out), m["headline"])
    print_summary(m, out)
    return m


def summarize(runs: list[PatientRun], a, year, trec_dir, ranking_path, keyword_path, files, command, metered,
              wall, batch_report=None) -> dict:
    boot = a.boot
    pairs = [p for r in runs for p in r.pairs]
    patients = [r.patient_id for r in runs]
    ndcg = {k: {r.patient_id: r.ndcg[k] for r in runs} for k in runs[0].ndcg} if runs else {}
    ranking_metrics = {
        "full_candidate_list": {
            "ranker": mean_with_ci(ndcg.get("ranker_full", {}), boot),
            "keyword": mean_with_ci(ndcg.get("keyword_full", {}), boot),
            "ranker_vs_keyword": paired_with_ci(ndcg.get("ranker_full", {}), ndcg.get("keyword_full", {}), boot),
        },
        "after_hard_rules": {
            "ranker": mean_with_ci(ndcg.get("ranker_pipeline", {}), boot),
            "keyword": mean_with_ci(ndcg.get("keyword_pipeline", {}), boot),
            "ranker_vs_keyword": paired_with_ci(ndcg.get("ranker_pipeline", {}), ndcg.get("keyword_pipeline", {}),
                                                boot),
        },
        "note": "Linear gains (0, 1, 2), log2 discounts, ideal order from all judged candidates. Every "
                "candidate is a judged trial, so 'judged trials only' gives the same numbers.",
    }
    screening = screening_metrics(pairs, n_boot=boot) if pairs else {}
    funnel_rows = [f for r in runs for f in r.funnel]
    funnel = {
        "eligible": category_shares([(f["patient_id"], f["stage"]) for f in funnel_rows if f["label"] == 2],
                                    STAGES, boot),
        "excluded": category_shares([(f["patient_id"], f["stage"]) for f in funnel_rows if f["label"] == 1],
                                    STAGES, boot),
    }
    shown = {r.patient_id: {f["stage"] for f in r.funnel if f["label"] == 2} for r in runs
             if any(f["label"] == 2 for f in r.funnel)}
    funnel["patients_with_an_eligible_trial_shown"] = {
        "likely_eligible": rate_with_ci([(p, "likely_eligible" in st) for p, st in shown.items()], boot),
        "likely_eligible_or_needs_information": rate_with_ci(
            [(p, bool(st & {"likely_eligible", "needs_information"})) for p, st in shown.items()], boot),
        "note": "Patients with at least one expert-eligible trial among their judged candidates, and how many "
                "of them see at least one such trial in the group named.",
    }
    quotes = {
        "found_word_for_word": rate_with_ci(
            [(r.patient_id, st == "found") for r in runs for _, _, st in r.quotes if st != "missing"], boot),
        "decisive_without_quote": rate_with_ci([(r.patient_id, st == "missing") for r in runs for _, _, st in r.quotes],
                                               boot),
        "note": "Decisive verdicts are the model's met / not met before the quote check. 'Found' is over the "
                "ones that gave a quote; a decisive verdict with no quote is counted apart. Both become "
                "unknown in the app, and every case is in quote_failures.csv.",
    }
    traces = [t for r in runs for t in r.traces]
    per_cost = {r.patient_id: sum(trace_cost(t)[0] for t in r.traces) for r in runs}
    per_spent = {r.patient_id: sum(trace_cost(t)[1] for t in r.traces) for r in runs}
    cost_time = {
        "list_price_per_patient_usd": mean_with_ci(per_cost, boot),
        "spent_per_patient_usd": mean_with_ci(per_spent, boot),
        "seconds_per_patient": mean_with_ci({r.patient_id: r.seconds for r in runs}, boot),
        "spent_total_usd": round(sum(per_spent.values()), 4),
        "list_price_total_usd": round(sum(per_cost.values()), 4),
        "judge_calls": sum(r.model_calls for r in runs),
        "model_calls": len(traces),
        "cache_hits": sum(1 for t in traces if t.cached),
        "failed_calls": sum(1 for t in traces if t.error),
        "calls_with_parse_problems": sum(1 for t in traces if t.parse_problems and not t.error),
        "tokens": {"input": sum(t.input_tokens or 0 for t in traces), "output": sum(t.output_tokens or 0 for t in traces),
                   "thinking": sum(t.thinking_tokens or 0 for t in traces)},
        "prices_per_million_tokens": PRICES_PER_MILLION,
        "wall_seconds": round(wall, 1),
        "note": "Seconds per patient are this run's wall time for the screen (hard rules, judge, groups); "
                "answers served from data/model_cache take no model time. List price is what the calls "
                "would cost without the cache.",
    }
    if metered:
        cost_time["budget"] = metered.summary()
    if batch_report is not None:
        cost_time["batch"] = batch_report.to_dict()
        cost_time["note"] += (" With --batch, the model calls were made in Gemini Batch Mode (half price) before "
                              "this pass, which answered from the cache: 'batch' has what they cost.")
    complete = cost_time["failed_calls"] == 0
    r = screening.get("rates", {})
    headline = {
        "patients": len(runs),
        "ndcg10_ranker": ranking_metrics["full_candidate_list"]["ranker"]["mean"],
        "ndcg10_keyword": ranking_metrics["full_candidate_list"]["keyword"]["mean"],
        "excluded_shown_likely": (r.get("excluded_shown_likely") or {}).get("rate"),
        "missed_eligible": (r.get("missed_eligible") or {}).get("rate"),
        "excluded_caught": (r.get("excluded_caught") or {}).get("rate"),
        "eligible_reaching_likely_eligible": funnel["eligible"]["stages"]["likely_eligible"]["share"],
        "complete": complete,
    }
    return {
        "run": {
            "command": command, **_git_and_time(), "split": a.split, "trec_year": year, "trec_dir": str(trec_dir),
            "data_files": files, "ranking": str(ranking_path), "keyword_ranking": str(keyword_path),
            "judge": a.judge, "prompt": a.prompt if a.judge == "gemini" else None, "top_k": a.top,
            "order": a.order, "rank_cutoff": a.rank_cutoff, "patients": patients, "bootstrap_resamples": boot,
            "batch": bool(getattr(a, "batch", False)), "complete": complete,
        },
        "headline": headline,
        "targets": TARGETS,
        "ranking": ranking_metrics,
        "screening_top_k": screening,
        "missed_patients_funnel": funnel,
        "quotes": quotes,
        "cost_and_time": cost_time,
    }


def write_outputs(out: Path, runs: list[PatientRun], m: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "command.txt").write_text(
        f"{m['run']['command']}\n# commit {m['run']['commit']}, {m['run']['time_et']}"
        + (f"; uncommitted changes: {', '.join(m['run']['uncommitted_changes'])}"
           if m['run']['uncommitted_changes'] else "") + "\n")
    (out / "metrics.json").write_text(json.dumps(m, indent=1, default=str) + "\n")
    with open(out / "per_patient.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["patient_id", "candidates", "eligible", "excluded", "ndcg10_ranker", "ndcg10_keyword",
                    "screened", "likely_eligible", "needs_information", "excluded_group", "model_calls",
                    "cache_hits", "list_price_usd", "spent_usd", "seconds"])
        for r in runs:
            g = Counter(p.group for p in r.pairs)
            labels = Counter(f["label"] for f in r.funnel)
            w.writerow([r.patient_id, r.candidates, labels[2], labels[1],
                        _round(r.ndcg["ranker_full"]), _round(r.ndcg["keyword_full"]), len(r.pairs),
                        g[Group.LIKELY_ELIGIBLE], g[Group.NEEDS_INFO], g[Group.EXCLUDED], r.model_calls,
                        sum(1 for t in r.traces if t.cached), round(sum(trace_cost(t)[0] for t in r.traces), 5),
                        round(sum(trace_cost(t)[1] for t in r.traces), 5), round(r.seconds, 2)])
    with open(out / "screened_pairs.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["patient_id", "nct_id", "trec_label", "group", "code_excluded"])
        for r in runs:
            for p in r.pairs:
                w.writerow([p.patient_id, p.nct_id, p.qrel, p.group.value, int(p.code_excluded)])
    with open(out / "funnel_eligible.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["patient_id", "nct_id", "position", "stage"])
        for r in runs:
            for row in r.funnel:
                if row["label"] == 2:
                    w.writerow([row["patient_id"], row["nct_id"], row["position"], row["stage"]])
    rows = [e for r in runs for e in r.eligible_excluded]
    if rows:
        with open(out / "eligible_but_excluded.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    fails = [(r.patient_id, nct, fl) for r in runs for nct, fl in r.quote_failures]
    if fails:
        with open(out / "quote_failures.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["patient_id", "nct_id", "rule_id", "label", "quote", "source"])
            for pid, nct, fl in fails:
                w.writerow([pid, nct, fl.rule_id, fl.label, fl.quote or "", fl.source])
    traces = [(r.patient_id, t) for r in runs for t in r.traces]
    if traces:
        with open(out / "model_calls.jsonl", "w") as f:
            for pid, t in traces:
                price, spent = trace_cost(t)
                f.write(json.dumps({"patient_id": pid, **t.to_dict(), "list_price_usd": round(price, 6),
                                    "spent_usd": round(spent, 6)}) + "\n")
    (out / "summary.md").write_text(summary_markdown(m))


def _round(x, nd=4):
    return "" if x is None else round(x, nd)


def summary_markdown(m: dict) -> str:
    run, rk, sc = m["run"], m["ranking"]["full_candidate_list"], m["screening_top_k"]
    rates = sc.get("rates", {})
    ct = m["cost_and_time"]
    vs = rk["ranker_vs_keyword"]
    k = run["top_k"]
    lines = [
        f"# evaluate: {run['split']} (TREC {run['trec_year']}), {len(run['patients'])} patients, judge "
        f"{run['judge']}{' ' + run['prompt'] if run['prompt'] else ''}, {run['order']}, top {k}",
        "",
        f"`{run['command']}`",
        "",
        f"Commit {run['commit'][:10]}{' with uncommitted changes' if run['uncommitted_changes'] else ''}, "
        f"{run['time_et']}. 95% intervals: {run['bootstrap_resamples']} bootstrap resamples of patients."
        + ("" if run["complete"] else f" **Incomplete: {ct['failed_calls']} model calls failed or were refused; "
                                       "their rules count as unknown.**"),
        "",
        "| Measure | Value | 95% CI | Target |",
        "|---|---|---|---|",
        f"| NDCG@10, ranker | {_fmt_mean(rk['ranker'], '.3f')} | |",
        f"| NDCG@10, keyword search | {_fmt_mean(rk['keyword'], '.3f')} | |",
    ]
    if vs.get("patients"):
        d, ra = vs["difference"], vs["ratio"]
        lines += [
            f"| Ranker minus keyword (paired) | {d['value']:+.3f} | {d['ci95'][0]:+.3f} to {d['ci95'][1]:+.3f} | |",
            f"| Ranker / keyword | {ra['value']:.2f}x | {ra['ci95'][0]:.2f}x to {ra['ci95'][1]:.2f}x | "
            f"{TARGETS['ndcg_ratio']} |",
        ]
    lines += [
        f"| Excluded shown as likely eligible (top {k}) | {_fmt_rate(rates.get('excluded_shown_likely'))} | "
        f"{TARGETS['excluded_shown_likely']} |",
        f"| Eligible we exclude (top {k}) | {_fmt_rate(rates.get('missed_eligible'))} | {TARGETS['missed_eligible']} |",
        f"| Excluded we catch (top {k}) | {_fmt_rate(rates.get('excluded_caught'))} | |",
        f"| Quotes found word for word (of quotes given) | {_fmt_rate(m['quotes']['found_word_for_word'])} | "
        f"{TARGETS['quotes_found']} |",
        f"| Met / not met with no quote (become unknown) | {_fmt_rate(m['quotes']['decisive_without_quote'])} | |",
        f"| Cost per patient, list price ($) | {_fmt_mean(ct['list_price_per_patient_usd'], '.4f')} | "
        f"{TARGETS['cost_per_patient']} |",
        f"| Spent per patient in this run ($) | {_fmt_mean(ct['spent_per_patient_usd'], '.4f')} | |",
        f"| Seconds per patient, this run | {_fmt_mean(ct['seconds_per_patient'], '.1f')} | "
        f"{TARGETS['seconds_per_patient']} |",
        "",
        (f"Model calls {ct['model_calls']} ({ct['cache_hits']} from the cache, {ct['failed_calls']} failed or "
         f"refused); spent ${ct['spent_total_usd']:.4f}, list price ${ct['list_price_total_usd']:.4f}."
         + (" Answers from the cache take no model time, so the seconds above understate a fresh run."
            if ct["cache_hits"] else "")
         if run["judge"] != "mock" else
         f"Mock judge: every rule is unknown, so only the code rules can exclude and nothing costs money. "
         f"A real judge would make {ct['judge_calls']} calls here."),
        "",
    ]
    b = ct.get("batch")
    if b:
        lines += [
            f"Batch Mode, before this pass: {b['answered']:,} answers in {len(b['jobs'])} "
            f"job{'s' if len(b['jobs']) != 1 else ''} ({b['failed']} failed "
            f"requests, {b['unanswered']} left without an answer), spent ${b['spent_usd']:.4f} "
            f"(${b['standard_price_usd']:.4f} at the standard price; estimate ${b['estimate_usd']:.4f}), "
            f"{b['wait_minutes']:.0f} minutes of waiting. This pass made "
            f"{(ct.get('budget') or {}).get('real_calls', 0)} standard calls. Every Batch Mode answer is in "
            "`batch_calls.jsonl`.",
            "",
        ]
    lines += [
        "## Missed patients: where every expert-eligible pair ends",
        "",
        f"Hard rules first, then the ranker's top {run['rank_cutoff']}, then the {k} trials screened, then the judge."
        if run["order"] == "rules-first" else
        f"Ranker first (as the app did until Dec 2), then the top {k} screened; a pair a hard rule drops counts there first.",
        "",
        "| Stage | Eligible pairs | Share | 95% CI | Excluded pairs | Share |",
        "|---|---|---|---|---|---|",
    ]
    fe, fx = m["missed_patients_funnel"]["eligible"], m["missed_patients_funnel"]["excluded"]
    names = {"dropped_by_hard_rules": "Dropped by hard rules", "outside_ranker_top_n": f"Outside the ranker's top {run['rank_cutoff']}",
             "outside_screened_top_k": f"Outside the screened top {k}", "excluded_by_judge": "Excluded by the judge",
             "needs_information": "Needs information", "likely_eligible": "Likely eligible"}
    for s in STAGES:
        e, x = fe["stages"][s], fx["stages"][s]
        ci = f"{e['ci95'][0]:.1%} to {e['ci95'][1]:.1%}" if e["ci95"] else "n/a"
        es = f"{e['share']:.1%}" if e["share"] is not None else "n/a"
        xs = f"{x['share']:.1%}" if x["share"] is not None else "n/a"
        lines.append(f"| {names[s]} | {e['count']} | {es} | {ci} | {x['count']} | {xs} |")
    pe = m["missed_patients_funnel"]["patients_with_an_eligible_trial_shown"]
    lines += ["", f"{fe['pairs']} expert-eligible and {fx['pairs']} expert-excluded pairs among the judged candidates.", "",
              "| Patients who see at least one expert-eligible trial | Patients | 95% CI |", "|---|---|---|",
              f"| ... as likely eligible | {_fmt_rate(pe['likely_eligible'])} |",
              f"| ... as likely eligible or needs information | {_fmt_rate(pe['likely_eligible_or_needs_information'])} |",
              ""]
    return "\n".join(lines)


def print_summary(m: dict, out: Path) -> None:
    print(summary_markdown(m))
    print(f"wrote {out}/")
