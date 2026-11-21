# TrialSieve — Data, Ranking & Evaluation

## Overview

This workstream implements and evaluates clinical trial candidate ranking for TrialSieve.

We use the TREC 2021 Clinical Trials benchmark prepared by [TrialGPT 2.0](https://github.com/TrialGPT2/TrialGPT2.0).

The pipeline compares two ranking methods:

- **BM25:** Keyword-based ranking.
- **Sentence embeddings:** Semantic similarity using `sentence-transformers/all-MiniLM-L6-v2`.

Both methods rerank the same candidate clinical trials for each patient.

## Development Dataset

- **Benchmark:** TREC 2021 Clinical Trials
- **Patients:** 75
- **Patient–trial pairs:** 35,832
- **Average candidate trials per patient:** 477.8
- **Relevance labels:** 0, 1, 2

All candidate pairs have expert relevance judgments.

## Results

| Metric | BM25 | Embeddings |
|---|---:|---:|
| NDCG@10 | 0.2413 | 0.5944 |
| Recall@20 (label 2) | 0.0370 | 0.1403 |
| Recall@20 (labels 1–2) | 0.0495 | 0.1409 |

Results use 95% patient-level bootstrap confidence intervals.

The paired NDCG@10 improvement for embeddings over BM25 is +0.3531 (95% CI: +0.2942 to +0.4136).

**Decision:** Use embeddings as the leading ranking approach for the MVP, based on development-set performance.

These results measure candidate reranking, not full ClinicalTrials.gov retrieval or clinical eligibility.

## Setup

Install dependencies in a Python virtual environment:

```bash
pip install numpy pandas scikit-learn rank-bm25 sentence-transformers tqdm
```

Download the benchmark data:

```bash
git clone --depth 1 https://github.com/TrialGPT2/TrialGPT2.0.git data/raw/trialgpt2
```

## Run Ranking

BM25:

```bash
python src/bm25_baseline.py
```

Embeddings:

```bash
python src/embedding_baseline.py
```

Both scripts generate ranking CSVs in `data/processed/`.

## Evaluate Rankings

Evaluate BM25:

```bash
python src/evaluate_rankings.py \
  --rankings data/processed/bm25_rankings_2021.csv \
  --qrels data/raw/trialgpt2/data/trec_2021/qrels/test.tsv \
  --output data/processed/bm25_eval_2021.csv \
  --expected-patients 75
```

Evaluate embeddings:

```bash
python src/evaluate_rankings.py \
  --rankings data/processed/embedding_rankings_2021.csv \
  --qrels data/raw/trialgpt2/data/trec_2021/qrels/test.tsv \
  --output data/processed/embedding_eval_2021.csv \
  --expected-patients 75
```

Compare models:

```bash
python src/compare_rankers.py
```

## Shared Files

The `data/shared/` folder contains:

| File | Purpose |
|---|---|
| `embedding_top20_2021.csv` | Top 20 embedding-ranked trials per patient |
| `review_worksheet_30.csv` | Blinded worksheet for independent eligibility review |
| `manual_review_30.csv` | Selected pairs with TREC relevance labels and ranking metadata |
| `bm25_eval_2021.csv` | Per-patient BM25 metrics |
| `embedding_eval_2021.csv` | Per-patient embedding metrics |

To reproduce the 30-pair sample and worksheet:

```bash
python src/sample_review_pairs.py
python src/prepare_review.py
```

The 30 selected pairs include 10 from each TREC relevance category, representing 29 patients.

**Important:** The TREC relevance labels are not independently verified rule-by-rule eligibility judgments. Human review is still required.

## Evaluation Notes

- NDCG@10 uses linear relevance gains and logarithmic rank discounts.
- Recall@20 is computed relative to relevant trials within each patient's supplied candidate set.
- Confidence intervals use 5,000 bootstrap resamples at the patient level.
- Embeddings use a lightweight general-purpose model, with input truncation for long trial descriptions.
- These results are for research and software evaluation, not clinical decision-making.

## Remaining Work

- Complete independent eligibility review of the 30 selected pairs.
- Integrate ranking with live ClinicalTrials.gov search and rule-by-rule judging.
- Finalize and freeze the evaluation protocol.
- Run the held-out TREC 2022 evaluation once on 50 patients.