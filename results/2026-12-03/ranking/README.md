# Ranking: MPNet replaces MiniLM in the app and the evals (Dec 3)

Workstream 1. Every number is on TREC 2021 dev patients, ranking only: no model calls and
no TREC 2022 label. 95% intervals come from 1,000 bootstrap resamples of patients; each
alternative is compared with the current ranker on the same resamples (paired).

## In short

- **The app and the evals now rank with MPNet** (all-mpnet-base-v2), MiniLM's
  110M-parameter sibling, trained on the same data and run through the same code. Of 21
  alternatives it led on patients 1-20, where choices were made: ahead of MiniLM on all
  three measures, and first on both recalls. On patients 21-75, kept for the check, it
  ordered the top 10 better than MiniLM: NDCG@10 +0.041 (95% CI +0.002 to +0.079), recall@20
  +0.9 points (-0.1 to +1.9).
- **On all 75 dev patients**: NDCG@10 0.655 against 0.620 (+0.034, +0.001 to +0.066; better
  for 45 patients, worse for 28); recall@20 12.0% against 11.1% (+1.0 points, +0.2 to +1.9),
  so a patient's top 20 holds 8.9 expert-eligible trials instead of 8.2; recall@100 46.7%
  against 45.6% (+1.2, -0.2 to +2.6).
- **Cost**: ranking a screen of 194 trials takes 5.6 s on this Mac's GPU, the app's default
  on a Mac, instead of 0.5 s, and 15.2 s on its CPU instead of 1.6 s. With the judge's 15 s
  a screen stays well under 2 minutes (about 32 s on the CPU). The model loads in under a
  second once torch is imported (about 3 s), and downloads 438 MB the first time instead of
  91 MB. No new package: `requirements-ranker.txt` is unchanged.
- **No other approach clearly beat MiniLM.** Keyword search, fusions, other trial text, BGE,
  NCBI's MedCPT and two cross-encoders tie or lose on patients 1-20; MedCPT's encoders and
  keyword search lose clearly. MPNet run on only MiniLM's top 50 or 100 comes close to MPNet
  alone.
- **A ranker reads the disease, not the eligibility.** MiniLM already fills its top 20 with
  trials for the right disease (15.0 of 20 on average; MPNet 15.6). Of those, 55% are
  eligible (MPNet 57%), against 53% of all the right-disease trials the code rules keep.
  Telling eligible from excluded is the judge's job, so any ranker's gain in the top 20 is
  small. Judging more trials is the larger lever: with MPNet the app's top 15 holds 6.8
  eligible trials per patient, the top 20 8.9 and the top 40 16.3, at about a quarter of a
  cent per extra trial judged.
- **How the pick happened**: a first pick, made with CPU timings that turned out 4 times too
  slow, failed the check on 21-75. With correct timings the same rule picks MPNet, which we
  had already noted as the best on 1-20. We saw the 21-75 numbers before redoing the
  timings, so read the check as weaker than a single untouched test (details below). MPNet
  is ahead of MiniLM on both halves of the patients.

## How we measured

- Rules-first, as the app runs: the age and sex rules in code drop trials, then the ranker
  orders the rest (`trialsieve/evaluate.py` does the same; 417 of 476 judged trials stay for
  the median patient).
- **NDCG@10** of that list, with the ideal order from every judged trial, as `evaluate`.
- **Recall@20 and recall@100**: the share of expert-eligible pairs inside each patient's top
  20 or top 100, pooled over patients as the missed-patients funnel counts them (pairs the
  rules drop count as missed). Patients have 74 eligible trials on average, so recall@20 can
  reach at most 25.5%; a ranker that put every right-disease trial (TREC label 1 or 2)
  first, in random order, would reach 15.0% (recall@100: 61.3%).
- Every ranker reads TrialGPT 2.0's text for each judged trial, as `trec-rank` does. Ranking
  reads no labels; scoring reads the labels of the patients asked for, and no others.
- **Choices were made on dev patients 1-20 only.** The best was to be checked once on
  patients 21-75, which no ranking choice had used, and shipped if the paired interval
  excludes zero on recall@20 or NDCG@10, the other's interval does not lie wholly below
  zero, and a screen stays well under 2 minutes on a laptop CPU.

## The current ranker (MiniLM), all 75 dev patients

