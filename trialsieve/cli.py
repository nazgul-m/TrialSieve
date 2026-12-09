"""Command line: python -m trialsieve <command> --help"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
from collections import Counter
from pathlib import Path

from . import calllog, ctgov, trec
from .criteria import split_trial
from .gemini import DEFAULT_CACHE, GeminiClient, ModelError, make_judge
from .hard_rules import run_hard_rules
from .judge import DEFAULT_PROMPT, MockJudge, RecordedJudge
from .metrics import PairResult, screening_metrics
from .schema import Effect, Group, effect
from .screen import LIKELY_SETTINGS, Policy, SplitCache, screen_patient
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


_MODEL_JUDGE = None


def _judge(a: argparse.Namespace, patient_id: str):
    global _MODEL_JUDGE
    if a.judge == "recorded":
        if not a.labels:
            sys.exit("--judge recorded needs --labels FILE (.csv label sheet or .jsonl)")
        if str(a.labels).endswith(".csv"):
            return RecordedJudge.from_csv(a.labels, patient_id)
        return RecordedJudge.from_jsonl(a.labels, patient_id)
    if a.judge == "gemini":
        if _MODEL_JUDGE is None:  # one judge per run, so its traces cover every call
            try:
                _MODEL_JUDGE = make_judge("gemini", prompt_version=a.prompt,
                                          cache_dir=None if a.no_cache else DEFAULT_CACHE,
                                          call_log=calllog.CallLog())
            except ModelError as e:
                sys.exit(str(e))
        # One trace per patient screen, so the call log can group calls by screen
        _MODEL_JUDGE.client.trace_id, _MODEL_JUDGE.client.patient_id = calllog.new_id(), patient_id
        return _MODEL_JUDGE
    return MockJudge()


def _write_traces(out: Path, judge) -> None:
    """Every model call of the run, one JSON line each, in the call-log format (calllog.py)."""
    log = getattr(getattr(judge, "client", None), "call_log", None)
    if not log or not log.records:
        return
    _write(out / "model_calls.jsonl", "".join(json.dumps(r) + "\n" for r in log.records))
    problems = sum(1 for t in getattr(judge, "traces", []) if t.parse_problems)
    print(f"{calllog.summary_line(log.records)}; answers with parse problems {problems}")
    print(f"cost and time per patient: python -m trialsieve cost-report {out / 'model_calls.jsonl'}")


def cmd_screen(a: argparse.Namespace) -> None:
    note = Path(a.note_file).read_text() if a.note_file else a.note
    if not note:
        sys.exit("give --note or --note-file")
    trials = ctgov.fetch_trials(a.nct, cache_dir=a.cache)
    run = screen_patient(note, [trials[n] for n in sorted(trials)], _judge(a, a.patient_id),
                         Policy.likely(a.likely, check_recruiting=a.live))
    print(summary_line(run.screens))
    for s in run.screens:
        print(f"  {s.group.value:16} {s.nct_id}  {s.title[:70]}")
    if a.json:
        _write(a.json, json.dumps([s.to_dict() for s in run.screens], indent=1))
    if a.worksheet:
        _write(a.worksheet, render(a.patient_id, run.screens, run.screens[0].judge if run.screens else "-"))
    if a.judge == "gemini":
        _write_traces(Path(a.json).parent if a.json else Path("results/screen"), _MODEL_JUDGE)


def cmd_download(a: argparse.Namespace) -> None:
    out = trec.download(a.year, a.data_dir)
    checks = trec.check_files(a.year, out)
    print(out)
    for name, state in checks.items():
        print(f"  {name}: {state}")


def cmd_trec_rank(a: argparse.Namespace) -> None:
    """Rank every patient's judged candidates with keyword search and/or the app's embedding rankers.

    Uses no labels (qrels are never read), so it may run on the held-out 2022 patients.
    """
    from . import rankers

    trec_dir = Path(a.trec_dir or f"{a.data_dir}/trec_{a.year}")
    notes = trec.load_queries(trec_dir)
    candidates = trec.load_candidates(trec_dir)
    records = trec.load_trial_records(trec_dir)
    missing = sorted({n for ns in candidates.values() for n in ns} - set(records))
    if missing:
        sys.exit(f"{len(missing)} candidate trials have no TrialGPT 2.0 record, e.g. {missing[:3]}")
    out = Path(a.out_dir)
    if a.ranker in ("bm25", "both", "all"):
        ranking = {pid: rankers.bm25_ranking(notes[pid], [records[n] for n in ns]) for pid, ns in candidates.items()}
        rankers.write_ranking(out / f"trec{a.year}_bm25.csv", ranking)
        print(f"wrote {out / f'trec{a.year}_bm25.csv'}: {len(ranking)} patients")
    if a.ranker in ("mpnet", "both", "all"):  # the app's ranker, through its own class
        from app.ranker import MPNetRanker

        ranking = rankers.embedding_rankings(notes, candidates, records, progress=False, ranker_cls=MPNetRanker)
        rankers.write_ranking(out / f"trec{a.year}_{MPNetRanker.TAG}.csv", ranking)
        print(f"wrote {out / f'trec{a.year}_{MPNetRanker.TAG}.csv'}: {len(ranking)} patients")
    if a.ranker in ("embeddings", "all"):  # MiniLM, the app's ranker until Dec 3
        ranking = rankers.embedding_rankings(notes, candidates, records, progress=False)
        rankers.write_ranking(out / f"trec{a.year}_embeddings.csv", ranking)
        print(f"wrote {out / f'trec{a.year}_embeddings.csv'}: {len(ranking)} patients")


def _trial_for(nct: str, snap: dict, api: dict, records: dict | None = None):
    """The 2021 text the TREC experts judged, with today's age and sex fields (trec.trial_for)."""
    try:
        return trec.trial_for(nct, snap, api, records)
    except KeyError as e:
        raise SystemExit(str(e.args[0])) from None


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
    if a.ranking:
        # The product's path: the ranker's top K trials per patient (e.g. Nazgul's
        # data/shared/embedding_top20_2021.csv), not every judged trial.
        per_patient = {pid: ids[:a.top] for pid, ids in trec.load_ranking(a.ranking).items()}
    else:
        data = json.loads((Path(a.trec_dir) / "retrieved_trials.json").read_text())
        per_patient = {inst["patient_id"]: [t["NCTID"] for lab in ("2", "1", "0") for t in inst.get(lab, [])]
                       for inst in data}
    if a.patients == "all":
        wanted = [pid for pid in notes if pid in per_patient]
    else:
        wanted = a.patients.split(",")
    if a.max_patients:
        wanted = wanted[:a.max_patients]
    missing = [pid for pid in wanted if pid not in per_patient]
    if missing:
        sys.exit(f"no trials for {', '.join(missing)}")
    per_patient = {pid: per_patient[pid] for pid in wanted}
    api = _structured(a.trec_dir, a.cache, {n for ids in per_patient.values() for n in ids})
    cache = SplitCache()
    out = Path(a.out)
    pairs = []
    summary = {}
    for pid in wanted:
        trials = [_trial_for(n, snap, api) for n in per_patient[pid]]
        run = screen_patient(notes[pid], trials, _judge(a, pid), Policy.likely(a.likely), cache)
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
                        "model_calls": run.model_calls, "quote_failures": len(run.quote_failures),
                        "verdict_problems": len(run.verdict_problems)}
        print(pid, summary[pid])
    m = screening_metrics(pairs, n_boot=a.boot)
    m["per_patient"] = summary
    m["run"] = {"judge": a.judge, "prompt": a.prompt if a.judge == "gemini" else None,
                "ranking": a.ranking, "top": a.top if a.ranking else None, "patients": len(wanted),
                "likely": a.likely}
    _write(out / "screen_metrics.json", json.dumps(m, indent=1))
    r = m["rates"]
    for name in ("missed_eligible", "excluded_shown_likely", "excluded_caught", "code_dropped_eligible"):
        x = r[name]
        rate = f"{x['rate']:.2%}" if x["rate"] is not None else "n/a"
        print(f"{name}: {x['count']}/{x['of']} = {rate}  95% CI {x.get('ci95')}")
    if a.judge == "gemini":
        _write_traces(out, _MODEL_JUDGE)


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
        f"Fastest: `python -m trialsieve label --sheet {out}` and open http://127.0.0.1:8010 (keys 1-4, select",
        "words in the note to quote them; every label is saved to the CSV as you go). Or open",
        f"`{out.name}` in any spreadsheet. For every row, read the patient note below and fill:",
        "",
        "- `label`: met, not_met, unknown or not_applicable (definitions and examples: `labels/README.md`).",
        "  For an exclusion rule, met means the exclusion applies (the patient is out). Unknown only when",
        "  nothing in the note bears on the rule, even by clear implication: a stated negative (\"no other",
        "  medical history\"), a number or normal result, a history or medication list, a date, or the",
        "  patient's plan answers a rule.",
        "- `quote`: the exact words from the note you relied on (needed for met and not_met).",
        "- `comment`: anything odd, such as a rule that was split badly.",
        "",
        "The sheet leaves out the experts' verdict for each pair on purpose, so it cannot sway the labels.",
        "",
        "# Patient notes",
        "",
    ]
    seen = set()
    titles: dict[str, str] = {}
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["patient_id", "nct_id", "rule_id", "kind", "context", "rule", "label", "quote", "comment"])
        for pair in a.pairs:
            pid, nct = pair.split(":")
            t = _trial_for(nct, snap, api)
            titles[nct] = " ".join((t.title or "").split())
            for r, _ in run_hard_rules(notes[pid], t):
                w.writerow([pid, nct, r.id, r.kind.value, "", r.text, "", "", "code rule"])
            for r in split_trial(t).rules:
                w.writerow([pid, nct, r.id, r.kind.value, r.context or "", r.text, "", "", ""])
            if pid not in seen:
                seen.add(pid)
                notes_md += [f"## {pid}", "", notes[pid].strip(), ""]
    notes_md += ["# Trials", ""] + [f"- {n}: {t}" for n, t in titles.items()] + [""]
    (out.with_suffix(".notes.md")).write_text("\n".join(notes_md))
    print(f"wrote {out} and {out.with_suffix('.notes.md')}")


