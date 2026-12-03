"""Screening metrics against the TREC expert labels, with 95% intervals.

TREC labels per patient-trial pair: 2 = eligible, 1 = excluded (relevant but
ineligible), 0 = not relevant. These metrics score the judging step (the
three groups). Ranking metrics (NDCG@10, P@10) live with the retrieval eval.

- missed_eligible: expert-eligible pairs we put in "excluded" (target < 10%).
- code_dropped_eligible: expert-eligible pairs a code rule excluded (target 0).
- excluded_shown_likely: expert-excluded pairs we put in "likely eligible"
  (target < 5%).
- auroc_excluding: how well our output separates excluded from eligible
  pairs, the "excluding" measure TrialGPT reports (Table 2).
Intervals: bootstrap over patients (pairs of one patient move together).
"""
from __future__ import annotations

import random
from collections import Counter, defaultdict
from dataclasses import dataclass

from .schema import Group, Label

EXCLUSION_SCORE = {Group.EXCLUDED: 2.0, Group.NEEDS_INFO: 1.0, Group.LIKELY_ELIGIBLE: 0.0}


@dataclass
class PairResult:
    patient_id: str
    nct_id: str
    group: Group
    qrel: int  # 2 eligible, 1 excluded, 0 not relevant
    code_excluded: bool = False
    score: float | None = None  # higher = more likely excluded; defaults to the group


# name -> (numerator test, denominator qrel)
RATES = {
    "missed_eligible": (lambda p: p.group == Group.EXCLUDED, 2),
    "code_dropped_eligible": (lambda p: p.code_excluded, 2),
    "excluded_shown_likely": (lambda p: p.group == Group.LIKELY_ELIGIBLE, 1),
    "excluded_caught": (lambda p: p.group == Group.EXCLUDED, 1),
    "code_caught_excluded": (lambda p: p.code_excluded, 1),
    "not_relevant_excluded": (lambda p: p.group == Group.EXCLUDED, 0),
}


