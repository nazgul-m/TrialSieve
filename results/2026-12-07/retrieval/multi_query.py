
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]

sys.path.insert(
    0, str(ROOT / "results/2026-12-03/ranking")
)

from compare import Ctx, st_encode

CACHE = ROOT.parent / "ranking-scratch"
OUT = Path(__file__).resolve().parent

MODEL = "sentence-transformers/all-mpnet-base-v2"

CHUNK_SIZE = 60
OVERLAP = 20
STRIDE = CHUNK_SIZE - OVERLAP


def split_note(note):
    words = note.split()

    if not words:
        raise ValueError("Empty patient note")

    chunks = []

    for start in range(0, len(words), STRIDE):
        end = min(start + CHUNK_SIZE, len(words))

        chunks.append(" ".join(words[start:end]))

        if end == len(words):
            break

    return chunks


def main():
    ctx = Ctx(CACHE)

    tv = np.load(CACHE / "mpnet_trials.npy")
    nv = np.load(CACHE / "mpnet_notes.npy")

    assert tv.shape == (len(ctx.ids), 768)
    assert nv.shape == (len(ctx.order), 768)

    all_chunks = []
    chunk_indices = {}
    metadata = []

    for patient in ctx.order:
        chunks = split_note(ctx.notes[patient])

        start = len(all_chunks)
        all_chunks.extend(chunks)
        end = len(all_chunks)

        chunk_indices[patient] = (start, end)

        metadata.append({
            "patient_id": patient,
            "note_words": len(ctx.notes[patient].split()),
            "num_chunks": len(chunks),
        })

    print("Patients:", len(ctx.order))
    print("Total chunks:", len(all_chunks))
    print(
        "Average chunks per patient:",
        round(len(all_chunks) / len(ctx.order), 2)
    )

    start = time.perf_counter()

    cv = st_encode(
        MODEL,
        all_chunks,
        CACHE / "mpnet_patient_chunks_60_20.npy"
    )

    assert cv.shape == (len(all_chunks), 768)
    assert np.isfinite(cv).all()

    print("Chunk embeddings:", cv.shape)

    print(
        "Chunk encoding seconds:",
        round(time.perf_counter() - start, 2)
    )

    pd.DataFrame(metadata).to_csv(
        OUT / "chunk_metadata.csv",
        index=False
    )

    print("\nChunk distribution:")
    print(
        pd.DataFrame(metadata)["num_chunks"]
        .value_counts()
        .sort_index()
    )

    print("\nChunk embeddings ready.")


if __name__ == "__main__":
    main()
