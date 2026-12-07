"""Compare fixed and adaptive retrieval budgets.

Tune on patients 1-20.
Compare on patients 21-75.
No LLM API calls.
"""

from pathlib import Path
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent

features = pd.read_csv(OUT / "patient_features.csv")
ranking = pd.read_csv(OUT / "mpnet_rules_first.csv")

tune = features[
    features["patient_number"] <= 20
].copy()

test = features[
    features["patient_number"] > 20
].copy()

MIN_K = 5
MAX_K = 30

STRATEGIES = {
    "low_confidence": ("top_score", -1),
    "low_mean_similarity": ("mean_top15", -1),
    "flat_distribution": ("score_std_top30", -1),
    "candidate_volume": ("candidate_count", 1),
}


def allocate_k(data, feature, direction, target):
    # Normalize using tuning patients only.
    mean = tune[feature].mean()
    std = max(tune[feature].std(), 1e-8)

    tune_z = direction * (
        tune[feature] - mean
    ) / std

    z = direction * (
        data[feature] - mean
    ) / std

    # Calibrate the budget on the tuning subset.
    offsets = np.linspace(-20, 20, 801)

    def budget_error(offset):
        k = np.clip(
            np.rint(target + 5 * tune_z + offset),
            MIN_K,
            MAX_K
        )
        return abs(k.mean() - target)

    offset = min(offsets, key=budget_error)

    return np.clip(
        np.rint(target + 5 * z + offset),
        MIN_K,
        MAX_K
    ).astype(int)


def evaluate(data, allocations, name, target):
    retrieved = []
    total_screened = 0

    for patient, k in zip(
        data["patient_id"], allocations
    ):
        selected = ranking[
            (ranking["patient_id"] == patient)
            & (ranking["filtered_rank"] <= k)
        ]

        retrieved.append(
            int(selected["eligible"].sum())
        )

        total_screened += len(selected)

    retrieved = np.array(retrieved)

    total_eligible = data["total_eligible"].sum()
    total_retrieved = retrieved.sum()

    return {
        "strategy": name,
        "target_k": target,
        "avg_k": total_screened / len(data),
        "screened": total_screened,
        "eligible_retrieved": total_retrieved,
        "recall": total_retrieved / total_eligible,
        "precision": total_retrieved / total_screened,
        "coverage": (retrieved > 0).mean(),
        "estimated_cost_usd": (
            0.0628 * total_screened / len(data) / 20
        )
    }


results = []
allocations_log = []

for target in [15, 20]:

    fixed = np.full(len(test), target)

    results.append(
        evaluate(test, fixed, "fixed", target)
    )

    for name, (feature, direction) in STRATEGIES.items():

        k = allocate_k(
            test, feature, direction, target
        )

        results.append(
            evaluate(test, k, name, target)
        )

        for patient, allocated in zip(
            test["patient_id"], k
        ):
            allocations_log.append({
                "patient_id": patient,
                "strategy": name,
                "target_k": target,
                "allocated_k": int(allocated)
            })


results = pd.DataFrame(results)

results.to_csv(
    OUT / "adaptive_metrics.csv",
    index=False
)

pd.DataFrame(allocations_log).to_csv(
    OUT / "adaptive_allocations.csv",
    index=False
)

display = results.copy()

for col in ["recall", "precision", "coverage"]:
    display[col] = display[col].map(
        lambda x: f"{x:.2%}"
    )

display["avg_k"] = display["avg_k"].round(2)

display["estimated_cost_usd"] = (
    display["estimated_cost_usd"]
    .map(lambda x: f"${x:.4f}")
)

print("Tuning patients:", len(tune))
print("Comparison patients:", len(test))

print("\nAdaptive Top-K results:")
print(display.to_string(index=False))

print("\nResults saved successfully.")