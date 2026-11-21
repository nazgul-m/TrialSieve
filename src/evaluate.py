
import numpy as np
import pandas as pd

RANKINGS = "data/processed/bm25_rankings_2021.csv"

df = pd.read_csv(RANKINGS)


def recall_at_k(group, k=20, positive_label=2):
    """Fraction of relevant candidate trials found in top k."""
    relevant = group["relevance"] >= positive_label
    total_relevant = relevant.sum()

    if total_relevant == 0:
        return np.nan

    retrieved_relevant = (
        (group["rank"] <= k) & relevant
    ).sum()

    return retrieved_relevant / total_relevant


def bootstrap_ci(values, n_boot=5000, seed=42):
    """95% bootstrap CI over patient-level scores."""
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

    means = samples.mean(axis=1)

    return (
        values.mean(),
        np.percentile(means, 2.5),
        np.percentile(means, 97.5),
    )


metrics = []

for patient_id, group in df.groupby("patient_id"):
    metrics.append({
        "patient_id": patient_id,
        "recall_at_20_label_2": recall_at_k(
            group, k=20, positive_label=2
        ),
        "recall_at_20_label_1": recall_at_k(
            group, k=20, positive_label=1
        ),
    })

metrics = pd.DataFrame(metrics)

ndcg = pd.read_csv(
    "data/processed/bm25_metrics_2021.csv"
)[["patient_id", "ndcg_at_10"]]

metrics = metrics.merge(ndcg, on="patient_id")

print("=== BM25 EVALUATION: TREC 2021 ===")

for column in [
    "ndcg_at_10",
    "recall_at_20_label_2",
    "recall_at_20_label_1",
]:
    mean, low, high = bootstrap_ci(metrics[column])

    print(
        f"{column}: {mean:.4f} "
        f"(95% CI: {low:.4f}–{high:.4f})"
    )

metrics.to_csv(
    "data/processed/bm25_evaluation_2021.csv",
    index=False,
)
