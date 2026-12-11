# Dec 11: the judge against Apoorva's labels, before and after her relabel (10 pairs, 150 rules)

```bash
python -m trialsieve agree --labels labels/apoorva_10_pairs.csv --judge gemini \
    --out results/2026-12-11/agree/apoorva_gemini_v3
python -m trialsieve agree --labels labels/apoorva_10_pairs.csv labels/apoorva_10_pairs_relabel.csv --judge gemini \
    --out results/2026-12-11/agree/apoorva_relabel_gemini_v3
```

Prompt v3 (the default), Gemini 3.5 Flash-Lite, the same judge answers for both runs (17 model calls, all from
the cache of her Dec 8 run; $0 spent, $0.033 at list price without the cache). The first run matches
results/2026-12-08/agree/apoorva_gemini_v3 exactly.
Apoorva's sheet: 10 TREC 2021 dev pairs, 150 rules (9 decided in code, 141 by the model). Her relabel
(PR #9) went over the 108 rules she had first marked unknown, by hand: 81 stay unknown, 27 now have an
answer from the note (16 not met, 11 met).

| Rules judged by the model (141) | First labels | After the relabel |
|---|---|---|
| Agreement with the hand labels (plan target 90%) | 93/141 = 66.0% | 103/141 = 73.0% |
| Labeled unknown, and the judge kept them unknown | 70/108 = 64.8% | 63/81 = 77.8% |
| Decided in code (age, sex) | 9/9 | 9/9 |

Agreement goes up, unlike Nazgul's (81.2% to 77.2%, results/2026-12-10/agree). Of the 27 rules Apoorva now
answers, the judge already gave the same answer on 17 (11 not met, 6 met). On 7 it still says unknown (4 she
reads as not met, 3 as met), and on 3 it answers differently: not applicable on one she reads as met and one
she reads as not met, and not met on one she reads as met. So on her sheet the judge had already answered
from the note much of what she first left open, while on Nazgul's it stayed more cautious than she did.

Both relabels together: the judge agrees with the hand labels on 218 of 290 model-judged rules (75.2%),
against 214 (73.8%) before; the plan target is 90%. Every disagreement is in
`apoorva_relabel_gemini_v3/disagreements.csv`, with both quotes and the judge's reason.
