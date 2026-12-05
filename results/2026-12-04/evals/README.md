# Dec 4: the whole pipeline on all 75 dev patients, in Batch Mode

The current configuration, as the app runs it: hard rules first, MPNet's top 20 per
patient, prompt v3 (v2 on every rule, then a second look at each rule that would exclude),
"likely eligible" strict. TREC 2021 dev, all 75 patients, 1,500 screened pairs. The first
full eval made in Batch Mode. No TREC 2022 patient was used.

```bash
python -m trialsieve evaluate --split dev --judge gemini --batch --max-usd 1.75 \
    --out results/2026-12-04/evals/dev_gemini_rules-first_top20_patients01-75
```

## Results (95% intervals by bootstrap over patients)

| Measure | All 75 | Patients 21-75 | Dec 3, prompt v3 on 21-75 (`../../2026-12-03/judge`) | Target |
|---|---|---|---|---|
| Excluded shown as likely eligible | 23/496 = 4.6% (2.7% to 6.8%) | 16/330 = 4.8% (2.4% to 7.6%) | 19/390 = 4.9% | under 5% |
| Eligible we exclude | 134/671 = 20.0% (15.7% to 24.1%) | 84/518 = 16.2% (12.8% to 20.4%) | 66/423 = 15.6% | under 10% |
| Excluded we catch | 316/496 = 63.7% | 201/330 = 60.9% | 276/390 = 70.8% | |
| Quotes found word for word | 98.2% | | | 100% |
| Cost per patient, 20 trials, list price | 6.3 cents (5.8 to 6.7) | | 5.0 cents | under 40 cents |

Ranking reproduces the Dec 3 ranking work (`../../2026-12-03/ranking`) exactly: NDCG@10 0.655
with MPNet after the hard rules (0.631 on the full candidate list), against 0.252 (0.241) for
keyword search, 2.6 times as high (target: 10% higher, met).

The Dec 3 column used Nazgul's top 20 per patient and ranked before the hard rules, so its
pairs differ; on the patients nobody looked at while writing v3 (21-75), the final pipeline
gives the same picture. Patients 1-20, used to write v2 and v3, are harder: 50/153 = 32.7%
of eligible trials excluded there.

Where the 5,570 expert-eligible pairs end: 1.2% dropped by hard rules, 52.1% ranked below 100,
34.7% ranked 21 to 100, 2.4% excluded by the judge, 6.6% need information, 3.0% likely
eligible. Patients who see at least one expert-eligible trial as likely eligible: 64 of 75
(85.3%); as likely eligible or needs information: 72 of 75 (96.0%).

## Cost

Batch Mode, two rounds (882 first-step calls and 6 checks, then 434 checks): 1,322 answers,
none failed, $1.4435 ($2.8870 at the standard price; the estimate was $1.3315). The other
929 of the run's 2,251 calls came from the model cache. The scoring pass made no standard
call. Every Batch Mode answer is in `batch_calls.jsonl`, every call of the scoring pass in
`model_calls.jsonl`.
