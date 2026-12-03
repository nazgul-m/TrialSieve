"""Rule-level agreement with physicians: `python -m trialsieve agree --source trialgpt`.

TrialGPT released physicians' criterion-level labels (Hugging Face dataset
ncbi/TrialGPT-Criterion-Annotations, 1,015 rows, public domain from NCBI; cite Jin et
al., "Matching Patients to Clinical Trials with Large Language Models"). Every row is
one eligibility criterion of one trial, read against one patient note, with the
physicians' label and GPT-4's label. All rows come from the SIGIR cohort (53 patients,
105 patient-trial pairs): none is a TREC 2022 test patient (checked by ID and by note
text), so all of them are development data.

We judge exactly their criterion text against their patient note: one call per
patient-trial pair with that pair's criteria as the rules, as the app judges a trial.
The trial's text block in the prompt is their criteria too, inclusion then exclusion.
The note is used as released (TrialGPT numbered its sentences). The quote check runs as
in the app, so a met or not met without a word-for-word quote becomes unknown.

Labels map to ours by the kind of criterion:
- inclusion: included -> met, not included -> not met;
- exclusion: excluded -> met (the exclusion applies: the patient is out),
  not excluded -> not met;
- not enough information -> unknown;
- not applicable: kept as its own label for the strict score, the one TrialGPT
  reports (GPT-4 87.3%, physicians 88.7% to 90.0%). For the three-label score it
  counts as "does not stand in the way", as in screen.py: met for an inclusion
  criterion, not met for an exclusion criterion. Both sides are mapped the same way.
"""
from __future__ import annotations

import csv
import json
import time
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .metrics import rate_with_ci
from .quotes import enforce_quotes
from .schema import Effect, Kind, Label, Rule, effect
from .trial import Trial
from .trec import HELD_OUT_PREFIX

DATASET = "ncbi/TrialGPT-Criterion-Annotations"
DATASET_REVISION = "1cfcafde94a1560a33b4addc1638664fe28fc059"  # main on Dec 2, 2026
ROWS_API = "https://datasets-server.huggingface.co/rows"
DEFAULT_PATH = Path("data/shared/trialgpt_criterion_annotations.jsonl")
TRIALGPT_REPORTED = {"gpt4_strict": 0.873, "physicians_strict": [0.887, 0.900], "target": 0.90}

_MAP = {
    "included": Label.MET, "not included": Label.NOT_MET,
    "excluded": Label.MET, "not excluded": Label.NOT_MET,
    "not enough information": Label.UNKNOWN, "not applicable": Label.NOT_APPLICABLE,
}
_ALLOWED = {
    Kind.INCLUSION: {"included", "not included", "not enough information", "not applicable"},
    Kind.EXCLUSION: {"excluded", "not excluded", "not enough information", "not applicable"},
}


def map_label(kind: Kind, label: str) -> Label:
    """A TrialGPT label as ours. Raises on a label that does not fit the kind of criterion."""
    word = (label or "").strip().lower()
    if word not in _ALLOWED[kind]:
        raise ValueError(f"{label!r} is not a TrialGPT label for an {kind.value} criterion")
    return _MAP[word]


def fold(kind: Kind, label: Label) -> Label:
    """Three labels: not applicable does not stand in the way of the patient."""
    if label == Label.NOT_APPLICABLE:
        return Label.MET if kind == Kind.INCLUSION else Label.NOT_MET
    return label


def download(dest: Path = DEFAULT_PATH, page: int = 100) -> Path:
    """All rows through the datasets-server JSON API (no new packages), one JSON per line."""
    rows: list[dict] = []
    total = None
    while total is None or len(rows) < total:
        q = urllib.parse.urlencode({"dataset": DATASET, "config": "default", "split": "train",
                                    "offset": len(rows), "length": page})
        req = urllib.request.Request(f"{ROWS_API}?{q}", headers={"User-Agent": "trialsieve-class-project"})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read())
        total = data["num_rows_total"]
        got = [x["row"] for x in data["rows"]]
        if not got:
            break
        rows += got
        time.sleep(0.5)
    rows.sort(key=lambda r: int(r["annotation_id"]))
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))
    return dest


