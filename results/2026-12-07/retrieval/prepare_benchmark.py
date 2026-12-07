"""Prepare labeled TREC 2021 pairs and rules-first MPNet rankings."""

import sys
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
CACHE = ROOT.parent / "ranking-scratch"

sys.path.insert(0, str(ROOT))
sys.path.insert(
    0, str(ROOT / "results/2026-12-03/ranking")
)

from compare import Ctx
from trialsieve import trec


def main():
    CACHE.mkdir(parents=True, exist_ok=True)

    ctx = Ctx(CACHE)
    fails = ctx.fails

    qrels = trec.load_qrels(
        ROOT / "data/trec_2021"
    )

    df = pd.read_csv(
        ROOT / "data/shared/rankings/trec2021_mpnet.csv"
    )

    assert not df.duplicated(
        ["patient_id", "trial_id"]
    ).any()

    df["label"] = [
        qrels.get((p, t), 0)
        for p, t in zip(df.patient_id, df.trial_id)
    ]

    df["eligible"] = df.label == 2

    df["hard_filter_pass"] = [
        t not in fails[p]
        for p, t in zip(df.patient_id, df.trial_id)
    ]

    assert df.patient_id.nunique() == 75
    assert len(df) == 35832
    assert df.eligible.sum() == 5570

    filtered = (
        df[df.hard_filter_pass]
        .copy()
        .sort_values(["patient_id", "rank"])
    )

    filtered["filtered_rank"] = (
        filtered.groupby("patient_id")
        .cumcount() + 1
    )

    df.to_csv(
        OUT / "benchmark_pairs.csv",
        index=False
    )

    filtered.to_csv(
        OUT / "mpnet_rules_first.csv",
        index=False
    )

    print("Patients:", df.patient_id.nunique())
    print("Total pairs:", len(df))
    print("Eligible pairs:", df.eligible.sum())
    print("Pairs after hard filters:", len(filtered))
    print(
        "Eligible after hard filters:",
        filtered.eligible.sum()
    )

    print("\nRetrieval depth validation:")

    for k in [15, 20, 50, 100]:
        retrieved = filtered[
            (filtered.filtered_rank <= k)
            & filtered.eligible
        ]

        print(f"Top-{k}: {len(retrieved)} eligible")

    print("\nBenchmark preparation complete.")


if __name__ == "__main__":
    main()
