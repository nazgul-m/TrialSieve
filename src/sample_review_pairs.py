
from pathlib import Path
import pandas as pd

BASE = Path("data/processed")
df = pd.read_csv(BASE / "embedding_rankings_2021.csv")

qrels = pd.read_csv(
    "data/raw/trialgpt2/data/trec_2021/qrels/test.tsv",
    sep="\t",
).rename(columns={
    "query-id": "patient_id",
    "corpus-id": "trial_id",
    "score": "trec_relevance",
})

df = df.merge(
    qrels,
    on=["patient_id", "trial_id"],
    how="inner",
    validate="one_to_one",
)

# Sample from top 20, using multiple patients
pool = df[df["rank"] <= 20].copy()

samples = []
for label in [0, 1, 2]:
    subset = pool[pool["trec_relevance"] == label]
    chosen = subset.sample(
        n=10, random_state=42
    )
    samples.append(chosen)

review = pd.concat(samples).sort_values(
    ["patient_id", "rank"]
)

# Columns for independent manual eligibility review
review["human_eligibility"] = ""
review["evidence_quote"] = ""
review["review_notes"] = ""

output = BASE / "manual_review_30.csv"
review.to_csv(output, index=False)

print("Selected pairs:", len(review))
print("Patients represented:", review["patient_id"].nunique())
print("TREC label distribution:")
print(review["trec_relevance"].value_counts().sort_index())
print("Saved:", output)
