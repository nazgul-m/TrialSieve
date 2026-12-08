# Dec 8: the held-out test (TREC 2022, 50 patients), run once

The frozen pipeline, as the app runs it and as the Dec 4 dev run measured it: hard rules
first, MPNet's top 20 per patient, prompt v3 (v2 on every rule, then a second look at each
rule that would exclude), "likely eligible" strict. Nothing in `app/`, `trialsieve/` or `src/`
changed since the Dec 4 dev run (commit 23c4d20). This is run 1 in
`../../held_out_ledger.jsonl`; nothing was tuned on these patients.

```bash
python -m trialsieve evaluate --split test --judge gemini --batch --max-usd 2.00 \
    --out results/2026-12-08/evals/test_gemini_rules-first_top20_patients01-50 \
    --held-out-reason "Final frozen pipeline (...), run once on Dec 8 for the Demo Day deck, brief and appendix"
```

## Results (95% intervals by bootstrap over patients)

| Measure | Held out: TREC 2022, 50 patients | Dev: TREC 2021, 75 patients (`../../2026-12-04/evals`) | Target |
|---|---|---|---|
| Ranker against keyword search, NDCG@10 | 2.72 times (2.13 to 3.65): 0.575 against 0.211 | 2.61 times (2.16 to 3.21): 0.631 against 0.241 | 10% higher |
| Excluded shown as likely eligible | 19/185 = 10.3% (5.9% to 14.9%) | 23/496 = 4.6% (2.7% to 6.8%) | under 5% |
| Eligible we exclude | 28/435 = 6.4% (3.1% to 10.0%) | 134/671 = 20.0% (15.7% to 24.1%) | under 10% |
| Excluded we catch | 72/185 = 38.9% | 316/496 = 63.7% | |
| Quotes found word for word | 99.5% | 98.2% | 100% |
| Patients shown an expert-eligible trial as likely eligible or needs information | 49/50 = 98.0% | 72/75 = 96.0% | |
| ... as likely eligible | 37/50 = 74.0% | 64/75 = 85.3% | |
| Cost per patient, 20 trials, list price | 4.9 cents (4.6 to 5.2) | 6.3 cents (5.8 to 6.7) | under 40 cents |

On new patients the judge's two errors trade places. It excludes far fewer eligible trials
(6.4%, inside the 10% target) but shows more excluded trials as likely eligible (10.3%, above
the 5% target) and catches fewer of the exclusions (38.9% against 63.7%). Ranking and cost
hold. Reported as it came out.

Where the 3,939 expert-eligible pairs end: 1.9% dropped by hard rules, 56.5% ranked below 100,
30.6% ranked 21 to 100, 0.7% excluded by the judge, 7.6% need information, 2.7% likely
eligible (`summary.md`).

## Cost

Batch Mode, two rounds: 1,323 answers, none failed, $1.2218 ($2.4436 at the standard price;
the estimate was $1.40), 7 minutes of waiting. The scoring pass then read every answer from
the cache, so the run's own time and spend show 0. The one uncommitted change the metrics
note is the ledger line this run wrote before it read any label.
