# Why the held-out test got 47 pairs wrong (Dec 9)

The Dec 8 held-out run (`../test_gemini_rules-first_top20_patients01-50`) made two kinds of
error in the top 20:

- **Shown as likely eligible, expert-excluded:** 19 of 185 expert-excluded pairs (10.3%, target under 5%).
- **Eligible, but we exclude:** 28 of 435 expert-eligible pairs (6.4%, target under 10%).

Both counts are confirmed from `screened_pairs.csv`, and the 28 match `eligible_but_excluded.csv`
(40 excluding rules). This folder groups the 47 by cause. It is reading only: no number in the
run changes, and nothing in the pipeline changed because of it.

## How I read them

1. `rebuild_cases.py` screens the 47 pairs again with the frozen code and a judge that may only
   read the model cache (0 model calls, 76 cached answers). Every pair lands in the same group as
   in the run. It loads no label file; the labels come from the run's `screened_pairs.csv`.
2. For each pair I read the note, the trial text as the judge saw it, every rule and verdict, and
   for the 19 shown as likely eligible also the trial's summary on ClinicalTrials.gov
   (`data/ctgov_cache`). All of it is in `cases.md`.
3. The deciding rule: for the 28 we excluded, the rule that excluded (4 pairs had 2 or more; I
   took the main one). For the 19 shown as likely eligible, the criterion that most plausibly made
   the experts exclude, and how we handled it.
4. I wrote a short open code for each pair, then merged the codes into 5 causes. One row per pair
   in `errors.csv`: the cause, a finer sub-cause, the deciding rule, our label and quote, one
   sentence on what went wrong, and my confidence.

## Counts by cause

| Cause | Shown as likely eligible | Eligible, but we exclude | All errors |
|---|---|---|---|
| Expert label looks wrong | 1 (5%) | 17 (61%) | **18 (38%)** |
| Judge misread the rule | 8 (42%) | 8 (29%) | **16 (34%)** |
| Requirement not in the criteria the judge saw | 6 (32%) | 0 | 6 (13%) |
| Diagnosis already made, not named | 4 (21%) | 0 | 4 (9%) |
| Rules split wrongly | 0 | 3 (11%) | 3 (6%) |
| **Total** | **19** | **28** | **47** |

Shares are of each column, rounded. What each cause means:

- **Expert label looks wrong.** Our verdict follows the note and a written criterion; the TREC
  label disagrees (17 times the note fails a criterion of a trial the experts marked eligible;
  once the note meets every written criterion of a trial they marked excluded).
- **Judge misread the rule.** The note had the facts, and the judge read the rule wrongly:
  - skipped a qualifier: 9 (7 shown as likely eligible, 2 excluded). It matched the main
    condition and ignored "without cholesteatoma", "not undergone previous biopsy", "confirmed by
    ultrasound or MRI" (twice), "healthcare workers", "admitted to" a hospital, stroke patients,
    "per day" and "Diabetes I";
  - too literal, another name for the same thing: 3 (NIA-AA instead of NINCDS-ADRDA twice;
    plaques instead of papules for hives);
  - too literal, a rule for some patients applied to all: 3 ("stable dose" of background drugs
    read as "must take them", twice; the definition of non-childbearing potential);
  - the second look cleared a correct exclusion: 1.
- **Requirement not in the criteria the judge saw.** The deciding requirement is only in the
  title or summary (3: COVID pneumonia, unexplained azoospermia, injection therapy for tennis
  elbow), in the study design (2: randomized watchful waiting, follow-up of an earlier cohort), or
  in criteria text that TrialGPT's file cut short (1). The judge sees the title and criteria, not
  the summary; the experts saw the whole record.
- **Diagnosis already made, not named.** The trial wants a case still being worked up
  (unexplained syncope, an effusion of unknown cause, suspected arteritis before biopsy). The
  note already gives the answer as findings without naming it, and the judge missed it.
- **Rules split wrongly.** A list of options became must-haves (2: cases or controls; a list of
  symptoms), or "will be excluded" lines under the inclusion heading became inclusion rules (1).

## The two biggest causes

**1. Expert label looks wrong: 18 of 47.** Almost all are expert-eligible pairs we excluded.

