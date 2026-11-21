
import json
from pathlib import Path

import pandas as pd

BASE = Path("data/raw/trialgpt2/data/trec_2021")
OUT = Path("data/processed")

pairs = pd.read_csv(OUT / "manual_review_30.csv")

with (BASE / "benchmark_cases.jsonl").open() as f:
    patients = {
        p["patient_id"]: p["patient_summary"]
        for line in f
        if (p := json.loads(line))
    }

rows = []

for _, pair in pairs.iterrows():
    patient_id = pair["patient_id"]
    trial_id = pair["trial_id"]

    with (BASE / "trials" / f"{trial_id}.json").open() as f:
        trial = json.load(f)

    rows.append({
        "patient_id": patient_id,
        "patient_summary": patients[patient_id],
        "trial_id": trial_id,
        "trial_title": trial.get("title", ""),
        "eligibility_criteria": trial.get("raw_criteria", ""),
        "human_eligibility": "",
        "evidence_quote": "",
        "review_notes": "",
    })

review = pd.DataFrame(rows)

path = OUT / "review_worksheet_30.csv"
review.to_csv(path, index=False)

print("Worksheet rows:", len(review))
print("Saved:", path)
