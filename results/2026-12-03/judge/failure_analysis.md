# Why prompt v2 excludes eligible trials (dev patients 1-20)

Categorized by an AI model (Claude), reading each patient note, the trial's 2021 text and the
model's answer. Not a clinician's review and not hand labels: treat the causes as a first
sort. Rows marked "debatable" could go either way.

Data: the Nov 28 prompt v2 answers on Nazgul's top 20 trials for dev patients 1-20 (400
pairs), replayed from the model cache. The replay gives the Nov 28 numbers to the pair
(21/70 and 23/60 eligible trials excluded) at no cost. Every row is in
`failure_analysis_v2_patients01-20.csv`: the rule that excluded the trial, the quote, the
model's reason, a cause per rule and a cause per pair.

## The 44 expert-eligible trials we exclude

A pair can be excluded by several rules. A pair counts as a lenient TREC label when at least
one of its excluding rules is right as written, because fixing the others would not move it.
Otherwise it takes the cause of its clearest error.

| Cause | Pairs | Patients 1-10 | Patients 11-20 | Excluding rules |
|---|---|---|---|---|
| Lenient TREC label (the judge is right as written) | 24 | 11 | 13 | 27 |
| Over-reading | 8 | 3 | 5 | 17 |
| Time window | 4 | 3 | 1 | 4 |
| Splitter error (one option of a list) | 3 | 2 | 1 | 4 |
| Flipped negation | 2 | 0 | 2 | 4 |
| Missing fact treated as not met | 1 | 1 | 0 | 5 |
| Lab value or unit | 1 | 0 | 1 | 1 |
| Hard-rule error | 1 | 1 | 0 | 1 |
| Abbreviation or synonym | 0 | 0 | 0 | 1 |
| Total | 44 | 21 | 23 | 64 |

Five of the 24 lenient labels are debatable. The rule column adds up to more than the pairs
because over-reading and missing facts often sit next to a correct exclusion in the same
trial.

What this means:

- About half of the "missed" trials are not judge errors. The note contradicts the rule as
  written: Burkitt lymphoma for a DLBCL trial, anaplastic astrocytoma for a low-grade one,
  EF 65% against "LVEF at most 60%", two prior C. diff recurrences against "primary episode
  or first recurrence", an implanted loop recorder against "no implanted device". The TREC
  experts judged eligibility loosely. With a perfect judge and today's aggregation, the
  TREC-measured rate would still be about 18% (24 of 130), not under 10%.
- The other 20 are real errors, and they have a common shape: the model decides a rule the
  note does not settle. Over-reading, time windows, lists of alternatives, a missing fact
  and a lab substitute all end in a decisive answer where the plan wants "unknown".
- Negation is rarer than expected on TREC (2 pairs) but real, and it also showed on the live
  demo (below).

## Examples

**Over-reading** (8 pairs, 17 rules): the answer claims more than the note says.

- "Actively taking Saccharomyces boulardii or other probiotic" marked met from "Pt was also
  encouraged to take probiotics". Advice is not taking (patient 6, NCT03834038).
- "A known (preexisting) source for ICH, for example a known untreated AVM" marked met from
  "consistent with AVM". The AVM was found by this admission's angiogram (patient 3).
- "Compromised pulmonary, cardiac, or liver function" marked met from "systemic amyloidosis
  (involvement of lungs, tongue, bladder, heart)": involvement is stated, compromised
  function is not (patient 17).
- "Immunosuppressed (... uncontrolled diabetes)" marked met from "Insulin Dependant
  Diabetic": the severity is not stated (patient 13).
- "Previously treated ... relapse following at least one autologous transplant" marked not
  met from "s/p allogeneic transplant"; the same note later says "autologous stem cell
  transplant" (patient 17).

**Time window** (4 pairs): a rule about the recent past decided from an undated history.

- "Heart infarction or cardiac surgery in last 3 months" marked met from "history of CAD
  and prior MI" (patient 19).
- "Active gastrointestinal bleeding, or in the last week" marked met from "Recent admission
  ...: UGIB" with no date (patient 7).
- "CLL patients on treatment" marked met from "he was ultimately switched to Campath
  therapy": a past switch, not current treatment (patient 8).