def cmd_set_key(a: argparse.Namespace) -> None:
    """Save a Gemini API key from the clipboard (or stdin) to .env, then check it. Never prints it."""
    import os
    import subprocess

    from .gemini import REPO_ROOT

    raw = sys.stdin.read() if a.stdin else subprocess.run(["pbpaste"], capture_output=True, text=True).stdout
    key = raw.strip()
    if not key or any(c.isspace() for c in key) or not 20 <= len(key) <= 200:
        sys.exit("The clipboard does not hold an API key. Copy it from https://aistudio.google.com/apikey first.")
    env = REPO_ROOT / ".env"
    lines = [x for x in env.read_text().splitlines() if not x.startswith("GEMINI_API_KEY=")] if env.exists() else []
    env.write_text("\n".join(lines + [f"GEMINI_API_KEY={key}"]) + "\n")
    os.chmod(env, 0o600)
    os.environ["GEMINI_API_KEY"] = key
    print(f"Saved to {env} (git ignores it). Checking the key...")
    try:
        models = GeminiClient(cache_dir=None).list_models()
    except ModelError as e:
        sys.exit(f"The key did not work: {e}")
    lite = sorted(m for m in models if "flash-lite" in m)
    print(f"Key works. {len(models)} models; Flash-Lite ones: {', '.join(lite) or 'none'}")