def auroc(scores: list[float], positives: list[bool]) -> float | None:
    """Area under the ROC curve, ties counted as half (Mann-Whitney)."""
    pos = [s for s, y in zip(scores, positives) if y]
    neg = [s for s, y in zip(scores, positives) if not y]
    if not pos or not neg:
        return None
    ranked = sorted((s, y) for s, y in zip(scores, positives))
    # average ranks with ties
    rank_sum, i, n = 0.0, 0, len(ranked)
    while i < n:
        j = i
        while j + 1 < n and ranked[j + 1][0] == ranked[i][0]:
            j += 1
        avg = (i + j) / 2 + 1
        rank_sum += avg * sum(1 for k in range(i, j + 1) if ranked[k][1])
        i = j + 1
    return (rank_sum - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


def _rate_counts(pairs: list[PairResult]) -> dict[str, tuple[int, int]]:
    out = {}
    for name, (test, qrel) in RATES.items():
        den = [p for p in pairs if p.qrel == qrel]
        out[name] = (sum(1 for p in den if test(p)), len(den))
    return out


def _auroc_pairs(pairs: list[PairResult]) -> float | None:
    rel = [p for p in pairs if p.qrel in (1, 2)]
    scores = [p.score if p.score is not None else EXCLUSION_SCORE[p.group] for p in rel]
    return auroc(scores, [p.qrel == 1 for p in rel])


def screening_metrics(pairs: list[PairResult], n_boot: int = 2000, seed: int = 0) -> dict:
    by_patient: dict[str, list[PairResult]] = defaultdict(list)
    for p in pairs:
        by_patient[p.patient_id].append(p)
    patients = sorted(by_patient)
    point = _rate_counts(pairs)
    rng = random.Random(seed)
    samples: dict[str, list[float]] = defaultdict(list)
    auc_samples: list[float] = []
    for _ in range(n_boot):
        pick = [rng.choice(patients) for _ in patients]
        sample = [p for pid in pick for p in by_patient[pid]]
        for name, (num, den) in _rate_counts(sample).items():
            if den:
                samples[name].append(num / den)
        a = _auroc_pairs(sample)
        if a is not None:
            auc_samples.append(a)
    rates = {}
    for name, (num, den) in point.items():
        rate = num / den if den else None
        rates[name] = {
            "count": num,
            "of": den,
            "rate": rate,
            "ci95": _ci(samples[name]),
        }
    confusion: dict[str, Counter] = {str(q): Counter() for q in (2, 1, 0)}
    for p in pairs:
        confusion[str(p.qrel)][p.group.value] += 1
    return {
        "patients": len(patients),
        "pairs": len(pairs),
        "pairs_by_label": {k: sum(v.values()) for k, v in confusion.items()},
        "confusion": {k: dict(v) for k, v in confusion.items()},
        "rates": rates,
        "auroc_excluding": {"value": _auroc_pairs(pairs), "ci95": _ci(auc_samples)},
    }


def _ci(values: list[float]) -> list[float] | None:
    if not values:
        return None
    v = sorted(values)
    lo = v[int(0.025 * (len(v) - 1))]
    hi = v[int(round(0.975 * (len(v) - 1)))]
    return [round(lo, 4), round(hi, 4)]


def rule_agreement(pred: dict, gold: dict) -> dict:
    """Rule-level agreement with hand labels (plan target: 90%).

    `pred` and `gold` map any key (e.g. (patient, nct, rule_id)) to a Label.
    Also reports how often a true "unknown" stays unknown (target: 85%).
    """
    keys = sorted(set(pred) & set(gold), key=str)
    if not keys:
        return {"n": 0}
    agree = sum(1 for k in keys if pred[k] == gold[k])
    confusion: dict[str, Counter] = defaultdict(Counter)
    for k in keys:
        confusion[gold[k].value][pred[k].value] += 1
    unk = [k for k in keys if gold[k] == Label.UNKNOWN]
    return {
        "n": len(keys),
        "accuracy": agree / len(keys),
        "unknown_kept": (sum(1 for k in unk if pred[k] == Label.UNKNOWN) / len(unk)) if unk else None,
        "confusion_gold_to_pred": {g: dict(c) for g, c in confusion.items()},
        "missing_predictions": len(set(gold) - set(pred)),
    }


# ---- ranking, funnel and per-patient numbers (evaluate command) ---------------------------

def ndcg_at_k(ranked_labels: list[int], k: int = 10, ideal_labels: list[int] | None = None) -> float | None:
    """NDCG@k with linear gains (label 0, 1, 2) and log2 discounts, as src/evaluate_rankings.py.

    `ranked_labels` are the labels in ranked order (unjudged count as 0); the ideal
    order sorts `ideal_labels` (default: the same list). None when nothing is relevant.
    """
    import math

    ideal = sorted(ranked_labels if ideal_labels is None else ideal_labels, reverse=True)[:k]
    idcg = sum(g / math.log2(i + 2) for i, g in enumerate(ideal))
    if idcg <= 0:
        return None
    dcg = sum(g / math.log2(i + 2) for i, g in enumerate(ranked_labels[:k]))
    return dcg / idcg


def bootstrap_patients(patients: list[str], stat, n_boot: int = 1000, seed: int = 0) -> list:
    """Run `stat(sample)` on `n_boot` resamples of the patient list (with replacement).

    Resampling whole patients keeps the pairs, rules or calls of one patient together.
    Samples where `stat` returns None are skipped.
    """
    rng = random.Random(seed)
    out = []
    for _ in range(n_boot):
        value = stat([rng.choice(patients) for _ in patients])
        if value is not None:
            out.append(value)
    return out


def mean_with_ci(values: dict[str, float | None], n_boot: int = 1000, seed: int = 0) -> dict:
    """Mean over patients of a per-patient number, with a 95% bootstrap interval."""
    vals = {p: v for p, v in values.items() if v is not None}
    patients = sorted(vals)
    if not patients:
        return {"mean": None, "ci95": None, "patients": 0}
    samples = bootstrap_patients(patients, lambda s: sum(vals[p] for p in s) / len(s), n_boot, seed)
    return {"mean": sum(vals.values()) / len(vals), "ci95": _ci(samples), "patients": len(patients)}


def paired_with_ci(a: dict[str, float | None], b: dict[str, float | None], n_boot: int = 1000, seed: int = 0) -> dict:
    """a against b on the same patients: mean difference and ratio of means, 95% intervals."""
    patients = sorted(p for p in a if a[p] is not None and b.get(p) is not None)
    if not patients:
        return {"patients": 0}

    def diff(s):
        return sum(a[p] - b[p] for p in s) / len(s)

    def ratio(s):
        den = sum(b[p] for p in s)
        return sum(a[p] for p in s) / den if den else None

    return {
        "patients": len(patients),
        "mean_a": sum(a[p] for p in patients) / len(patients),
        "mean_b": sum(b[p] for p in patients) / len(patients),
        "difference": {"value": diff(patients), "ci95": _ci(bootstrap_patients(patients, diff, n_boot, seed))},
        "ratio": {"value": ratio(patients), "ci95": _ci(bootstrap_patients(patients, ratio, n_boot, seed))},
        "a_better_on": sum(1 for p in patients if a[p] > b[p]),
        "b_better_on": sum(1 for p in patients if b[p] > a[p]),
    }


def category_shares(rows: list[tuple[str, str]], categories: list[str], n_boot: int = 1000, seed: int = 0) -> dict:
    """Share of rows in each category, rows being (patient_id, category); intervals by patient."""
    by_patient: dict[str, Counter] = defaultdict(Counter)
    for pid, cat in rows:
        by_patient[pid][cat] += 1
    patients = sorted(by_patient)
    total = len(rows)
    samples: dict[str, list[float]] = defaultdict(list)
    rng = random.Random(seed)
    for _ in range(n_boot):
        pick = [rng.choice(patients) for _ in patients] if patients else []
        counts: Counter = Counter()
        for pid in pick:
            counts.update(by_patient[pid])
        n = sum(counts.values())
        if n:
            for c in categories:
                samples[c].append(counts[c] / n)
    counts = Counter(cat for _, cat in rows)
    return {
        "pairs": total,
        "patients": len(patients),
        "stages": {c: {"count": counts[c], "share": counts[c] / total if total else None,
                       "ci95": _ci(samples[c])} for c in categories},
    }


def rate_with_ci(rows: list[tuple[str, bool]], n_boot: int = 1000, seed: int = 0) -> dict:
    """Share of True among (patient_id, bool) rows, with a 95% interval by patient."""
    share = category_shares([(p, "yes" if ok else "no") for p, ok in rows], ["yes", "no"], n_boot, seed)
    yes = share["stages"]["yes"]
    return {"count": yes["count"], "of": share["pairs"], "rate": yes["share"], "ci95": yes["ci95"],
            "patients": share["patients"]}
