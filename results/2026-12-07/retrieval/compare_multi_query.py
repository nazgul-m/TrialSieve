
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
CACHE = ROOT.parent / "ranking-scratch"

sys.path.insert(
    0, str(ROOT / "results/2026-12-03/ranking")
)

from compare import Ctx
from multi_query import split_note

METHODS = [
    "full_note",
    "chunk_mean",
    "chunk_max",
    "hybrid_mean",
    "hybrid_max",
    "rrf",
]

TOP_K = [10, 15, 20, 50, 100]
RRF_K = 60


def rank_indices(scores, ids):
    return np.lexsort((ids, -scores))


def reciprocal_rank(scores, ids):
    order = rank_indices(scores, ids)

    ranks = np.empty(len(scores), dtype=int)
    ranks[order] = np.arange(1, len(scores) + 1)

    return 1.0 / (RRF_K + ranks)


def ndcg(labels, ideal_labels, k=10):
    labels = np.asarray(labels[:k])
    ideal = np.sort(ideal_labels)[::-1][:k]

    dcg = np.sum(
        (2.0 ** labels - 1)
        / np.log2(np.arange(2, len(labels) + 2))
    )

    idcg = np.sum(
        (2.0 ** ideal - 1)
        / np.log2(np.arange(2, len(ideal) + 2))
    )

    return dcg / idcg if idcg > 0 else 0.0


def main():
    ctx = Ctx(CACHE)

    tv = np.load(CACHE / "mpnet_trials.npy")
    nv = np.load(CACHE / "mpnet_notes.npy")
    cv = np.load(
        CACHE / "mpnet_patient_chunks_60_20.npy"
    )

    benchmark = pd.read_csv(
        OUT / "benchmark_pairs.csv"
    )

    trial_idx = {
        n: i for i, n in enumerate(ctx.ids)
    }

    assert len(tv) == len(ctx.ids)
    assert len(nv) == len(ctx.order)

    rows = []
    ranking_rows = []
    offset = 0

    for i, patient in enumerate(ctx.order):

        chunks = split_note(ctx.notes[patient])
        num_chunks = len(chunks)

        patient_chunks = cv[
            offset:offset + num_chunks
        ]

        offset += num_chunks

        patient_df = benchmark[
            benchmark.patient_id == patient
        ].copy()

        total_eligible = int(
            (patient_df.label == 2).sum()
        )

        ideal_labels = patient_df.label.to_numpy()

        candidates = patient_df[
            patient_df.hard_filter_pass
        ].sort_values("trial_id")

        ids = candidates.trial_id.to_numpy()
        labels = candidates.label.to_numpy()

        indices = [trial_idx[n] for n in ids]
        vectors = tv[indices]

        full = vectors @ nv[i]

        chunk_scores = vectors @ patient_chunks.T

        mean = chunk_scores.mean(axis=1)
        maximum = chunk_scores.max(axis=1)

        chunk_rrf = np.mean(
            [
                reciprocal_rank(
                    chunk_scores[:, j], ids
                )
                for j in range(num_chunks)
            ],
            axis=0,
        )

        scores_by_method = {
            "full_note": full,
            "chunk_mean": mean,
            "chunk_max": maximum,
            "hybrid_mean": 0.5 * full + 0.5 * mean,
            "hybrid_max": 0.5 * full + 0.5 * maximum,
            "rrf": (
                0.5 * reciprocal_rank(full, ids)
                + 0.5 * chunk_rrf
            ),
        }

        patient_number = int(
            patient.removeprefix("trec-2021")
        )

        for method, scores in scores_by_method.items():

            order = rank_indices(scores, ids)
            ranked_labels = labels[order]

            for rank, j in enumerate(order, 1):
                ranking_rows.append({
                    "patient_id": patient,
                    "method": method,
                    "trial_id": ids[j],
                    "rank": rank,
                    "score": float(scores[j]),
                    "label": int(labels[j]),
                })

            for k in TOP_K:

                selected = ranked_labels[:k]

                retrieved = int(
                    (selected == 2).sum()
                )

                rows.append({
                    "patient_id": patient,
                    "patient_number": patient_number,
                    "method": method,
                    "top_k": k,
                    "total_eligible": total_eligible,
                    "screened": len(selected),
                    "eligible_retrieved": retrieved,
                    "has_match": int(retrieved > 0),
                    "ndcg10": ndcg(
                        ranked_labels,
                        ideal_labels,
                    ),
                })

    assert offset == len(cv)

    per_patient = pd.DataFrame(rows)

    per_patient.to_csv(
        OUT / "multi_query_per_patient.csv",
        index=False,
    )

    pd.DataFrame(ranking_rows).to_csv(
        OUT / "multi_query_rankings.csv",
        index=False,
    )

    # Verify the rules-first baseline.
    baseline = per_patient[
        (per_patient.method == "full_note")
        & (per_patient.top_k == 15)
    ]

    assert baseline.eligible_retrieved.sum() == 508

    summary = []

    cohorts = {
        "all_75": per_patient,
        "first_20": per_patient[
            per_patient.patient_number <= 20
        ],
        "comparison_55": per_patient[
            per_patient.patient_number > 20
        ],
    }

    for cohort, data in cohorts.items():

        for (method, k), group in data.groupby(
            ["method", "top_k"]
        ):
            retrieved = group.eligible_retrieved.sum()
            eligible = group.total_eligible.sum()
            screened = group.screened.sum()

            summary.append({
                "cohort": cohort,
                "method": method,
                "top_k": k,
                "patients": len(group),
                "screened": screened,
                "eligible_retrieved": retrieved,
                "recall": retrieved / eligible,
                "precision": retrieved / screened,
                "coverage": group.has_match.mean(),
                "ndcg10": group.ndcg10.mean(),
            })

    results = pd.DataFrame(summary)

    results.to_csv(
        OUT / "multi_query_metrics.csv",
        index=False,
    )

    print("\nPrimary comparison: patients 21-75")

    display = results[
        (results.cohort == "comparison_55")
        & (results.top_k == 15)
    ].sort_values("recall", ascending=False).copy()

    for col in ["recall", "precision", "coverage"]:
        display[col] = display[col].map(
            lambda x: f"{x:.2%}"
        )

    print(
        display[
            [
                "method",
                "screened",
                "eligible_retrieved",
                "recall",
                "precision",
                "coverage",
                "ndcg10",
            ]
        ].to_string(index=False)
    )

    print("\nResults saved successfully.")


if __name__ == "__main__":
    main()
