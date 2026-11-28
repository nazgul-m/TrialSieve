# Nov 26: the baseline before the model (product path, 75 dev patients)

Each TREC 2021 dev patient's top 20 trials from the embedding ranker
(`data/shared/embedding_top20_2021.csv`): 1,500 pairs, of which the experts
judged 553 eligible, 574 excluded and 373 not relevant. Judge: the mock, so only
the age and sex rules in code can exclude anything.

| Measure | Code rules only |
|---|---|
| Expert-excluded trials we exclude | 125 / 574 = 21.8% (95% CI 15.4% to 28.9%) |
| Expert-eligible trials we wrongly exclude | 5 / 553 = 0.9% (95% CI 0.2% to 1.8%) |
| Excluded shown as likely eligible | 0 / 574 (the mock never says likely eligible) |
| Model calls the Gemini run will need | 1,312 (188 pairs need none: a code rule already excludes them) |

This is the number the judge has to improve on: the rest of the 574 excluded
pairs are for the model to catch, without losing the 553 eligible ones.

```bash
python -m trialsieve trec-screen --judge mock --ranking data/shared/embedding_top20_2021.csv \
    --top 20 --patients all --trec-dir data/trec_2021 --out results/screen_mock_top20
```

Metrics: `code_rules_top20_metrics.json`. Intervals: 1,000 bootstrap resamples by patient.
