# Labeling guide: what each label means (Dec 9)

Each sheet here holds every rule of 10 patient-trial pairs from TREC 2021 (dev). A person labels
each rule from the patient note alone. These hand labels measure how often the judge agrees with
a careful reader (`python -m trialsieve agree`), so they must come from people and stay
independent: never look at the judge's answers, the experts' verdicts or an AI estimate before
labeling.

On Dec 8 the TA noted that most rules we marked unknown seem to have an answer somewhere in the
note. So "unknown" is now narrow: it means nothing in the note bears on the rule. The label tool
shows the same definitions as this page.

## The four labels

Decide from the note only, one rule at a time.

- Met: the note shows the rule is true for this patient, in its own words or by clear implication (a definition, a named drug or procedure, a number inside the rule's range). For an exclusion rule, met means the exclusion applies and the patient is out. Quote the words.
- Not met: the note shows the rule is false for this patient: a stated negative, a number outside the range, a different diagnosis, stage or plan, a date outside the window, or a history or medication list that leaves it out. Quote the words.
- Not applicable: the rule cannot apply to this patient. It is written for a group they would not join (controls, another cohort, fertile women when the patient is 79), it is one option of a list the patient already meets another way, it is about what happens during the study (a reaction to the first dose), or it is about consent, willingness or the ability to follow the study, which the coordinator checks at enrollment. No quote.
- Unknown: nothing in the note bears on the rule, even by clear implication. Use it last, only after looking for the six kinds of evidence below. Typical: a lab value, score or measurement the note never gives, or an event that no sentence and no list touches.

## Before you choose unknown

Look for these six kinds of evidence. Each one answers the rule:

1. A stated negative that covers the rule: "past medical history is non-significant", "does not have any signs of dementia", "takes no other medications".
2. A number or result to check against the rule: "EF of 65%" against "ejection fraction between 15% and 40%"; a normal PT, PTT and INR against "uncorrected coagulopathy".
3. A history, treatment or medication list: a long-term disease, major procedure or regular drug that is not on the list is absent. A list does not answer one-off or rarely charted facts (an allergy to a device material, another study).
4. A date or time: "the most recent just 1 month ago", "recently diagnosed" or "is offered Levodopa" answers a window such as "within 60 days" or "on the therapy for 6 months or longer".
5. What a finding means by definition: metastases to the adrenal glands are distant metastases; mitral valve prolapse with regurgitation is primary mitral regurgitation.
6. The patient's situation or plan: "now prepared to undergo mitral valve repair/replacement surgery" answers "eligible for a mitral surgery intervention" (met).

A rule joined by "or" is met when one option is shown, not met only when every option is shown false, and otherwise unknown. A rule joined by "and" is met only when every part is shown, not met when one part is shown false, and otherwise unknown.

## Worked examples from our sheets

| Pair, rule | The note | Label | Why |
|---|---|---|---|
| trec-202164, NCT02693847, inclusion: "HIV Infection" | "His past medical history is non-significant." (his infections are HCV and HBV) | not met | stated negative |
| trec-202112, NCT01920698, inclusion: "Left ventricular ejection fraction between 15% and 40%" | "EF of 65% on TTE" | not met | number |
| trec-202160, NCT02006303, exclusion: "Uncorrected coagulopathy" | "PT: 12 second PTT: 34 second INR: 0.9" | not met | normal result |
| trec-202117, NCT00367185, inclusion: "Previously untreated patients" | "Initially treated with melphalan and prednisone, followed by VAD regimen, and autologous stem cell transplant." | not met | treatment history |
| trec-202112, NCT01920698, exclusion: "Stroke within three months prior to randomization." | The Past Medical History list (Marfans Syndrome to foot surgery) has no stroke. | not met | history list |
| trec-20216, NCT02589847, inclusion: "A positive stool test for the presence of C. difficile within 60 days prior to enrollment" | "C diff assay positive on admission" | met | date: this admission |
| trec-202175, NCT03703570, inclusion: "... have been on the therapy for 6 months or longer ..." (levodopa) | "He is offered Levodopa and Trihexyphenidyl." | not met | time: not started yet |
| trec-202111, NCT03813706, exclusion: "distant metastasis" | "Metastatic to lymph nodes and adrenal glands" | met | definition |
| trec-202112, NCT01920698, exclusion: "Eligible for a mitral surgery intervention according to the Heart Team." | "now prepared to undergo mitral valve repair/replacement surgery" | met | plan |
| trec-202116, NCT00730067, exclusion: "Fall in blood pressure ... after intake of the first dose of trial medication." | Happens during the study. | not applicable | during the study |
| trec-202116, NCT00730067, inclusion: "Reliable anticonception for fertile women." | "79 yo F" | not applicable | another group |
| trec-202121, NCT04743323, inclusion: "Characteristic findings of AP on computed tomography ...", one of a list that needs two | The pain and "high amylase (1200)" already make two. | not applicable | list met another way |
| trec-202125, NCT00001378, inclusion: "Bilirubin normal." | The note gives no lab values. | unknown | nothing bears on it |
| trec-202112, NCT01920698, exclusion: "Participation to another trial." | Nothing about other studies. | unknown | nothing bears on it |

## Label, relabel, score

```bash
python -m trialsieve label --sheet labels/jules_10_pairs.csv               # label a sheet; open http://127.0.0.1:8010
python -m trialsieve label --sheet labels/apoorva_10_pairs.csv --relabel   # label its unknowns again
python -m trialsieve agree --labels labels/apoorva_10_pairs.csv labels/apoorva_10_pairs_relabel.csv --judge gemini
```

Relabel mode shows only the rules the sheet marks unknown, with the note, the rule and these
definitions, and no model answer. It saves to `labels/<name>_10_pairs_relabel.csv`, where each row
keeps its first label in `old_label`; the first sheet does not change, and stopping and starting
again picks up where you left off. In `agree`, a later sheet's label replaces an earlier one's for
the same rule, and an empty one does not, so the command above scores the new labels where there
are some and the first ones elsewhere. `labels/*_10_pairs.csv` still matches only the first sheets.

After you relabel, and not before: one AI reader's estimate of how many of these unknowns the note
answers is in `results/2026-12-09/unknown_labels/README.md`. It is an estimate, not labels.

## Files

| File | What |
|---|---|
| `apoorva_10_pairs.csv`, `nazgul_10_pairs.csv` | Hand labels: Apoorva's 150 rules (Dec 8) and Nazgul's 161 (Dec 7). |
| `jules_10_pairs.csv` | Jules's sheet, not labeled yet. |
| `jules_10_pairs_ai.csv` | Labels made by an AI model (Claude) on Nov 29, marked in every row. Not hand labels. |
| `*.notes.md` | The patient notes and trial titles for each sheet, with short instructions. |
| `*_relabel.csv` | Relabel mode's output, once someone runs it. |
| `nazgul_10_pairs_relabel.csv` | Nazgul's relabel of her 122 unknowns (Dec 10, PR #8): 31 now answered from the note. Scored in `results/2026-12-10/agree` (agreement 81.2% before, 77.2% after). |
| `apoorva_10_pairs_relabel.csv` | Apoorva's relabel of her 108 unknowns (Dec 10, PR #9): 27 now answered from the note. Scored in `results/2026-12-11/agree` (agreement 66.0% before, 73.0% after). |