def load(path: Path = DEFAULT_PATH) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def build_pairs(rows: list[dict]) -> tuple[list[dict], dict]:
    """Group judgeable dev rows by patient-trial pair. Returns (pairs, what was set aside)."""
    held_out = [r for r in rows if str(r["patient_id"]).startswith(HELD_OUT_PREFIX)]
    no_text = [r for r in rows if not (r.get("criterion_text") or "").strip()
               and not str(r["patient_id"]).startswith(HELD_OUT_PREFIX)]
    aside_ids = {r["annotation_id"] for r in held_out + no_text}
    usable = [r for r in rows if r["annotation_id"] not in aside_ids]
    grouped: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in sorted(usable, key=lambda r: int(r["annotation_id"])):
        grouped[(r["patient_id"], r["trial_id"])].append(r)
    pairs = []
    for (pid, nct), items in grouped.items():
        rules, gold, counts = [], {}, Counter()
        for r in items:
            kind = Kind(r["criterion_type"].strip().lower())
            counts[kind] += 1
            rid = f"{'inc' if kind == Kind.INCLUSION else 'exc'}-{counts[kind]}"
            rules.append(Rule(rid, kind, r["criterion_text"].strip()))
            gold[rid] = r
        inc = [x.text for x in rules if x.kind == Kind.INCLUSION]
        exc = [x.text for x in rules if x.kind == Kind.EXCLUSION]
        trial = Trial(nct, items[0].get("trial_title") or nct, [], inclusion_text="\n".join(inc),
                      exclusion_text="\n".join(exc), source="trialgpt-annotations")
        pairs.append({"patient_id": pid, "nct_id": nct, "note": items[0]["note"], "trial": trial,
                      "rules": rules, "rows": gold})
    aside = {"held_out_rows": len(held_out), "held_out_patients": sorted({r["patient_id"] for r in held_out}),
             "rows_without_criterion_text": [r["annotation_id"] for r in no_text]}
    return pairs, aside


def judge_pairs(pairs: list[dict], judge, workers: int = 4) -> list[dict]:
    """One judge call per pair; returns one scored row per criterion."""
    def one(p):
        verdicts = judge.judge(p["note"], p["trial"], p["rules"])
        checked, failures = enforce_quotes(verdicts, p["note"])
        out = []
        for rule, raw, v in zip(p["rules"], verdicts, checked):
            g = p["rows"][rule.id]
            out.append({
                "annotation_id": int(g["annotation_id"]), "patient_id": p["patient_id"], "nct_id": p["nct_id"],
                "rule_id": rule.id, "kind": rule.kind.value, "criterion": rule.text,
                "physician": map_label(rule.kind, g["expert_eligibility"]).value,
                "gpt4": map_label(rule.kind, g["gpt4_eligibility"]).value,
                "judge_raw": raw.label.value, "judge": v.label.value, "quote": v.quote or "",
                "quote_ok": v.quote_ok, "reason": v.reason,
            })
        return out

    with ThreadPoolExecutor(max_workers=workers) as pool:
        return [row for rows in pool.map(one, pairs) for row in rows]


