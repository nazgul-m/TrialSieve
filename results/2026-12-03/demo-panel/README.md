# Demo panel (Dec 3): eight made-up patients, screened live

The eight example patients in `app/examples.json`, each screened the way the page does it:
the note is read (condition and place), then `pipeline.screen` searches ClinicalTrials.gov
within 50 miles, drops trials by age, sex or status in code, ranks the rest with MPNet, and
the judge (Gemini 3.5 Flash-Lite, prompt v3) marks every rule of the best 15. One command:
`python -m app --panel`. The patients are made up and have no expert labels, so this shows
what the app does with full referral notes, not how accurate it is.

## In short

- **Every screen worked end to end.** 856 recruiting trials were found near the eight
  patients (21 to 272 each; two searches needed a second page of results), 28 were ruled out
  by age, sex or status, and the best 15 of the rest were judged for each patient: 120 trials.
- **13 trials came back likely eligible, for 6 of the 8 patients.** The five-sentence demo
  note of Dec 2 reached none. 37 need information and 70 are excluded. The lung cancer and
  heart failure patients have none (see below for the rules that stayed open).
- **A first run costs 8.5 cents and takes 19 seconds per patient on average.** The most:
  13.8 cents and 29 seconds (breast cancer: long oncology criteria). Every judge call was
  new; all eight cost $0.678.
- **top_k stays 15.** Judging 20 trials found 65 likely eligible or needs-information trials;
  the top 15 hold 77% of them, the top 10 only 49%. Top 20 would cost 11.2 cents per patient
  on average, over the 10-cent limit. Two patients cost more than 10 cents even at 15.
- **Things to know before showing it:** one breast cancer trial with 150 rules gets its
  answer cut off at the model's output limit, so all its rules stay unknown, and it costs 2.4
  cents on every screen. A few exclusions look wrong (listed below).

## The panel: top 15, recorded for the replay

<!-- panel:start -->
Made by `python -m app --panel --top-k 15` on Dec 3, 2026 at 12:19 PM ET (code b3ab128). Judge: model:gemini-3.5-flash-lite, prompt judge_v3; ranker: embeddings-mpnet; the best 15 of the trials the code rules keep are judged; within 50 miles; the search reads up to 1,000 trials. Each screen was recorded for the replay.

| Patient | Searched | Ruled out by code | Judged | Likely eligible | Needs information | Excluded | Quote failures | Seconds | Model calls | Cents |
|---|---|---|---|---|---|---|---|---|---|---|
| Breast cancer, HER2-positive, Brooklyn NY | 272 | 11 | 15 | 1 | 5 | 9 | 49 | 29 | 26 | 13.8 |
| Lung cancer, EGFR-mutant, after osimertinib, Los Angeles CA | 205 | 0 | 15 | 0 | 6 | 9 | 8 | 23 | 29 | 9.3 |
| Colorectal cancer, metastatic, KRAS G12D, Houston TX | 154 | 3 | 15 | 1 | 3 | 11 | 37 | 23 | 27 | 10.0 |
| Type 2 diabetes with obesity and kidney disease, Washington DC | 55 | 5 | 15 | 1 | 4 | 10 | 5 | 16 | 27 | 6.7 |
| Heart failure, reduced ejection fraction, Chicago IL | 53 | 2 | 15 | 0 | 4 | 11 | 38 | 17 | 28 | 8.0 |
| Early Alzheimer's disease, Miami FL | 38 | 1 | 15 | 2 | 6 | 7 | 13 | 18 | 24 | 7.3 |
| Rheumatoid arthritis, active on methotrexate, Dallas TX | 21 | 1 | 15 | 2 | 4 | 9 | 17 | 15 | 27 | 7.4 |
| Depression, treatment-resistant, Boston MA | 58 | 5 | 15 | 6 | 5 | 4 | 1 | 12 | 20 | 5.3 |
| Total | 856 | 28 | 120 | 13 | 37 | 70 | 168 | 152 | 208 | 67.8 |
| Average per patient | 107.0 | 3.5 | 15.0 | 1.6 | 4.6 | 8.8 | 21.0 | 19.1 | 26.0 | 8.5 |

Time is the screen as the page times it: search, code rules, ranking and judging. On average the search took 0.4 s, ranking 1.5 s (95 trials embedded, 8 from the embedding cache) and judging 17.1 s. The notes' readings came from the model cache. Cents are what the model calls cost, reading the note included; 8 of the 208 calls came from the model cache, so this run cost $0.678 against $0.681 without the cache.

