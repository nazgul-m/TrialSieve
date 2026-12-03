# Rule-level agreement with physicians (TrialGPT's criterion annotations), judge gemini judge_v3

`python -m trialsieve agree --source trialgpt --judge gemini --prompt judge_v3 --cache-only --out results/2026-12-03/evals/agree_trialgpt_gemini_v3`

Commit b4fb2e00e0, 2026-12-02 11:41 PM EST. 1014 criteria, 105 patient-trial pairs, 53 patients (SIGIR cohort). 95% intervals: 1000 bootstrap resamples of patients.

| Who | Three labels (met / not met / unknown) | 95% CI | Strict, four labels | 95% CI |
|---|---|---|---|---|
| Our judge (final, after the quote check) | 563/1014 = 55.5% | 50.9% to 59.8% | 511/1014 = 50.4% | 46.0% to 54.8% |
| Our judge before the quote check | 656/1014 = 64.7% | 60.0% to 69.8% | 596/1014 = 58.8% | 53.8% to 63.8% |
| GPT-4 in TrialGPT (same rows, from the dataset) | 934/1014 = 92.1% | 89.7% to 94.2% | 885/1014 = 87.3% | 83.3% to 90.4% |

TrialGPT reported 87.3% (GPT-4) and 88.7% to 90.0% (physicians) on the strict labels; our target is 90%.

Confusion, three labels (rows: physicians; columns: our judge):

| Physicians \ judge | met | not met | unknown |
|---|---|---|---|
| met | 134 | 0 | 35 |
| not met | 8 | 165 | 379 |
| unknown | 23 | 6 | 264 |

By kind (three labels): inclusion 287/356 = 80.6%, exclusion 276/658 = 41.9%.

| What it means for the patient | Criteria | 95% CI |
|---|---|---|
| Our judge rules the patient out where physicians do not | 5/981 = 0.5% | 0.1% to 0.9% |
| Physicians rule the patient out, our judge does not | 25/33 = 75.8% | 57.7% to 90.5% |
| Physicians say unknown, our judge says unknown | 264/293 = 90.1% | 85.8% to 93.5% |

Exclusion criteria the physicians call not excluded (or not applicable) and our judge leaves unknown: 365 (105 of them a not met without a quote that the quote check turned into unknown). An unknown exclusion does not exclude in the app; it is listed for the coordinator to check.

Calls 125 (125 from the cache, 0 failed); spent $0.0000, list price $0.2023; 0.0 s.

Not applicable counts as 'does not stand in the way' in the three-label score: met for an inclusion criterion, not met for an exclusion criterion, on both sides.
Set aside: 1 row(s) with no criterion text; 0 row(s) from TREC 2022 test patients.