def cmd_check_model(a: argparse.Namespace) -> None:
    """One real call on a four-rule example, to see the model, the verdicts, tokens and time."""
    from .quotes import enforce_quotes
    from .trial import Trial

    try:
        judge = make_judge("gemini", cache_dir=None, **({"model": a.model} if a.model else {}))
    except ModelError as e:
        sys.exit(str(e))
    trial = Trial("NCT-CHECK", "Setup check", ["Breast cancer"], criteria_text=(
        "Inclusion Criteria:\n\n* Histologically confirmed HER2-positive breast cancer\n"
        "* ECOG performance status 0 or 1\n\nExclusion Criteria:\n\n* Pregnant or breastfeeding\n"
        "* Prior treatment with trastuzumab\n"))
    note = ("A 58-year-old woman with HER2-positive metastatic breast cancer, confirmed on biopsy. "
            "ECOG 1. She has never received trastuzumab.")
    rules = split_trial(trial).rules
    verdicts, _ = enforce_quotes(judge.judge(note, trial, rules), note)
    for r, v in zip(rules, verdicts):
        print(f"{r.id:6} {r.kind.value:9} {v.label.value:14} {r.text}\n{'':31}quote: {v.quote!r}  ok: {v.quote_ok}")
    t = judge.traces[-1]
    print(f"model {judge.model}: {t.seconds:.1f}s, tokens in {t.input_tokens}, out {t.output_tokens}, "
          f"thinking {t.thinking_tokens}; problems: {t.parse_problems or 'none'}; error: {t.error or 'none'}")
    if t.error:
        sys.exit(1)


