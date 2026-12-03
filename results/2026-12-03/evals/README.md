# Dec 3: the full pipeline scored on dev, rule agreement with physicians, missing facts

All numbers are on development data: TREC 2021 patients and TrialGPT's SIGIR annotations.
No TREC 2022 label was read. 95% intervals come from 1,000 bootstrap resamples of
patients. Each folder holds the command that made it (`command.txt`), every number
(`metrics.json` or `agreement.json`), a summary, and one row per pair, criterion or case.
Every folder was made at commit 3beb84a, except `agree_trialgpt_gemini_v3` (commit
b4fb2e0). The dev runs rank with MiniLM, the app's ranker until MPNet replaced it later on
Dec 3 (`../ranking`). The Gemini ones replay answers from the model cache, so rerunning
them is free; the real model calls behind them are listed under "Cost".

## What we ran

| Folder | What |
|---|---|
| `dev_mock_rules-first_top20` | All 75 dev patients. Hard rules, then the ranker's top 20, then the mock judge (every rule unknown) |
| `dev_mock_rank-first_top20` | The same with the ranker first, as the app did until Dec 2 |
| `dev_gemini_rules-first_top20_patients01-20` | Gemini, prompt v2, dev patients 1-20 |
| `dev_gemini_rules-first_top20_patients11-20` | The same, patients 11-20 only: prompt v2 was written from 1-10 |
| `dev_gemini_rank-first_top20_patients01-20` | Gemini with the ranker first; reproduces the Nov 28 numbers exactly |
| `agree_trialgpt_gemini` | Gemini, prompt v2, on TrialGPT's 1,015 physician-labeled criteria (1,014 scored: one has no criterion text) |
| `agree_trialgpt_gemini_v3` | The same with prompt v3 (commit b4fb2e0): 55.5% agree, and we rule a patient out where physicians do not on 5 of 981 criteria |
| `missing_fact_gemini` | Gemini, prompt v2, on 20 dev cases with one fact deleted |

## Results against the plan's targets

