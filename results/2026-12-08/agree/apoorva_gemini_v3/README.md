# Dec 8: the judge against Apoorva's labels (10 pairs, 150 rules)

```bash
python -m trialsieve agree --labels labels/apoorva_10_pairs.csv --judge gemini \
    --out results/2026-12-08/agree/apoorva_gemini_v3
```

Prompt v3 (the default), Gemini 3.5 Flash-Lite. Apoorva's sheet: 10 TREC 2021 dev pairs, 150 rules
(9 decided in code, 141 by the model). 17 model calls, 15 of them from the cache: $0.0035
($0.033 at list price without the cache).

| Rules | Agreement |
|---|---|
| Judged by the model | 93/141 = 66.0% (plan target 90%) |
| Labeled unknown, and the judge kept them unknown | 70/108 = 64.8% |
| Decided in code (age, sex) | 9/9 |

Where they differ (48 rules), 38 are rules the sheet leaves as unknown: the judge answered 26
of them from the note (18 not met, 8 met) and set 12 aside as not applicable (rules for a
control group, or about events during the study). The other 10: 4 labeled not met that the
judge calls not applicable, 3 met and 2 not met that the judge leaves unknown, and 1 met that
it calls not applicable. Every one is in `disagreements.csv`, with both quotes and the judge's
reason.
