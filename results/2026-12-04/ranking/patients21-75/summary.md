# Rankers on TREC 2021 dev patients 21-75 (55 patients, 4050 expert-eligible pairs)

Rules-first, as the app. 95% intervals from 1000 bootstrap resamples of patients; differences are paired against `minilm` (points for recall).

| Ranker | NDCG@10 | minus current | Recall@20 | minus current (points) | Recall@100 | minus current (points) | Top 20 per patient: right disease, eligible | NDCG@10, full list |
|---|---|---|---|---|---|---|---|---|
| `minilm` | 0.632 (0.566 to 0.698) |  | 11.9% (10.0% to 14.1%) |  | 47.4% (42.1% to 53.4%) |  | 14.7, 8.7 | 0.603 (0.546 to 0.664) |
| `bm25_patient` | 0.240 (0.180 to 0.300) | -0.391 (-0.465 to -0.319) | 3.7% (2.6% to 4.7%) | -8.2 (-10.3 to -6.4) | 20.5% (17.2% to 23.9%) | -26.9 (-31.9 to -22.2) | 6.2, 2.7 | 0.228 (0.177 to 0.283) |
| `bm25_global` | 0.377 (0.305 to 0.449) | -0.255 (-0.328 to -0.188) | 6.0% (4.5% to 7.5%) | -5.9 (-7.9 to -4.3) | 26.9% (22.5% to 31.3%) | -20.4 (-24.5 to -16.9) | 9.3, 4.4 | 0.355 (0.286 to 0.425) |
| `rrf_bm25g_minilm` | 0.573 (0.511 to 0.634) | -0.058 (-0.095 to -0.023) | 10.2% (8.5% to 12.1%) | -1.6 (-2.7 to -0.7) | 39.3% (34.3% to 44.8%) | -8.1 (-10.2 to -6.4) | 13.7, 7.5 | 0.548 (0.491 to 0.606) |
| `minilm_tcs` | 0.613 (0.551 to 0.671) | -0.019 (-0.050 to +0.011) | 11.4% (9.5% to 13.6%) | -0.5 (-1.3 to +0.3) | 47.7% (42.9% to 53.1%) | +0.3 (-1.1 to +1.5) | 14.0, 8.4 | 0.585 (0.527 to 0.642) |
| `minilm_512` | 0.617 (0.559 to 0.675) | -0.015 (-0.042 to +0.012) | 11.8% (10.1% to 13.9%) | -0.0 (-0.7 to +0.5) | 47.0% (42.1% to 52.6%) | -0.4 (-1.3 to +0.5) | 14.6, 8.7 | 0.589 (0.536 to 0.644) |
| `minilm_chunkmax` | 0.625 (0.560 to 0.685) | -0.007 (-0.036 to +0.020) | 11.4% (9.6% to 13.5%) | -0.4 (-1.1 to +0.2) | 45.0% (39.8% to 50.5%) | -2.4 (-3.6 to -1.2) | 14.5, 8.4 | 0.593 (0.530 to 0.652) |
| `rrf_minilm_tcs` | 0.617 (0.552 to 0.679) | -0.015 (-0.039 to +0.008) | 11.5% (9.8% to 13.6%) | -0.3 (-0.9 to +0.3) | 47.7% (42.7% to 53.4%) | +0.3 (-0.4 to +1.0) | 14.4, 8.5 | 0.596 (0.539 to 0.653) |
| `minilm_l12` | 0.635 (0.575 to 0.691) | +0.004 (-0.031 to +0.039) | 12.3% (10.2% to 15.0%) | +0.4 (-0.4 to +1.4) | 50.0% (44.8% to 55.9%) | +2.6 (+1.4 to +3.8) | 15.1, 9.1 | 0.600 (0.549 to 0.652) |
| `mpnet` | 0.673 (0.619 to 0.722) | +0.041 (+0.002 to +0.079) | 12.8% (10.8% to 15.4%) | +0.9 (-0.1 to +1.9) | 48.2% (43.0% to 54.4%) | +0.9 (-0.5 to +2.4) | 15.4, 9.4 | 0.644 (0.592 to 0.696) |
| `minilm_mpnet50` | 0.667 (0.612 to 0.721) | +0.035 (+0.001 to +0.072) | 12.6% (10.6% to 15.1%) | +0.7 (+0.0 to +1.5) | 47.4% (42.1% to 53.4%) | +0.0 (+0.0 to +0.0) | 15.5, 9.3 | n/a |
| `minilm_mpnet100` | 0.672 (0.616 to 0.722) | +0.040 (+0.000 to +0.079) | 12.6% (10.5% to 15.2%) | +0.7 (-0.2 to +1.8) | 47.4% (42.1% to 53.4%) | +0.0 (+0.0 to +0.0) | 15.6, 9.3 | n/a |
| `multiqa_minilm` | 0.568 (0.496 to 0.634) | -0.063 (-0.117 to -0.016) | 10.6% (8.7% to 12.5%) | -1.3 (-2.4 to -0.3) | 42.7% (37.9% to 47.6%) | -4.7 (-7.4 to -2.4) | 13.8, 7.8 | 0.523 (0.458 to 0.584) |
| `bge_small` | 0.616 (0.558 to 0.675) | -0.016 (-0.059 to +0.027) | 11.6% (9.8% to 13.8%) | -0.3 (-1.2 to +0.7) | 45.3% (40.3% to 51.1%) | -2.0 (-4.0 to -0.3) | 14.6, 8.5 | 0.588 (0.537 to 0.641) |
| `bge_base` | 0.611 (0.551 to 0.666) | -0.020 (-0.057 to +0.015) | 11.6% (9.5% to 14.1%) | -0.3 (-1.4 to +0.8) | 45.0% (39.7% to 51.0%) | -2.4 (-4.3 to -0.6) | 14.9, 8.5 | 0.591 (0.537 to 0.645) |
| `medcpt` | 0.502 (0.447 to 0.553) | -0.130 (-0.192 to -0.076) | 9.1% (7.5% to 10.9%) | -2.8 (-4.1 to -1.6) | 38.3% (33.6% to 43.8%) | -9.1 (-12.0 to -6.6) | 12.5, 6.7 | 0.470 (0.422 to 0.521) |
| `rrf_minilm_medcpt` | 0.612 (0.557 to 0.664) | -0.020 (-0.052 to +0.009) | 11.2% (9.3% to 13.5%) | -0.7 (-1.3 to -0.1) | 44.6% (39.5% to 50.4%) | -2.8 (-4.2 to -1.6) | 14.7, 8.3 | 0.567 (0.514 to 0.620) |
| `medcpt_ce_all` | 0.627 (0.560 to 0.684) | -0.005 (-0.045 to +0.031) | 12.2% (10.2% to 14.8%) | +0.3 (-0.6 to +1.2) | 45.5% (40.0% to 51.5%) | -1.9 (-3.8 to +0.1) | 15.2, 9.0 | 0.599 (0.539 to 0.653) |
| `minilm_ce50` | 0.646 (0.586 to 0.700) | +0.015 (-0.017 to +0.044) | 12.4% (10.3% to 14.9%) | +0.5 (-0.2 to +1.3) | 47.4% (42.1% to 53.4%) | +0.0 (+0.0 to +0.0) | 15.5, 9.1 | n/a |
| `minilm_ce100` | 0.639 (0.582 to 0.693) | +0.007 (-0.028 to +0.038) | 12.5% (10.6% to 15.1%) | +0.7 (-0.2 to +1.5) | 47.4% (42.1% to 53.4%) | +0.0 (+0.0 to +0.0) | 15.5, 9.2 | n/a |
| `msmarco_ce_all` | 0.451 (0.379 to 0.526) | -0.180 (-0.258 to -0.109) | 8.4% (7.1% to 10.1%) | -3.4 (-5.2 to -1.9) | 37.1% (32.7% to 42.2%) | -10.3 (-14.8 to -6.2) | 11.1, 6.2 | 0.420 (0.350 to 0.490) |
| `minilm_msce50` | 0.564 (0.494 to 0.630) | -0.068 (-0.121 to -0.018) | 10.8% (9.2% to 12.7%) | -1.1 (-2.2 to -0.1) | 47.4% (42.1% to 53.4%) | +0.0 (+0.0 to +0.0) | 14.1, 8.0 | n/a |
| `minilm_msce100` | 0.546 (0.477 to 0.608) | -0.086 (-0.148 to -0.026) | 10.3% (8.9% to 11.9%) | -1.5 (-3.0 to -0.3) | 47.4% (42.1% to 53.4%) | +0.0 (+0.0 to +0.0) | 13.6, 7.6 | n/a |

