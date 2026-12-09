# The demo panel: every example patient, screened as the page does

<!-- panel:start -->
Made by `python -m app --panel --outside --no-cache --max-usd 1.80` on Dec 9, 2026 at 3:02 AM ET (code de4fbc8). Judge: model:gemini-3.5-flash-lite, prompt judge_v3; ranker: embeddings-mpnet; the best 15 of the trials the code rules keep are judged; within 50 miles; the search reads up to 1,000 trials. Each screen was recorded for the replay.

| Patient | Searched | No recruiting site near | Ruled out by code | Judged | Likely eligible | Needs information | Excluded | Quote failures | Seconds | Model calls | Cents |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Breast cancer, HER2-positive, Brooklyn NY | 271 | 19 | 10 | 15 | 2 | 1 | 12 | 14 | 15 | 29 | 12.2 |
| Lung cancer, EGFR-mutant, after osimertinib, Los Angeles CA | 206 | 26 | 0 | 15 | 1 | 2 | 12 | 16 | 10 | 28 | 8.3 |
| Colorectal cancer, metastatic, KRAS G12D, Houston TX | 155 | 13 | 3 | 15 | 1 | 1 | 13 | 33 | 14 | 29 | 10.5 |
| Type 2 diabetes with obesity and kidney disease, Washington DC | 55 | 12 | 5 | 15 | 2 | 2 | 11 | 3 | 8 | 27 | 6.4 |
| Heart failure, reduced ejection fraction, Chicago IL | 54 | 7 | 2 | 15 | 0 | 5 | 10 | 48 | 10 | 28 | 8.5 |
| Early Alzheimer's disease, Miami FL | 38 | 5 | 1 | 15 | 2 | 7 | 6 | 24 | 9 | 25 | 7.5 |
| Rheumatoid arthritis, active on methotrexate, Dallas TX | 21 | 1 | 1 | 15 | 2 | 4 | 9 | 17 | 12 | 28 | 8.3 |
| Depression, treatment-resistant, Boston MA | 58 | 5 | 5 | 15 | 6 | 4 | 5 | 2 | 8 | 21 | 5.5 |
| Breast cancer, ER-positive, on ovarian suppression, New York NY | 271 | 19 | 15 | 15 | 1 | 3 | 11 | 53 | 13 | 29 | 10.6 |
| Langerhans cell sarcoma of the skin, Boston MA | 1 | 0 | 0 | 1 | 0 | 1 | 0 | 21 | 6 | 2 | 1.1 |
| Endometrial cancer spread to the colon, Houston TX | 80 | 4 | 2 | 15 | 0 | 7 | 8 | 45 | 9 | 26 | 7.0 |
| Merkel cell carcinoma in the liver, Baltimore MD | 7 | 0 | 0 | 7 | 1 | 3 | 3 | 39 | 5 | 13 | 3.4 |
| Bladder cancer, non-muscle-invasive, San Francisco CA | 28 | 6 | 1 | 15 | 2 | 5 | 8 | 76 | 13 | 27 | 9.8 |
| Total | 1245 | 117 | 45 | 173 | 20 | 45 | 108 | 391 | 132 | 312 | 99.2 |
| Average per patient | 95.8 | 9.0 | 3.5 | 13.3 | 1.5 | 3.5 | 8.3 | 30.1 | 10.2 | 24.0 | 7.6 |

Searched is every trial found within the radius. Of those, "No recruiting site near" had sites inside the radius but none of them recruiting, and "Ruled out by code" failed the patient's age or sex, or the trial's status; the ranker chose the judged trials from the rest.

Time is the screen as the page times it: search, code rules, ranking and judging. On average the search took 0.4 s, ranking 0.1 s (0 trials embedded, 83 from the embedding cache) and judging 9.7 s. Reading the note before the screen took 0.6 s more. Cents are what the model calls cost, reading the note included; every call was new, so time and cost are a first run's: $0.992 in all.

Where the judged trials ranked (1 is the ranker's best fit):

| Patient | Likely eligible | Needs information | Excluded |
|---|---|---|---|
| Breast cancer, HER2-positive, Brooklyn NY | 1, 11 | 9 | 2, 3, 4, 5, 6, 7, 8, 10, 12, 13, 14, 15 |
| Lung cancer, EGFR-mutant, after osimertinib, Los Angeles CA | 6 | 3, 10 | 1, 2, 4, 5, 7, 8, 9, 11, 12, 13, 14, 15 |
| Colorectal cancer, metastatic, KRAS G12D, Houston TX | 13 | 2 | 1, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 15 |
| Type 2 diabetes with obesity and kidney disease, Washington DC | 12, 13 | 5, 15 | 1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 14 |
| Heart failure, reduced ejection fraction, Chicago IL | none | 3, 4, 5, 6, 10 | 1, 2, 7, 8, 9, 11, 12, 13, 14, 15 |
| Early Alzheimer's disease, Miami FL | 3, 13 | 1, 4, 5, 7, 10, 12, 14 | 2, 6, 8, 9, 11, 15 |
| Rheumatoid arthritis, active on methotrexate, Dallas TX | 5, 12 | 2, 3, 4, 14 | 1, 6, 7, 8, 9, 10, 11, 13, 15 |
| Depression, treatment-resistant, Boston MA | 2, 4, 5, 7, 10, 15 | 3, 8, 11, 13 | 1, 6, 9, 12, 14 |
| Breast cancer, ER-positive, on ovarian suppression, New York NY | 1 | 10, 11, 15 | 2, 3, 4, 5, 6, 7, 8, 9, 12, 13, 14 |
| Langerhans cell sarcoma of the skin, Boston MA | none | 1 | none |
| Endometrial cancer spread to the colon, Houston TX | none | 1, 4, 5, 8, 9, 13, 15 | 2, 3, 6, 7, 10, 11, 12, 14 |
| Merkel cell carcinoma in the liver, Baltimore MD | 7 | 3, 4, 5 | 1, 2, 6 |
| Bladder cancer, non-muscle-invasive, San Francisco CA | 2, 8 | 1, 3, 5, 13, 14 | 4, 6, 7, 9, 10, 11, 12, 15 |

With a smaller top_k, from the same ranks and each trial's own calls (time estimated):

| top_k | Likely eligible kept | Needs information kept | Excluded kept | Cost per patient | Most for one patient | Time per patient | Longest |
|---|---|---|---|---|---|---|---|
| 5 | 8 | 23 | 30 | 2.7 cents | 4.6 cents | 4 s | 6 s |
| 10 | 13 | 33 | 72 | 5.3 cents | 9.2 cents | 7 s | 12 s |
| 15 | 20 | 45 | 108 | 7.6 cents | 12.2 cents | 10 s | 15 s |

Real model calls in this run: $0.992 of a $1.80 limit.

Written outside the team (published case reports, app/outside_notes.json): Breast cancer, ER-positive, on ovarian suppression, New York NY; Langerhans cell sarcoma of the skin, Boston MA; Endometrial cancer spread to the colon, Houston TX; Merkel cell carcinoma in the liver, Baltimore MD; Bladder cancer, non-muscle-invasive, San Francisco CA. Each was searched for its stated condition at its stated ZIP code.

Every number is in `summary.json`; every model call is in `model_calls.jsonl` (`python -m trialsieve cost-report <folder>`).
<!-- panel:end -->
