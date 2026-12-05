# evaluate: dev (TREC 2021), 75 patients, judge gemini judge_v3, rules-first, top 20

`python -m trialsieve evaluate --split dev --judge gemini --batch --max-usd 1.75 --out results/2026-12-04/evals/dev_gemini_rules-first_top20_patients01-75`

Commit 23c4d2066b, 2026-12-04 7:04 PM EST. 95% intervals: 1000 bootstrap resamples of patients.

| Measure | Value | 95% CI | Target |
|---|---|---|---|
| NDCG@10, ranker | 0.631 | 0.586 to 0.676 | |
| NDCG@10, keyword search | 0.241 | 0.196 to 0.292 | |
| Ranker minus keyword (paired) | +0.389 | +0.330 to +0.447 | |
| Ranker / keyword | 2.61x | 2.16x to 3.21x | at least 1.10 (10% above keyword search) |
| Excluded shown as likely eligible (top 20) | 23/496 = 4.6% | 2.7% to 6.8% | under 5% |
| Eligible we exclude (top 20) | 134/671 = 20.0% | 15.7% to 24.1% | under 10% |
| Excluded we catch (top 20) | 316/496 = 63.7% | 56.3% to 70.3% | |
| Quotes found word for word (of quotes given) | 6911/7036 = 98.2% | 97.6% to 98.8% | 100% |
| Met / not met with no quote (become unknown) | 2438/9474 = 25.7% | 22.4% to 29.4% | |
| Cost per patient, list price ($) | 0.0628 | 0.0584 to 0.0670 | under $0.40 |
| Spent per patient in this run ($) | 0.0000 | 0.0000 to 0.0000 | |
| Seconds per patient, this run | 0.1 | 0.1 to 0.1 | under 120 s |

Model calls 2251 (2251 from the cache, 0 failed or refused); spent $0.0000, list price $4.7112. Answers from the cache take no model time, so the seconds above understate a fresh run.

Batch Mode, before this pass: 1,322 answers in 2 jobs (0 failed requests, 0 left without an answer), spent $1.4435 ($2.8870 at the standard price; estimate $1.3315), 5 minutes of waiting. This pass made 0 standard calls. Every Batch Mode answer is in `batch_calls.jsonl`.

## Missed patients: where every expert-eligible pair ends

Hard rules first, then the ranker's top 100, then the 20 trials screened, then the judge.

| Stage | Eligible pairs | Share | 95% CI | Excluded pairs | Share |
|---|---|---|---|---|---|
| Dropped by hard rules | 67 | 1.2% | 0.8% to 1.6% | 1050 | 17.4% |
| Outside the ranker's top 100 | 2900 | 52.1% | 47.2% to 56.3% | 2754 | 45.8% |
| Outside the screened top 20 | 1932 | 34.7% | 31.6% to 37.9% | 1719 | 28.6% |
| Excluded by the judge | 134 | 2.4% | 1.9% to 2.9% | 316 | 5.3% |
| Needs information | 368 | 6.6% | 5.4% to 8.1% | 157 | 2.6% |
| Likely eligible | 169 | 3.0% | 2.5% to 3.7% | 23 | 0.4% |

5570 expert-eligible and 6019 expert-excluded pairs among the judged candidates.

| Patients who see at least one expert-eligible trial | Patients | 95% CI |
|---|---|---|
| ... as likely eligible | 64/75 = 85.3% | 77.3% to 93.3% |
| ... as likely eligible or needs information | 72/75 = 96.0% | 90.7% to 100.0% |
