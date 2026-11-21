
import numpy as np
import pandas as pd

BASE = "data/processed/"
QRELS = "data/raw/trialgpt2/data/trec_2021/qrels/test.tsv"

qrels = pd.read_csv(QRELS, sep="\t").rename(
    columns={
        "query-id": "patient_id",
        "corpus-id": "trial_id",
        "score": "relevance",
    }
)

def evaluate(path):
    df = pd.read_csv(BASE + path)
    df = df.drop(columns=["relevance"], errors="ignore")
    df = df.merge(
        qrels,
        on=["patient_id", "trial_id"],
        how="left",
        validate="one_to_one",
    )
    df["relevance"] = df["relevance"].fillna(0)

    results = []

    for patient_id, group in df.groupby("patient_id"):
        group = group.sort_values("rank")
        labels = group["relevance"].to_numpy()

        # Linear-gain NDCG@10
        gains = labels[:10]
        discounts = np.log2(np.arange(2, len(gains) + 2))
        dcg = np.sum(gains / discounts)

        ideal = np.sort(labels)[::-1][:10]
        idcg = np.sum(ideal / discounts)

        ndcg = dcg / idcg if idcg > 0 else np.nan

        row = {
            "patient_id": patient_id,
            "ndcg_at_10": ndcg,
        }

        for threshold in [1, 2]:
            relevant = labels >= threshold
            total = relevant.sum()
            row[f"recall_at_20_label_{threshold}"] = (
                relevant[:20].sum() / total
                if total > 0 else np.nan
            )

        results.append(row)

    return pd.DataFrame(results).set_index("patient_id")


def bootstrap_ci(values, seed=42, n_boot=5000):
    values = np.asarray(values, dtype=float)
    values = values[~np.isnan(values)]

    if len(values) == 0:
        return np.nan, np.nan, np.nan

    rng = np.random.default_rng(seed)
    samples = rng.choice(
        values,
        size=(n_boot, len(values)),
        replace=True,
    )
    means = samples.mean(axis=1)

    return (
        values.mean(),
        *np.percentile(means, [2.5, 97.5]),
    )


bm25 = evaluate("bm25_rankings_2021.csv")
embeddings = evaluate("embedding_rankings_2021.csv")

assert bm25.index.equals(embeddings.index), (
    "Patient sets differ between methods"
)

print("\n=== BM25 VS EMBEDDINGS: TREC 2021 ===")

for metric in [
    "ndcg_at_10",
    "recall_at_20_label_2",
    "recall_at_20_label_1",
]:
    print(f"\n{metric}")

    for name, scores in [
        ("BM25", bm25[metric]),
        ("Embeddings", embeddings[metric]),
    ]:
        mean, low, high = bootstrap_ci(scores)
        print(
            f"  {name}: {mean:.4f} "
            f"(95% CI: {low:.4f}–{high:.4f})"
        )

    # Paired bootstrap: same patients, both methods
    difference = embeddings[metric] - bm25[metric]
    mean, low, high = bootstrap_ci(difference)

    print(
        f"  Embeddings - BM25: {mean:+.4f} "
        f"(95% CI: {low:+.4f} to {high:+.4f})"
    )

embeddings.reset_index().to_csv(
    BASE + "embedding_metrics_2021.csv",
    index=False,
)

top20 = pd.read_csv(BASE + "embedding_rankings_2021.csv")
top20[top20["rank"] <= 20].to_csv(
    BASE + "embedding_top20_2021.csv",
    index=False,
)

print("\nSaved embedding metrics and top-20 rankings.")
