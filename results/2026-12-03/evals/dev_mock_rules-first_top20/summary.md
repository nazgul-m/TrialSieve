# evaluate: dev (TREC 2021), 75 patients, judge mock, rules-first, top 20

`python -m trialsieve evaluate --split dev --judge mock --out results/2026-12-03/evals/dev_mock_rules-first_top20`

Commit 3beb84aa5d, 2026-12-02 11:06 PM EST. 95% intervals: 1000 bootstrap resamples of patients.

| Measure | Value | 95% CI | Target |
|---|---|---|---|
| NDCG@10, ranker | 0.594 | 0.545 to 0.646 | |
| NDCG@10, keyword search | 0.241 | 0.196 to 0.292 | |
| Ranker minus keyword (paired) | +0.353 | +0.289 to +0.416 | |
| Ranker / keyword | 2.46x | 2.04x to 3.01x | at least 1.10 (10% above keyword search) |
| Excluded shown as likely eligible (top 20) | 1/508 = 0.2% | 0.0% to 0.6% | under 5% |
| Eligible we exclude (top 20) | 0/617 = 0.0% | 0.0% to 0.0% | under 10% |
| Excluded we catch (top 20) | 0/508 = 0.0% | 0.0% to 0.0% | |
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
| Outside the ranker's top 100 | 2965 | 53.2% | 48.5% to 57.4% | 2801 | 46.5% |
| Outside the screened top 20 | 1921 | 34.5% | 31.5% to 37.8% | 1660 | 27.6% |
| Excluded by the judge | 0 | 0.0% | 0.0% to 0.0% | 0 | 0.0% |
| Needs information | 617 | 11.1% | 9.6% to 12.8% | 507 | 8.4% |
| Likely eligible | 0 | 0.0% | 0.0% to 0.0% | 1 | 0.0% |

5570 expert-eligible and 6019 expert-excluded pairs among the judged candidates.

| Patients who see at least one expert-eligible trial | Patients | 95% CI |
|---|---|---|
| ... as likely eligible | 0/75 = 0.0% | 0.0% to 0.0% |
| ... as likely eligible or needs information | 73/75 = 97.3% | 93.3% to 100.0% |
