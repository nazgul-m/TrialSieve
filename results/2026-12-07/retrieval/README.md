# Retrieval Experiments and Failure Analysis

**Author:** Nazgul Maksutkhan  
**Date:** December 7, 2026  
**Project:** TrialSieve

## Overview

MPNet improves trial retrieval over keyword-based search,
but many eligible trials remain outside the screening budget.

We tested retrieval depth, adaptive top-K allocation, and
multi-query ranking to see whether we could improve recall
without substantially increasing screening costs.

### Key findings

- Increasing K from 15 to 50 improves recall from 9.12% to 26.93%.
- Adaptive top-K did not reliably outperform fixed top-K
  at the same screening budget.
- Multi-query retrieval showed no clear improvement over
  full-note MPNet.
- 52.08% of eligible trials rank below position 100.
- MPNet captures clinical relevance but struggles to
  distinguish eligible from relevant-excluded trials.
- All 21 new tests pass. The full project suite passes
  all 232 tests.

Based on these results, we kept the existing production ranker.

## 1. Data and Setup

All experiments use TREC 2021 development data:

| Metric | Count |
|---|---:|
| Patients | 75 |
| Unique trials | 26,162 |
| Patient-trial pairs | 35,832 |
| Eligible pairs | 5,570 |
| Pairs after local hard filters | 30,683 |
| Eligible pairs after local hard filters | 5,504 |

TREC labels: 0 = irrelevant, 1 = relevant but excluded,
2 = eligible.

Baseline: all-mpnet-base-v2 with cosine similarity.

Adaptive strategies were tuned on patients 1-20 and
evaluated on patients 21-75. Multi-query comparisons
also report results for patients 21-75.

Confidence intervals use 10,000 patient-level bootstrap
resamples with seed 42. Comparisons use paired resampling.

Recall is measured against all expert-labeled eligible
pairs, including those removed by hard filters.

No paid LLM API calls were made. TREC 2022 was not used.

## 2. Fixed Top-K

**Question:** How much recall do we gain by screening more trials?

Results from the December 4 team evaluation funnel:

| K | Eligible retrieved | Recall | Patient coverage | Est. cost/patient |
|---:|---:|---:|---:|---:|
| 5 | 193 | 3.46% | 90.67% | $0.0157 |
| 10 | 354 | 6.36% | 94.67% | $0.0314 |
| 15 | 508 | 9.12% | 94.67% | $0.0471 |
| 20 | 671 | 12.05% | 97.33% | $0.0628 |
| 30 | 961 | 17.25% | 98.67% | $0.0942 |
| 50 | 1,500 | 26.93% | 98.67% | $0.1570 |
| 75 | 2,059 | 36.97% | 100% | $0.2356 |
| 100 | 2,603 | 46.73% | 100% | $0.3141 |
| 150 | 3,445 | 61.85% | 100% | $0.4711 |
| 200 | 4,098 | 73.57% | 100% | $0.6282 |

Patient coverage is the percentage of patients with at
least one eligible trial retrieved.

Costs are estimated by scaling the observed mean cost
at K=20 ($0.0628), not by running additional screening calls.

**Decision:** Keep the current screening depth. Larger K
improves recall but increases cost, while patient coverage
improves more slowly.

Results: [depth_metrics.csv](depth_metrics.csv)

## 3. Adaptive Top-K

**Question:** Can we retrieve more eligible trials by
allocating different screening budgets to different patients?

We tested four allocation signals:

- Low confidence: lower maximum similarity.
- Low mean similarity: lower mean top-15 similarity.
- Flat distribution: lower top-30 score standard deviation.
- Candidate volume: larger candidate pool.

Features were normalized using the first 20 patients.
K was limited to 5-30 trials per patient.

We also compared strategies at exactly equal total
screening budgets across the remaining 55 patients.