def cmd_agree(a: argparse.Namespace) -> None:
    """Score a judge against filled label sheets or physicians' labels: rule by rule, plus where they disagree."""
    import csv

    from .metrics import rule_agreement
    from .quotes import enforce_quotes
    from .schema import Label

    if a.source == "trialgpt":
        from . import physician_agreement

        if a.labels:
            sys.exit("--source trialgpt uses TrialGPT's physician labels; leave out --labels")
        a.out = a.out if a.out != "results/agree" else "results/agree_trialgpt"
        try:
            physician_agreement.run(a)
        except ModelError as e:
            sys.exit(str(e))
        return
    if not a.labels:
        sys.exit("--labels FILE ... is needed (or --source trialgpt)")
    gold: dict[tuple[str, str, str], Label] = {}
    sheet_rows: dict[tuple[str, str, str], dict] = {}
    pairs: list[tuple[str, str]] = []
    for path in a.labels:
        with open(path, newline="") as f:
            for d in csv.DictReader(f):
                key = (d["patient_id"], d["nct_id"], d["rule_id"])
                if (d["patient_id"], d["nct_id"]) not in pairs:
                    pairs.append((d["patient_id"], d["nct_id"]))
                label = (d.get("label") or "").strip().lower().replace(" ", "_")
                if label:
                    gold[key] = Label(label)
                    sheet_rows[key] = d
    pairs = [p for p in pairs if any(k[:2] == p for k in gold)]
    if not pairs:
        sys.exit("No labels yet: fill a sheet first (python -m trialsieve label --sheet ...).")
    notes = trec.load_queries(a.trec_dir)
    snap = trec.load_snapshot_trials(a.trec_dir)
    api = ctgov.fetch_trials({n for _, n in pairs}, cache_dir=a.cache)
    pred: dict[tuple[str, str, str], Label] = {}
    pred_rows: dict[tuple[str, str, str], tuple] = {}
    changed_rules = []
    for pid, nct in pairs:
        t = _trial_for(nct, snap, api)
        note = notes[pid]
        code = run_hard_rules(note, t)
        rules = split_trial(t).rules
        for r in rules:  # the sheet must describe the same rules the judge sees
            row = sheet_rows.get((pid, nct, r.id))
            if row is not None and row["rule"].strip() != r.text.strip():
                changed_rules.append(f"{pid} {nct} {r.id}")
        judge = _judge(a, pid)
        verdicts = judge.judge(note, t, rules) if rules else []
        checked, _ = enforce_quotes([v for _, v in code] + verdicts, note)
        for r, v in zip([r for r, _ in code] + rules, checked):
            pred[(pid, nct, r.id)] = v.label
            pred_rows[(pid, nct, r.id)] = (r, v)
    keys = [k for k in gold if k in pred]
    model_keys = [k for k in keys if not k[2].startswith("code-")]
    report = {
        "pairs": len(pairs), "labeled_rules": len(gold), "judge": a.judge,
        "model_rules": rule_agreement({k: pred[k] for k in model_keys}, {k: gold[k] for k in model_keys}),
        "code_rules": rule_agreement({k: pred[k] for k in keys if k[2].startswith("code-")},
                                     {k: gold[k] for k in keys if k[2].startswith("code-")}),
        "sheet_rules_that_no_longer_match_the_splitter": changed_rules,
    }
    out = Path(a.out)
    _write(out / "agreement.json", json.dumps(report, indent=1, default=str))
    with open(out / "disagreements.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["patient_id", "nct_id", "rule_id", "kind", "rule", "human", "model", "model_quote",
                    "human_quote", "model_reason"])
        for k in keys:
            if pred[k] != gold[k]:
                r, v = pred_rows[k]
                w.writerow([*k, r.kind.value, r.text, gold[k].value, pred[k].value, v.quote or "",
                            sheet_rows[k].get("quote", ""), v.reason])
    m = report["model_rules"]
    print(f"{report['labeled_rules']} labeled rules on {len(pairs)} pairs; judge {a.judge}")
    if m.get("n"):
        print(f"model rules: agreement {m['accuracy']:.1%} on {m['n']}; true unknowns kept unknown: "
              f"{m['unknown_kept'] if m['unknown_kept'] is None else format(m['unknown_kept'], '.1%')}")
    if changed_rules:
        print(f"warning: {len(changed_rules)} sheet rules differ from today's split; regenerate those sheets")
    print(f"wrote {out / 'agreement.json'} and {out / 'disagreements.csv'}")
    if a.judge == "gemini":
        _write_traces(out, _MODEL_JUDGE)