Where the judged trials ranked (1 is the ranker's best fit):

| Patient | Likely eligible | Needs information | Excluded |
|---|---|---|---|
| Breast cancer, HER2-positive, Brooklyn NY | 14 | 1, 2, 8, 12, 15 | 3, 4, 5, 6, 7, 9, 10, 11, 13 |
| Lung cancer, EGFR-mutant, after osimertinib, Los Angeles CA | none | 1, 4, 8, 11, 13, 14 | 2, 3, 5, 6, 7, 9, 10, 12, 15 |
| Colorectal cancer, metastatic, KRAS G12D, Houston TX | 12 | 2, 8, 15 | 1, 3, 4, 5, 6, 7, 9, 10, 11, 13, 14 |
| Type 2 diabetes with obesity and kidney disease, Washington DC | 14 | 1, 2, 6, 7 | 3, 4, 5, 8, 9, 10, 11, 12, 13, 15 |
| Heart failure, reduced ejection fraction, Chicago IL | none | 4, 6, 7, 13 | 1, 2, 3, 5, 8, 9, 10, 11, 12, 14, 15 |
| Early Alzheimer's disease, Miami FL | 3, 14 | 1, 4, 5, 8, 13, 15 | 2, 6, 7, 9, 10, 11, 12 |
| Rheumatoid arthritis, active on methotrexate, Dallas TX | 11, 13 | 1, 2, 3, 4 | 5, 6, 7, 8, 9, 10, 12, 14, 15 |
| Depression, treatment-resistant, Boston MA | 2, 4, 5, 7, 10, 11 | 1, 3, 8, 12, 14 | 6, 9, 13, 15 |

With a smaller top_k, from the same ranks and each trial's own calls (time estimated):

| top_k | Likely eligible kept | Needs information kept | Excluded kept | Cost per patient | Most for one patient | Time per patient | Longest |
|---|---|---|---|---|---|---|---|
| 5 | 4 | 17 | 19 | 2.9 cents | 5.0 cents | 8 s | 14 s |
| 10 | 6 | 26 | 48 | 6.0 cents | 10.9 cents | 14 s | 24 s |
| 15 | 13 | 37 | 70 | 8.5 cents | 13.8 cents | 19 s | 29 s |

Real model calls in this run: $0.678 of a $0.85 limit.

Answers cut off at the model's output limit (that trial's rules stay unknown): Breast cancer, HER2-positive, Brooklyn NY, 1.

Every number is in `summary.json`; every model call is in `model_calls.jsonl` (`python -m trialsieve cost-report <folder>`).
<!-- panel:end -->

The ranks show the ranker does not sort by eligibility: 7 of the 13 likely-eligible trials
sit at ranks 11 to 15. That fits the Dec 3 ranking results: a ranker reads the disease, not
the eligibility (`results/2026-12-03/ranking`).

## How many trials to judge (top_k)

The task: the smallest top_k that keeps most of the useful trials (likely eligible or needs
information), within 10 cents and 2 minutes per patient. To see past rank 15, the same eight
patients were judged again with top_k 20 (`top20/`; ranks 1 to 15 came from the model
cache and were the same trials with the same answers, so only ranks 16 to 20 were new).

| top_k | Likely eligible kept (of 21) | Needs information kept (of 44) | Both | Patients with a likely-eligible trial | Cost per patient, average (most) | First-run time per patient, average (longest) |
|---|---|---|---|---|---|---|
| 5 | 4 | 17 | 32% | 2 of 8 | 2.9 cents (5.0) | 8 s (14 s), estimated |
| 10 | 6 | 26 | 49% | 2 of 8 | 6.0 cents (10.9) | 14 s (24 s), estimated |
| **15** | **13** | **37** | **77%** | **6 of 8** | **8.5 cents (13.8)** | **19 s (29 s), measured** |
| 20 | 21 | 44 | 100% | 6 of 8 | 11.2 cents (16.9) | 24 s (35 s), estimated |

Cost at each top_k adds up each judged trial's own calls at list price (both steps of prompt
v3) and the note's reading. Times other than 15 are estimated: the first run's judging time,
scaled by the share of call time the first k trials took (calls run 4 at a time).

**Choice: keep 15**, the app's default since Dec 2. It is the smallest top_k that keeps most
of what top 20 finds (77%; top 10 keeps under half), and the largest whose average stays
under 10 cents. Time is far from the limit at every top_k (the longest screen, 35 s at top
20). Two patients pass 10 cents at 15: breast cancer (13.8 cents, of which 2.4 for the trial
whose answer is cut off) and colorectal cancer (10.0). For the breast cancer patient, top 10
already costs 10.9 cents. Ranks 16 to 20 still held 8 likely eligible and 7
needs-information trials, so judging more would find more; the limit is cost.

## Where nothing reached likely eligible

Every needs-information trial of these two patients, with the rules that kept it out of
likely eligible (an inclusion rule left unknown, or an exclusion a first reading found and
the second look left open):

- **Lung cancer, EGFR-mutant (Los Angeles)**, 6 trials: measurable disease per RECIST 1.1
  (twice; the note gives lesion sizes but never says "measurable"), consent, archival tissue
  (twice), a screening window, "eligible for platinum doublet chemotherapy", "not eligible
  for an approved targeted therapy", life expectancy and suitability for radiation (an SBRT
  trial), and one doubted exclusion for brain metastases although the note says the brain
  MRI showed none. In one trial for first treatment, "no prior EGFR TKI" lost its quote and
  stayed unknown, so a trial she cannot join shows as needs information.
