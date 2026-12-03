# Rankers on TREC 2021 dev patients all (75 patients, 5570 expert-eligible pairs)

Rules-first, as the app. 95% intervals from 1000 bootstrap resamples of patients; differences are paired against `minilm` (points for recall).

| Ranker | NDCG@10 | minus current | Recall@20 | minus current (points) | Recall@100 | minus current (points) | Top 20 per patient: right disease, eligible | NDCG@10, full list |
|---|---|---|---|---|---|---|---|---|
| `minilm` | 0.620 (0.563 to 0.677) |  | 11.1% (9.6% to 12.8%) |  | 45.6% (41.5% to 50.3%) |  | 15.0, 8.2 | 0.594 (0.545 to 0.646) |
| `bm25_patient` | 0.252 (0.201 to 0.307) | -0.369 (-0.434 to -0.307) | 3.8% (3.0% to 4.7%) | -7.3 (-9.1 to -5.7) | 20.5% (18.1% to 23.4%) | -25.0 (-29.6 to -21.4) | 6.7, 2.8 | 0.241 (0.196 to 0.292) |
| `bm25_global` | 0.378 (0.319 to 0.440) | -0.242 (-0.305 to -0.177) | 5.8% (4.7% to 7.0%) | -5.3 (-6.9 to -3.9) | 27.1% (23.9% to 30.7%) | -18.4 (-21.8 to -15.5) | 10.0, 4.3 | 0.358 (0.301 to 0.418) |
| `rrf_bm25g_minilm` | 0.563 (0.509 to 0.615) | -0.058 (-0.091 to -0.025) | 9.4% (8.1% to 11.1%) | -1.6 (-2.4 to -0.9) | 38.3% (34.6% to 42.7%) | -7.3 (-8.9 to -5.7) | 14.0, 7.0 | 0.543 (0.495 to 0.591) |
| `minilm_tcs` | 0.595 (0.540 to 0.648) | -0.025 (-0.053 to -0.001) | 10.9% (9.5% to 12.7%) | -0.2 (-0.9 to +0.5) | 45.7% (42.1% to 50.0%) | +0.1 (-0.9 to +1.4) | 14.1, 8.1 | 0.573 (0.520 to 0.619) |
| `minilm_512` | 0.604 (0.557 to 0.655) | -0.017 (-0.040 to +0.008) | 11.0% (9.5% to 12.7%) | -0.1 (-0.6 to +0.4) | 44.5% (40.7% to 49.2%) | -1.0 (-2.0 to -0.1) | 14.7, 8.1 | 0.579 (0.533 to 0.627) |
| `minilm_chunkmax` | 0.601 (0.551 to 0.653) | -0.019 (-0.048 to +0.011) | 10.3% (8.9% to 12.0%) | -0.8 (-1.3 to -0.1) | 42.8% (38.8% to 47.3%) | -2.8 (-3.9 to -1.8) | 14.7, 7.7 | 0.578 (0.530 to 0.631) |
| `rrf_minilm_tcs` | 0.609 (0.554 to 0.662) | -0.011 (-0.031 to +0.007) | 11.0% (9.6% to 12.8%) | -0.1 (-0.6 to +0.4) | 45.8% (42.0% to 50.5%) | +0.2 (-0.5 to +0.9) | 14.5, 8.1 | 0.589 (0.539 to 0.639) |
| `minilm_l12` | 0.624 (0.578 to 0.670) | +0.004 (-0.031 to +0.037) | 11.5% (9.9% to 13.4%) | +0.4 (-0.4 to +1.0) | 47.6% (43.6% to 52.3%) | +2.1 (+1.1 to +3.1) | 15.2, 8.5 | 0.592 (0.548 to 0.634) |
| `mpnet` | 0.655 (0.609 to 0.700) | +0.034 (+0.001 to +0.066) | 12.0% (10.5% to 14.1%) | +1.0 (+0.2 to +1.9) | 46.7% (42.6% to 51.6%) | +1.2 (-0.2 to +2.6) | 15.6, 8.9 | 0.631 (0.586 to 0.676) |
| `minilm_mpnet50` | 0.645 (0.599 to 0.694) | +0.025 (-0.004 to +0.055) | 11.7% (10.1% to 13.8%) | +0.6 (+0.0 to +1.3) | 45.6% (41.5% to 50.3%) | +0.0 (+0.0 to +0.0) | 15.6, 8.7 | n/a |
| `minilm_mpnet100` | 0.652 (0.606 to 0.699) | +0.031 (-0.002 to +0.063) | 11.8% (10.2% to 14.0%) | +0.7 (-0.0 to +1.6) | 45.6% (41.5% to 50.3%) | +0.0 (+0.0 to +0.0) | 15.7, 8.8 | n/a |
| `multiqa_minilm` | 0.556 (0.496 to 0.616) | -0.064 (-0.116 to -0.019) | 10.0% (8.8% to 11.6%) | -1.0 (-2.2 to -0.1) | 40.4% (37.0% to 44.5%) | -5.2 (-7.4 to -3.4) | 13.8, 7.5 | 0.520 (0.462 to 0.574) |
| `bge_small` | 0.589 (0.537 to 0.640) | -0.031 (-0.073 to +0.007) | 10.6% (9.2% to 12.1%) | -0.5 (-1.4 to +0.2) | 43.6% (39.7% to 48.2%) | -2.0 (-3.4 to -0.7) | 14.5, 7.8 | 0.567 (0.519 to 0.615) |
| `bge_base` | 0.590 (0.540 to 0.639) | -0.030 (-0.068 to +0.003) | 10.7% (9.2% to 12.6%) | -0.4 (-1.3 to +0.5) | 43.1% (39.2% to 47.9%) | -2.4 (-4.1 to -0.9) | 14.9, 7.9 | 0.573 (0.527 to 0.619) |
| `medcpt` | 0.490 (0.440 to 0.538) | -0.130 (-0.183 to -0.082) | 8.6% (7.4% to 10.0%) | -2.5 (-3.6 to -1.5) | 37.4% (34.0% to 41.4%) | -8.2 (-10.5 to -6.2) | 12.6, 6.4 | 0.462 (0.415 to 0.508) |
| `rrf_minilm_medcpt` | 0.597 (0.547 to 0.644) | -0.024 (-0.056 to +0.009) | 10.3% (8.9% to 12.0%) | -0.8 (-1.4 to -0.2) | 43.0% (39.1% to 47.3%) | -2.5 (-3.6 to -1.6) | 14.8, 7.7 | 0.565 (0.516 to 0.612) |
| `medcpt_ce_all` | 0.612 (0.558 to 0.664) | -0.009 (-0.047 to +0.025) | 11.3% (9.8% to 13.2%) | +0.3 (-0.5 to +1.1) | 44.3% (40.1% to 49.2%) | -1.3 (-3.1 to +0.7) | 15.3, 8.4 | 0.592 (0.540 to 0.642) |
| `minilm_ce50` | 0.634 (0.585 to 0.682) | +0.014 (-0.017 to +0.045) | 11.6% (10.0% to 13.6%) | +0.5 (-0.1 to +1.2) | 45.6% (41.5% to 50.3%) | +0.0 (+0.0 to +0.0) | 15.7, 8.6 | n/a |
| `minilm_ce100` | 0.631 (0.581 to 0.681) | +0.010 (-0.024 to +0.043) | 11.7% (10.2% to 13.6%) | +0.6 (-0.1 to +1.3) | 45.6% (41.5% to 50.3%) | +0.0 (+0.0 to +0.0) | 15.7, 8.7 | n/a |
| `msmarco_ce_all` | 0.447 (0.387 to 0.512) | -0.173 (-0.246 to -0.111) | 8.2% (7.2% to 9.5%) | -2.9 (-4.5 to -1.5) | 36.4% (33.0% to 40.3%) | -9.2 (-12.9 to -5.9) | 11.5, 6.1 | 0.419 (0.359 to 0.481) |
| `minilm_msce50` | 0.552 (0.491 to 0.610) | -0.069 (-0.120 to -0.022) | 10.3% (9.2% to 11.8%) | -0.7 (-1.7 to +0.0) | 45.6% (41.5% to 50.3%) | +0.0 (+0.0 to +0.0) | 14.2, 7.7 | n/a |
| `minilm_msce100` | 0.521 (0.460 to 0.584) | -0.099 (-0.158 to -0.041) | 9.6% (8.5% to 10.9%) | -1.5 (-2.8 to -0.4) | 45.6% (41.5% to 50.3%) | +0.0 (+0.0 to +0.0) | 13.6, 7.1 | n/a |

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