| Measure | Value (95% CI) |
|---|---|
| NDCG@10, rules-first | 0.620 (0.563 to 0.677) |
| NDCG@10, full list (the Nov 21 number) | 0.594 (0.545 to 0.646) |
| Recall@20 | 11.1% (9.6% to 12.8%): 617 of 5,570 eligible pairs |
| Recall@100 | 45.6% (41.5% to 50.3%): 2,538 of 5,570 |

These match `results/2026-12-03/evals/dev_mock_rules-first_top20` exactly, and the MiniLM
ranking this harness builds is the committed `trec2021_embeddings.csv`, trial for trial.

## What we tried

| Ranker | What | Extra download |
|---|---|---|
| `minilm` (current) | all-MiniLM-L6-v2 on title, conditions, summary and criteria; reads the first 256 word pieces | (91 MB, already used) |
| `bm25_global` | keyword search, one index over all 26,162 dev trials instead of one per patient | none |
| `rrf_bm25g_minilm` | reciprocal rank fusion (k 60) of `bm25_global` and `minilm` | none |
| `minilm_tcs` | MiniLM on title, conditions and summary only | none |
| `minilm_512` | MiniLM reading 512 word pieces instead of 256 | none |
| `minilm_chunkmax` | MiniLM, best match over title and conditions plus each 150-word window of the text | none |
| `rrf_minilm_tcs` | fusion of `minilm` and `minilm_tcs` | none |
| `minilm_l12` | all-MiniLM-L12-v2: 12 layers instead of 6, same training; 256 word pieces | 134 MB |
| `mpnet` (shipped) | all-mpnet-base-v2: 110M parameters, same training data; 384 word pieces | 438 MB |
| `minilm_mpnet50`, `minilm_mpnet100` | `minilm`, then its top 50 or 100 reordered by `mpnet` | 438 MB |
| `multiqa_minilm` | multi-qa-MiniLM-L6: MiniLM trained to match questions to passages; 512 word pieces | 91 MB |
| `bge_small`, `bge_base` | BGE v1.5 search embeddings, 33M and 110M parameters; 512 word pieces | 134 / 438 MB |
| `medcpt` | NCBI's MedCPT: query encoder on the note, article encoder on the trial; 512 word pieces | 876 MB |
| `rrf_minilm_medcpt` | fusion of `minilm` and `medcpt` | 876 MB |
| `medcpt_ce_all` | MedCPT's cross-encoder reads the note and each trial together, every trial | 438 MB |
| `minilm_ce50`, `minilm_ce100` | `minilm`, then its top 50 or 100 reordered by MedCPT's cross-encoder | 438 MB |
| `msmarco_ce_all` | a small web-search cross-encoder (MS MARCO MiniLM-L6), every trial | 91 MB |
| `minilm_msce50`, `minilm_msce100` | `minilm`, then its top 50 or 100 reordered by that cross-encoder | 91 MB |

Fusion is reciprocal rank fusion with k 60, the usual setting; no weight was tuned. The
rerankers reorder the top of the rules-first list, as the app would. All of these models
run with packages already in `requirements-ranker.txt` (transformers, sentence-transformers).
The committed keyword baseline, one index per patient, is in the tables as `bm25_patient`.

## Results on patients 1-20 (where choices were made)

20 patients, 1,520 expert-eligible pairs. "Minus current" is paired against MiniLM. The
last column is per patient: how many of the top 20 are for the right disease (TREC label 1
or 2), and how many are eligible (label 2).