- **Heart failure (Chicago)**, 4 trials: heart failure diagnosed 6 months or more before
  screening (its quote was not found word for word) and a recent-admission exclusion read
  against his August stay and then left open, "able to respond in English", nine rules of a
  device trial (a CardioMEMS sensor, willingness to get an LVAD, cardiac index, consent), and
  one doubted rule: a trial for an ejection fraction above 40% (this patient's is 30%) was
  excluded on the first reading, but the second look left it open, so it shows as needs
  information instead of excluded.

## What looks wrong

No expert labels exist for these patients; these are the exclusions a reviewer would question
from the rule and quote the page shows, plus two problems in the trial text:

- Depression: excluded for "HAM-A 22 or less" on the quote "HAM-D 17-item 23" (a depression
  scale read as the anxiety scale), NCT06633016.
- Rheumatoid arthritis: excluded for "another autoimmune rheumatic disease that is active",
  quoting her rheumatoid arthritis itself, NCT07737743.
- Type 2 diabetes: two exclusions for "stable body weight for 3 months" on "up 4 kg in the
  past year" (NCT07662109, NCT07784270), a time window read too loosely.
- Breast cancer, NCT06435429: the trial text says "Participants are excluded from the study
  if any of the following criteria apply" instead of "Exclusion Criteria", so the splitter
  filed every exclusion as an inclusion, and "has uncontrolled or significant cardiovascular
  disease" excluded a patient with none.
- Breast cancer, NCT07137416: the registry lists "chest radiation therapy within 4 weeks"
  under inclusion criteria; read as written, radiation in April 2024 fails it.
- Type 2 diabetes, NCT05390892: "active smoking" is one of several risk features a patient
  needs one of, but it was judged as a rule of its own.
- Breast cancer, NCT04802759: 150 rules; the answer is cut off at 8,192 output tokens, so its
  147 model rules stay unknown. A cut-off answer is not cached, so every screen pays for it
  again (2.4 cents). The page now says when an answer was cut off.

Quote failures (168 at top 15) are mostly harmless here: 145 are exclusion rules judged
"does not apply" on facts the note never mentions (114 with no quote at all). The quote check
turns them into unknown, and an open exclusion rule does not keep a trial from likely
eligible. Of the other 23, 21 are inclusion rules, which can.

## How it was run, and what it cost

- The eight notes were written from clinical knowledge and committed at 12:01 PM ET
  (`906afd1`), before the first model call (the notes' readings, 12:14 PM ET) and the first
  screen (12:19 PM ET). No note was changed after that.
- Gemini read the same condition and place as the offline rules for seven notes. For the
  depression patient it read "major depressive disorder" (58 trials nearby); "depression"
  would have found 116. The panel kept Gemini's reading, as the page would.
- The ranker's embedding cache was emptied before the first run, so its times include
  embedding every trial (95 a patient on average, 1.5 s; 4.2 s for the 261 breast cancer
  trials on this Mac's GPU). With the cache, ranking took 0.1 s.
- Commands (from the repo root, with a Gemini key):

  ```bash
  python -m app --panel --judge gemini --top-k 15 --max-usd 0.85    # this folder, recorded for --replay
  python -m app --panel --judge gemini --top-k 20 --no-record --out results/2026-12-03/demo-panel/top20 --max-usd 0.30
  python -m app --panel --judge gemini --top-k 20 --only depression-boston --no-record \
      --out results/2026-12-03/demo-panel/top20 --max-usd 0.03       # after the guard refused 3 calls
  python -m trialsieve cost-report results/2026-12-03/demo-panel     # every call, both folders
  ```

- Real spend, from the call logs: $0.681 here (the 8 readings, $0.004, and the top-15 run,
  $0.678) and $0.237 in `top20/`, so $0.918 in all.
- In the top-20 run the spending guard refused 3 calls for the depression patient at the
  end: it set aside 2 cents for each call in flight, 4 at a time. The first `--only` try was
  refused once more for the same reason (it had spent 0.4 cents of 5). The guard now waits
  for calls in flight to finish before it refuses, and the second try finished. The panel
  now flags a screen with failed or refused calls and does not record it for the replay.
- Two recordings (Los Angeles, Houston) say code `b3ab128+changes`: a test file was edited
  while the run was going. The app's code was `b3ab128`.

## Files

| File | What |
|---|---|
| `README.md` | This page; `python -m app --panel` rewrites only the part between the two marker lines |
| `summary.json` | Every number above, per patient and per judged trial (rank, group, rules, calls, cost) |
| `model_calls.jsonl` | Every model call: the 8 readings and the top-15 run |
| `top20/` | The top-20 run: its README, `summary.json` and call log |
| `../../../app/recordings/` | The eight recorded screens and their ClinicalTrials.gov answers, for `python -m app --replay` |
