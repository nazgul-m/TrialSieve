# Demo panel, top 20 (Dec 3): the evidence for top_k

The same eight patients as `../README.md`, with the best 20 trials judged instead of 15. Ranks
1 to 15 were the same trials with the same answers as the top-15 run, from the model cache, so
only ranks 16 to 20 were new calls; the times here are not first-run times. Nothing here was
recorded for the replay. What it shows, and the choice of top_k, are in `../README.md`.

<!-- panel:start -->
Made by `python -m app --panel --top-k 20` on Dec 3, 2026 at 12:23 PM ET (code c5b3cc2). Judge: model:gemini-3.5-flash-lite, prompt judge_v3; ranker: embeddings-mpnet; the best 20 of the trials the code rules keep are judged; within 50 miles; the search reads up to 1,000 trials. Nothing was recorded for the replay.

| Patient | Searched | Ruled out by code | Judged | Likely eligible | Needs information | Excluded | Quote failures | Seconds | Model calls | Cents |
|---|---|---|---|---|---|---|---|---|---|---|
| Breast cancer, HER2-positive, Brooklyn NY | 272 | 11 | 20 | 1 | 5 | 14 | 58 | 16 | 36 | 5.4 |
| Lung cancer, EGFR-mutant, after osimertinib, Los Angeles CA | 205 | 0 | 20 | 0 | 7 | 13 | 13 | 12 | 38 | 3.4 |
| Colorectal cancer, metastatic, KRAS G12D, Houston TX | 154 | 3 | 20 | 2 | 4 | 14 | 43 | 6 | 35 | 2.6 |
| Type 2 diabetes with obesity and kidney disease, Washington DC | 55 | 5 | 20 | 3 | 5 | 12 | 5 | 6 | 34 | 1.7 |
| Heart failure, reduced ejection fraction, Chicago IL | 53 | 2 | 20 | 0 | 5 | 15 | 52 | 10 | 37 | 3.3 |
| Early Alzheimer's disease, Miami FL | 38 | 1 | 20 | 3 | 7 | 10 | 22 | 6 | 33 | 2.0 |
| Rheumatoid arthritis, active on methotrexate, Dallas TX | 21 | 1 | 20 | 2 | 6 | 12 | 21 | 11 | 36 | 3.8 |
| Depression, treatment-resistant, Boston MA | 58 | 5 | 20 | 10 | 5 | 5 | 1 | 2 | 26 | 0.2 |
| Total | 856 | 28 | 160 | 21 | 44 | 95 | 215 | 70 | 275 | 22.5 |
| Average per patient | 107.0 | 3.5 | 20.0 | 2.6 | 5.5 | 11.9 | 26.9 | 8.7 | 34.4 | 2.8 |

Time is the screen as the page times it: search, code rules, ranking and judging. On average the search took 0.4 s, ranking 0.1 s (0 trials embedded, 104 from the embedding cache) and judging 8.2 s. The notes' readings came from the model cache. Cents are what the model calls cost, reading the note included; 212 of the 275 calls came from the model cache, so these screens cost $0.225 against $0.895 without the cache.

Where the judged trials ranked (1 is the ranker's best fit):

| Patient | Likely eligible | Needs information | Excluded |
|---|---|---|---|
| Breast cancer, HER2-positive, Brooklyn NY | 14 | 1, 2, 8, 12, 15 | 3, 4, 5, 6, 7, 9, 10, 11, 13, 16, 17, 18, 19, 20 |
| Lung cancer, EGFR-mutant, after osimertinib, Los Angeles CA | none | 1, 4, 8, 11, 13, 14, 20 | 2, 3, 5, 6, 7, 9, 10, 12, 15, 16, 17, 18, 19 |
| Colorectal cancer, metastatic, KRAS G12D, Houston TX | 12, 20 | 2, 8, 15, 18 | 1, 3, 4, 5, 6, 7, 9, 10, 11, 13, 14, 16, 17, 19 |
| Type 2 diabetes with obesity and kidney disease, Washington DC | 14, 16, 20 | 1, 2, 6, 7, 19 | 3, 4, 5, 8, 9, 10, 11, 12, 13, 15, 17, 18 |
| Heart failure, reduced ejection fraction, Chicago IL | none | 4, 6, 7, 13, 20 | 1, 2, 3, 5, 8, 9, 10, 11, 12, 14, 15, 16, 17, 18, 19 |
| Early Alzheimer's disease, Miami FL | 3, 14, 17 | 1, 4, 5, 8, 13, 15, 18 | 2, 6, 7, 9, 10, 11, 12, 16, 19, 20 |
| Rheumatoid arthritis, active on methotrexate, Dallas TX | 11, 13 | 1, 2, 3, 4, 17, 20 | 5, 6, 7, 8, 9, 10, 12, 14, 15, 16, 18, 19 |
| Depression, treatment-resistant, Boston MA | 2, 4, 5, 7, 10, 11, 16, 18, 19, 20 | 1, 3, 8, 12, 14 | 6, 9, 13, 15, 17 |

With a smaller top_k, from the same ranks and each trial's own calls (time estimated):

| top_k | Likely eligible kept | Needs information kept | Excluded kept | Cost per patient | Most for one patient | Time per patient | Longest |
|---|---|---|---|---|---|---|---|
| 5 | 4 | 17 | 19 | 2.9 cents | 5.0 cents | n/a (answers from the cache) | n/a |
| 10 | 6 | 26 | 48 | 6.0 cents | 10.9 cents | n/a (answers from the cache) | n/a |
| 15 | 13 | 37 | 70 | 8.5 cents | 13.8 cents | n/a (answers from the cache) | n/a |
| 20 | 21 | 44 | 95 | 11.2 cents | 16.9 cents | n/a (answers from the cache) | n/a |

Real model calls in the last run into this folder (`--only`): $0.002 of a $0.03 limit. The cents column is each patient's own screen.

Answers cut off at the model's output limit (that trial's rules stay unknown): Breast cancer, HER2-positive, Brooklyn NY, 1.

Screened again later with `--only`: Depression, treatment-resistant, Boston MA (Dec 3, 2026 at 12:29 PM ET).

Every number is in `summary.json`; every model call is in `model_calls.jsonl` (`python -m trialsieve cost-report <folder>`).
<!-- panel:end -->
