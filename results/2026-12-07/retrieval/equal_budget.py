"""Compare adaptive retrieval at exactly equal screening budgets."""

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

rng = np.random.default_rng(42)


def allocate_equal_budget(feature, direction, target):

    mean = tune[feature].mean()
    std = max(tune[feature].std(), 1e-8)

    z = direction * (
        test[feature].to_numpy() - mean
    ) / std

    desired = target + 5 * z

    k = np.clip(
        np.rint(desired), MIN_K, MAX_K
    ).astype(int)

    budget = target * len(test)

    while k.sum() < budget:
        priority = np.where(
            k < MAX_K,
            desired - k,
            -np.inf
        )
        k[np.argmax(priority)] += 1

    while k.sum() > budget:
        priority = np.where(
            k > MIN_K,
            k - desired,
            -np.inf
        )
        k[np.argmax(priority)] -= 1

    assert k.sum() == budget

    return k


def retrieve_counts(allocations):

    counts = []
    screened = []

    for patient, k in zip(
        test["patient_id"], allocations
    ):
        selected = ranking[
            (ranking["patient_id"] == patient)
            & (ranking["filtered_rank"] <= k)
        ]

        counts.append(
            int(selected["eligible"].sum())
        )
        screened.append(len(selected))

    assert sum(screened) == sum(allocations)

    return np.array(counts)


denominator = test["total_eligible"].to_numpy()

# Paired patient-level bootstrap.
indices = rng.integers(
    0, len(test), size=(10000, len(test))
)

results = []

for target in [15, 20]:

    fixed_k = np.full(len(test), target)
    baseline = retrieve_counts(fixed_k)

    budget = target * len(test)

    policies = {
        "fixed": fixed_k
    }

    for name, (feature, direction) in STRATEGIES.items():

        policies[name] = allocate_equal_budget(
            feature, direction, target
        )

    for name, k in policies.items():

        counts = retrieve_counts(k)

        delta = counts - baseline

        bootstrap_delta = (
            delta[indices].sum(axis=1)
            / denominator[indices].sum(axis=1)
        )

        lower, upper = np.percentile(
            bootstrap_delta, [2.5, 97.5]
        )

        results.append({
            "strategy": name,
            "target_k": target,
            "screened": budget,
            "eligible_retrieved": counts.sum(),
            "recall": (
                counts.sum() / denominator.sum()
            ),
            "precision": counts.sum() / budget,
            "coverage": (counts > 0).mean(),
            "additional_eligible": delta.sum(),
            "recall_delta_pp": (
                100 * delta.sum() / denominator.sum()
            ),
            "ci_lower_pp": 100 * lower,
            "ci_upper_pp": 100 * upper,
            "min_k": k.min(),
            "max_k": k.max()
        })

results = pd.DataFrame(results)

results.to_csv(
    OUT / "equal_budget_metrics.csv",
    index=False
)

display = results.copy()

for col in ["recall", "precision", "coverage"]:
    display[col] = display[col].map(
        lambda x: f"{x:.2%}"
    )

print("\nEqual-budget comparison:")
print(display.round(3).to_string(index=False))

print("\nResults saved successfully.")