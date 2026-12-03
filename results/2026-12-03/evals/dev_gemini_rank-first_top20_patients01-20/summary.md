# evaluate: dev (TREC 2021), 20 patients, judge gemini judge_v2, rank-first, top 20

`python -m trialsieve evaluate --split dev --judge gemini --cache-only --order rank-first --max-patients 20 --out results/2026-12-03/evals/dev_gemini_rank-first_top20_patients01-20`

Commit 3beb84aa5d, 2026-12-02 11:06 PM EST. 95% intervals: 1000 bootstrap resamples of patients.

| Measure | Value | 95% CI | Target |
|---|---|---|---|
| NDCG@10, ranker | 0.572 | 0.487 to 0.650 | |
| NDCG@10, keyword search | 0.276 | 0.182 to 0.371 | |
| Ranker minus keyword (paired) | +0.296 | +0.183 to +0.399 | |
| Ranker / keyword | 2.07x | 1.52x to 3.11x | at least 1.10 (10% above keyword search) |
| Excluded shown as likely eligible (top 20) | 5/184 = 2.7% | 0.0% to 6.9% | under 5% |
| Eligible we exclude (top 20) | 44/130 = 33.8% | 25.9% to 41.4% | under 10% |
| Excluded we catch (top 20) | 150/184 = 81.5% | 74.7% to 87.6% | |
| Quotes found word for word (of quotes given) | 1404/1427 = 98.4% | 97.2% to 99.4% | 100% |
| Met / not met with no quote (become unknown) | 562/1989 = 28.3% | 23.3% to 32.5% | |
| Cost per patient, list price ($) | 0.0502 | 0.0443 to 0.0556 | under $0.40 |
| Spent per patient in this run ($) | 0.0000 | 0.0000 to 0.0000 | |
| Seconds per patient, this run | 0.0 | 0.0 to 0.0 | under 120 s |

Model calls 370 (370 from the cache, 0 failed or refused); spent $0.0000, list price $1.0031. Answers from the cache take no model time, so the seconds above understate a fresh run.

## Missed patients: where every expert-eligible pair ends

Ranker first (as the app did until Dec 2), then the top 20 screened; a pair a hard rule drops counts there first.

| Stage | Eligible pairs | Share | 95% CI | Excluded pairs | Share |
|---|---|---|---|---|---|
| Dropped by hard rules | 16 | 1.1% | 0.4% to 1.9% | 191 | 10.2% |
| Outside the ranker's top 100 | 919 | 60.5% | 55.4% to 65.2% | 1005 | 53.8% |
| Outside the screened top 20 | 456 | 30.0% | 26.3% to 33.7% | 510 | 27.3% |
| Excluded by the judge | 43 | 2.8% | 2.1% to 3.7% | 129 | 6.9% |
| Needs information | 56 | 3.7% | 2.8% to 4.8% | 29 | 1.6% |
| Likely eligible | 30 | 2.0% | 1.2% to 3.2% | 5 | 0.3% |

1520 expert-eligible and 1869 expert-excluded pairs among the judged candidates.

| Patients who see at least one expert-eligible trial | Patients | 95% CI |
|---|---|---|
| ... as likely eligible | 13/20 = 65.0% | 45.0% to 85.0% |
| ... as likely eligible or needs information | 19/20 = 95.0% | 85.0% to 100.0% |
