"""Prepare cached MPNet embeddings for retrieval experiments."""

import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
CACHE = ROOT.parent / "ranking-scratch"

sys.path.insert(0, str(ROOT))
sys.path.insert(
    0, str(ROOT / "results/2026-12-03/ranking")
)

from compare import Ctx, st_encode, text_current

MODEL = "sentence-transformers/all-mpnet-base-v2"


def main():
    CACHE.mkdir(parents=True, exist_ok=True)

    ctx = Ctx(CACHE)

    print("Model:", MODEL)
    print("Patients:", len(ctx.order))
    print("Unique trials:", len(ctx.ids))

    trial_vectors = st_encode(
        MODEL,
        [text_current(ctx.records[n]) for n in ctx.ids],
        CACHE / "mpnet_trials.npy",
    )

    note_vectors = st_encode(
        MODEL,
        ctx.note_list(),
        CACHE / "mpnet_notes.npy",
    )

    assert trial_vectors.shape == (len(ctx.ids), 768)
    assert note_vectors.shape == (len(ctx.order), 768)

    print("Trial embeddings:", trial_vectors.shape)
    print("Patient embeddings:", note_vectors.shape)
    print("Cache directory:", CACHE)
    print("Embedding preparation complete.")


if __name__ == "__main__":
    main()
