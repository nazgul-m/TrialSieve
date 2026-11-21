
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

METRICS = [
    "ndcg_at_10",
    "recall_at_20_label_2",
    "recall_at_20_label_1",
]


def load_rankings(path):
    df = pd.read_csv(path)

    required = {"patient_id", "trial_id", "rank"}
    missing = required - set(df.columns)

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    if df.duplicated(["patient_id", "trial_id"]).any():
        raise ValueError("Duplicate patient-trial pairs")

    if df.duplicated(["patient_id", "rank"]).any():
        raise ValueError("Duplicate ranks within a patient")

    return df


def score_rankings(rankings, qrels):
    df = rankings.drop(
        columns=["relevance"], errors="ignore"
    ).merge(
        qrels,
        on=["patient_id", "trial_id"],
        how="left",
        validate="one_to_one",
    )

    if df["relevance"].isna().any():
        raise ValueError(
            "Missing relevance judgments for ranked pairs"
        )

    results = []

    for patient_id, group in df.groupby("patient_id"):
        group = group.sort_values("rank")
        labels = group["relevance"].to_numpy()

        discounts = np.log2(np.arange(2, 12))
        dcg = np.sum(labels[:10] / discounts[:len(labels[:10])])

        ideal = np.sort(labels)[::-1][:10]
        idcg = np.sum(ideal / discounts[:len(ideal)])

        row = {
            "patient_id": patient_id,
            "ndcg_at_10": (
                dcg / idcg if idcg > 0 else np.nan
            ),
        }

        for threshold in (1, 2):
            relevant = labels >= threshold
            total = relevant.sum()
            row[f"recall_at_20_label_{threshold}"] = (
                relevant[:20].sum() / total
                if total else np.nan
            )

        results.append(row)

    return pd.DataFrame(results)


def bootstrap_ci(values, seed=42, n_boot=5000):
    values = np.asarray(values, dtype=float)
    values = values[~np.isnan(values)]

    if len(values) == 0:
        return np.nan, np.nan, np.nan

    rng = np.random.default_rng(seed)
    samples = rng.choice(
        values,
        size=(n_boot, len(values)),
        replace=True,
    )

    return (
        values.mean(),
        *np.percentile(samples.mean(axis=1), [2.5, 97.5]),
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rankings", required=True)
    parser.add_argument("--qrels", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--expected-patients", type=int)
    args = parser.parse_args()

    rankings = load_rankings(args.rankings)

    qrels = pd.read_csv(args.qrels, sep="\t").rename(
        columns={
            "query-id": "patient_id",
            "corpus-id": "trial_id",
            "score": "relevance",
        }
    )

    metrics = score_rankings(rankings, qrels)

    if (
        args.expected_patients is not None
        and len(metrics) != args.expected_patients
    ):
        raise ValueError(
            f"Expected {args.expected_patients} patients, "
            f"got {len(metrics)}"
        )

    print(f"\nPatients evaluated: {len(metrics)}")

    for metric in METRICS:
        mean, low, high = bootstrap_ci(metrics[metric])
        print(
            f"{metric}: {mean:.4f} "
            f"(95% CI: {low:.4f}–{high:.4f})"
        )

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    metrics.to_csv(output, index=False)

    print(f"\nSaved: {output}")


if __name__ == "__main__":
    main()
