# Rankers on TREC 2021 dev patients 1-20 (20 patients, 1520 expert-eligible pairs)

Rules-first, as the app. 95% intervals from 1000 bootstrap resamples of patients; differences are paired against `minilm` (points for recall).

| Ranker | NDCG@10 | minus current | Recall@20 | minus current (points) | Recall@100 | minus current (points) | Top 20 per patient: right disease, eligible | NDCG@10, full list |
|---|---|---|---|---|---|---|---|---|
| `minilm` | 0.590 (0.504 to 0.667) |  | 8.9% (7.2% to 11.3%) |  | 40.7% (36.1% to 46.1%) |  | 15.8, 6.8 | 0.572 (0.487 to 0.650) |
| `bm25_patient` | 0.283 (0.191 to 0.376) | -0.306 (-0.410 to -0.194) | 4.1% (2.9% to 5.4%) | -4.8 (-7.8 to -2.7) | 20.6% (16.7% to 24.7%) | -20.1 (-26.7 to -13.8) | 8.1, 3.1 | 0.276 (0.182 to 0.371) |
| `bm25_global` | 0.382 (0.283 to 0.475) | -0.208 (-0.313 to -0.110) | 5.4% (3.8% to 7.0%) | -3.6 (-6.3 to -1.5) | 27.6% (23.2% to 32.2%) | -13.1 (-18.8 to -8.1) | 11.9, 4.1 | 0.369 (0.275 to 0.465) |
| `rrf_bm25g_minilm` | 0.535 (0.459 to 0.615) | -0.055 (-0.117 to +0.008) | 7.3% (5.7% to 9.3%) | -1.6 (-2.7 to -0.7) | 35.7% (32.0% to 40.4%) | -5.0 (-7.8 to -2.4) | 14.8, 5.5 | 0.529 (0.453 to 0.610) |
| `minilm_tcs` | 0.547 (0.457 to 0.633) | -0.043 (-0.096 to +0.014) | 9.5% (7.7% to 12.0%) | +0.5 (-1.0 to +1.9) | 40.4% (36.0% to 45.1%) | -0.3 (-2.8 to +2.2) | 14.2, 7.2 | 0.537 (0.449 to 0.623) |
| `minilm_512` | 0.568 (0.494 to 0.639) | -0.022 (-0.071 to +0.034) | 8.6% (6.9% to 11.2%) | -0.3 (-1.2 to +0.8) | 38.0% (32.8% to 43.9%) | -2.7 (-4.8 to -0.9) | 15.2, 6.5 | 0.552 (0.475 to 0.626) |
| `minilm_chunkmax` | 0.536 (0.471 to 0.597) | -0.053 (-0.125 to +0.023) | 7.3% (5.8% to 9.6%) | -1.6 (-2.7 to -0.5) | 36.8% (32.6% to 41.7%) | -3.9 (-5.8 to -1.8) | 15.2, 5.5 | 0.537 (0.470 to 0.597) |
| `rrf_minilm_tcs` | 0.588 (0.499 to 0.673) | -0.002 (-0.038 to +0.035) | 9.5% (7.8% to 11.7%) | +0.5 (-0.2 to +1.3) | 40.7% (36.5% to 45.4%) | -0.1 (-1.7 to +1.4) | 14.9, 7.2 | 0.571 (0.482 to 0.657) |
| `minilm_l12` | 0.593 (0.529 to 0.658) | +0.004 (-0.076 to +0.081) | 9.1% (7.6% to 11.2%) | +0.2 (-1.3 to +1.5) | 41.5% (37.5% to 46.5%) | +0.8 (-0.5 to +2.1) | 15.6, 7.0 | 0.571 (0.505 to 0.633) |
| `mpnet` | 0.605 (0.533 to 0.675) | +0.015 (-0.045 to +0.086) | 10.1% (7.9% to 13.1%) | +1.1 (-0.3 to +2.7) | 42.7% (38.2% to 48.4%) | +2.0 (-1.4 to +5.4) | 15.9, 7.7 | 0.593 (0.517 to 0.668) |
| `minilm_mpnet50` | 0.586 (0.519 to 0.652) | -0.004 (-0.055 to +0.046) | 9.3% (7.3% to 12.0%) | +0.3 (-0.6 to +1.6) | 40.7% (36.1% to 46.1%) | +0.0 (+0.0 to +0.0) | 15.9, 7.0 | n/a |
| `minilm_mpnet100` | 0.596 (0.527 to 0.665) | +0.007 (-0.054 to +0.072) | 9.7% (7.6% to 12.6%) | +0.7 (-0.5 to +2.2) | 40.7% (36.1% to 46.1%) | +0.0 (+0.0 to +0.0) | 15.9, 7.3 | n/a |
| `multiqa_minilm` | 0.523 (0.433 to 0.624) | -0.066 (-0.170 to +0.030) | 8.5% (7.0% to 10.2%) | -0.5 (-2.9 to +1.3) | 34.3% (30.1% to 39.1%) | -6.4 (-9.8 to -3.4) | 13.7, 6.5 | 0.511 (0.421 to 0.611) |
| `bge_small` | 0.515 (0.445 to 0.587) | -0.074 (-0.170 to +0.016) | 7.8% (6.7% to 9.0%) | -1.2 (-3.0 to +0.2) | 38.9% (34.5% to 43.7%) | -1.8 (-4.5 to +0.6) | 14.2, 5.9 | 0.510 (0.436 to 0.584) |
| `bge_base` | 0.533 (0.462 to 0.604) | -0.057 (-0.126 to +0.009) | 8.4% (6.8% to 10.2%) | -0.5 (-2.4 to +1.0) | 38.3% (34.1% to 43.6%) | -2.4 (-5.3 to +0.9) | 14.8, 6.4 | 0.522 (0.457 to 0.584) |
| `medcpt` | 0.457 (0.360 to 0.560) | -0.132 (-0.221 to -0.044) | 7.2% (5.6% to 8.8%) | -1.7 (-3.9 to -0.3) | 35.1% (31.3% to 39.0%) | -5.7 (-9.4 to -2.2) | 13.0, 5.5 | 0.441 (0.351 to 0.543) |
| `rrf_minilm_medcpt` | 0.556 (0.473 to 0.646) | -0.034 (-0.113 to +0.042) | 7.9% (6.4% to 9.7%) | -1.1 (-2.5 to +0.0) | 38.8% (34.1% to 43.9%) | -1.9 (-3.6 to -0.5) | 14.8, 6.0 | 0.559 (0.470 to 0.654) |
| `medcpt_ce_all` | 0.571 (0.483 to 0.657) | -0.019 (-0.096 to +0.057) | 9.1% (7.0% to 11.7%) | +0.1 (-1.4 to +1.7) | 41.1% (35.0% to 48.2%) | +0.3 (-3.5 to +4.3) | 15.3, 6.9 | 0.571 (0.487 to 0.659) |
| `minilm_ce50` | 0.600 (0.525 to 0.680) | +0.011 (-0.065 to +0.093) | 9.4% (7.3% to 12.3%) | +0.5 (-0.8 to +1.9) | 40.7% (36.1% to 46.1%) | +0.0 (+0.0 to +0.0) | 16.1, 7.2 | n/a |
| `minilm_ce100` | 0.609 (0.538 to 0.683) | +0.020 (-0.053 to +0.096) | 9.3% (7.4% to 12.0%) | +0.4 (-1.1 to +1.8) | 40.7% (36.1% to 46.1%) | +0.0 (+0.0 to +0.0) | 16.0, 7.1 | n/a |
| `msmarco_ce_all` | 0.437 (0.344 to 0.532) | -0.153 (-0.291 to -0.020) | 7.6% (6.3% to 9.2%) | -1.3 (-4.2 to +1.1) | 34.5% (30.3% to 39.7%) | -6.2 (-12.6 to -0.7) | 12.7, 5.8 | 0.416 (0.321 to 0.513) |
| `minilm_msce50` | 0.519 (0.439 to 0.596) | -0.071 (-0.172 to +0.028) | 9.1% (7.6% to 11.0%) | +0.1 (-0.9 to +1.0) | 40.7% (36.1% to 46.1%) | +0.0 (+0.0 to +0.0) | 14.4, 6.9 | n/a |
| `minilm_msce100` | 0.454 (0.361 to 0.550) | -0.136 (-0.258 to -0.020) | 7.7% (6.4% to 9.2%) | -1.2 (-3.4 to +0.5) | 40.7% (36.1% to 46.1%) | +0.0 (+0.0 to +0.0) | 13.8, 5.8 | n/a |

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