def score(rows: list[dict], boot: int = 1000) -> dict:
    def agree(r, pred_key, strict):
        kind = Kind(r["kind"])
        gold, pred = Label(r["physician"]), Label(r[pred_key])
        if not strict:
            gold, pred = fold(kind, gold), fold(kind, pred)
        return gold == pred

    out: dict = {"criteria": len(rows), "patients": len({r["patient_id"] for r in rows}),
                 "pairs": len({(r["patient_id"], r["nct_id"]) for r in rows})}
    for name, key in (("judge", "judge"), ("judge_before_quote_check", "judge_raw"), ("gpt4_trialgpt", "gpt4")):
        out[name] = {
            "three_labels": rate_with_ci([(r["patient_id"], agree(r, key, False)) for r in rows], boot),
            "strict_four_labels": rate_with_ci([(r["patient_id"], agree(r, key, True)) for r in rows], boot),
        }
    by_kind = {}
    for kind in ("inclusion", "exclusion"):
        sub = [r for r in rows if r["kind"] == kind]
        by_kind[kind] = rate_with_ci([(r["patient_id"], agree(r, "judge", False)) for r in sub], boot)
    out["judge_by_kind_three_labels"] = by_kind

    def fails(r, key):
        return effect(Kind(r["kind"]), Label(r[key])) == Effect.FAILS

    out["judge_rules_out_where_physicians_do_not"] = rate_with_ci(
        [(r["patient_id"], fails(r, "judge")) for r in rows if not fails(r, "physician")], boot)
    out["physicians_rule_out_judge_does_not"] = rate_with_ci(
        [(r["patient_id"], not fails(r, "judge")) for r in rows if fails(r, "physician")], boot)
    out["unknown_kept_unknown"] = rate_with_ci(
        [(r["patient_id"], r["judge"] == "unknown") for r in rows if r["physician"] == "unknown"], boot)
    out["exclusion_physicians_pass_judge_unknown"] = {
        "count": sum(1 for r in rows if r["kind"] == "exclusion" and r["judge"] == "unknown"
                     and fold(Kind.EXCLUSION, Label(r["physician"])) == Label.NOT_MET),
        "of_them_quote_check": sum(1 for r in rows if r["kind"] == "exclusion" and r["judge"] == "unknown"
                                   and r["judge_raw"] == "not_met"
                                   and fold(Kind.EXCLUSION, Label(r["physician"])) == Label.NOT_MET),
    }
    labels3 = ["met", "not_met", "unknown"]
    conf = {g: {p: 0 for p in labels3} for g in labels3}
    conf4 = defaultdict(Counter)
    for r in rows:
        kind = Kind(r["kind"])
        g, p = fold(kind, Label(r["physician"])).value, fold(kind, Label(r["judge"])).value
        conf[g][p] += 1
        conf4[f"{r['kind']} {r['physician']}"][r["judge"]] += 1
    out["confusion_physician_rows_judge_columns"] = conf
    out["confusion_strict_by_kind"] = {k: dict(v) for k, v in sorted(conf4.items())}
    out["physician_labels"] = dict(Counter(f"{r['kind']} {r['physician']}" for r in rows))
    out["trialgpt_reported"] = TRIALGPT_REPORTED
    return out


