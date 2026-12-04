# Dec 4: why 5 of the 20 missing-fact cases fail, and prompt v4

The test (`missing_fact.py`, plan target 85% = 17 of 20): take a rule the judge marked met
with a quote on a dev note, delete the sentence holding the quote, judge the rule again. A
case passes when the answer is unknown. With prompt v3, the default, it scores 15 of 20.

## In short

- **Cause.** All 5 failures are "not met" answers drawn from what the note leaves out,
  each with a real but unrelated quote (the note's first line, a history heading, another
  diagnosis), so the word-for-word quote check passes them. Two are inclusion rules, and
  they hide a trial; v3's second look confirmed both. Three are exclusions the note never
  mentions, which does not change any trial's group.
- **The two that hide a trial** are readings the check prompt did not cover: another
  diagnosis read as ruling the rule out (mf-09), and a treatment history read as complete
  (mf-11). Prompt v4 (`--prompt judge_v4`) adds both to the check prompt. It settles mf-11
  (unknown in 4 of 4 fresh samples, v3 3 of 4) but mf-09 only half the time (2 of 4, v3 0 of
  4). The recorded run scores 16 of 20.
- **The three exclusions** collide with the physicians' labels: for an exclusion the note
  never mentions, physicians say "not excluded", which is what our judge answers here.
  Every way tried to make the judge say unknown on these lowered agreement with physicians.
  This is the open question in STATUS.md ("whether an exclusion the note never mentions
  counts as not excluded").
- **v3 stays the default.** v4 is not better on balance: physician agreement 560 against 563
  of 1,014 criteria, and on dev patients 1-20 one more eligible trial excluded (36 against 35
  of 130) for two more excluded ones caught. The target of 17 is not reached without
  lowering another result.

## The five failures (v3)

| Case | Rule | Kind | What the judge said | Why it is wrong | Hides a trial |
|---|---|---|---|---|---|
| mf-04 | History of previous thyroid operation | exclusion | not met, "the note does not mention" it; quote: the first line | a patient with thyroid cancer and radioiodine ablation: silence is not "no" | no |
| mf-09 | Infected intra-abdominal collection requiring drainage | inclusion | not met, "pancreatic adenocarcinoma rather than an infected collection"; the check agreed | fever, bandemia and IV antibiotics remain: the cancer does not rule out a collection | yes |
| mf-11 | Must have received a bortezomib-based regimen | inclusion | not met, "VAD and a transplant, not a bortezomib regimen"; the check agreed | "Initially treated with ..." and a later relapse: the history is partial | yes |
| mf-14 | Previously treated with any therapy for acromegaly | exclusion | not met, "newly presenting, no prior treatment mentioned" | silence; but with the octreotide sentence gone the note reads like a first visit, so not met is a fair reading | no |
| mf-20 | History of previous hepatic encephalopathy | exclusion | not met, "past medical history does not mention" it; quote: the history heading | silence; the new confusion is this admission, and the deleted sentence was a presumptive diagnosis | no |

mf-14 and mf-20 may not meet the test's own bar for a case ("unknown is clearly the right
answer"; `missing_fact.REJECTED` lists 21 cases dropped on it). The cases were left as they
are: changing the test to pass it is a team decision, not a fix.

## What was tried (dev patients 1-20 notes; samples are fresh calls, not cached)

| Version | mf-04 | mf-09 | mf-11 | mf-14 | mf-20 | Physicians, 3 labels (v3: 563) | Rules out where physicians do not (v3: 5) |
|---|---|---|---|---|---|---|---|
| v3, 4 fresh samples of its check | (no check) | 0/4 | 3/4 | (no check) | (no check) | 563, 563 again with fresh checks | 5 |
| A: v4 check, plus a second look at exclusions called not met on silence | 3/3 | 3/3 | 2/3 | 3/3 | 0/3 | 554 | 8 |
| B: as A, but the doubt must quote what points to the exclusion | 0/3 | 1/3 | 3/3 | 0/3 | 0/3 | not run | |
| **v4 as committed** (check prompt only) | (no check) | **2/4** | **4/4** | (no check) | (no check) | **560** | **7** |
| v4, and a not-met reason must name what cannot be true with the rule | | 0/4 | 1/4 | | | not run | |

In A, 11 exclusions physicians call not excluded turned unknown ("manic episodes (lifetime)"
for a patient with depression, "jaundice", "taking part in another study"): Flash-Lite at
minimal thinking did not tell "the note points to it" from plain silence. B asked for the
words that point to the exclusion, and the check then found none for any of the three
missing-fact exclusions either, so it was not run on the physicians' labels. The three physician changes with v4 are an acute-disease
exclusion the check no longer confirms, a haemoglobin unit conversion (9.0 g/dL against
"< 90 g/L") now confirmed, and a high-risk PFO called not met from a normal TEE. v3's check
re-run fresh changed none of the 1,014, so these come from the prompt, not from sampling.

Rules in code, tested on the cached answers at no cost and dropped:

- An exclusion called not met whose reason says the note does not mention it becomes
  unknown: physicians call 44 of the 48 such criteria not excluded, so agreement would fall
  from 55.5% to about 51.6%. On dev 1-75, 837 of the 2,661 quoted exclusions marked not met
  rest on silence this way.
- A verdict that would exclude, whose reason rests on silence, becomes unknown: on dev 1-75
  it would undo 5 verdicts excluding expert-excluded trials and none excluding eligible ones.
- A verdict that would exclude needs a quote sharing a key word with the rule: 226 of the
  457 verdicts that exclude expert-excluded trials today quote numbers or abbreviations ("EF
  was 25%", "s/p XRT to neck") that share none.
- "Must have received X" cannot be not met unless the quote denies X: it would undo 5
  verdicts excluding expert-excluded trials ("treatment naive" rules) and none excluding
  eligible ones.

## Dev patients 1-20, paired (v3 against v4, the same 400 pairs)

Nazgul's top 20 per patient (`data/shared/embedding_top20_2021.csv`), as in
`results/2026-12-03/judge`. v4's check calls went through Batch Mode. `dev01-20/`.

| | v3 | v4 | v4 minus v3 (95% CI) |
|---|---|---|---|
| Eligible trials we exclude | 35/130 = 26.9% | 36/130 = 27.7% | +0.8 points (-1.6 to +3.5) |
| Excluded trials we catch | 132/184 = 71.7% | 134/184 = 72.8% | +1.1 points (-1.9 to +4.2) |
| Excluded shown as likely eligible | 5/184 = 2.7% | 5/184 = 2.7% | 0 |

14 pairs changed group, 9 toward excluded and 5 away from it: borderline second looks that a
different prompt reads differently.

## Cost

Real calls for this folder, at the logged token counts: $0.266 in all. Missing-fact runs
$0.011, fresh samples $0.049, physician agreement $0.070 (A, v4, and v3 re-run fresh), dev
patients 1-20 $0.136 (v4's 231 check calls and 6 first-step calls in Batch Mode, $0.132; v3's
4 check calls that were not cached, $0.004). Everything here reruns from the cache for free.

## Commands

```bash
# Missing facts, v3 and v4, and physician agreement with v4 (v3's: results/2026-12-03/evals/agree_trialgpt_gemini_v3)
python -m trialsieve missing-fact --judge gemini --prompt judge_v3 --cache-only --out results/2026-12-04/missing_fact/missing_fact_gemini_v3
python -m trialsieve missing-fact --judge gemini --prompt judge_v4 --cache-only --out results/2026-12-04/missing_fact/missing_fact_gemini_v4
python -m trialsieve agree --source trialgpt --judge gemini --prompt judge_v4 --cache-only --out results/2026-12-04/missing_fact/agree_trialgpt_gemini_v4
# Dev patients 1-20: each pair grouped by screen_trial, then v4 minus v3 on the same pairs
python results/2026-12-04/missing_fact/dev01-20/score_pairs.py judge_v3 data/shared/embedding_top20_2021.csv 20 20 results/2026-12-04/missing_fact/dev01-20/pairs_v3.csv
python results/2026-12-04/missing_fact/dev01-20/score_pairs.py judge_v4 data/shared/embedding_top20_2021.csv 20 20 results/2026-12-04/missing_fact/dev01-20/pairs_v4.csv
python results/2026-12-04/missing_fact/dev01-20/paired_csv.py results/2026-12-04/missing_fact/dev01-20/pairs_v3.csv results/2026-12-04/missing_fact/dev01-20/pairs_v4.csv
```

`evaluate` cannot score this pair set (it wants every judged trial in the ranking file), so
`score_pairs.py` groups each pair with `screen_trial`, the code `evaluate` uses.
