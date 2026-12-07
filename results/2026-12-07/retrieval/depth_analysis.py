
"""Evaluate retrieval depth on the TREC 2021 development set.

Uses existing expert labels and rules-first ranking positions.
No embedding inference or LLM API calls are required.
"""

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[3]

EVAL_DIR = (
    ROOT
    / "results"
    / "2026-12-04"
    / "evals"
    / "dev_gemini_rules-first_top20_patients01-75"
)

OUTPUT_DIR = Path(__file__).resolve().parent

K_VALUES = [5, 10, 15, 20, 30, 50, 75, 100, 150, 200]


def main():
    funnel = pd.read_csv(EVAL_DIR / "funnel_eligible.csv")
    patients = pd.read_csv(EVAL_DIR / "per_patient.csv")

    patient_ids = patients["patient_id"].unique()
    n_patients = len(patient_ids)
    total_eligible = len(funnel)

    # Validate the benchmark data.
    assert not funnel.duplicated(
        ["patient_id", "nct_id"]
    ).any()

    assert total_eligible == patients["eligible"].sum()

    assert set(funnel["patient_id"]).issubset(
        set(patient_ids)
    )

    # Observed average list-price cost for screening
    # 20 trials per patient in the development run.
    baseline_cost = patients["list_price_usd"].mean()

    results = []

    for k in K_VALUES:
        retrieved = funnel[
            funnel["position"].notna()
            & (funnel["position"] <= k)
        ]

        n_retrieved = len(retrieved)

        patients_with_match = retrieved[
            "patient_id"
        ].nunique()

        recall = n_retrieved / total_eligible
        coverage = patients_with_match / n_patients

        # Approximate cost assuming proportional scaling.
        estimated_cost = baseline_cost * k / 20

        results.append({
            "top_k": k,
            "eligible_retrieved": n_retrieved,
            "recall": recall,
            "patients_with_match": patients_with_match,
            "patient_coverage": coverage,
            "avg_eligible_per_patient": (
                n_retrieved / n_patients
            ),
            "estimated_cost_usd": estimated_cost,
        })

    results_df = pd.DataFrame(results)

    results_df["additional_eligible"] = (
        results_df["eligible_retrieved"]
        .diff()
        .fillna(results_df["eligible_retrieved"])
        .astype(int)
    )

    results_df.to_csv(
        OUTPUT_DIR / "depth_metrics.csv",
        index=False,
    )

    print(f"Patients: {n_patients}")
    print(f"Expert-eligible pairs: {total_eligible}")
    print(f"Baseline cost at K=20: ${baseline_cost:.4f}")
    print()

    display = results_df.copy()

    for col in ["recall", "patient_coverage"]:
        display[col] = display[col].map(
            lambda x: f"{x:.2%}"
        )

    display["estimated_cost_usd"] = display[
        "estimated_cost_usd"
    ].map(lambda x: f"${x:.4f}")

    display["avg_eligible_per_patient"] = display[
        "avg_eligible_per_patient"
    ].round(2)

    print(display.to_string(index=False))

    print("\nResults saved to depth_metrics.csv")


if __name__ == "__main__":
    main()
