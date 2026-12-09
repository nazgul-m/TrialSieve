# Dec 9: how many hand-labeled unknowns does the note answer?

## One AI reader's estimate, not labels

Read this only after you relabel. Everything below is one AI reader's estimate (Claude, Dec 9),
not labels: nothing here was written to any sheet, and it must never be scored as a label. Hand
labels come from people.

The TA's note (Dec 8): most rules marked unknown in our hand labels seem to have an answer
somewhere in the note. The labeling guide (`labels/README.md`) now defines unknown narrowly:
nothing in the note bears on the rule, even by clear implication. I read every rule Apoorva and
Nazgul marked unknown against its patient note with those definitions, and sorted each into one
of four outcomes.

| Sheet | Rules marked unknown | The note answers it (met or not met) | ... of which only through a history list | Not applicable by the definitions | Stays unknown |
|---|---|---|---|---|---|
| Apoorva, 10 pairs | 108 | 50 (46%) | 16 | 11 (10%) | 47 (44%) |
| Nazgul, 10 pairs | 122 | 34 (28%) | 2 | 10 (8%) | 78 (64%) |

So by this reading, 61 of Apoorva's 108 unknowns (56%) and 44 of Nazgul's 122 (36%) should get
another label. "Only through a history list" counts rules answered only because a long-term
disease or procedure is missing from the note's history list (the guide's third kind of evidence);
without that rule, the note answers 34 of Apoorva's and 32 of Nazgul's.

Most of Nazgul's unknowns that stay unknown are exclusions (68 of the sheet's 93 exclusion
unknowns): those trials list many rare facts that short notes never mention, such as recent live
vaccines, another study's drug or a TB risk. The sheet's inclusion unknowns mostly have an answer
(17 of 29).

## Three examples each

Apoorva:

- trec-202120, NCT01114633, exclusion "Tumor". The note: "MRI reveals a macroadenoma". Met.
- trec-202121, NCT04743323, inclusion "Serum lipase activity (or amylase activity) at least three
  times greater than the upper limit of normal". The note: "high amylase (1200)". Met.
- trec-202116, NCT00730067, inclusion "Stable COPD ... Any exacerbation resulting in admission to
  hospital ... must have ceased for at least 6 weeks". The note: "admitted with complaints of
  worsening shortness of breath". Not met.

Nazgul:

- trec-202173, NCT01169740, inclusion "Newborn infant admitted to normal newborn nursery". The
  note: "kept in an incubator due to her gestational age". Not met.
- trec-202172, NCT03059888, exclusion "Subject's MG is responding adequately to conventional
  immunosuppressive treatment". The note: "She is on acetylcholinesterase inhibitor treatment
  combined with immunosuppressants. But she still has some symptoms." Not met.
- trec-202164, NCT02693847, inclusion "No previous or concomitant decompensation of liver
  disease". The note: "There is no evidence of alcoholic liver disease, bleeding from esophageal
  varices ..." and "no ascites". Met.

What stays unknown, for contrast: "Subject has received any live vaccine within 3 months of
screening" (trec-202172) and "Absolute neutrophil count ≥500 cells/mm3" (trec-20218, no blood
counts in the note).

## Caveats

- One reader, and an AI one. The line between "clear implication" and a guess is a judgment
  call; the history-list cases (18 in all) are the most open to disagreement.
- These are the rules the two sheets mark unknown, from 20 TREC 2021 dev pairs. The rate on other
  pairs depends on how long the trials' exclusion lists are and how much the notes say.
- The relabels decide; this only says what to expect. To score them:
  `python -m trialsieve agree --labels labels/apoorva_10_pairs.csv labels/apoorva_10_pairs_relabel.csv --judge gemini`
  (the first agreement, 66.0% on Apoorva's 141 model-judged rules, is in
  `../../2026-12-08/agree/apoorva_gemini_v3`).