Right disease: TREC label 1 or 2. NDCG@10 of the full list (before the code rules) is the Nov 21 measure; it is n/a for the rerankers, which reorder the top of the rules-first list as the app would.

| Ranker | What |
|---|---|
| `minilm` | Current: MiniLM, title + conditions + summary + criteria, first 256 word pieces |
| `bm25_patient` | Keyword search, one index per patient (the committed baseline file) |
| `bm25_global` | Keyword search, one index over all 26,162 trials |
| `rrf_bm25g_minilm` | Reciprocal rank fusion (k 60) of bm25_global and minilm |
| `minilm_tcs` | MiniLM, title + conditions + summary only (no criteria) |
| `minilm_512` | MiniLM, current text, 512 word pieces instead of 256 |
| `minilm_chunkmax` | MiniLM, best of title + conditions + each 150-word window |
| `rrf_minilm_tcs` | Reciprocal rank fusion (k 60) of minilm and minilm_tcs (two views of the trial) |
| `minilm_l12` | all-MiniLM-L12-v2 (33M, 12 layers, same training as the current model), current text, 256 |
| `mpnet` | all-mpnet-base-v2 (110M, same training data), current text, 384 word pieces |
| `minilm_mpnet50` | minilm, then its top 50 reordered by mpnet |
| `minilm_mpnet100` | minilm, then its top 100 reordered by mpnet |
| `multiqa_minilm` | multi-qa-MiniLM-L6-cos-v1 (22M, trained for question to passage search), current text, 512 |
| `bge_small` | BGE small v1.5 (33M), current text, 512 word pieces |
| `bge_base` | BGE base v1.5 (110M), current text, 512 word pieces |
| `medcpt` | MedCPT query encoder (note) and article encoder (title; conditions, summary, criteria), 512 word pieces |
| `rrf_minilm_medcpt` | Reciprocal rank fusion (k 60) of minilm and medcpt |
| `medcpt_ce_all` | MedCPT cross-encoder on every candidate (note, trial text), 512 |
| `minilm_ce50` | minilm, then its top 50 reranked by MedCPT's cross-encoder |
| `minilm_ce100` | minilm, then its top 100 reranked by MedCPT's cross-encoder |
| `msmarco_ce_all` | MS MARCO MiniLM-L6 cross-encoder (22M, web search) on every candidate, 512 |
| `minilm_msce50` | minilm, then its top 50 reranked by the MS MARCO cross-encoder |
| `minilm_msce100` | minilm, then its top 100 reranked by the MS MARCO cross-encoder |