| Ranker | NDCG@10 | minus current | Recall@20 | minus current, points | Recall@100 | minus current, points | Top 20: right disease, eligible |
|---|---|---|---|---|---|---|---|
| `minilm` (current) | 0.590 (0.504 to 0.667) |  | 8.9% (7.2% to 11.3%) |  | 40.7% (36.1% to 46.1%) |  | 15.8, 6.8 |
| `minilm_l12` | 0.593 (0.529 to 0.658) | +0.004 (-0.076 to +0.081) | 9.1% (7.6% to 11.2%) | +0.2 (-1.3 to +1.5) | 41.5% (37.5% to 46.5%) | +0.8 (-0.5 to +2.1) | 15.6, 7.0 |
| `rrf_minilm_tcs` | 0.588 (0.499 to 0.673) | -0.002 (-0.038 to +0.035) | 9.5% (7.8% to 11.7%) | +0.5 (-0.2 to +1.3) | 40.7% (36.5% to 45.4%) | -0.1 (-1.7 to +1.4) | 14.9, 7.2 |
| `minilm_tcs` | 0.547 (0.457 to 0.633) | -0.043 (-0.096 to +0.014) | 9.5% (7.7% to 12.0%) | +0.5 (-1.0 to +1.9) | 40.4% (36.0% to 45.1%) | -0.3 (-2.8 to +2.2) | 14.2, 7.2 |
| `minilm_512` | 0.568 (0.494 to 0.639) | -0.022 (-0.071 to +0.034) | 8.6% (6.9% to 11.2%) | -0.3 (-1.2 to +0.8) | 38.0% (32.8% to 43.9%) | -2.7 (-4.8 to -0.9) | 15.2, 6.5 |
| `mpnet` | 0.605 (0.533 to 0.675) | +0.015 (-0.045 to +0.086) | 10.1% (7.9% to 13.1%) | +1.1 (-0.3 to +2.7) | 42.7% (38.2% to 48.4%) | +2.0 (-1.4 to +5.4) | 15.9, 7.7 |
| `minilm_mpnet50` | 0.586 (0.519 to 0.652) | -0.004 (-0.055 to +0.046) | 9.3% (7.3% to 12.0%) | +0.3 (-0.6 to +1.6) | 40.7% (36.1% to 46.1%) | +0.0 (+0.0 to +0.0) | 15.9, 7.0 |
| `minilm_mpnet100` | 0.596 (0.527 to 0.665) | +0.007 (-0.054 to +0.072) | 9.7% (7.6% to 12.6%) | +0.7 (-0.5 to +2.2) | 40.7% (36.1% to 46.1%) | +0.0 (+0.0 to +0.0) | 15.9, 7.3 |
| `bge_base` | 0.533 (0.462 to 0.604) | -0.057 (-0.126 to +0.009) | 8.4% (6.8% to 10.2%) | -0.5 (-2.4 to +1.0) | 38.3% (34.1% to 43.6%) | -2.4 (-5.3 to +0.9) | 14.8, 6.4 |
| `bge_small` | 0.515 (0.445 to 0.587) | -0.074 (-0.170 to +0.016) | 7.8% (6.7% to 9.0%) | -1.2 (-3.0 to +0.2) | 38.9% (34.5% to 43.7%) | -1.8 (-4.5 to +0.6) | 14.2, 5.9 |
| `multiqa_minilm` | 0.523 (0.433 to 0.624) | -0.066 (-0.170 to +0.030) | 8.5% (7.0% to 10.2%) | -0.5 (-2.9 to +1.3) | 34.3% (30.1% to 39.1%) | -6.4 (-9.8 to -3.4) | 13.7, 6.5 |
| `minilm_chunkmax` | 0.536 (0.471 to 0.597) | -0.053 (-0.125 to +0.023) | 7.3% (5.8% to 9.6%) | -1.6 (-2.7 to -0.5) | 36.8% (32.6% to 41.7%) | -3.9 (-5.8 to -1.8) | 15.2, 5.5 |
| `rrf_minilm_medcpt` | 0.556 (0.473 to 0.646) | -0.034 (-0.113 to +0.042) | 7.9% (6.4% to 9.7%) | -1.1 (-2.5 to +0.0) | 38.8% (34.1% to 43.9%) | -1.9 (-3.6 to -0.5) | 14.8, 6.0 |
| `rrf_bm25g_minilm` | 0.535 (0.459 to 0.615) | -0.055 (-0.117 to +0.008) | 7.3% (5.7% to 9.3%) | -1.6 (-2.7 to -0.7) | 35.7% (32.0% to 40.4%) | -5.0 (-7.8 to -2.4) | 14.8, 5.5 |
| `minilm_ce50` | 0.600 (0.525 to 0.680) | +0.011 (-0.065 to +0.093) | 9.4% (7.3% to 12.3%) | +0.5 (-0.8 to +1.9) | 40.7% (36.1% to 46.1%) | +0.0 (+0.0 to +0.0) | 16.1, 7.2 |
| `minilm_ce100` | 0.609 (0.538 to 0.683) | +0.020 (-0.053 to +0.096) | 9.3% (7.4% to 12.0%) | +0.4 (-1.1 to +1.8) | 40.7% (36.1% to 46.1%) | +0.0 (+0.0 to +0.0) | 16.0, 7.1 |
| `medcpt_ce_all` | 0.571 (0.483 to 0.657) | -0.019 (-0.096 to +0.057) | 9.1% (7.0% to 11.7%) | +0.1 (-1.4 to +1.7) | 41.1% (35.0% to 48.2%) | +0.3 (-3.5 to +4.3) | 15.3, 6.9 |
| `medcpt` | 0.457 (0.360 to 0.560) | -0.132 (-0.221 to -0.044) | 7.2% (5.6% to 8.8%) | -1.7 (-3.9 to -0.3) | 35.1% (31.3% to 39.0%) | -5.7 (-9.4 to -2.2) | 13.0, 5.5 |
| `minilm_msce50` | 0.519 (0.439 to 0.596) | -0.071 (-0.172 to +0.028) | 9.1% (7.6% to 11.0%) | +0.1 (-0.9 to +1.0) | 40.7% (36.1% to 46.1%) | +0.0 (+0.0 to +0.0) | 14.4, 6.9 |
| `minilm_msce100` | 0.454 (0.361 to 0.550) | -0.136 (-0.258 to -0.020) | 7.7% (6.4% to 9.2%) | -1.2 (-3.4 to +0.5) | 40.7% (36.1% to 46.1%) | +0.0 (+0.0 to +0.0) | 13.8, 5.8 |
| `msmarco_ce_all` | 0.437 (0.344 to 0.532) | -0.153 (-0.291 to -0.020) | 7.6% (6.3% to 9.2%) | -1.3 (-4.2 to +1.1) | 34.5% (30.3% to 39.7%) | -6.2 (-12.6 to -0.7) | 12.7, 5.8 |
| `bm25_global` | 0.382 (0.283 to 0.475) | -0.208 (-0.313 to -0.110) | 5.4% (3.8% to 7.0%) | -3.6 (-6.3 to -1.5) | 27.6% (23.2% to 32.2%) | -13.1 (-18.8 to -8.1) | 11.9, 4.1 |
| `bm25_patient` | 0.283 (0.191 to 0.376) | -0.306 (-0.410 to -0.194) | 4.1% (2.9% to 5.4%) | -4.8 (-7.8 to -2.7) | 20.6% (16.7% to 24.7%) | -20.1 (-26.7 to -13.8) | 8.1, 3.1 |