def run(a) -> dict:
    """The `agree --source trialgpt` command."""
    import shlex

    from . import heldout
    from .costs import make_metered_judge, trace_cost
    from .judge import MockJudge

    path = Path(a.annotations)
    if not path.exists():
        print(f"downloading {DATASET} rows to {path} ...")
        download(path)
    rows = load(path)
    pairs, aside = build_pairs(rows)
    if a.max_pairs:
        pairs = pairs[:a.max_pairs]
    metered = None
    if a.judge == "gemini":
        judge, metered = make_metered_judge(a.prompt, cache_only=a.cache_only, max_usd=a.max_usd, no_cache=a.no_cache)
    else:
        judge = MockJudge()
    started = time.perf_counter()
    scored = judge_pairs(pairs, judge)
    seconds = time.perf_counter() - started
    traces = getattr(judge, "traces", [])
    result = {
        "run": {"command": "python -m trialsieve " + " ".join(shlex.quote(x) for x in a.argv),
                "time_et": heldout.now_et(), **heldout.git_state(), "judge": a.judge,
                "prompt": a.prompt if a.judge == "gemini" else None, "dataset": DATASET,
                "dataset_revision": DATASET_REVISION, "annotations_file": str(path), "rows_in_file": len(rows),
                "set_aside": aside, "bootstrap_resamples": a.boot,
                "complete": not any(t.error for t in traces)},
        **score(scored, a.boot),
        "calls": {"model_calls": len(traces), "cache_hits": sum(1 for t in traces if t.cached),
                  "failed_calls": sum(1 for t in traces if t.error),
                  "spent_usd": round(sum(trace_cost(t)[1] for t in traces), 4),
                  "list_price_usd": round(sum(trace_cost(t)[0] for t in traces), 4),
                  "seconds": round(seconds, 1), "budget": metered.summary() if metered else None},
    }
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "command.txt").write_text(f"{result['run']['command']}\n# commit {result['run']['commit']}, "
                                     f"{result['run']['time_et']}\n")
    (out / "agreement.json").write_text(json.dumps(result, indent=1) + "\n")
    with open(out / "criteria.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(scored[0]) if scored else ["annotation_id"])
        w.writeheader()
        w.writerows(sorted(scored, key=lambda r: r["annotation_id"]))
    if traces:
        with open(out / "model_calls.jsonl", "w") as f:
            for t in traces:
                price, spent = trace_cost(t)
                f.write(json.dumps({**t.to_dict(), "list_price_usd": round(price, 6), "spent_usd": round(spent, 6)})
                        + "\n")
    (out / "summary.md").write_text(summary_markdown(result))
    print(summary_markdown(result))
    print(f"wrote {out}/")
    return result


def _pct(x: dict) -> str:
    if not x or x.get("rate") is None:
        return "n/a | n/a"
    lo, hi = x["ci95"]
    return f"{x['count']}/{x['of']} = {x['rate']:.1%} | {lo:.1%} to {hi:.1%}"


def summary_markdown(r: dict) -> str:
    run, calls = r["run"], r["calls"]
    lines = [
        f"# Rule-level agreement with physicians (TrialGPT's criterion annotations), judge {run['judge']}"
        f"{' ' + run['prompt'] if run['prompt'] else ''}",
        "",
        f"`{run['command']}`",
        "",
        f"Commit {run['commit'][:10]}, {run['time_et']}. {r['criteria']} criteria, {r['pairs']} patient-trial "
        f"pairs, {r['patients']} patients (SIGIR cohort). 95% intervals: {run['bootstrap_resamples']} bootstrap "
        "resamples of patients." + ("" if run["complete"] else
                                    f" **Incomplete: {calls['failed_calls']} calls failed; their criteria count as unknown.**"),
        "",
        "| Who | Three labels (met / not met / unknown) | 95% CI | Strict, four labels | 95% CI |",
        "|---|---|---|---|---|",
    ]
    for name, who in (("judge", "Our judge (final, after the quote check)"),
                      ("judge_before_quote_check", "Our judge before the quote check"),
                      ("gpt4_trialgpt", "GPT-4 in TrialGPT (same rows, from the dataset)")):
        lines.append(f"| {who} | {_pct(r[name]['three_labels'])} | {_pct(r[name]['strict_four_labels'])} |")
    lines += [
        "",
        "TrialGPT reported 87.3% (GPT-4) and 88.7% to 90.0% (physicians) on the strict labels; our target is 90%.",
        "",
        "Confusion, three labels (rows: physicians; columns: our judge):",
        "",
        "| Physicians \\ judge | met | not met | unknown |",
        "|---|---|---|---|",
    ]
    conf = r["confusion_physician_rows_judge_columns"]
    for g in ("met", "not_met", "unknown"):
        lines.append(f"| {g.replace('_', ' ')} | {conf[g]['met']} | {conf[g]['not_met']} | {conf[g]['unknown']} |")
    bk = r["judge_by_kind_three_labels"]
    gap = r["exclusion_physicians_pass_judge_unknown"]
    lines += ["", f"By kind (three labels): inclusion {_pct(bk['inclusion']).split(' | ')[0]}, "
                  f"exclusion {_pct(bk['exclusion']).split(' | ')[0]}.",
              "",
              "| What it means for the patient | Criteria | 95% CI |",
              "|---|---|---|",
              f"| Our judge rules the patient out where physicians do not | "
              f"{_pct(r['judge_rules_out_where_physicians_do_not'])} |",
              f"| Physicians rule the patient out, our judge does not | {_pct(r['physicians_rule_out_judge_does_not'])} |",
              f"| Physicians say unknown, our judge says unknown | {_pct(r['unknown_kept_unknown'])} |",
              "",
              f"Exclusion criteria the physicians call not excluded (or not applicable) and our judge leaves "
              f"unknown: {gap['count']} ({gap['of_them_quote_check']} of them a not met without a quote that the "
              "quote check turned into unknown). An unknown exclusion does not exclude in the app; it is listed "
              "for the coordinator to check.",
              "", f"Calls {calls['model_calls']} ({calls['cache_hits']} from the cache, {calls['failed_calls']} failed); "
                  f"spent ${calls['spent_usd']:.4f}, list price ${calls['list_price_usd']:.4f}; {calls['seconds']} s.",
              "", "Not applicable counts as 'does not stand in the way' in the three-label score: met for an "
                  "inclusion criterion, not met for an exclusion criterion, on both sides.",
              f"Set aside: {len(run['set_aside']['rows_without_criterion_text'])} row(s) with no criterion text; "
              f"{run['set_aside']['held_out_rows']} row(s) from TREC 2022 test patients.", ""]
    return "\n".join(lines)
