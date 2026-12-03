# evaluate: dev (TREC 2021), 10 patients, judge gemini judge_v2, rules-first, top 20

`python -m trialsieve evaluate --split dev --judge gemini --cache-only --patients trec-202111,trec-202112,trec-202113,trec-202114,trec-202115,trec-202116,trec-202117,trec-202118,trec-202119,trec-202120 --out results/2026-12-03/evals/dev_gemini_rules-first_top20_patients11-20`

Commit 3beb84aa5d, 2026-12-02 11:06 PM EST. 95% intervals: 1000 bootstrap resamples of patients.

| Measure | Value | 95% CI | Target |
|---|---|---|---|
| NDCG@10, ranker | 0.528 | 0.428 to 0.626 | |
| NDCG@10, keyword search | 0.315 | 0.184 to 0.455 | |
| Ranker minus keyword (paired) | +0.214 | +0.103 to +0.336 | |
| Ranker / keyword | 1.68x | 1.24x to 2.67x | at least 1.10 (10% above keyword search) |
| Excluded shown as likely eligible (top 20) | 1/88 = 1.1% | 0.0% to 4.1% | under 5% |
| Eligible we exclude (top 20) | 25/65 = 38.5% | 28.3% to 47.9% | under 10% |
| Excluded we catch (top 20) | 72/88 = 81.8% | 73.6% to 88.1% | |
| Quotes found word for word (of quotes given) | 714/723 = 98.8% | 97.3% to 99.9% | 100% |
| Met / not met with no quote (become unknown) | 213/936 = 22.8% | 15.7% to 28.5% | |
| Cost per patient, list price ($) | 0.0493 | 0.0440 to 0.0560 | under $0.40 |
| Spent per patient in this run ($) | 0.0000 | 0.0000 to 0.0000 | |
| Seconds per patient, this run | 0.0 | 0.0 to 0.0 | under 120 s |

Model calls 200 (200 from the cache, 0 failed or refused); spent $0.0000, list price $0.4931. Answers from the cache take no model time, so the seconds above understate a fresh run.

## Missed patients: where every expert-eligible pair ends

Hard rules first, then the ranker's top 100, then the 20 trials screened, then the judge.

| Stage | Eligible pairs | Share | 95% CI | Excluded pairs | Share |
|---|---|---|---|---|---|
| Dropped by hard rules | 5 | 0.6% | 0.1% to 1.1% | 109 | 10.9% |
| Outside the ranker's top 100 | 482 | 61.6% | 54.5% to 68.5% | 529 | 52.7% |
| Outside the screened top 20 | 230 | 29.4% | 23.8% to 35.0% | 277 | 27.6% |
| Excluded by the judge | 25 | 3.2% | 2.2% to 4.3% | 72 | 7.2% |
| Needs information | 27 | 3.5% | 2.2% to 5.0% | 15 | 1.5% |
| Likely eligible | 13 | 1.7% | 0.8% to 2.6% | 1 | 0.1% |

782 expert-eligible and 1003 expert-excluded pairs among the judged candidates.

| Patients who see at least one expert-eligible trial | Patients | 95% CI |
|---|---|---|
| ... as likely eligible | 7/10 = 70.0% | 40.0% to 90.0% |
| ... as likely eligible or needs information | 10/10 = 100.0% | 100.0% to 100.0% |