## The check on patients 21-75

55 patients, 4,050 expert-eligible pairs. No ranker was built or tuned on them, but we saw
them before the timings were redone (next section). MPNet, the pick, passes the rule:
NDCG@10 +0.041 (+0.002 to +0.079), better for 34 patients and worse for 19; recall@20 +0.9
points (-0.1 to +1.9). The other rankers are shown for information only: picking one of
them after seeing this table would be choosing on the check set.

| Ranker | NDCG@10 | minus current | Recall@20 | minus current, points | Recall@100 | minus current, points | Top 20: right disease, eligible |
|---|---|---|---|---|---|---|---|
| `minilm` (current) | 0.632 (0.566 to 0.698) |  | 11.9% (10.0% to 14.1%) |  | 47.4% (42.1% to 53.4%) |  | 14.7, 8.7 |
| `minilm_l12` | 0.635 (0.575 to 0.691) | +0.004 (-0.031 to +0.039) | 12.3% (10.2% to 15.0%) | +0.4 (-0.4 to +1.4) | 50.0% (44.8% to 55.9%) | +2.6 (+1.4 to +3.8) | 15.1, 9.1 |
| `rrf_minilm_tcs` | 0.617 (0.552 to 0.679) | -0.015 (-0.039 to +0.008) | 11.5% (9.8% to 13.6%) | -0.3 (-0.9 to +0.3) | 47.7% (42.7% to 53.4%) | +0.3 (-0.4 to +1.0) | 14.4, 8.5 |
| `minilm_tcs` | 0.613 (0.551 to 0.671) | -0.019 (-0.050 to +0.011) | 11.4% (9.5% to 13.6%) | -0.5 (-1.3 to +0.3) | 47.7% (42.9% to 53.1%) | +0.3 (-1.1 to +1.5) | 14.0, 8.4 |
| `minilm_512` | 0.617 (0.559 to 0.675) | -0.015 (-0.042 to +0.012) | 11.8% (10.1% to 13.9%) | -0.0 (-0.7 to +0.5) | 47.0% (42.1% to 52.6%) | -0.4 (-1.3 to +0.5) | 14.6, 8.7 |
| `mpnet` | 0.673 (0.619 to 0.722) | +0.041 (+0.002 to +0.079) | 12.8% (10.8% to 15.4%) | +0.9 (-0.1 to +1.9) | 48.2% (43.0% to 54.4%) | +0.9 (-0.5 to +2.4) | 15.4, 9.4 |
| `minilm_mpnet50` | 0.667 (0.612 to 0.721) | +0.035 (+0.001 to +0.072) | 12.6% (10.6% to 15.1%) | +0.7 (+0.0 to +1.5) | 47.4% (42.1% to 53.4%) | +0.0 (+0.0 to +0.0) | 15.5, 9.3 |
| `minilm_mpnet100` | 0.672 (0.616 to 0.722) | +0.040 (+0.000 to +0.079) | 12.6% (10.5% to 15.2%) | +0.7 (-0.2 to +1.8) | 47.4% (42.1% to 53.4%) | +0.0 (+0.0 to +0.0) | 15.6, 9.3 |
| `bge_base` | 0.611 (0.551 to 0.666) | -0.020 (-0.057 to +0.015) | 11.6% (9.5% to 14.1%) | -0.3 (-1.4 to +0.8) | 45.0% (39.7% to 51.0%) | -2.4 (-4.3 to -0.6) | 14.9, 8.5 |
| `bge_small` | 0.616 (0.558 to 0.675) | -0.016 (-0.059 to +0.027) | 11.6% (9.8% to 13.8%) | -0.3 (-1.2 to +0.7) | 45.3% (40.3% to 51.1%) | -2.0 (-4.0 to -0.3) | 14.6, 8.5 |
| `multiqa_minilm` | 0.568 (0.496 to 0.634) | -0.063 (-0.117 to -0.016) | 10.6% (8.7% to 12.5%) | -1.3 (-2.4 to -0.3) | 42.7% (37.9% to 47.6%) | -4.7 (-7.4 to -2.4) | 13.8, 7.8 |
| `minilm_chunkmax` | 0.625 (0.560 to 0.685) | -0.007 (-0.036 to +0.020) | 11.4% (9.6% to 13.5%) | -0.4 (-1.1 to +0.2) | 45.0% (39.8% to 50.5%) | -2.4 (-3.6 to -1.2) | 14.5, 8.4 |
| `rrf_minilm_medcpt` | 0.612 (0.557 to 0.664) | -0.020 (-0.052 to +0.009) | 11.2% (9.3% to 13.5%) | -0.7 (-1.3 to -0.1) | 44.6% (39.5% to 50.4%) | -2.8 (-4.2 to -1.6) | 14.7, 8.3 |
| `rrf_bm25g_minilm` | 0.573 (0.511 to 0.634) | -0.058 (-0.095 to -0.023) | 10.2% (8.5% to 12.1%) | -1.6 (-2.7 to -0.7) | 39.3% (34.3% to 44.8%) | -8.1 (-10.2 to -6.4) | 13.7, 7.5 |
| `minilm_ce50` | 0.646 (0.586 to 0.700) | +0.015 (-0.017 to +0.044) | 12.4% (10.3% to 14.9%) | +0.5 (-0.2 to +1.3) | 47.4% (42.1% to 53.4%) | +0.0 (+0.0 to +0.0) | 15.5, 9.1 |
| `minilm_ce100` | 0.639 (0.582 to 0.693) | +0.007 (-0.028 to +0.038) | 12.5% (10.6% to 15.1%) | +0.7 (-0.2 to +1.5) | 47.4% (42.1% to 53.4%) | +0.0 (+0.0 to +0.0) | 15.5, 9.2 |
| `medcpt_ce_all` | 0.627 (0.560 to 0.684) | -0.005 (-0.045 to +0.031) | 12.2% (10.2% to 14.8%) | +0.3 (-0.6 to +1.2) | 45.5% (40.0% to 51.5%) | -1.9 (-3.8 to +0.1) | 15.2, 9.0 |
| `medcpt` | 0.502 (0.447 to 0.553) | -0.130 (-0.192 to -0.076) | 9.1% (7.5% to 10.9%) | -2.8 (-4.1 to -1.6) | 38.3% (33.6% to 43.8%) | -9.1 (-12.0 to -6.6) | 12.5, 6.7 |
| `minilm_msce50` | 0.564 (0.494 to 0.630) | -0.068 (-0.121 to -0.018) | 10.8% (9.2% to 12.7%) | -1.1 (-2.2 to -0.1) | 47.4% (42.1% to 53.4%) | +0.0 (+0.0 to +0.0) | 14.1, 8.0 |
| `minilm_msce100` | 0.546 (0.477 to 0.608) | -0.086 (-0.148 to -0.026) | 10.3% (8.9% to 11.9%) | -1.5 (-3.0 to -0.3) | 47.4% (42.1% to 53.4%) | +0.0 (+0.0 to +0.0) | 13.6, 7.6 |
| `msmarco_ce_all` | 0.451 (0.379 to 0.526) | -0.180 (-0.258 to -0.109) | 8.4% (7.1% to 10.1%) | -3.4 (-5.2 to -1.9) | 37.1% (32.7% to 42.2%) | -10.3 (-14.8 to -6.2) | 11.1, 6.2 |
| `bm25_global` | 0.377 (0.305 to 0.449) | -0.255 (-0.328 to -0.188) | 6.0% (4.5% to 7.5%) | -5.9 (-7.9 to -4.3) | 26.9% (22.5% to 31.3%) | -20.4 (-24.5 to -16.9) | 9.3, 4.4 |
| `bm25_patient` | 0.240 (0.180 to 0.300) | -0.391 (-0.465 to -0.319) | 3.7% (2.6% to 4.7%) | -8.2 (-10.3 to -6.4) | 20.5% (17.2% to 23.9%) | -26.9 (-31.9 to -22.2) | 6.2, 2.7 |

