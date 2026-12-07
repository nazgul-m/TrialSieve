
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
N_BOOT = 10000
SEED = 42


def main():

    df = pd.read_csv(
        OUT / "failure_per_patient.csv"
    )

    a = df["auc_eligible_vs_all"].to_numpy()
    b = df["auc_eligible_vs_relevant_excluded"].to_numpy()

    valid = np.isfinite(a) & np.isfinite(b)
    a, b = a[valid], b[valid]

    rng = np.random.default_rng(SEED)

    idx = rng.integers(
        0, len(a), size=(N_BOOT, len(a))
    )

    rows = []

    for name, values in [
        ("eligible_vs_all", a),
        ("eligible_vs_relevant_excluded", b),
        ("paired_auc_difference", a - b),
        ("eligible_vs_excluded_minus_random", b - 0.5),
    ]:

        boot = values[idx].mean(axis=1)

        lo, hi = np.percentile(
            boot, [2.5, 97.5]
        )

        rows.append({
            "metric": name,
            "patients": len(a),
            "estimate": values.mean(),
            "ci_lower": lo,
            "ci_upper": hi,
            "bootstrap_samples": N_BOOT,
        })

    results = pd.DataFrame(rows)

    results.to_csv(
        OUT / "failure_bootstrap.csv",
        index=False
    )

    print(results.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
