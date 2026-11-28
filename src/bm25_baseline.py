
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from rank_bm25 import BM25Okapi
from sklearn.metrics import ndcg_score


BASE = Path("data/raw/trialgpt2/data/trec_2021")
OUTPUT = Path("data/processed")
OUTPUT.mkdir(parents=True, exist_ok=True)


def tokenize(text):
    return re.findall(r"\b\w+\b", str(text).lower())


def trial_text(trial):
    """Combine searchable fields from a clinical trial."""
    conditions = trial.get("condition", [])
    if isinstance(conditions, list):
        conditions = " ".join(conditions)

    return " ".join([
        str(trial.get("title") or ""),
        str(trial.get("brief_summary") or ""),
        str(conditions or ""),
        str(trial.get("raw_criteria") or ""),
    ])


def load_patients():
    patients = []
    with (BASE / "benchmark_cases.jsonl").open() as f:
        for line in f:
            patients.append(json.loads(line))
    return patients


def load_qrels():
    df = pd.read_csv(BASE / "qrels/test.tsv", sep="\t")
    return {
        (str(row["query-id"]), str(row["corpus-id"])): float(row["score"])
        for _, row in df.iterrows()
    }


def rank_patient(patient):
    trial_ids = patient["candidate_trial_ids"]
    trials = []

    for trial_id in trial_ids:
        path = BASE / "trials" / f"{trial_id}.json"
        if not path.exists():
            continue

        with path.open() as f:
            trial = json.load(f)

        trials.append({
            "trial_id": trial_id,
            "text": trial_text(trial),
        })

    if not trials:
        return []

    corpus = [tokenize(t["text"]) for t in trials]
    bm25 = BM25Okapi(corpus)

    query = tokenize(patient["patient_summary"])
    scores = bm25.get_scores(query)

    ranked = sorted(
        zip(trials, scores),
        key=lambda x: (-float(x[1]), x[0]["trial_id"]),
    )

    return [
        (trial["trial_id"], float(score))
        for trial, score in ranked
    ]


def evaluate_patient(patient_id, ranked, qrels):
    labels = [
        qrels.get((patient_id, trial_id), 0.0)
        for trial_id, _ in ranked
    ]

    if not labels:
        return 0.0

    ideal = sorted(labels, reverse=True)

    if max(ideal) <= 0:
        return 0.0

    return float(
        ndcg_score(
            np.asarray([ideal]),
            np.asarray([labels]),
            k=10,
        )
    )


def main():
    patients = load_patients()
    qrels = load_qrels()

    results = []
    metrics = []

    for i, patient in enumerate(patients, start=1):
        patient_id = patient["patient_id"]
        ranked = rank_patient(patient)

        ndcg = evaluate_patient(patient_id, ranked, qrels)

        metrics.append({
            "patient_id": patient_id,
            "ndcg_at_10": ndcg,
            "candidate_count": len(ranked),
        })

        for rank, (trial_id, score) in enumerate(ranked, start=1):
            results.append({
                "patient_id": patient_id,
                "trial_id": trial_id,
                "rank": rank,
                "bm25_score": score,
                "relevance": qrels.get((patient_id, trial_id), 0),
            })

        print(
            f"[{i}/{len(patients)}] "
            f"{patient_id}: {len(ranked)} trials, "
            f"NDCG@10={ndcg:.4f}"
        )

    pd.DataFrame(results).to_csv(
        OUTPUT / "bm25_rankings_2021.csv", index=False
    )

    pd.DataFrame(metrics).to_csv(
        OUTPUT / "bm25_metrics_2021.csv", index=False
    )

    print("\n=== FINAL RESULTS ===")
    print("Patients:", len(metrics))
    print(
        "Mean NDCG@10:",
        round(np.mean([m["ndcg_at_10"] for m in metrics]), 4)
    )
    print("Saved results to:", OUTPUT)


if __name__ == "__main__":
    main()
