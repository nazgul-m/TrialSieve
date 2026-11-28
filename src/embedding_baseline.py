
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer

BASE = Path("data/raw/trialgpt2/data/trec_2021")
OUT = Path("data/processed")
OUT.mkdir(parents=True, exist_ok=True)

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def trial_text(trial):
    conditions = trial.get("condition") or []
    if isinstance(conditions, list):
        conditions = " ".join(conditions)

    return " ".join([
        str(trial.get("title") or ""),
        str(conditions),
        str(trial.get("brief_summary") or ""),
        str(trial.get("raw_criteria") or ""),
    ])


def load_patients():
    with (BASE / "benchmark_cases.jsonl").open() as f:
        return [json.loads(line) for line in f]


def main():
    patients = load_patients()

    trial_ids = sorted({
        tid
        for patient in patients
        for tid in patient["candidate_trial_ids"]
    })

    texts = {}
    for tid in trial_ids:
        path = BASE / "trials" / f"{tid}.json"
        if path.exists():
            with path.open() as f:
                texts[tid] = trial_text(json.load(f))

    print("Unique trials:", len(texts), flush=True)

    model = SentenceTransformer(MODEL_NAME)

    ids = list(texts)
    trial_embeddings = model.encode(
        [texts[tid] for tid in ids],
        batch_size=32,
        normalize_embeddings=True,
        show_progress_bar=True,
    )

    patient_embeddings = model.encode(
        [p["patient_summary"] for p in patients],
        normalize_embeddings=True,
        show_progress_bar=True,
    )

    id_to_idx = {tid: i for i, tid in enumerate(ids)}

    rows = []

    for i, patient in enumerate(patients):
        candidate_ids = [
            tid for tid in patient["candidate_trial_ids"]
            if tid in id_to_idx
        ]

        indices = [id_to_idx[tid] for tid in candidate_ids]

        scores = trial_embeddings[indices] @ patient_embeddings[i]

        ranked = sorted(
            zip(candidate_ids, scores),
            key=lambda item: (-float(item[1]), item[0]),
        )

        for rank, (tid, score) in enumerate(ranked, start=1):
            rows.append({
                "patient_id": patient["patient_id"],
                "trial_id": tid,
                "rank": rank,
                "embedding_score": float(score),
            })

        print(
            f"[{i + 1}/{len(patients)}] {patient['patient_id']}",
            flush=True,
        )

    pd.DataFrame(rows).to_csv(
        OUT / "embedding_rankings_2021.csv",
        index=False,
    )

    print("Saved embedding rankings!")


if __name__ == "__main__":
    main()
