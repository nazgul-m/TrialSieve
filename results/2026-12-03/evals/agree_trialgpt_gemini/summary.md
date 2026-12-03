# Rule-level agreement with physicians (TrialGPT's criterion annotations), judge gemini judge_v2

`python -m trialsieve agree --source trialgpt --judge gemini --cache-only --out results/2026-12-03/evals/agree_trialgpt_gemini`

Commit 3beb84aa5d, 2026-12-02 11:06 PM EST. 1014 criteria, 105 patient-trial pairs, 53 patients (SIGIR cohort). 95% intervals: 1000 bootstrap resamples of patients.

| Who | Three labels (met / not met / unknown) | 95% CI | Strict, four labels | 95% CI |
|---|---|---|---|---|
| Our judge (final, after the quote check) | 562/1014 = 55.4% | 50.7% to 59.7% | 510/1014 = 50.3% | 45.9% to 54.5% |
| Our judge before the quote check | 655/1014 = 64.6% | 60.1% to 69.4% | 595/1014 = 58.7% | 53.9% to 63.6% |
| GPT-4 in TrialGPT (same rows, from the dataset) | 934/1014 = 92.1% | 89.7% to 94.2% | 885/1014 = 87.3% | 83.3% to 90.4% |

TrialGPT reported 87.3% (GPT-4) and 88.7% to 90.0% (physicians) on the strict labels; our target is 90%.

Confusion, three labels (rows: physicians; columns: our judge):

| Physicians \ judge | met | not met | unknown |
|---|---|---|---|
| met | 135 | 2 | 32 |
| not met | 11 | 166 | 375 |
| unknown | 24 | 8 | 261 |

By kind (three labels): inclusion 287/356 = 80.6%, exclusion 275/658 = 41.8%.

| What it means for the patient | Criteria | 95% CI |
|---|---|---|
| Our judge rules the patient out where physicians do not | 13/981 = 1.3% | 0.6% to 2.2% |
| Physicians rule the patient out, our judge does not | 22/33 = 66.7% | 50.0% to 81.2% |
| Physicians say unknown, our judge says unknown | 261/293 = 89.1% | 84.6% to 92.6% |

Exclusion criteria the physicians call not excluded (or not applicable) and our judge leaves unknown: 363 (105 of them a not met without a quote that the quote check turned into unknown). An unknown exclusion does not exclude in the app; it is listed for the coordinator to check.

Calls 105 (105 from the cache, 0 failed); spent $0.0000, list price $0.1864; 0.0 s.

Not applicable counts as 'does not stand in the way' in the three-label score: met for an inclusion criterion, not met for an exclusion criterion, on both sides.
Set aside: 1 row(s) with no criterion text; 0 row(s) from TREC 2022 test patients.