All 75 patients together are in `patients01-75/summary.md`.

## How the pick was made, in order

1. Every alternative ranked all 75 patients (no labels) and was scored on patients 1-20
   only, in four rounds: first the obvious options (one keyword index, fusion, the trial
   text, MedCPT, BGE), then MiniLM's siblings and a small web-search reranker, then one
   more fusion, then MPNet on MiniLM's top 50 or 100 to cut its cost.
2. The rule: pick the best on 1-20 among rankers that keep a screen well under 2 minutes
   on a laptop CPU, check it once on 21-75, ship it if it passes.
3. The first CPU timings were taken while this Mac's GPU computed other rankings, and they
   came out about 4 times too slow (MiniLM 6.4 s instead of 1.6 s, MPNet 79 s instead of
   15 s). With them MPNet looked too slow, so the pick was MiniLM's top 50 reordered by
   MedCPT's cross-encoder, the best of the rest. On 21-75 it gained NDCG@10 +0.015 (-0.017
   to +0.044) and recall@20 +0.5 points (-0.2 to +1.3): not a win.
4. A timing run on a quiet machine then gave MPNet 15 s. With correct timings the rule
   picks MPNet: on 1-20 it is ahead of MiniLM on all three measures and leads on recall@20
   and recall@100 (on NDCG@10 it is within 0.005 of the top, MiniLM's top 100 reordered by
   MedCPT's cross-encoder). On 21-75 it passes.
5. So read the check with this in mind: the 21-75 numbers were known when the timings were
   redone. The timings use no labels and the rule did not change, but this is weaker than a
   single untouched test. MPNet is ahead on both halves (NDCG@10 +0.015 on 1-20 and +0.041
   on 21-75; recall@20 +1.1 and +0.9 points), and the two cheaper ways to use it, on
   MiniLM's top 50 or 100, come next on 21-75. The held-out 2022 run on Dec 9 will be the
   untouched test.

## Why the others lose or tie

- **Keyword search** finds fewer trials for the right disease, even with one index over all
  trials (NDCG@10 0.38 against 0.59 on patients 1-20), and fusing it with MiniLM pulls
  MiniLM down.
- **More or less text does not help MiniLM.** It reads 256 word pieces, which cuts 73% of
  the trial texts and 17 of the 75 notes, but reading 512, or the best 150-word window,
  orders worse: the extra text is mostly exclusion lists and boilerplate, and MiniLM was
  trained on texts cut to 128 word pieces (so was MPNet). Title, conditions and summary
  alone order the top 10 worse. MPNet reads 384 word pieces by default.
- **Models trained to match a short question to a passage do worse** than models trained
  for general similarity between texts: BGE (with its search instruction), multi-qa
  MiniLM, the MS MARCO reranker, and NCBI's MedCPT, trained on short PubMed searches. A
  patient note is not a question; like the trial, it describes a person with a disease.
  TrialGPT fed MedCPT short keywords written by GPT-4; with no model call here, the note is
  the query, which is not what MedCPT was trained for.
- **MedCPT's cross-encoder**, reading the note and each trial together, ties MiniLM over
  every trial and gains a little reordering MiniLM's top 50 or 100 (NDCG@10 +0.011 and
  +0.020 on 1-20, +0.015 and +0.007 on 21-75); none of it is clear.

