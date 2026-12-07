
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent

N_BOOT = 10000
SEED = 42

df = pd.read_csv(
    OUT / "multi_query_per_patient.csv"
)

df = df[df.patient_number > 20]

rng = np.random.default_rng(SEED)

results = []

for k in sorted(df.top_k.unique()):

    data = df[df.top_k == k]

    pivot = data.pivot(
        index="patient_id",
        columns="method",
        values="eligible_retrieved"
    )

    eligible = (
        data[data.method == "full_note"]
        .set_index("patient_id")
        .loc[pivot.index, "total_eligible"]
        .to_numpy()
    )

    baseline = pivot["full_note"].to_numpy()

    samples = rng.integers(
        0,
        len(pivot),
        size=(N_BOOT, len(pivot))
    )

    denominators = eligible[samples].sum(axis=1)

    for method in pivot.columns:

        if method == "full_note":
            continue

        proposed = pivot[method].to_numpy()

        diff = proposed - baseline

        observed = (
            diff.sum() / eligible.sum() * 100
        )

        bootstrap = (
            diff[samples].sum(axis=1)
            / denominators
            * 100
        )

        lower, upper = np.percentile(
            bootstrap, [2.5, 97.5]
        )

        results.append({
            "method": method,
            "top_k": k,
            "patients": len(pivot),
            "additional_eligible": int(diff.sum()),
            "patients_improved": int((diff > 0).sum()),
            "patients_worsened": int((diff < 0).sum()),
            "patients_unchanged": int((diff == 0).sum()),
            "recall_delta_pp": observed,
            "ci_lower_pp": lower,
            "ci_upper_pp": upper,
            "significant": lower > 0 or upper < 0,
        })

results = pd.DataFrame(results)

results.to_csv(
    OUT / "multi_query_bootstrap.csv",
    index=False
)

print("\nPrimary comparison: Recall@15")

print(
    results[results.top_k == 15]
    .sort_values("recall_delta_pp", ascending=False)
    .round(4)
    .to_string(index=False)
)

print("\nHybrid Max across retrieval depths:")

print(
    results[results.method == "hybrid_max"]
    .round(4)
    .to_string(index=False)
)
