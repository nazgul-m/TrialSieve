
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

OUT = Path(__file__).resolve().parent

TOP_K = 15


def main():

    benchmark = pd.read_csv(
        OUT / "benchmark_pairs.csv"
    )

    ranked = pd.read_csv(
        OUT / "mpnet_rules_first.csv"
    )

    assert not benchmark.duplicated(
        ["patient_id", "trial_id"]
    ).any()

    assert not ranked.duplicated(
        ["patient_id", "trial_id"]
    ).any()

    eligible = benchmark[
        benchmark.label == 2
    ].copy()

    eligible = eligible.merge(
        ranked[
            ["patient_id", "trial_id", "filtered_rank"]
        ],
        on=["patient_id", "trial_id"],
        how="left",
        validate="one_to_one"
    )

    # 1. Retrieval failure funnel

    eligible["stage"] = np.select(
        [
            ~eligible.hard_filter_pass,
            eligible.filtered_rank <= 15,
            eligible.filtered_rank <= 20,
            eligible.filtered_rank <= 50,
            eligible.filtered_rank <= 100,
        ],
        [
            "hard_filter",
            "rank_1_15",
            "rank_16_20",
            "rank_21_50",
            "rank_51_100",
        ],
        default="rank_above_100"
    )

    funnel = (
        eligible.groupby("stage")
        .size()
        .rename("eligible_trials")
        .reset_index()
    )

    funnel["percentage"] = (
        funnel.eligible_trials / len(eligible)
    )

    funnel.to_csv(
        OUT / "failure_funnel.csv",
        index=False
    )

    print("\n=== ELIGIBLE TRIAL FUNNEL ===")

    print(
        funnel.round(4).to_string(index=False)
    )

    # 2. Similarity by expert relevance label

    score_stats = (
        ranked.groupby("label")["score"]
        .agg(
            count="count",
            mean="mean",
            median="median",
            std="std",
            minimum="min",
            maximum="max",
        )
        .reset_index()
    )

    score_stats.to_csv(
        OUT / "similarity_by_label.csv",
        index=False
    )

    print("\n=== SIMILARITY BY EXPERT LABEL ===")

    print(
        score_stats.round(4).to_string(index=False)
    )

    # 3. Patient-level retrieval failures

    rows = []

    for patient, group in benchmark.groupby("patient_id"):

        candidates = ranked[
            ranked.patient_id == patient
        ].sort_values("filtered_rank")

        selected = candidates.head(TOP_K)

        total_eligible = int(
            (group.label == 2).sum()
        )

        retrieved = int(
            (selected.label == 2).sum()
        )

        relevant_excluded = int(
            (selected.label == 1).sum()
        )

        irrelevant = int(
            (selected.label == 0).sum()
        )

        labels = candidates.label.to_numpy()
        scores = candidates.score.to_numpy()

        # Eligible vs all other candidates

        auc_all = np.nan

        if len(np.unique(labels == 2)) == 2:

            auc_all = roc_auc_score(
                labels == 2,
                scores
            )

        # Eligible vs relevant-but-excluded

        mask = labels > 0

        auc_relevant = np.nan

        if len(np.unique(labels[mask])) == 2:

            auc_relevant = roc_auc_score(
                labels[mask] == 2,
                scores[mask]
            )

        rows.append({
            "patient_id": patient,
            "candidate_count": len(group),
            "filtered_candidates": len(candidates),
            "total_eligible": total_eligible,
            "eligible_retrieved": retrieved,
            "relevant_excluded_top15": relevant_excluded,
            "irrelevant_top15": irrelevant,
            "recall_at15": (
                retrieved / total_eligible
                if total_eligible else np.nan
            ),
            "precision_at15": (
                retrieved / len(selected)
                if len(selected) else np.nan
            ),
            "auc_eligible_vs_all": auc_all,
            "auc_eligible_vs_relevant_excluded": auc_relevant,
        })

    patients = pd.DataFrame(rows)

    patients.to_csv(
        OUT / "failure_per_patient.csv",
        index=False
    )

    print("\n=== TOP-15 COMPOSITION ===")

    for col in [
        "eligible_retrieved",
        "relevant_excluded_top15",
        "irrelevant_top15",
    ]:

        print(col, ":", patients[col].sum())

    print("\n=== PATIENT-LEVEL STATISTICS ===")

    print(
        patients[
            [
                "recall_at15",
                "precision_at15",
                "auc_eligible_vs_all",
                "auc_eligible_vs_relevant_excluded",
            ]
        ].describe().round(4)
    )

    print("\n=== 10 LOWEST-RECALL PATIENTS ===")

    print(
        patients.sort_values("recall_at15")
        .head(10)
        .round(4)
        .to_string(index=False)
    )

    print("\n=== MEAN PATIENT-LEVEL AUC ===")

    print(
        "Eligible vs all:",
        round(patients.auc_eligible_vs_all.mean(), 4)
    )

    print(
        "Eligible vs relevant-but-excluded:",
        round(
            patients
            .auc_eligible_vs_relevant_excluded
            .mean(),
            4
        )
    )

    print("\nResults saved successfully.")


if __name__ == "__main__":
    main()