| Strategy | Trials screened | Eligible retrieved | Recall |
|---|---:|---:|---:|
| Fixed K=15 | 825 | 393 | 9.70% |
| Low confidence | 825 | 392 | 9.68% |
| Low mean similarity | 825 | 382 | 9.43% |
| Flat distribution | 825 | 396 | 9.78% |
| Candidate volume | 825 | 394 | 9.73% |
| Fixed K=20 | 1,100 | 518 | 12.79% |
| Low confidence | 1,100 | 507 | 12.52% |
| Low mean similarity | 1,100 | 500 | 12.35% |
| Flat distribution | 1,100 | 519 | 12.81% |
| Candidate volume | 1,100 | 518 | 12.79% |

The best adaptive result at K=15 retrieved three
additional eligible trials.

Recall gain: +0.074 percentage points
(95% CI: -1.017 to +0.982).

**Decision:** Keep fixed top-K. The tested adaptive
strategies did not show a reliable improvement.

Results:
[adaptive_metrics.csv](adaptive_metrics.csv),
[equal_budget_metrics.csv](equal_budget_metrics.csv)

## 4. Multi-Query Retrieval

**Question:** Does splitting patient notes into smaller
chunks improve retrieval?

We split 75 patient notes into 252 overlapping chunks
using 60-word windows and 20-word overlap.

We compared full-note embeddings, mean and maximum
chunk similarity, hybrid scoring, and reciprocal rank
fusion (RRF). Hybrid methods use equal weights;
RRF uses a rank constant of 60.

### Baseline validation

We reconstructed the original MPNet ranking using
cached embeddings:

- 35,832 validated pairs.
- 100% exact rank agreement.
- 100% overlap at K=10, 15, 20, and 100.
- Maximum absolute score difference: 6.14e-7.

### Results at K=15

Comparison cohort: 55 patients.

| Method | Eligible retrieved | Recall | Precision | NDCG@10 |
|---|---:|---:|---:|---:|
| Full note | 393 | 9.70% | 47.64% | 0.6239 |
| Chunk mean | 365 | 9.01% | 44.24% | 0.5806 |
| Chunk max | 393 | 9.70% | 47.64% | 0.6152 |
| Hybrid mean | 379 | 9.36% | 45.94% | 0.6092 |
| Hybrid max | 397 | 9.80% | 48.12% | 0.6268 |
| RRF | 379 | 9.36% | 45.94% | 0.6008 |

NDCG uses exponential relevance gains.

Hybrid max retrieved four additional eligible trials
at K=15.

Recall gain: +0.099 percentage points
(95% CI: -0.360 to +0.527).

At K=20, it retrieved nine additional eligible trials,
but the confidence interval also included zero.

**Decision:** Keep full-note MPNet. Multi-query retrieval
adds computation without a clear improvement in recall.
Runtime overhead was not measured.

Results:
[multi_query_metrics.csv](multi_query_metrics.csv),
[multi_query_bootstrap.csv](multi_query_bootstrap.csv)

## 5. Failure Analysis

### Where eligible trials are lost

Using the locally reconstructed rules-first ranking:

| Stage | Eligible pairs | Share |
|---|---:|---:|
| Removed by hard filters | 66 | 1.18% |
| Rank 1-15 | 508 | 9.12% |
| Rank 16-20 | 163 | 2.93% |
| Rank 21-50 | 830 | 14.90% |
| Rank 51-100 | 1,102 | 19.78% |
| Rank above 100 | 2,901 | 52.08% |

More than half of eligible trials rank below 100.

### Similarity scores by label

| Label | Pairs | Mean similarity |
|---|---:|---:|
| Irrelevant | 20,210 | 0.3162 |
| Relevant but excluded | 4,969 | 0.5155 |
| Eligible | 5,504 | 0.5115 |

Eligible and relevant-excluded trials receive similar
MPNet scores.

### Eligibility discrimination

| Comparison | Mean patient-level AUC | 95% CI |
|---|---:|---:|
| Eligible vs. all other trials | 0.7744 | [0.7466, 0.8013] |
| Eligible vs. relevant excluded | 0.5194 | [0.4916, 0.5472] |

Paired AUC difference: 0.2549
(95% CI: 0.2307 to 0.2799).

