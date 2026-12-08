# evaluate: test (TREC 2022), 50 patients, judge gemini judge_v3, rules-first, top 20

`python -m trialsieve evaluate --split test --judge gemini --batch --max-usd 2.00 --out results/2026-12-08/evals/test_gemini_rules-first_top20_patients01-50 --held-out-reason 'Final frozen pipeline (prompt v3, hard rules first, MPNet top 20, likely-eligible strict; no pipeline code changed since the Dec 4 dev run), run once on Dec 8 for the Demo Day deck, brief and appendix'`

Commit 0f9e8569a6 with uncommitted changes, 2026-12-08 5:52 PM EST. 95% intervals: 1000 bootstrap resamples of patients.

| Measure | Value | 95% CI | Target |
|---|---|---|---|
| NDCG@10, ranker | 0.575 | 0.495 to 0.647 | |
| NDCG@10, keyword search | 0.211 | 0.152 to 0.271 | |
| Ranker minus keyword (paired) | +0.363 | +0.280 to +0.440 | |
| Ranker / keyword | 2.72x | 2.13x to 3.65x | at least 1.10 (10% above keyword search) |
| Excluded shown as likely eligible (top 20) | 19/185 = 10.3% | 5.9% to 14.9% | under 5% |
| Eligible we exclude (top 20) | 28/435 = 6.4% | 3.1% to 10.0% | under 10% |
| Excluded we catch (top 20) | 72/185 = 38.9% | 27.7% to 50.2% | |
| Quotes found word for word (of quotes given) | 3380/3396 = 99.5% | 99.2% to 99.8% | 100% |
| Met / not met with no quote (become unknown) | 1531/4927 = 31.1% | 26.7% to 35.5% | |
| Cost per patient, list price ($) | 0.0489 | 0.0458 to 0.0521 | under $0.40 |
| Spent per patient in this run ($) | 0.0000 | 0.0000 to 0.0000 | |
| Seconds per patient, this run | 0.0 | 0.0 to 0.0 | under 120 s |

Model calls 1323 (1323 from the cache, 0 failed or refused); spent $0.0000, list price $2.4436. Answers from the cache take no model time, so the seconds above understate a fresh run.

Batch Mode, before this pass: 1,323 answers in 2 jobs (0 failed requests, 0 left without an answer), spent $1.2218 ($2.4436 at the standard price; estimate $1.4014), 7 minutes of waiting. This pass made 0 standard calls. Every Batch Mode answer is in `batch_calls.jsonl`.

## Missed patients: where every expert-eligible pair ends

Hard rules first, then the ranker's top 100, then the 20 trials screened, then the judge.

| Stage | Eligible pairs | Share | 95% CI | Excluded pairs | Share |
|---|---|---|---|---|---|
| Dropped by hard rules | 73 | 1.9% | 1.1% to 2.6% | 900 | 29.6% |
| Outside the ranker's top 100 | 2226 | 56.5% | 50.4% to 61.8% | 1338 | 44.1% |
| Outside the screened top 20 | 1205 | 30.6% | 26.6% to 35.0% | 613 | 20.2% |
| Excluded by the judge | 28 | 0.7% | 0.3% to 1.2% | 72 | 2.4% |
| Needs information | 300 | 7.6% | 6.3% to 9.3% | 94 | 3.1% |
| Likely eligible | 107 | 2.7% | 1.9% to 3.9% | 19 | 0.6% |

3939 expert-eligible and 3036 expert-excluded pairs among the judged candidates.

| Patients who see at least one expert-eligible trial | Patients | 95% CI |
|---|---|---|
| ... as likely eligible | 37/50 = 74.0% | 62.0% to 86.0% |
| ... as likely eligible or needs information | 49/50 = 98.0% | 94.0% to 100.0% |