**Splitter error** (3 pairs): the rule is one option of a list; the patient meets another.

- "Age >80 AND symptomatic" is one of seven high-risk options under "at least one of the
  following". The splitter kept only the first three together; the model marked the 74-year-old
  as not meeting this option (patient 5).
- In a pancreatic cancer registry, "Must have undergone complete surgical resection" and
  "Pancreatic mass less than 4 cm" are options under "Patients must meet 1 of the following
  criteria"; she meets the first one, adenocarcinoma of the pancreas (patient 15).

**Flipped negation** (2 pairs, 4 rules).

- "Obstructing urolithiasis" marked met from "a non-obstructing stone in the L ureter"
  (patient 13).
- "Patients with significant non-endocrine medical conditions" marked met for acromegaly,
  an endocrine disease (patient 20).
- Live demo, Dec 2: on ShortStop-HER2 the rule "No stage IV (metastatic) breast cancer" came
  back met. The model's own reason says the opposite: "this rule is NOT met". The label is
  written before the reason in v2's answer format, so the model commits first and reasons
  after. In the 5,666 v2 answers on TREC patients 1-20 this exact contradiction never happens;
  it is rare but visible.

**Missing fact treated as not met** (1 pair, 5 rules): an "or" rule where one option is not
addressed, for example "aggressive non-Hodgkin's lymphoma and registered to front-line
CALGB protocols": Burkitt lymphoma qualifies, and registration is simply not mentioned
(patient 4).

**Lab value or unit** (1 pair): "Hgb ≥10 g/dL" marked not met from "Anemia (HCT 30.7)". A
hematocrit of 30.7 suggests a hemoglobin near 10; the note gives no hemoglobin (patient 15).

**Hard-rule error** (1 pair): the code's sex rule excluded a 74-year-old man from a carotid
surgery trial whose record says "female only" (and a minimum age of 40 months). The trial's
text has no sex limit and the record was last updated in 2012, so this is a data-entry error
in the record, not a change since 2021. A code fix would have to override the trial's own
field; we leave it and count it.

## Expert-excluded trials shown as likely eligible (5 of 184)

| Patient, trial | What happened |
|---|---|
| 5, NCT04651998 | Every inclusion rule met with a fair quote; the exclusions are not in the note. The judge looks right; the experts' reason is not visible. |
| 6, NCT00304408 | Over-reading: "All patients at the Houston VA with documented C. difficile infection" met, though the note does not say where she is treated. |
| 6, NCT00304356 | "Renal insufficiency (BUN or creatinine >2 times baseline)" left unknown for a dialysis patient; open exclusions do not block "likely eligible". |
| 6, NCT00304889 | "Medically unstable, e.g. in an ICU on pressors" became unknown when its quote was not found word for word; she was in the ICU on pressors earlier in the stay. |
| 19, NCT00170261 | Over-reading: "Two or more episodes of syncope within 12 months" met from "history of ... syncope" (no count). An ICD indication stayed unknown. |

Two come from over-reading an inclusion rule, and two from an exclusion the note arguably
answers but that stayed open. None of them is the judge being too strict.

## What we changed, and what it fixed

Details and numbers are in `README.md`. In short:

1. Over-reading, time windows, missing facts and lab substitutes (14 pairs): prompt v3 keeps
   v2 for every rule and adds a second look at each rule that would exclude the patient, with
   a prompt that asks for every qualifier of the rule in the note. On these patients it fixed
   7 of the 14 (and on patients 21-75, which nobody looked at, it cut eligible trials excluded
   from 22.9% to 15.6%).
2. Lists of alternatives (3 pairs): the check prompt reads the original text for "one of the
   following" headings. It fixed none of the 3; the splitter cannot see these lists in the
   flattened TREC text, and the model does not reliably find them either.
3. Negation (2 pairs, plus the demo): the check writes its reason before its label and marks
   rules written in the negative; code turns a verdict into unknown when its reason says the
   opposite or its quote negates the rule's key word, and sends it to the second look. Fixed
   1 of the 2, and the demo's "No stage IV" now excludes ShortStop-HER2 for the right reason.
4. A hedged quote ("likely abscess") can no longer exclude: that moved 1 lenient label.
5. The hard-rule error is a wrong record; we left the code rule as it is.