| Measure | Result (95% CI) | Target |
|---|---|---|
| NDCG@10, embeddings vs keyword search, 75 patients | 0.594 (0.545 to 0.646) vs 0.241 (0.196 to 0.292); 2.46 times (2.04 to 3.01) | 1.10 times: met |
| Expert-eligible pairs the hard rules drop, 75 patients | 67 of 5,570 = 1.2% (0.8% to 1.6%) | 0: not met (on Nov 20, 54 of these 67 read as label errors) |
| Excluded shown as likely eligible, Gemini, patients 1-20 | 5/180 = 2.8% (0.0% to 7.1%) | under 5%: met |
| Eligible we exclude, Gemini, patients 1-20 | 46/136 = 33.8% (26.1% to 41.5%); 11-20 alone 25/65 = 38.5% | under 10%: not met |
| Excluded we catch, Gemini, patients 1-20 | 144/180 = 80.0% (73.6% to 85.6%) | |
| Quotes found word for word, of quotes given | 1,526/1,549 = 98.5% (97.3% to 99.4%) | 100%: not met |
| Met or not met given with no quote (become unknown) | 608/2,157 = 28.2% (22.5% to 33.2%) | |
| Rule agreement with physicians, met / not met / unknown | 562/1,014 = 55.4% (50.7% to 59.7%); GPT-4 92.1% on the same rows | 90%: not met |
| Unknown when the fact is missing: criteria physicians call unknown | 261/293 = 89.1% (84.6% to 92.6%) | 85% |
| Unknown when the fact is missing: 20 dev cases with one fact deleted | 15/20 = 75% (56% to 90%) | 85% |
| Unknown when the fact is missing, both together (the plan's measure) | 276/313 = 88.2% | 85%: met, but the deletion cases alone are not |
| Cost per patient, list price, Gemini top 20 | $0.054 ($0.049 to $0.059) | under $0.40: met |

Time per patient: answers from the cache take no time, so these runs cannot measure it.
Fresh calls took a median 1.6 seconds each (4 at a time); with 20 trials that is about
10 seconds per patient, as on Nov 28 (target 2 minutes: met).

## Missed patients: where every expert-eligible pair ends

Gemini, prompt v2, patients 1-20, hard rules first (`dev_gemini_rules-first_top20_patients01-20`):

| Stage | Expert-eligible pairs | Share (95% CI) |
|---|---|---|
| Dropped by hard rules | 16 | 1.1% (0.4% to 1.9%) |
| Outside the ranker's top 100 | 885 | 58.2% (53.0% to 63.0%) |
| Outside the screened top 20 | 483 | 31.8% (28.0% to 35.6%) |
| Excluded by the judge | 46 | 3.0% (2.3% to 3.9%) |
| Needs information | 57 | 3.8% (2.8% to 5.0%) |
| Likely eligible | 33 | 2.2% (1.4% to 3.4%) |

TREC patients have about 74 expert-eligible trials each among about 478 judged ones, so a
top 20 can only ever show a few of them; the ranker's depth, not the judge, is where most
eligible pairs are lost. Per patient the picture is better: 19 of 20 patients see at least
one expert-eligible trial as likely eligible or needs information, and 14 of 20 see one as
likely eligible.

## Did measurement change a decision?

1. **Hard rules before the ranker.** With the mock judge on all 75 patients, filtering age
   and sex before ranking puts 617 expert-eligible trials in front of the coordinator
   instead of 548 (12.6% more), and 73 instead of 71 patients see at least one, for 1,500
   judge calls instead of 1,312. The app ranked first when this ran; on this evidence it has
   filtered first since the evening of Dec 2 (app/pipeline.py), as the plan describes.
   `evaluate` does that by default; `--order rank-first` scores the old order.
2. **Rule agreement is far below target, for one main reason.** 363 of the 452
   disagreements with physicians are exclusion criteria the note never mentions: the
   physicians mark them "not excluded", our judge marks them unknown (105 of those because
   the judge said not met without a quote and the quote check turned it into unknown). In
   the app an unknown exclusion does not exclude anyone, so these cost the coordinator
   checking time, not missed patients. The judge rules a patient out where physicians do not
   on only 13 of 981 criteria (1.3%). Whether to count a silent note as "not excluded" is a
   decision for the judge prompt.
3. **Silence read as "not met".** All 5 missing-fact failures are "not met" answers drawn
   from what the note does not say, each with a real but irrelevant quote, so the quote
   check cannot catch them. Two are inclusion rules (a myeloma regimen, an abdominal
   collection) and would wrongly exclude the patient.

## Where the system fails, by type

- Excluding eligible trials (a third of them). Nov 28 read the 21 cases from patients 1-10;
  `eligible_but_excluded.csv` in each Gemini folder lists every one with the rule, quote and
  reason.
- Lab units: "haemoglobin < 90 g/L" judged met against "Hb of 9.0 g/dL" (the same value).
- Decisive answers without quotes: 28% of met or not met answers carry no quote; the quote
  check makes them unknown, so they cost recall, not safety.
- A trial whose split has no inclusion rules is "likely eligible" even with nothing checked
  (1 of 508 excluded pairs with the mock judge).

## Cost

Real calls for this folder: 155, all prompt v2, on Dec 2 (ET). 30 for the hard-rules-first
top 20 of patients 1-20 (10:50 PM, $0.077), 105 for the physician criteria (10:56 PM,
$0.186), 20 for the missing-fact cases (11:04 PM, $0.012). Total $0.275, from the logged
tokens at $0.30 per million in and $2.50 out. Everything else came from the cache. The
logs of those first runs, with `"cached": false` on each real call, are in `real_calls/`.
`agree_trialgpt_gemini_v3` replays 125 cached answers: the 105 calls above and 20 check
calls paid in the judge work (`../judge/real_calls.jsonl`).