def cmd_cost_report(a: argparse.Namespace) -> None:
    from .cost_report import report

    try:
        text, data = report(a.logs, show_screens=a.screens)
    except FileNotFoundError as e:
        sys.exit(str(e))
    print(text, end="")
    if a.json:
        _write(a.json, json.dumps(data, indent=1))


def cmd_evaluate(a: argparse.Namespace) -> None:
    """Score the whole pipeline on TREC dev or (once) test; see trialsieve/evaluate.py."""
    from . import evaluate
    from .batch import BatchError
    from .heldout import HeldOutRefused

    try:
        evaluate.run(a)
    except (evaluate.EvalError, BatchError, HeldOutRefused, trec.HeldOutError, ModelError) as e:
        sys.exit(str(e))


def cmd_missing_fact(a: argparse.Namespace) -> None:
    """Delete the sentence that proves a met rule, judge that rule again: is it unknown? (missing_fact.py)"""
    from . import missing_fact

    try:
        missing_fact.run(a)
    except (ModelError, RuntimeError) as e:
        sys.exit(str(e))


def cmd_label(a: argparse.Namespace) -> None:
    from .label_tool import serve

    if a.out and not a.relabel:
        sys.exit("--out goes with --relabel")
    serve(a.sheet, port=a.port, relabel=a.relabel, out=a.out)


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
    s.add_argument("--judge", choices=["mock", "recorded", "gemini"], default="mock")
    s.add_argument("--labels", help="JSON lines of saved verdicts for --judge recorded")
    s.add_argument("--prompt", default=DEFAULT_PROMPT, help="prompt version in trialsieve/prompts")
    s.add_argument("--no-cache", action="store_true", help="always call the model, even for a seen prompt")
    s.add_argument("--json")
    s.add_argument("--worksheet")
    s.add_argument("--likely", choices=sorted(LIKELY_SETTINGS), default="strict",
                   help='how strict "likely eligible" is (default strict: every inclusion rule met)')
    s.set_defaults(fn=cmd_screen)

    s = sub.add_parser("trec-download", help="download TrialGPT's TREC files (2021 dev, 2022 held-out test)")
    s.add_argument("--year", type=int, choices=[2021, 2022], default=2021)
    s.add_argument("--data-dir", default="data")
    s.set_defaults(fn=cmd_download)

    s = sub.add_parser("trec-rank", help="rank every judged candidate per patient (keyword search, embeddings); no labels")
    s.add_argument("--year", type=int, choices=[2021, 2022], default=2021)
    s.add_argument("--ranker", choices=["bm25", "mpnet", "embeddings", "both", "all"], default="both",
                   help="both (default): keyword search and the app's ranker (mpnet), the two files evaluate "
                        "reads; embeddings: MiniLM, the app's ranker until Dec 3; all: the three")
    s.add_argument("--data-dir", default="data")
    s.add_argument("--trec-dir", help="default: <data-dir>/trec_<year>")
    s.add_argument("--out-dir", default="data/shared/rankings")
    s.set_defaults(fn=cmd_trec_rank)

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
    s.add_argument("--patients", default="trec-20211,trec-202161", help='comma-separated IDs, or "all"')
    s.add_argument("--max-patients", type=int, help="only the first N of --patients")
    s.add_argument("--ranking", help="CSV with patient_id,trial_id,rank: screen each patient's top --top trials")
    s.add_argument("--top", type=int, default=20)
    s.add_argument("--judge", choices=["mock", "recorded", "gemini"], default="mock")
    s.add_argument("--prompt", default=DEFAULT_PROMPT, help="prompt version in trialsieve/prompts")
    s.add_argument("--no-cache", action="store_true", help="always call the model, even for a seen prompt")
    s.add_argument("--labels")
    s.add_argument("--boot", type=int, default=1000)
    s.add_argument("--out", default="results/screen")
    s.add_argument("--full-json", help="folder for the full JSON of every trial screen (large)")
    s.add_argument("--likely", choices=sorted(LIKELY_SETTINGS), default="strict",
                   help='how strict "likely eligible" is (default strict: every inclusion rule met)')
    s.set_defaults(fn=cmd_trec_screen)

    s = sub.add_parser("evaluate", help="score the pipeline on TREC: ranking, three groups, missed patients, cost",
                       description="Runs hard rules, the ranker's top K, the judge and the three groups on TREC "
                                   "patients and scores them against the experts' labels, with 95%% intervals "
                                   "by patient. --split test is the held-out set: it runs once.")
    s.add_argument("--split", choices=["dev", "test"], required=True,
                   help="dev: TREC 2021, 75 patients. test: TREC 2022, 50 patients, held out")
    s.add_argument("--judge", choices=["mock", "gemini"], default="mock")
    s.add_argument("--prompt", default=DEFAULT_PROMPT, help="prompt version in trialsieve/prompts (gemini)")
    s.add_argument("--top", type=int, default=20,
                   help="trials per patient that go to the judge (default 20; the app judges 15 by default)")
    s.add_argument("--order", choices=["rules-first", "rank-first"], default="rules-first",
                   help="rules-first (as the app): hard rules drop trials before ranking; "
                        "rank-first: as app/pipeline.py did until Dec 2")
    s.add_argument("--rank-cutoff", type=int, default=100, help="the funnel's ranking stage: top N after ranking")
    s.add_argument("--patients", default="all", help='comma-separated IDs, or "all" (in the TREC order)')
    s.add_argument("--max-patients", type=int, help="only the first N of --patients")
    s.add_argument("--ranking", help="ranker CSV (default data/shared/rankings/trec<year>_mpnet.csv, the app's ranker)")
    s.add_argument("--keyword-ranking", help="baseline CSV (default data/shared/rankings/trec<year>_bm25.csv)")
    s.add_argument("--trec-dir", help="default data/trec_<year>")
    s.add_argument("--cache", default="data/ctgov_cache")
    s.add_argument("--offline", action="store_true", help="never call ClinicalTrials.gov; use the cache and TrialGPT 2.0")
    s.add_argument("--cache-only", action="store_true",
                   help="gemini: answer only from data/model_cache and never call the API (free; no key needed)")
    s.add_argument("--max-usd", type=float, help="gemini: stop calling the model once this run has spent this "
                                                  "much; with --batch, no batch is sent whose estimate would pass it")
    s.add_argument("--no-cache", action="store_true", help="gemini: always call the model, even for a seen prompt")
    s.add_argument("--batch", action="store_true",
                   help="gemini: make every model call missing from the cache in Gemini Batch Mode (half price; "
                        "usually minutes, Google's target is 24 hours), then score from the cache with no standard "
                        "call. "
                        "Without --max-usd it only prints the estimate. Run the same command again to pick up a "
                        "job already sent (state in data/batch_jobs/)")
    s.add_argument("--standard-fallback", action="store_true",
                   help="with --batch: make requests the batch could not answer (after one retry) as standard "
                        "calls, within --max-usd")
    s.add_argument("--boot", type=int, default=1000, help="bootstrap resamples for the 95%% intervals")
    s.add_argument("--out", help="results folder (default results/evals/<split>_<judge>_<order>_top<K>)")
    s.add_argument("--held-out-reason", help="--split test only: why the held-out set runs now (recorded)")
    s.add_argument("--rerun-reason", help="--split test only: why it runs again after a recorded run (recorded)")
    s.set_defaults(fn=cmd_evaluate)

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

    s = sub.add_parser("set-key", help="save a Gemini API key from the clipboard to .env and check it")
    s.add_argument("--stdin", action="store_true", help="read the key from stdin instead of the clipboard")
    s.set_defaults(fn=cmd_set_key)

    s = sub.add_parser("check-model", help="one real model call on a four-rule example")
    s.add_argument("--model", help="model ID (default: TRIALSIEVE_MODEL or the built-in default)")
    s.set_defaults(fn=cmd_check_model)

    s = sub.add_parser("agree", help="score a judge rule by rule: against our label sheets or physicians' labels")
    s.add_argument("--source", choices=["labels", "trialgpt"], default="labels",
                   help="labels: our filled sheets (--labels); trialgpt: TrialGPT's physician annotations")
    s.add_argument("--labels", nargs="+", help="filled label sheets (CSV), for --source labels; a later sheet's "
                                               "label replaces an earlier one's for the same rule (a _relabel "
                                               "sheet after its first sheet)")
    s.add_argument("--annotations", default="data/shared/trialgpt_criterion_annotations.jsonl",
                   help="--source trialgpt: the rows (downloaded from Hugging Face if missing)")
    s.add_argument("--max-pairs", type=int, help="--source trialgpt: only the first N patient-trial pairs")
    s.add_argument("--judge", choices=["mock", "gemini"], default="gemini")
    s.add_argument("--prompt", default=DEFAULT_PROMPT)
    s.add_argument("--no-cache", action="store_true")
    s.add_argument("--cache-only", action="store_true", help="--source trialgpt: model cache only, no API call")
    s.add_argument("--max-usd", type=float, help="--source trialgpt: stop calling the model at this spend")
    s.add_argument("--boot", type=int, default=1000)
    s.add_argument("--trec-dir", default="data/trec_2021")
    s.add_argument("--cache", default="data/ctgov_cache")
    s.add_argument("--out", default="results/agree")
    s.set_defaults(fn=cmd_agree)

    s = sub.add_parser("cost-report", help="cost, time, cache hits and errors per patient screen, from call logs")
    s.add_argument("logs", nargs="*", help="model_calls.jsonl files or folders of them (default: logs/model_calls.jsonl)")
    s.add_argument("--screens", action="store_true", help="also list every screen")
    s.add_argument("--json", help="also write the numbers to this JSON file")
    s.set_defaults(fn=cmd_cost_report)

    s = sub.add_parser("missing-fact", help="20 dev cases with one fact deleted: does the judge say unknown?")
    s.add_argument("--build", action="store_true",
                   help="(re)make the cases from the judge's cached dev answers (no model call)")
    s.add_argument("--cases", default="data/shared/missing_fact_cases.jsonl")
    s.add_argument("--judge", choices=["mock", "gemini"], default="gemini")
    s.add_argument("--prompt", default=DEFAULT_PROMPT)
    s.add_argument("--cache-only", action="store_true", help="model cache only, no API call")
    s.add_argument("--max-usd", type=float, help="stop calling the model at this spend")
    s.add_argument("--boot", type=int, default=1000)
    s.add_argument("--out", default="results/missing_fact")
    s.set_defaults(fn=cmd_missing_fact)

    s = sub.add_parser("label", help="hand-label a sheet in the browser (saves to the CSV as you go)")
    s.add_argument("--sheet", required=True, help="e.g. labels/jules_10_pairs.csv")
    s.add_argument("--port", type=int, default=8010)
    s.add_argument("--relabel", action="store_true",
                   help="label again only the rules marked unknown, with the narrow definitions; saves to "
                        "<sheet>_relabel.csv (old label in its own column) and never changes the sheet")
    s.add_argument("--out", help="--relabel: where to save (default labels/<name>_relabel.csv)")
    s.set_defaults(fn=cmd_label)

    a = p.parse_args(argv)
    a.argv = list(sys.argv[1:] if argv is None else argv)
    try:
        a.fn(a)
    except trec.HeldOutError as e:  # any command pointed at the held-out labels
        sys.exit(str(e))


if __name__ == "__main__":
    main()