MPNet captures broad clinical relevance but performs
close to random when distinguishing eligible trials
from relevant-excluded trials.

This supports separating semantic retrieval from
criterion-level eligibility judging.

### Qualitative review

We reviewed ten patient-trial pairs across five selected
patients: one highly ranked relevant-excluded trial and
one missed eligible trial per patient.

Observed issues included:

- Disease severity and metastatic status.
- Treatment history and study intent.
- Lymph node involvement.
- Laboratory abnormalities.
- Potential benchmark label inconsistency.

One case showed a possible conflict between the benchmark
label and a trial's Cobb angle requirement. The original
label was preserved.

This review is exploratory, not clinical validation or
independent criterion-level annotation.

Results:
[failure_funnel.csv](failure_funnel.csv),
[similarity_by_label.csv](similarity_by_label.csv),
[failure_bootstrap.csv](failure_bootstrap.csv),
[failure_case_analysis.csv](failure_case_analysis.csv)

## 6. Engineering Decisions

| Experiment | Decision |
|---|---|
| Retrieval depth | Keep current screening budget |
| Adaptive top-K | Keep fixed top-K |
| Multi-query retrieval | Keep full-note MPNet |
| Failure analysis | Keep criterion-level judging |

Eligibility-aware retrieval is a potential direction
for future work but was not evaluated here.

No production ranking or judging behavior was changed.

## 7. Reproduce

Run all commands from the repository root using the
project's Python virtual environment.

Install dependencies:

    .venv/bin/python -m pip install -r requirements-ranker.txt
    .venv/bin/python -m pip install -r results/2026-12-07/retrieval/requirements.txt

Download development data:

    .venv/bin/python -m trialsieve trec-download --year 2021

Run fixed-depth, adaptive, and failure analyses using
the committed benchmark files:

    .venv/bin/python results/2026-12-07/retrieval/depth_analysis.py
    .venv/bin/python results/2026-12-07/retrieval/adaptive_topk.py
    .venv/bin/python results/2026-12-07/retrieval/compare_adaptive.py
    .venv/bin/python results/2026-12-07/retrieval/equal_budget.py
    .venv/bin/python results/2026-12-07/retrieval/failure_analysis.py
    .venv/bin/python results/2026-12-07/retrieval/failure_bootstrap.py

Run multi-query experiments:

    .venv/bin/python results/2026-12-07/retrieval/prepare_embeddings.py
    .venv/bin/python results/2026-12-07/retrieval/validate_embeddings.py
    .venv/bin/python results/2026-12-07/retrieval/multi_query.py
    .venv/bin/python results/2026-12-07/retrieval/compare_multi_query.py
    .venv/bin/python results/2026-12-07/retrieval/multi_query_bootstrap.py

Embeddings are cached in the sibling ranking-scratch
directory. Initial model downloads and embedding
computation may take several minutes.

The generated multi_query_rankings.csv is not committed
because it can be regenerated.

To rebuild the benchmark (optional):

    .venv/bin/python results/2026-12-07/retrieval/prepare_benchmark.py

Use the committed benchmark files to reproduce the
reported results. Rebuilding hard filters may produce
slightly different results depending on the local
ClinicalTrials.gov cache.

Run tests:

    .venv/bin/python -m pytest tests/test_retrieval_analysis.py -v
    .venv/bin/python -m pytest -q

Local test results:

- Retrieval tests: 21 passed in 0.40s.
- Full project suite: 232 passed in 9.49s.

## 8. Limitations

- All results are from development data.
- Confidence intervals are exploratory and not adjusted
  for multiple comparisons.
- Equal-budget allocation is a cohort-level experiment,
  not an online allocation policy.
- Screening costs are estimated using linear scaling.
- Retrieval metrics do not measure downstream judge accuracy.
- Local hard filters differ slightly from the December 4
  team evaluation.
- Qualitative findings are based on five selected patients.
- TREC relevance labels do not establish clinical eligibility.
- Reproducibility was checked locally with existing caches,
  not from an independent clean checkout.
