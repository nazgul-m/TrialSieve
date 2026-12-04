# Rule-level agreement with physicians (TrialGPT's criterion annotations), judge gemini judge_v4

`python -m trialsieve agree --source trialgpt --judge gemini --prompt judge_v4 --cache-only --out results/2026-12-04/missing_fact/agree_trialgpt_gemini_v4`

Commit 69709143e1, 2026-12-04 6:49 PM EST. 1014 criteria, 105 patient-trial pairs, 53 patients (SIGIR cohort). 95% intervals: 1000 bootstrap resamples of patients.

| Who | Three labels (met / not met / unknown) | 95% CI | Strict, four labels | 95% CI |
|---|---|---|---|---|
| Our judge (final, after the quote check) | 560/1014 = 55.2% | 50.6% to 59.4% | 508/1014 = 50.1% | 45.6% to 54.4% |
| Our judge before the quote check | 653/1014 = 64.4% | 59.7% to 69.5% | 593/1014 = 58.5% | 53.4% to 63.5% |
| GPT-4 in TrialGPT (same rows, from the dataset) | 934/1014 = 92.1% | 89.7% to 94.2% | 885/1014 = 87.3% | 83.3% to 90.4% |

TrialGPT reported 87.3% (GPT-4) and 88.7% to 90.0% (physicians) on the strict labels; our target is 90%.

Confusion, three labels (rows: physicians; columns: our judge):

| Physicians \ judge | met | not met | unknown |
|---|---|---|---|
| met | 133 | 0 | 36 |
| not met | 9 | 164 | 379 |
| unknown | 23 | 7 | 263 |

By kind (three labels): inclusion 286/356 = 80.3%, exclusion 274/658 = 41.6%.

| What it means for the patient | Criteria | 95% CI |
|---|---|---|
| Our judge rules the patient out where physicians do not | 7/981 = 0.7% | 0.2% to 1.3% |
| Physicians rule the patient out, our judge does not | 26/33 = 78.8% | 60.6% to 93.0% |
| Physicians say unknown, our judge says unknown | 263/293 = 89.8% | 85.4% to 93.2% |

Exclusion criteria the physicians call not excluded (or not applicable) and our judge leaves unknown: 365 (105 of them a not met without a quote that the quote check turned into unknown). An unknown exclusion does not exclude in the app; it is listed for the coordinator to check.

Calls 125 (125 from the cache, 0 failed); spent $0.0000, list price $0.2034; 0.1 s.

Not applicable counts as 'does not stand in the way' in the three-label score: met for an inclusion criterion, not met for an exclusion criterion, on both sides.
Set aside: 1 row(s) with no criterion text; 0 row(s) from TREC 2022 test patients.