## Latency on this Mac

One screen ranks what the code rules keep: 194 of the demo patient's 200 live breast cancer
trials (`app/recordings`; long eligibility text, so most trials fill the model's window).
Each ranker ran alone, in a fresh process, with nothing else running. "Per screen" is the
median of three rankings after a first one; the app loads its model once, at start, after
importing torch (about 3 s). Apple M5 Pro, torch 2.15 with 6 CPU threads. On a Mac the app
runs the model on the Apple GPU by default; the CPU column is what a laptop without a
usable GPU would see, at best (an older laptop CPU would be slower).

| Ranker | Per screen, CPU only | Added vs current, CPU | Per screen, Apple GPU | Model load | Download |
|---|---|---|---|---|---|
| `minilm` | 1.6 s |  | 0.5 s | 0.3 s | (91 MB, already used) |
| `minilm_l12` | 3.1 s | +1.5 s | 0.9 s | 0.3 s | 134 MB |
| `multiqa_minilm` | 3.3 s | +1.8 s | 1.2 s | 0.3 s | 91 MB |
| `bge_small` | 6.5 s | +5.0 s | 1.9 s | 0.4 s | 134 MB |
| `mpnet` | 15.2 s | +13.7 s | 5.6 s | 0.3 s | 438 MB |
| `minilm_mpnet50` | 5.5 s | +4.0 s | 2.0 s | 0.5 s | 438 MB |
| `minilm_mpnet100` | 9.4 s | +7.8 s | 3.5 s | 0.5 s | 438 MB |
| `bge_base` | 18.0 s | +16.4 s | 6.0 s | 0.3 s | 438 MB |
| `medcpt` | 19.0 s | +17.4 s | 6.3 s | 0.5 s | 876 MB |
| `msmarco_ce_all` | 3.6 s | +2.0 s | 1.1 s | 0.4 s | 91 MB |
| `minilm_msce50` | 2.5 s | +0.9 s | 0.8 s | 0.6 s | 91 MB |
| `minilm_msce100` | 3.4 s | +1.8 s | 1.2 s | 0.6 s | 91 MB |
| `minilm_ce50` | 6.5 s | +4.9 s | 2.2 s | 0.6 s | 438 MB |
| `minilm_ce100` | 11.4 s | +9.8 s | 3.8 s | 0.6 s | 438 MB |
| `medcpt_ce_all` | 19.0 s | +17.4 s | 6.4 s | 0.4 s | 438 MB |

If 15 s on a laptop CPU proves too slow, MPNet on MiniLM's top 50 takes 5.5 s: on 21-75 it
kept most of MPNet's gain, but on 1-20 it did not beat MiniLM. The first timings, taken
while the GPU was computing other rankings, were about 4 times slower than these; none of
them is used here.

## What changed in the code

| Change | Where |
|---|---|
| `MPNetRanker`: `EmbeddingRanker` with all-mpnet-base-v2. `default_ranker()` loads it; the fallbacks are unchanged (nearest-first, with the reason, when sentence-transformers is missing or the model does not load) | `app/ranker.py` |
| `trec-rank` builds `trec<year>_mpnet.csv` through the app's class. `--ranker both`, the default, is keyword search and MPNet, the two files `evaluate` reads; `--ranker embeddings` remakes MiniLM's | `trialsieve/cli.py`, `trialsieve/rankers.py` |
| `evaluate` reads `trec<year>_mpnet.csv` by default (`DEFAULT_RANKING`) | `trialsieve/evaluate.py` |
| New ranking files for 2021 and 2022, made by `trec-rank --ranker mpnet` (2022 reads no label) | `data/shared/rankings/` |
| Tests: the app ranks with MPNet and `evaluate` reads that ranker's file; the evals' file is the app's own order; `trec-rank` builds it with the app's model and no labels | `tests/` |

MiniLM's files stay as they are: the evals and judge results of Dec 3
(`results/2026-12-03/evals`, `results/2026-12-03/judge`) and the missing-fact cases were
built on them (`missing_fact.py` reads `trec2021_embeddings.csv`). To rerun a result made
before this change, add `--ranking data/shared/rankings/trec2021_embeddings.csv`. A Gemini
run on the new default judges a different top 20 (9 of 20 trials in common with MiniLM's, on
average), so more than half of its calls are new: about 3 cents a patient. The demo replay
(`app/recordings`) was recorded again later on Dec 3 with MPNet, by the panel run in
`results/2026-12-03/demo-panel`.

## The pipeline with MPNet (mock judge, all 75 patients)

`evaluate --split dev --judge mock` now reads MPNet's file (`dev_mock_rules-first_top20/`).
The mock judge leaves every rule unknown, so this is the ranking stage of the missed-patients
funnel, against the evals run with MiniLM (`results/2026-12-03/evals/dev_mock_rules-first_top20`):

| Expert-eligible pairs (5,570) | MiniLM (evals run) | MPNet (now) |
|---|---|---|
| Dropped by the code rules | 67 (1.2%) | 67 (1.2%) |
| Outside the ranker's top 100 | 2,965 (53.2%) | 2,900 (52.1%) |
| Ranked 21 to 100 | 1,921 (34.5%) | 1,932 (34.7%) |
| In the top 20 (needs information: mock judge) | 617 (11.1%) | 671 (12.0%) |
| NDCG@10, full list (the Nov 21 measure) | 0.594 | 0.631 |
| Patients with an eligible trial in their top 20 | 73 of 75 | 73 of 75 |

Against keyword search, MPNet's full-list NDCG@10 is 2.61 (2.16 to 3.21) times as high
(MiniLM: 2.46), far above the plan's target of 1.10.

## Files

| File | What |
|---|---|
| `compare.py` | Builds every ranking (no labels) and scores a patient range, paired against MiniLM |
| `latency.py` | Times model load and one screen's ranking, each ranker in a fresh process |
| `patients01-20/`, `patients21-75/`, `patients01-75/` | `summary.md`, `metrics.json` (every number with its interval, and how many patients each ranker wins or loses against MiniLM), `per_patient.csv` |
| `latency.json` | Every timing, CPU and Apple GPU |
| `dev_mock_rules-first_top20/` | `evaluate --split dev --judge mock` with the new default ranking |

## Reproduce

From the repo root, with the ranker's packages (`requirements-ranker.txt`) and the TREC
2021 files. No key, no model call, no TREC 2022 label.

```bash
# The comparison: every ranker on all 75 dev patients (no labels; embeddings and rankings
# are cached outside git, in ../ranking-scratch), then the scores. One to two hours on an
# M5 Pro's GPU, most of it the 110M-parameter models; about 3 GB of model weights.
.venv/bin/python results/2026-12-03/ranking/compare.py rank
.venv/bin/python results/2026-12-03/ranking/compare.py score --patients 1-20 --out results/2026-12-03/ranking/patients01-20
.venv/bin/python results/2026-12-03/ranking/compare.py score --patients 21-75 --out results/2026-12-03/ranking/patients21-75
.venv/bin/python results/2026-12-03/ranking/compare.py score --patients all --out results/2026-12-03/ranking/patients01-75

# Latency: each ranker alone, CPU only and on the Apple GPU (run nothing else meanwhile)
.venv/bin/python results/2026-12-03/ranking/latency.py --devices cpu,mps --out results/2026-12-03/ranking/latency.json

# The shipped ranking files, through the app's class (2022 reads no label)
.venv/bin/python -m trialsieve trec-rank --year 2021 --ranker mpnet
.venv/bin/python -m trialsieve trec-rank --year 2022 --ranker mpnet

# The pipeline with the new default ranking, mock judge
.venv/bin/python -m trialsieve evaluate --split dev --judge mock --offline --out results/2026-12-03/ranking/dev_mock_rules-first_top20
```