- Patient trec-202238 alone gives 6. The note says "hand tremor that started few months ago".
  The experts marked six essential tremor trials eligible, and we excluded each: five need a
  longer history ("Essential Tremor diagnosis at least 3 years duration", NCT03769961; "tremor
  present in both hands for at least one year", NCT00223743), and NCT00001925 excludes "Any
  patient with pathologic tremor, such as ... essential tremor".
- NCT01541813, "Rare Iron Overloads Except C282Y Homozygosity", lists "HFE hemochromatosis:
  C282Y/C282Y homozygosity" under non-inclusion. Patient trec-20223: "Genotype testing is
  consistent with homozygosity for the C282Y mutation." Marked eligible.

If a person confirms these 17, the pipeline's own mistakes among expert-eligible pairs are 11,
not 28. The 18 label calls come from 8 patients, 9 of them from 2 (trec-202238 and trec-202248),
so treat this as a reading to check, not a corrected score.

**2. Judge misread the rule: 16 of 47.** It is the biggest cause among the pairs shown as likely
eligible (8 of 19), the error kind that misses its target.

- Skipped a qualifier. NCT00222417 asks for a "Tympanic membrane perforation without chronic
  secretion or cholesteatoma". Patient trec-202225 has "intermittent ear discharge" and "a small
  perforation in the left tympanic membrane and a pearly mass behind the membrane". The judge said
  met, with the reason "a pearly mass suggesting cholesteatoma".
- Too literal. NCT00870519 asks for "probable Alzheimer's disease based on ... NINCDS/ADRDA
  criteria". Patient trec-202250: "The diagnosis of AD is made using the National Institute on
  Aging and the Alzheimer's Association (NIA-AA) criteria." The judge said not met, "not the
  NINCDS/ADRDA criteria required by the rule". NIA-AA is the 2011 update of NINCDS-ADRDA. Same on
  NCT01231971.

## Other things the reading shows

- Shown as likely eligible (10.3%) is the error kind above target, and 18 of its 19 are ours or
  the trial text's, not the label's: the judge misread a rule (8), the requirement was not in the
  criteria (6), or the note gave the diagnosis without naming it (4).
- TREC 2022 notes read like exam questions: they describe findings and leave the diagnosis
  unnamed ("Echocardiography shows asymmetric interventricular septal hypertrophy"; "epithelioid-type
  cells with very long microvilli"). In 4 of the 19, the judge did not turn the findings into the
  diagnosis.
- Two settings of the frozen pipeline let errors through (reported, not changed). "Likely
  eligible" (strict) needs every inclusion rule met but ignores open exclusion rules, so an
  exclusion left unknown never blocks it (2 of the 19: NCT02781207, NCT04235998). And when the
  second look overturns an exclusion with a definite answer ("not applicable" here) instead of
  "unknown", the exclusion is cleared and the trial can show as likely eligible; `screen.decide`
  holds a doubted trial in needs information only when the second look says unknown (1 case:
  NCT02280343).
- The 47 errors come from 24 of the 50 patients.

## Caveats

- One reader, and an AI one (Claude, Dec 9). My confidence is high for 24 pairs, medium for 19
  and low for 4. A teammate should re-read at least the 18 label calls and the 4 low ones;
  `cases.md` has every note, trial text and verdict.
- TREC labels are trial-level: the experts never say which criterion decided. For the 19 shown as
  likely eligible, the deciding criterion is my best guess.
- Small counts: 19 and 28 pairs from 24 patients, and one patient gives 6. A few changed calls
  move the shares a lot.
- The experts saw the whole trial record and may have weighed facts differently. For example,
  factor VIII activity of 40% (3 hemophilia pairs) may have been measured after treatment.
- No reported number changes. The held-out run stays as it came out, and nothing in the pipeline
  changed because of this reading.

## What it suggests for a later version (not done; the tested pipeline stays frozen)

- Check every part of a rule before answering met: "without", "not", "confirmed by", and the
  population ("healthcare workers", "admitted").
- Read "stable dose of X" as "if taking X", and accept a newer name for the same criteria.
- Give the judge the trial summary, so requirements stated only there can be checked.

## Deck-ready

Of 47 wrong calls, 18 look like expert-label slips (tremor for "a few months" marked eligible for
trials needing 1 to 3 years). In 16, the judge misread a rule, often skipping a qualifier like
"without cholesteatoma".
