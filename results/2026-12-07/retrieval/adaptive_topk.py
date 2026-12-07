"""Analyze patient-level ranking features for adaptive retrieval."""

from pathlib import Path
import pandas as pd

OUT = Path(__file__).resolve().parent

df = pd.read_csv(OUT / "mpnet_rules_first.csv")
pairs = pd.read_csv(OUT / "benchmark_pairs.csv")

rows = []

for patient, group in df.groupby("patient_id"):
    group = group.sort_values("filtered_rank")

    scores = group["score"].to_numpy()

    top15 = group.head(15)
    top30 = group.head(30)

    total_eligible = pairs.loc[
        pairs["patient_id"] == patient,
        "eligible"
    ].sum()

    eligible15 = top15["eligible"].sum()
    eligible30 = top30["eligible"].sum()

    rows.append({
        "patient_id": patient,
        "patient_number": int(
            patient.removeprefix("trec-2021")
        ),
        "candidate_count": len(group),
        "top_score": scores[0],
        "mean_top15": scores[:15].mean(),
        "score_gap_1_15": (
            scores[0] - scores[min(14, len(scores)-1)]
        ),
        "score_gap_15_30": (
            scores[min(14, len(scores)-1)]
            - scores[min(29, len(scores)-1)]
        ),
        "score_std_top30": scores[:30].std(),
        "total_eligible": total_eligible,
        "eligible_at15": eligible15,
        "eligible_at30": eligible30,
        "additional_eligible_15_30": (
            eligible30 - eligible15
        ),
        "recall_at15": (
            eligible15 / total_eligible
            if total_eligible else 0
        )
    })

features = pd.DataFrame(rows)
features = features.sort_values("patient_number")

features.to_csv(
    OUT / "patient_features.csv",
    index=False
)

feature_cols = [
    "candidate_count",
    "top_score",
    "mean_top15",
    "score_gap_1_15",
    "score_gap_15_30",
    "score_std_top30"
]

target_cols = [
    "eligible_at15",
    "additional_eligible_15_30",
    "recall_at15"
]

# Use only the first 20 patients for strategy exploration.
tune = features[
    features["patient_number"] <= 20
]

print("Total patients:", len(features))
print("Tuning patients:", len(tune))
print("Comparison patients:", len(features) - len(tune))

print("\nFeature statistics (tuning subset):")
print(tune[feature_cols].describe().round(4))

print("\nSpearman correlations (tuning subset):")

corr = tune[
    feature_cols + target_cols
].corr(method="spearman")

print(
    corr.loc[feature_cols, target_cols]
    .round(3)
    .to_string()
)

print("\nPatient features saved successfully.")