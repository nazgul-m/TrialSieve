"""Paired comparison of two screening runs on the same TREC patients, with 95% intervals.

    # one CSV per run from trec-screen output folders (their *_summary.json files)
    python results/2026-12-03/judge/paired.py export out/v3_pairs.csv results/screen_v3 [more folders]
    # B minus A on the same pairs; intervals by bootstrap over patients (pairs move together)
    python results/2026-12-03/judge/paired.py compare out/v2_pairs.csv out/v3_pairs.csv

A pairs CSV has patient_id, nct_id, trec_label (2 eligible, 1 excluded, 0 not relevant), group.
Standard library only.
"""
from __future__ import annotations

import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

# name -> (group that counts, TREC label of the denominator)
RATES = {
    "missed_eligible": ("excluded", 2),
    "eligible_shown_likely": ("likely_eligible", 2),
    "excluded_caught": ("excluded", 1),
    "excluded_shown_likely": ("likely_eligible", 1),
}


def export(out_csv: str, *run_dirs: str) -> None:
    rows = []
    for f in sorted(f for d in run_dirs for f in Path(d).glob("*_summary.json")):
        pid = f.name.replace("_summary.json", "")
        for t in json.loads(f.read_text()):
            rows.append((pid, t["nct_id"], t["trec_label"], t["group"]))
    Path(out_csv).parent.mkdir(parents=True, exist_ok=True)
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["patient_id", "nct_id", "trec_label", "group"])
        w.writerows(rows)
    print(f"{len(rows)} pairs from {len({r[0] for r in rows})} patients -> {out_csv}")


def load(path: str) -> dict[tuple[str, str], tuple[int, str]]:
    with open(path, newline="") as f:
        return {(r["patient_id"], r["nct_id"]): (int(r["trec_label"]), r["group"]) for r in csv.DictReader(f)}


def _rate(pairs: list[tuple[int, str]], name: str) -> tuple[int, int]:
    group, label = RATES[name]
    den = [g for lab, g in pairs if lab == label]
    return sum(1 for g in den if g == group), len(den)


def _ci(values: list[float]) -> list[float]:
    v = sorted(values)
    return [round(v[int(0.025 * (len(v) - 1))], 4), round(v[int(round(0.975 * (len(v) - 1)))], 4)]


def compare(a_csv: str, b_csv: str, n_boot: int = 2000, seed: int = 0) -> dict:
    a, b = load(a_csv), load(b_csv)
    keys = sorted(set(a) & set(b))
    if len(keys) != len(a) or len(keys) != len(b):
        print(f"warning: comparing the {len(keys)} pairs both runs share ({len(a)} and {len(b)} in the files)")
    by_patient: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for k in keys:
        by_patient[k[0]].append(k)
    patients = sorted(by_patient)
    rng = random.Random(seed)
    boot: dict[str, list[tuple[float, float, float]]] = defaultdict(list)
    for _ in range(n_boot):
        pick = [rng.choice(patients) for _ in patients]
        ks = [k for p in pick for k in by_patient[p]]
        for name in RATES:
            na, da = _rate([a[k] for k in ks], name)
            nb, db = _rate([b[k] for k in ks], name)
            if da:
                boot[name].append((na / da, nb / db, nb / db - na / da))
    out = {"pairs": len(keys), "patients": len(patients), "rates": {}}
    for name in RATES:
        na, da = _rate([a[k] for k in keys], name)
        nb, db = _rate([b[k] for k in keys], name)
        samples = boot[name]
        out["rates"][name] = {
            "a": [na, da, round(na / da, 4) if da else None], "b": [nb, db, round(nb / db, 4) if db else None],
            "a_ci95": _ci([s[0] for s in samples]), "b_ci95": _ci([s[1] for s in samples]),
            "difference": round(nb / db - na / da, 4) if da else None,
            "difference_ci95": _ci([s[2] for s in samples]),
        }
    moves: dict[str, int] = defaultdict(int)
    for k in keys:
        if a[k][1] != b[k][1]:
            moves[f"label {a[k][0]}: {a[k][1]} -> {b[k][1]}"] += 1
    out["moves"] = dict(sorted(moves.items()))
    return out


def main(argv: list[str]) -> None:
    if len(argv) >= 3 and argv[0] == "export":
        export(argv[1], *argv[2:])
    elif len(argv) in (3, 4) and argv[0] == "compare":
        res = compare(argv[1], argv[2])
        if len(argv) == 4:
            Path(argv[3]).write_text(json.dumps(res, indent=1))
        print(f"{res['patients']} patients, {res['pairs']} pairs; B minus A, 95% interval by patient bootstrap")
        for name, r in res["rates"].items():
            print(f"  {name:22} A {r['a'][0]}/{r['a'][1]} = {r['a'][0] / r['a'][1]:.1%}  "
                  f"B {r['b'][0]}/{r['b'][1]} = {r['b'][0] / r['b'][1]:.1%}  "
                  f"difference {r['difference']:+.1%} [{r['difference_ci95'][0]:+.1%}, {r['difference_ci95'][1]:+.1%}]")
        for m, n in res["moves"].items():
            print(f"  {m}: {n}")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
