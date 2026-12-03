# evaluate: dev (TREC 2021), 20 patients, judge gemini judge_v2, rules-first, top 20

`python -m trialsieve evaluate --split dev --judge gemini --cache-only --max-patients 20 --out results/2026-12-03/evals/dev_gemini_rules-first_top20_patients01-20`

Commit 3beb84aa5d, 2026-12-02 11:06 PM EST. 95% intervals: 1000 bootstrap resamples of patients.

| Measure | Value | 95% CI | Target |
|---|---|---|---|
| NDCG@10, ranker | 0.572 | 0.487 to 0.650 | |
| NDCG@10, keyword search | 0.276 | 0.182 to 0.371 | |
| Ranker minus keyword (paired) | +0.296 | +0.183 to +0.399 | |
| Ranker / keyword | 2.07x | 1.52x to 3.11x | at least 1.10 (10% above keyword search) |
| Excluded shown as likely eligible (top 20) | 5/180 = 2.8% | 0.0% to 7.1% | under 5% |
| Eligible we exclude (top 20) | 46/136 = 33.8% | 26.1% to 41.5% | under 10% |
| Excluded we catch (top 20) | 144/180 = 80.0% | 73.6% to 85.6% | |
| Quotes found word for word (of quotes given) | 1526/1549 = 98.5% | 97.3% to 99.4% | 100% |
| Met / not met with no quote (become unknown) | 608/2157 = 28.2% | 22.5% to 33.2% | |
| Cost per patient, list price ($) | 0.0540 | 0.0491 to 0.0590 | under $0.40 |
| Spent per patient in this run ($) | 0.0000 | 0.0000 to 0.0000 | |
| Seconds per patient, this run | 0.0 | 0.0 to 0.0 | under 120 s |

Model calls 400 (400 from the cache, 0 failed or refused); spent $0.0000, list price $1.0800. Answers from the cache take no model time, so the seconds above understate a fresh run.

## Missed patients: where every expert-eligible pair ends

Hard rules first, then the ranker's top 100, then the 20 trials screened, then the judge.

| Stage | Eligible pairs | Share | 95% CI | Excluded pairs | Share |
|---|---|---|---|---|---|
| Dropped by hard rules | 16 | 1.1% | 0.4% to 1.9% | 191 | 10.2% |
| Outside the ranker's top 100 | 885 | 58.2% | 53.0% to 63.0% | 952 | 50.9% |
| Outside the screened top 20 | 483 | 31.8% | 28.0% to 35.6% | 546 | 29.2% |
| Excluded by the judge | 46 | 3.0% | 2.3% to 3.9% | 144 | 7.7% |
| Needs information | 57 | 3.8% | 2.8% to 5.0% | 31 | 1.7% |
| Likely eligible | 33 | 2.2% | 1.4% to 3.4% | 5 | 0.3% |

1520 expert-eligible and 1869 expert-excluded pairs among the judged candidates.

| Patients who see at least one expert-eligible trial | Patients | 95% CI |
|---|---|---|
| ... as likely eligible | 14/20 = 70.0% | 50.0% to 90.0% |
| ... as likely eligible or needs information | 19/20 = 95.0% | 85.0% to 100.0% |
