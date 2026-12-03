# Judging step: first results (Fri Nov 20, 2026)

Data: TREC Clinical Trials 2021 (our 75 dev patients), TrialGPT's copy of the April 2021 trial
text, and the age and sex fields from ClinicalTrials.gov today. No model was called: the judge
is a mock, so these numbers cover the code rules, the splitter and the plumbing, not the
model's verdicts. The 2022 test patients were not touched.

## 1. Age and sex rules in code, on every judged pair

35,810 expert-judged pairs (75 patients, 26,150 trials; 5,569 eligible, 6,018 excluded,
24,223 not relevant). 95% intervals from a bootstrap over patients.
The 22 other judged pairs (12 trials ClinicalTrials.gov did not return) are left out
here. Later runs (`evaluate`, Dec 3) read those trials from TrialGPT 2.0 and count all
35,832 pairs, 5,570 of them eligible; the same 67 eligible pairs are dropped.

| What | Result |
|---|---|
| Expert-excluded pairs the code rules exclude for free | **1,050 of 6,018 = 17.4%** (12.7% to 23.1%) |
| Expert-eligible pairs the code rules exclude (target: none) | **67 of 5,569 = 1.20%** (0.81% to 1.62%) |
| Pairs that need no model call at all | 5,152 of 35,810 = 14.4% |
| AUROC, excluded vs eligible, code rules alone | 0.58 (0.56 to 0.61) |

The 67 eligible pairs we exclude, read one by one (`hard_rules/dropped_eligible_review.json`):

- **54 look like errors in the expert labels.** The trial's own 2021 record excludes the
  patient: either its text states the same age or sex limit (22), or the text is silent and
  the age or sex field has not changed since 2021 (32). Example: a 31-year-old woman marked
  eligible for a trial whose text says "All children under the age of 18 years".
- **7 cannot be told apart:** the text is silent and the trial was updated after 2021.
- **6 are real misses:** the age or sex field is stricter than the trial's own text (a cohort
  with other ages, an "unless unfit" exception, a field that holds the mother's age, a "male
  only" field on a trial whose text has criteria for women). That is 0.11% of eligible pairs.
  The worksheet shows the code reason and the quote, so a coordinator can catch it.

Measurement changed the code once already: the first run dropped 75 eligible pairs, 8 of them
newborns, because trials put gestational age ("33 Weeks or older") in the age field. Limits of
20 weeks or more are now "unknown, check by hand" instead of "excluded".

Context, not a like-for-like comparison: TrialGPT reports an excluding AUROC of 0.80 for GPT-4
and 0.62 for the best non-LLM baseline, averaged over three cohorts on its top 500 trials per
patient. Our 0.58 comes from two code rules and no model.

## 2. Splitting eligibility text into rules

All 13,142 TREC 2021 trials in TrialGPT's files: 178,714 rules, median 10 per trial
(4 inclusion, 5 exclusion), 90th percentile 29. 787 trials (6%) have an inclusion list of
alternatives kept as one rule ("must not have any of the following" is not counted as one). 1 trial fell back to "whole text as one rule". 991 trials have
no exclusion rules at all.

Hand check of 20 random trials (`split/split_hand_check.md`, seeds 1 and 2):
- First 10: 9 clean. 1 missed a cohort heading, so 2 inclusion rules were labeled exclusion. Fixed.
- Next 10, after the fix: 9 clean. 1 minor: 3 rules lost their header as context (no wrong split).

Live ClinicalTrials.gov text: 5 trials checked, 4 clean. The fifth, a long NIH protocol, had
small problems: "--" sub-items (now handled), a heading without a colon kept as a rule, and one
sentence split in two.

## 3. Full pipeline on two dev patients (mock judge)

trec-20211 (45-year-old man, spinal anaplastic astrocytoma) and trec-202161 (45-year-old woman,
HER2-positive breast cancer), against the 522 trials TrialGPT retrieved for them.

| | trec-20211 | trec-202161 |
|---|---|---|
| Trials | 231 | 291 |
| Excluded by code (no model call) | 25 | 6 |
| Needs information (mock judge leaves every rule open) | 206 | 285 |
| Likely eligible | 0 (needs the model) | 0 (needs the model) |

Expert-eligible pairs excluded: 0 of 124. Expert-excluded pairs caught by code: 18 of 164.
Quote failures: 0 (code quotes come from the note). Worksheets: `screen_mock/*_worksheet.md`;
format examples: `screen_mock/*_example_screens.json`.

## Next

1. Plug Gemini Flash-Lite into `LLMJudge` and rerun section 3; then the 75 dev patients.
2. Hand-label the 30 pairs (sheet for the first 10: `labels/jules_10_pairs.csv`) to measure
   rule-level agreement (target 90%) and "unknown when the fact is missing" (target 85%).
3. Decide as a team whether the 54 suspect expert labels are scored as given or adjudicated.
