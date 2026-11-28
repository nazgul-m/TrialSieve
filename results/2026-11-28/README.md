# First runs with the real model (Nov 28)

Gemini Flash-Lite (`gemini-3.5-flash-lite`) as the rule-by-rule judge, on Nazgul's top 20
trials for the first 20 TREC 2021 dev patients (400 patient-trial pairs). The experts' TREC
labels score each pair: eligible, excluded or not relevant.

Patients 1-10 were used to write prompt v2 (by reading why v1 got them wrong). Patients
11-20 were not looked at before both prompts ran on them, so they are the fair check.

| Patients | Judge | Eligible trials we excluded (target < 10%) | Excluded trials we caught | Excluded trials shown as likely eligible (target < 5%) | AUROC (excluding) |
|---|---|---|---|---|---|
| 1-10 | code rules only | 1/70 = 1.4% | 9/95 = 9.5% | 0/95 = 0% | 0.54 |
| 1-10 | prompt v1 | 32/70 = 45.7% | 78/95 = 82.1% | 3/95 = 3.2% | 0.70 |
| 1-10 | prompt v2 | 21/70 = 30.0% | 77/95 = 81.1% | 4/95 = 4.2% | 0.77 |
| 11-20 | code rules only | 0/60 = 0% | 12/89 = 13.5% | 0/89 = 0% | 0.57 |
| 11-20 | prompt v1 | 31/60 = 51.7% | 82/89 = 92.1% | 0/89 = 0% | 0.71 |
| 11-20 | prompt v2 | 23/60 = 38.3% | 73/89 = 82.0% | 1/89 = 1.1% | 0.73 |

95% intervals (bootstrap by patient) are in the `*_metrics.json` files; with 10 patients
they are wide (v2 on 11-20, eligible excluded: 28.6% to 46.7%).

What it means:

- The model catches four in five of the trials the experts excluded, against one in ten for
  the age and sex rules alone, and it almost never shows an excluded trial as likely
  eligible (0% to 4%, under the 5% target).
- Its weak spot is the reverse: it puts a third of the expert-eligible trials in "excluded".
  That hides trials from the coordinator, the error the plan cares most about.
- Prompt v2 cuts that from about half to about a third on both sets of patients, for a
  10-point drop in excluded trials caught on 11-20. Those trials now land in "needs
  information", where the coordinator checks them, so v2 is now the default (CLI and app).

Prompt v2 (`trialsieve/prompts/judge_v2.txt`) changes two things:

1. Strict evidence: timing ("within 30 days", "active"), severity ("severe", "uncontrolled")
   and numbers must be stated in the note; a past history is not a current condition; no
   stretching ("CABG" is not neck surgery). v1 excluded trials over "prior CVA" against
   "stroke in the last 30 days" and "hypertension" against "no uncontrolled hypertension".
2. The model also sees the trial's original eligibility text, so it can tell when the
   splitter broke a list of alternatives (several eligible lymphoma types, "at least one of
   the following") into separate rules. The TREC files lose the indentation that shows this.

## What is left (v2, patients 1-10)

`judge_v2_patients01-10_eligible_but_excluded.csv` lists the 21 expert-eligible trials v2
still excludes, with the rule, the quote and the model's reason. A first read:

- 14: the note does contradict the rule as written (Burkitt lymphoma for a DLBCL trial, prior
  chemotherapy where the rule allows none, a 74-year-old against an "over 80" option). Either
  the expert label is lenient or the rule belongs to a cohort we did not spot. Our hand
  labels on these pairs will say which.
- 4: the model still over-reads (advice to take probiotics read as taking them, "consistent
  with AVM" read as a known AVM).
- 2: a rule that is one option of several, missed even with the original text.
- 1: the code's sex rule, which uses today's ClinicalTrials.gov record (now female only).

If all 14 are label leniency, the real rate is about 12% (7 of 56). If not, the next lever
is the decision rule: exclude only on exclusion rules and keep failed inclusion rules in
"needs information".

## Cost and time

| Run | Calls | Tokens in | Tokens out | Cost |
|---|---|---|---|---|
| v1, patients 1-10 | 190 | 222,512 | 173,048 | $0.50 |
| v2, patients 1-10 | 190 | 366,753 | 178,884 | $0.56 |
| v1, patients 11-20 | 180 | 188,492 | 133,822 | $0.39 |
| v2, patients 11-20 | 180 | 311,686 | 140,947 | $0.45 |

Flash-Lite list price: $0.30 per million tokens in, $2.50 out. About 5 cents and 10 seconds
per patient for 20 trials with 4 calls at a time (plan: under $0.40 and 2 minutes). Every
call is in the `*_model_calls.jsonl` files (tokens, seconds, parse problems; no patient text).

```bash
python -m trialsieve trec-screen --judge gemini --prompt judge_v2 \
    --ranking data/shared/embedding_top20_2021.csv --top 20 --patients all --max-patients 10 \
    --trec-dir ../data/trialgpt/trec_2021 --out results/screen_v2
```

Model answers are cached in `data/model_cache/`, so rerunning a finished run costs nothing.
