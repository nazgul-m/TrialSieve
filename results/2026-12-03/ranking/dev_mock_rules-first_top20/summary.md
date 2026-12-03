# evaluate: dev (TREC 2021), 75 patients, judge mock, rules-first, top 20

`python -m trialsieve evaluate --split dev --judge mock --offline --out results/2026-12-03/ranking/dev_mock_rules-first_top20`

Commit 46e3e7e9ba, 2026-12-03 1:42 AM EST. 95% intervals: 1000 bootstrap resamples of patients.

| Measure | Value | 95% CI | Target |
|---|---|---|---|
| NDCG@10, ranker | 0.631 | 0.586 to 0.676 | |
| NDCG@10, keyword search | 0.241 | 0.196 to 0.292 | |
| Ranker minus keyword (paired) | +0.389 | +0.330 to +0.447 | |
| Ranker / keyword | 2.61x | 2.16x to 3.21x | at least 1.10 (10% above keyword search) |
| Excluded shown as likely eligible (top 20) | 0/496 = 0.0% | 0.0% to 0.0% | under 5% |
| Eligible we exclude (top 20) | 0/671 = 0.0% | 0.0% to 0.0% | under 10% |
| Excluded we catch (top 20) | 0/496 = 0.0% | 0.0% to 0.0% | |
| Quotes found word for word (of quotes given) | n/a | n/a | 100% |
| Met / not met with no quote (become unknown) | n/a | n/a | |
| Cost per patient, list price ($) | 0.0000 | 0.0000 to 0.0000 | under $0.40 |
| Spent per patient in this run ($) | 0.0000 | 0.0000 to 0.0000 | |
| Seconds per patient, this run | 0.0 | 0.0 to 0.0 | under 120 s |

Mock judge: every rule is unknown, so only the code rules can exclude and nothing costs money. A real judge would make 1500 calls here.

## Missed patients: where every expert-eligible pair ends

Hard rules first, then the ranker's top 100, then the 20 trials screened, then the judge.

| Stage | Eligible pairs | Share | 95% CI | Excluded pairs | Share |
|---|---|---|---|---|---|
| Dropped by hard rules | 67 | 1.2% | 0.8% to 1.6% | 1050 | 17.4% |
| Outside the ranker's top 100 | 2900 | 52.1% | 47.2% to 56.3% | 2754 | 45.8% |
| Outside the screened top 20 | 1932 | 34.7% | 31.6% to 37.9% | 1719 | 28.6% |
| Excluded by the judge | 0 | 0.0% | 0.0% to 0.0% | 0 | 0.0% |
| Needs information | 671 | 12.0% | 10.5% to 14.1% | 496 | 8.2% |
| Likely eligible | 0 | 0.0% | 0.0% to 0.0% | 0 | 0.0% |

5570 expert-eligible and 6019 expert-excluded pairs among the judged candidates.

| Patients who see at least one expert-eligible trial | Patients | 95% CI |
|---|---|---|
| ... as likely eligible | 0/75 = 0.0% | 0.0% to 0.0% |
| ... as likely eligible or needs information | 73/75 = 97.3% | 93.3% to 100.0% |
