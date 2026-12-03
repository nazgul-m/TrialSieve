# evaluate: dev (TREC 2021), 75 patients, judge mock, rank-first, top 20

`python -m trialsieve evaluate --split dev --judge mock --order rank-first --out results/2026-12-03/evals/dev_mock_rank-first_top20`

Commit 3beb84aa5d, 2026-12-02 11:06 PM EST. 95% intervals: 1000 bootstrap resamples of patients.

| Measure | Value | 95% CI | Target |
|---|---|---|---|
| NDCG@10, ranker | 0.594 | 0.545 to 0.646 | |
| NDCG@10, keyword search | 0.241 | 0.196 to 0.292 | |
| Ranker minus keyword (paired) | +0.353 | +0.289 to +0.416 | |
| Ranker / keyword | 2.46x | 2.04x to 3.01x | at least 1.10 (10% above keyword search) |
| Excluded shown as likely eligible (top 20) | 0/574 = 0.0% | 0.0% to 0.0% | under 5% |
| Eligible we exclude (top 20) | 5/553 = 0.9% | 0.2% to 1.8% | under 10% |
| Excluded we catch (top 20) | 125/574 = 21.8% | 15.4% to 28.9% | |
| Quotes found word for word (of quotes given) | n/a | n/a | 100% |
| Met / not met with no quote (become unknown) | n/a | n/a | |
| Cost per patient, list price ($) | 0.0000 | 0.0000 to 0.0000 | under $0.40 |
| Spent per patient in this run ($) | 0.0000 | 0.0000 to 0.0000 | |
| Seconds per patient, this run | 0.0 | 0.0 to 0.0 | under 120 s |

Mock judge: every rule is unknown, so only the code rules can exclude and nothing costs money. A real judge would make 1312 calls here.

## Missed patients: where every expert-eligible pair ends

Ranker first (as the app did until Dec 2), then the top 20 screened; a pair a hard rule drops counts there first.

| Stage | Eligible pairs | Share | 95% CI | Excluded pairs | Share |
|---|---|---|---|---|---|
| Dropped by hard rules | 67 | 1.2% | 0.8% to 1.6% | 1050 | 17.4% |
| Outside the ranker's top 100 | 3203 | 57.5% | 53.2% to 61.2% | 2977 | 49.5% |
| Outside the screened top 20 | 1752 | 31.5% | 28.7% to 34.3% | 1543 | 25.6% |
| Excluded by the judge | 0 | 0.0% | 0.0% to 0.0% | 0 | 0.0% |
| Needs information | 548 | 9.8% | 8.7% to 11.4% | 449 | 7.5% |
| Likely eligible | 0 | 0.0% | 0.0% to 0.0% | 0 | 0.0% |

5570 expert-eligible and 6019 expert-excluded pairs among the judged candidates.

| Patients who see at least one expert-eligible trial | Patients | 95% CI |
|---|---|---|
| ... as likely eligible | 0/75 = 0.0% | 0.0% to 0.0% |
| ... as likely eligible or needs information | 71/75 = 94.7% | 89.3% to 98.7% |
