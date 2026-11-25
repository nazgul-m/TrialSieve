"""Command line: python -m trialsieve <command> --help"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
from collections import Counter
from pathlib import Path

from . import ctgov, trec
from .criteria import split_trial
from .hard_rules import run_hard_rules
from .judge import MockJudge, RecordedJudge
from .metrics import PairResult, screening_metrics
from .schema import Effect, Group, effect
from .screen import Policy, SplitCache, screen_patient
from .worksheet import render, summary_line


def _write(path: str | Path, text: str) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text)


def cmd_split(a: argparse.Namespace) -> None:
    trials = ctgov.fetch_trials(a.nct, cache_dir=a.cache)
    for nct in a.nct:
        t = trials.get(nct.upper())
        if not t:
            print(f"{nct}: not found on ClinicalTrials.gov")
            continue
        res = split_trial(t)
        print(f"== {t.nct_id}: {t.title}")
        print(f"   {len(res.inclusion())} inclusion, {len(res.exclusion())} exclusion rules"
              f"{' (fallback: whole text)' if res.fallback else ''}")
        for r in res.rules:
            ctx = f"[{r.context}] " if r.context else ""
            grp = " (one of these is enough)" if r.group == "any" else ""
            print(f"   {r.id:7} {ctx}{r.text}{grp}")


def _judge(a: argparse.Namespace, patient_id: str):
    if a.judge == "recorded":
        if not a.labels:
            sys.exit("--judge recorded needs --labels FILE (.csv label sheet or .jsonl)")
        if str(a.labels).endswith(".csv"):
            return RecordedJudge.from_csv(a.labels, patient_id)
        return RecordedJudge.from_jsonl(a.labels, patient_id)
    return MockJudge()


def cmd_screen(a: argparse.Namespace) -> None:
    note = Path(a.note_file).read_text() if a.note_file else a.note
    if not note:
        sys.exit("give --note or --note-file")
    trials = ctgov.fetch_trials(a.nct, cache_dir=a.cache)
    run = screen_patient(note, [trials[n] for n in sorted(trials)], _judge(a, a.patient_id),
                         Policy(check_recruiting=a.live))
    print(summary_line(run.screens))
    for s in run.screens:
        print(f"  {s.group.value:16} {s.nct_id}  {s.title[:70]}")
    if a.json:
        _write(a.json, json.dumps([s.to_dict() for s in run.screens], indent=1))
    if a.worksheet:
        _write(a.worksheet, render(a.patient_id, run.screens, run.screens[0].judge if run.screens else "-"))


def cmd_download(a: argparse.Namespace) -> None:
    print(trec.download(a.year, a.data_dir))


def _structured(trec_dir: str, cache: str, ids: set[str]) -> dict:
    return ctgov.fetch_trials(ids, cache_dir=cache)


def cmd_trec_hard_rules(a: argparse.Namespace) -> None:
    notes = trec.load_queries(a.trec_dir)
    qrels = {k: v for k, v in trec.load_qrels(a.trec_dir).items() if v in set(a.labels)}
    api = _structured(a.trec_dir, a.cache, {t for _, t in qrels})
    pairs, dropped, missing = [], [], 0
    rule_counts: Counter = Counter()
    for (pid, nct), qrel in sorted(qrels.items()):
        t = api.get(nct)
        if t is None:
            missing += 1
            continue
        results = run_hard_rules(notes[pid], t)
        fails = [(r, v) for r, v in results if effect(r.kind, v.label) == Effect.FAILS]
        for r, v in results:
            rule_counts[(r.id, v.label.value)] += 1
        pairs.append(PairResult(pid, nct, Group.EXCLUDED if fails else Group.NEEDS_INFO, qrel, bool(fails)))
        if fails and qrel == 2:
            dropped.append({
                "patient_id": pid, "nct_id": nct,
                "rules": [f"{r.text}: {v.reason}" for r, v in fails],
                "quote": [v.quote for _, v in fails],
                "trial_last_update": t.last_update,
            })
    m = screening_metrics(pairs, n_boot=a.boot)
    m["trials_not_found_on_api"] = missing
    m["unique_trials"] = len({p.nct_id for p in pairs})
    m["code_rule_outcomes"] = {f"{k[0]} {k[1]}": n for k, n in sorted(rule_counts.items())}
    m["updated_after_snapshot"] = sum(1 for t in api.values() if (t.last_update or "") > "2021-04-27")
    out = Path(a.out)
    _write(out / "hard_rules_metrics.json", json.dumps(m, indent=1))
    _write(out / "hard_rules_dropped_eligible.json", json.dumps(dropped, indent=1))
    r = m["rates"]
    print(f"pairs {m['pairs']} ({m['pairs_by_label']}), trials {m['unique_trials']}, not found {missing}")
    for name in ("code_dropped_eligible", "code_caught_excluded", "not_relevant_excluded"):
        x = r[name]
        print(f"{name}: {x['count']}/{x['of']} = {x['rate']:.2%}  95% CI {x['ci95']}")
    print(f"AUROC (excluded vs eligible, code rules only): {m['auroc_excluding']}")


def cmd_trec_screen(a: argparse.Namespace) -> None:
    notes = trec.load_queries(a.trec_dir)
    qrels = trec.load_qrels(a.trec_dir)
    snap = trec.load_snapshot_trials(a.trec_dir)
    data = json.loads((Path(a.trec_dir) / "retrieved_trials.json").read_text())
    wanted = a.patients.split(",")
    per_patient = {inst["patient_id"]: [t["NCTID"] for lab in ("2", "1", "0") for t in inst.get(lab, [])]
                   for inst in data if inst["patient_id"] in wanted}
    api = _structured(a.trec_dir, a.cache, {n for ids in per_patient.values() for n in ids})
    cache = SplitCache()
    out = Path(a.out)
    pairs = []
    summary = {}
    for pid in wanted:
        trials = [snap[n].with_structured_fields(api[n]) if n in api else snap[n] for n in per_patient[pid]]
        run = screen_patient(notes[pid], trials, _judge(a, pid), Policy(), cache)
        for s in run.screens:
            pairs.append(PairResult(pid, s.nct_id, s.group, qrels.get((pid, s.nct_id), 0),
                                    any(r.source == "code" and effect(r.kind, s.verdict_for(r.id).label) == Effect.FAILS
                                        for r in s.rules)))
        compact = [{"nct_id": s.nct_id, "title": s.title, "group": s.group.value, "trec_label": qrels.get((pid, s.nct_id), 0),
                    "why": s.why, "rules": len(s.rules), "to_check": len(s.to_check)} for s in run.screens]
        _write(out / f"{pid}_summary.json", json.dumps(compact, indent=1))
        if a.full_json:
            _write(Path(a.full_json) / f"{pid}_screens.json", json.dumps([s.to_dict() for s in run.screens], indent=1))
        examples = ([s for s in run.screens if s.group == Group.EXCLUDED][:1]
                    + [s for s in run.screens if s.group != Group.EXCLUDED][:1])
        _write(out / f"{pid}_example_screens.json", json.dumps([s.to_dict() for s in examples], indent=1))
        _write(out / f"{pid}_worksheet.md", render(pid, run.screens, run.screens[0].judge if run.screens else "-"))
        summary[pid] = {"trials": len(run.screens), "summary": summary_line(run.screens),
                        "model_calls": run.model_calls, "quote_failures": len(run.quote_failures)}
        print(pid, summary[pid])
    m = screening_metrics(pairs, n_boot=a.boot)
    m["per_patient"] = summary
    _write(out / "screen_metrics.json", json.dumps(m, indent=1))
    r = m["rates"]
    for name in ("missed_eligible", "excluded_shown_likely", "excluded_caught", "code_dropped_eligible"):
        x = r[name]
        rate = f"{x['rate']:.2%}" if x["rate"] is not None else "n/a"
        print(f"{name}: {x['count']}/{x['of']} = {rate}")


def cmd_split_report(a: argparse.Namespace) -> None:
    snap = trec.load_snapshot_trials(a.trec_dir)
    stats = Counter()
    n_rules, n_inc, n_exc = [], [], []
    for t in snap.values():
        res = split_trial(t)
        n_rules.append(len(res.rules))
        n_inc.append(len(res.inclusion()))
        n_exc.append(len(res.exclusion()))
        stats["fallback"] += res.fallback
        stats["merged_groups"] += res.merged_groups
        stats["with_merged_group"] += res.merged_groups > 0
        stats["no_inclusion_rules"] += not res.inclusion()
        stats["no_exclusion_rules"] += not res.exclusion()
        stats["with_context"] += any(r.context for r in res.rules)
    q = statistics.quantiles(n_rules, n=10)
    report = {
        "trials": len(snap),
        "rules_total": sum(n_rules),
        "rules_per_trial_median": statistics.median(n_rules),
        "rules_per_trial_p90": q[-1],
        "inclusion_median": statistics.median(n_inc),
        "exclusion_median": statistics.median(n_exc),
        **dict(stats),
    }
    ids = sorted(snap)
    if a.ids:
        sample = a.ids.split(",")
    else:
        sample = random.Random(a.seed).sample(ids, a.sample)
    lines = ["# Splitter hand check", "", f"Seed {a.seed}. For each trial: the text as judged in TREC 2021, then our rules.", ""]
    for nct in sample:
        t = snap[nct]
        res = split_trial(t)
        lines += [f"## {nct}: {t.title}", "", "Original inclusion:", "```", (t.inclusion_text or "").strip(), "```",
                  "Original exclusion:", "```", (t.exclusion_text or "").strip(), "```", "Rules:", ""]
        for r in res.rules:
            ctx = f"[{r.context}] " if r.context else ""
            grp = " (one of these is enough)" if r.group == "any" else ""
            lines.append(f"- `{r.id}` {ctx}{r.text}{grp}")
        lines += ["", "Check: OK / problems:", ""]
    _write(Path(a.out) / "split_stats.json", json.dumps(report, indent=1))
    _write(Path(a.out) / "split_hand_check.md", "\n".join(lines) + "\n")
    print(json.dumps(report, indent=1))


def cmd_label_sheet(a: argparse.Namespace) -> None:
    """A CSV to hand-label every rule of some patient-trial pairs (the 30-pair eval set)."""
    import csv

    notes = trec.load_queries(a.trec_dir)
    snap = trec.load_snapshot_trials(a.trec_dir)
    api = ctgov.fetch_trials([p.split(":")[1] for p in a.pairs], cache_dir=a.cache)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    notes_md = [
        "# Label sheet: how to fill it",
        "",
        f"Open `{out.name}` in any spreadsheet. For every row, read the patient note below and fill:",
        "",
        "- `label`: met, not_met, unknown or not_applicable. For an exclusion rule, met means the",
        "  exclusion applies (the patient is out). Use unknown when the note does not say.",
        "- `quote`: the exact words from the note you relied on (needed for met and not_met).",
        "- `comment`: anything odd, such as a rule that was split badly.",
        "",
        "The sheet leaves out the experts' verdict for each pair on purpose, so it cannot sway the labels.",
        "",
        "# Patient notes",
        "",
    ]
    seen = set()
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["patient_id", "nct_id", "rule_id", "kind", "context", "rule", "label", "quote", "comment"])
        for pair in a.pairs:
            pid, nct = pair.split(":")
            t = snap[nct].with_structured_fields(api[nct]) if nct in api else snap[nct]
            for r, _ in run_hard_rules(notes[pid], t):
                w.writerow([pid, nct, r.id, r.kind.value, "", r.text, "", "", "code rule"])
            for r in split_trial(t).rules:
                w.writerow([pid, nct, r.id, r.kind.value, r.context or "", r.text, "", "", ""])
            if pid not in seen:
                seen.add(pid)
                notes_md += [f"## {pid}", "", notes[pid].strip(), ""]
    (out.with_suffix(".notes.md")).write_text("\n".join(notes_md))
    print(f"wrote {out} and {out.with_suffix('.notes.md')}")


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="trialsieve", description="TrialSieve rule-by-rule screening")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("split", help="split live trials into rules")
    s.add_argument("nct", nargs="+")
    s.add_argument("--cache", default="data/ctgov_cache")
    s.set_defaults(fn=cmd_split)

    s = sub.add_parser("screen", help="screen one note against live trials")
    s.add_argument("--note")
    s.add_argument("--note-file")
    s.add_argument("--nct", nargs="+", required=True)
    s.add_argument("--patient-id", default="patient")
    s.add_argument("--cache", default="data/ctgov_cache")
    s.add_argument("--live", action="store_true", help="also require an open recruiting status")
    s.add_argument("--judge", choices=["mock", "recorded"], default="mock")
    s.add_argument("--labels", help="JSON lines of saved verdicts for --judge recorded")
    s.add_argument("--json")
    s.add_argument("--worksheet")
    s.set_defaults(fn=cmd_screen)

    s = sub.add_parser("trec-download", help="download TrialGPT's TREC files")
    s.add_argument("--year", type=int, default=2021)
    s.add_argument("--data-dir", default="data")
    s.set_defaults(fn=cmd_download)

    s = sub.add_parser("trec-hard-rules", help="score the code rules on every judged TREC pair")
    s.add_argument("--trec-dir", default="data/trec_2021")
    s.add_argument("--cache", default="data/ctgov_cache")
    s.add_argument("--labels", type=int, nargs="+", default=[2, 1, 0])
    s.add_argument("--boot", type=int, default=1000)
    s.add_argument("--out", default="results/hard_rules")
    s.set_defaults(fn=cmd_trec_hard_rules)

    s = sub.add_parser("trec-screen", help="run the full screen on some TREC patients")
    s.add_argument("--trec-dir", default="data/trec_2021")
    s.add_argument("--cache", default="data/ctgov_cache")
    s.add_argument("--patients", default="trec-20211,trec-202161")
    s.add_argument("--judge", choices=["mock", "recorded"], default="mock")
    s.add_argument("--labels")
    s.add_argument("--boot", type=int, default=1000)
    s.add_argument("--out", default="results/screen")
    s.add_argument("--full-json", help="folder for the full JSON of every trial screen (large)")
    s.set_defaults(fn=cmd_trec_screen)

    s = sub.add_parser("split-report", help="splitter stats on all TREC trials plus a hand-check sheet")
    s.add_argument("--trec-dir", default="data/trec_2021")
    s.add_argument("--sample", type=int, default=10)
    s.add_argument("--seed", type=int, default=1)
    s.add_argument("--ids", help="comma-separated NCT IDs to check instead of a random sample")
    s.add_argument("--out", default="results/split")
    s.set_defaults(fn=cmd_split_report)

    s = sub.add_parser("label-sheet", help="CSV to hand-label every rule of some TREC pairs")
    s.add_argument("--trec-dir", default="data/trec_2021")
    s.add_argument("--cache", default="data/ctgov_cache")
    s.add_argument("--pairs", nargs="+", required=True, help="patient_id:NCT_ID ...")
    s.add_argument("--out", default="labels/label_sheet.csv")
    s.set_defaults(fn=cmd_label_sheet)

    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
