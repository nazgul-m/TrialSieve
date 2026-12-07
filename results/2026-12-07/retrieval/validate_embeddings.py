"""Validate cached embeddings against the original MPNet ranking."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
CACHE = ROOT.parent / "ranking-scratch"

sys.path.insert(0, str(ROOT))
sys.path.insert(
    0, str(ROOT / "results/2026-12-03/ranking")
)

from compare import Ctx


def main():
    ctx = Ctx(CACHE)

    trial_vectors = np.load(CACHE / "mpnet_trials.npy")
    note_vectors = np.load(CACHE / "mpnet_notes.npy")

    assert trial_vectors.shape == (len(ctx.ids), 768)
    assert note_vectors.shape == (len(ctx.order), 768)

    assert np.isfinite(trial_vectors).all()
    assert np.isfinite(note_vectors).all()

    trial_index = {
        n: i for i, n in enumerate(ctx.ids)
    }

    original = pd.read_csv(
        ROOT / "data/shared/rankings/trec2021_mpnet.csv"
    )

    rows = []

    for i, patient in enumerate(ctx.order):

        candidates = sorted(ctx.cands[patient])

        indices = [
            trial_index[n] for n in candidates
        ]

        scores = trial_vectors[indices] @ note_vectors[i]

        order = sorted(
            range(len(candidates)),
            key=lambda j: (-float(scores[j]), candidates[j])
        )

        for rank, j in enumerate(order, start=1):
            rows.append({
                "patient_id": patient,
                "trial_id": candidates[j],
                "reconstructed_rank": rank,
                "reconstructed_score": float(scores[j]),
            })

    reconstructed = pd.DataFrame(rows)

    merged = original.merge(
        reconstructed,
        on=["patient_id", "trial_id"],
        how="outer",
        validate="one_to_one",
        indicator=True,
    )

    assert len(merged) == len(original)
    assert (merged["_merge"] == "both").all()

    rank_agreement = (
        merged["rank"] == merged["reconstructed_rank"]
    ).mean()

    score_diff = (
        merged["score"] - merged["reconstructed_score"]
    ).abs()

    print("Validated pairs:", len(merged))
    print(f"Exact rank agreement: {rank_agreement:.2%}")
    print("Mean absolute score difference:", score_diff.mean())
    print("Max absolute score difference:", score_diff.max())

    for k in [10, 15, 20, 100]:
        overlaps = []

        for _, group in merged.groupby("patient_id"):
            original_top = set(
                group.loc[group["rank"] <= k, "trial_id"]
            )
            reconstructed_top = set(
                group.loc[
                    group["reconstructed_rank"] <= k,
                    "trial_id"
                ]
            )

            overlaps.append(
                len(original_top & reconstructed_top)
                / len(original_top)
            )

        print(f"Top-{k} overlap: {np.mean(overlaps):.2%}")

    assert rank_agreement == 1.0
    assert score_diff.max() < 1e-5

    print("\nEmbedding validation PASSED.")


if __name__ == "__main__":
    main()
