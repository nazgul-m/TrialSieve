# Dec 10: the judge against Nazgul's labels, before and after her relabel (10 pairs, 161 rules)

```bash
python -m trialsieve agree --labels labels/nazgul_10_pairs.csv --judge gemini \
    --out results/2026-12-10/agree/nazgul_gemini_v3
python -m trialsieve agree --labels labels/nazgul_10_pairs.csv labels/nazgul_10_pairs_relabel.csv --judge gemini \
    --out results/2026-12-10/agree/nazgul_relabel_gemini_v3
```

Prompt v3 (the default), Gemini 3.5 Flash-Lite, the same judge answers for both runs (13 model calls; the
second run came entirely from the cache; $0.0021 in all, $0.029 at list price without the cache).
Nazgul's sheet: 10 TREC 2021 dev pairs, 161 rules (12 decided in code, 149 by the model). Her relabel
(PR #8) went over the 122 rules she had first marked unknown, by hand: 91 stay unknown, 31 now have an
answer from the note (13 not met, 10 not applicable, 8 met).

| Rules judged by the model (149) | First labels | After the relabel |
|---|---|---|
| Agreement with the hand labels (plan target 90%) | 121/149 = 81.2% | 115/149 = 77.2% |
| Labeled unknown, and the judge kept them unknown | 98/122 = 80.3% | 80/91 = 87.9% |
| Decided in code (age, sex) | 12/12 | 12/12 |

Agreement goes down, not up. Of the 31 rules Nazgul now answers, the judge agrees on 12. On 18 it still
says unknown (11 she reads as not met, 5 as not applicable, 2 as met), and on 1 it says not met where she
says not applicable. So the judge is more cautious than a careful reader on these rules: it leaves open
what a person answers from the note. That is the safe direction for a screen (unknown never excludes a
trial), but it means more chart checks for the coordinator. Every disagreement is in
`nazgul_relabel_gemini_v3/disagreements.csv`, with both quotes and the judge's reason.

Apoorva's relabel (labels/apoorva_10_pairs_relabel.csv) has not landed yet; her first sheet's score is in
results/2026-12-08/agree.
