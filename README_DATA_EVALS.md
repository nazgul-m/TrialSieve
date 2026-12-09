# TrialSieve: data and evals

How we measure TrialSieve, on which data, with which commands, and what we found on the
development set. Everything here runs from a clean checkout with Python 3.10 or newer and
the standard library, except building the embedding ranking (sentence-transformers).

## The data

| Split | What | Patients | Judged patient-trial pairs | Use |
|---|---|---|---|---|
| dev | TREC Clinical Trials 2021 | 75 | 35,832 | Every number below |
| test | TREC Clinical Trials 2022 | 50 | 35,394 | Once, for the final version (Dec 9) |

TREC experts labeled every pair 2 (eligible), 1 (excluded: relevant but not eligible) or 0
(not relevant). We use two public-domain releases from the National Library of Medicine,
each pinned to a commit and checked by SHA-256, so a clean checkout scores the same bytes:

- TrialGPT (github.com/ncbi-nlp/TrialGPT): patient notes, expert labels, and the
  eligibility text the experts judged in April 2021 for about half the pairs.
- TrialGPT 2.0 (github.com/TrialGPT2/TrialGPT2.0): every judged trial per patient and one
  record per trial (title, conditions, summary, criteria, age and sex). It is the
  ClinicalTrials.gov record as TrialGPT 2.0 saved it, not the April 2021 text.

```bash
python -m trialsieve trec-download --year 2021   # about 10 seconds, about 120 MB on disk
python -m trialsieve trec-download --year 2022   # the held-out set; its labels stay locked
```

The judge sees what `trec-screen` always gave it: the April 2021 text when TrialGPT has it,
otherwise today's ClinicalTrials.gov record, with today's age and sex fields
(`trec.trial_for`). The first run looks up every trial on ClinicalTrials.gov (about 4
minutes per year) and caches it in `data/ctgov_cache`; `--offline` uses the cache and the
TrialGPT 2.0 records instead.

**The 2022 labels are locked.** `trec.load_qrels` refuses to read them, so `trec-screen`,
`trec-hard-rules` or a notebook cannot score the test set by accident. Only
`evaluate --split test` opens them, once (see "The held-out run").

## Rankings

```bash
python -m trialsieve trec-rank --year 2021   # keyword search and the app's ranker (MPNet)
python -m trialsieve trec-rank --year 2022   # uses no labels, so it is allowed on the test set
```

Each patient's full list of judged trials is ranked and saved in
`data/shared/rankings/trec<year>_{bm25,mpnet,embeddings}.csv` (committed):

- keyword search (`bm25`): BM25 in plain Python, the same scores as the `rank_bm25` package;
- `mpnet`: the app's own ranker since Dec 3 (`app/ranker.py` `MPNetRanker`,
  all-mpnet-base-v2), through the app's own class, so the eval scores what the app runs.
  `evaluate` reads it by default. Building it needs sentence-transformers (about 11 minutes
  a year on an M5 Pro's GPU); reading the files does not;
- `embeddings`: MiniLM, the app's ranker until Dec 3 (`--ranker embeddings`), kept for
  comparison and for the results that used it: Nov 26 to Nov 28, and the Dec 3 evals and
  judge results.

The keyword and MiniLM files reproduce the Nov 21 work exactly: per-patient NDCG@10 matches
for all 75 dev patients (0.594 and 0.241), and every patient's top 20 is the same list in
the same order. Why MPNet replaced MiniLM, and the 21 rankers tried, are in
`results/2026-12-03/ranking/README.md`.

## One command for any version: evaluate

```bash
# Code rules and ranking alone, all 75 dev patients: free, about 10 seconds
python -m trialsieve evaluate --split dev --judge mock

# The Gemini judge from the model cache only: free, no key, never calls the API
python -m trialsieve evaluate --split dev --judge gemini --cache-only --max-patients 20

# The Gemini judge with real calls, stopping at a budget
python -m trialsieve evaluate --split dev --judge gemini --max-patients 20 --max-usd 0.50
```

For each patient it runs what the app runs, with the same code: the hard rules in code (age
and sex) on every judged trial, then the ranker's order, then the judge on the top K
(`--top 20`; the app judges 15 by default), then the three groups (`screen.py`).
`--order rank-first` ranks before the hard rules, as `app/pipeline.py` did until Dec 2.
`--prompt` picks the judge's prompt; `--ranking` scores another ranker's file. The default
has been MPNet's file since Dec 3; earlier runs, including the Dec 3 evals and judge
results, used MiniLM's, so add
`--ranking data/shared/rankings/trec2021_embeddings.csv` to reproduce them. Their judge
answers are cached for MiniLM's top 20; MPNet's top 20 shares 9 trials with it on average,
so a Gemini run on the new default makes new calls. Answers are cached in
`data/model_cache`, so a rerun costs nothing; `--max-usd` stops real calls at a budget, and
an HTTP 402 (credits used up) stops every later call. A run with any failed or refused call
says "incomplete".

Each run writes a folder (default `results/evals/...`, or `--out`) with `command.txt` (the
command, commit and time), `metrics.json`, `summary.md`, one row per screened pair, one row
per expert-eligible pair, the eligible trials we excluded with the rule and quote, the
quote failures, and every model call with its tokens and cost.

What each number means (all with 95% intervals from 1,000 bootstrap resamples of patients):

| Number | Meaning | Target (PLAN.md) |
|---|---|---|
| NDCG@10, ranker vs keyword search | How well the top 10 is ordered, 0 to 1, on each patient's full list of judged trials; the difference and the ratio are paired by patient | 1.10 times keyword search |
| Excluded shown as likely eligible | Expert-excluded trials in the top K that we call likely eligible | under 5% |
| Eligible we exclude | Expert-eligible trials in the top K that we call excluded; these are hidden from the coordinator | under 10% |
| Excluded we catch | Expert-excluded trials in the top K that we call excluded | |
| Quotes found word for word | Of the met or not met answers that quote the note, how many quotes are really in it | 100% |
| Met or not met with no quote | Decisive answers with no quote; the app turns them into unknown | |
| Cost and time per patient | From the logged tokens at list price ($0.30 per million tokens in, $2.50 out), and the run's wall time | under $0.40 and 2 minutes |
| Missed patients | Where every expert-eligible pair ends: dropped by hard rules, outside the ranker's top 100, outside the screened top K, excluded by the judge, needs information, likely eligible | hard rules drop none; judge excludes under 10% |
| Patients who see an eligible trial | Patients with at least one expert-eligible trial in likely eligible (or needs information) | |

Every candidate is a judged trial, so "unjudged counts as not relevant" and "judged trials
only" give the same NDCG here.

## The held-out run (TREC 2022, once)

```bash
python -m trialsieve evaluate --split test --judge gemini --max-usd 4 \
    --held-out-reason "Final frozen version (commit ...), Dec 9"
```

- `--split test` refuses to run without `--held-out-reason` (a written sentence).
- Before any test label loads, the run is appended to `results/held_out_ledger.jsonl`
  (commit, uncommitted files, time in ET, command, reason, data hashes); a second line adds
  the results folder and headline numbers. Commit the ledger with the results.
- A second run is refused unless `--rerun-reason "..."` says why; it is recorded too.
- The judge is set up before the record, so a missing key does not use up the run, and
  `--cache-only` is refused on the test set.
- Cost: with prompt v3, about 5 to 6 cents a patient at list price for the top 20 (v2 cost
  5.4 cents on dev patients 1-20 and 4.2 on 21-75; v3's check adds about 0.8), so about $3
  for 50 patients. No answer for them is cached, so every call is paid. Check the credits
  first: a run that stops at `--max-usd` or a 402 is incomplete and needs `--rerun-reason`.
- Half price: add `--batch` to make every model call in Gemini Batch Mode first (about
  $1.50 for the 50 patients). Its collect passes read no labels and leave the ledger
  alone; the scoring pass that follows is the one recorded, and it starts only once every
  request has an answer, so a batch that fails does not use up the run. See
  `trialsieve/README.md`, "Batch Mode".
- The guard is tested on made-up fixtures (`tests/test_evaluate.py`), never on 2022 data.

## Rule agreement with physicians

```bash
python -m trialsieve agree --source trialgpt --judge gemini --max-usd 0.40   # about $0.20 with v3 ($0.19 with v2, 45 seconds)
```

TrialGPT released physicians' labels for single eligibility criteria (Hugging Face
`ncbi/TrialGPT-Criterion-Annotations`, 1,015 rows). Its license is a US government public
domain notice from NCBI: free to use and share, no warranty, please cite Jin et al.,
"Matching Patients to Clinical Trials with Large Language Models". We keep a copy in
`data/shared/trialgpt_criterion_annotations.jsonl`.

- All rows are SIGIR patients (53 patients, 105 patient-trial pairs). None is a TREC 2022
  test patient, by ID or by note text; the code would set aside any that were.
- We judge exactly their criterion text against their patient note, one call per pair, as
  the app judges a trial, with the quote check. The note is used as released (TrialGPT
  numbered its sentences). One row has no criterion text and is set aside.
- Labels map by the kind of criterion: included or excluded is met (for an exclusion
  criterion, met means the exclusion applies), not included or not excluded is not met,
  not enough information is unknown.
- Not applicable: its own label in the strict score, the one TrialGPT reports (GPT-4 87.3%,
  physicians 88.7% to 90.0%). In the three-label score it counts as "does not stand in the
  way", as in `screen.py`: met for an inclusion criterion, not met for an exclusion one,
  on both sides.

`agree --labels labels/*_10_pairs.csv` still scores our own hand labels the same way. The labels
follow `labels/README.md` (Dec 9: unknown only when nothing in the note bears on the rule);
`label --sheet <sheet> --relabel` labels a sheet's unknowns again into `<sheet>_relabel.csv`, and
`agree --labels <sheet> <relabel sheet>` scores the new labels over the first ones.

## Unknown when the fact is missing

```bash
python -m trialsieve missing-fact --judge gemini      # 20 calls, about 1 cent
python -m trialsieve missing-fact --build             # remake the cases (no model call)
```

The plan's test: take rules the judge marks met with a quote on dev notes, delete the
sentence that holds the quote, and judge only that rule again; a case passes when the
answer is unknown. The 20 cases come from prompt v2's cached answers on dev patients 1-20
and are committed in `data/shared/missing_fact_cases.jsonl` (edited note, rule and trial
text), so the test runs without the TREC files. Code checks that the quote, its content
words and its abbreviation are gone from the edited note and that the rule is one fact.
Reading the picks one by one rejected 21 more where the fact or a synonym stayed (benadryl
for diphenhydramine, OSA, a monitor still mentioned) or unknown was not clearly right; the
reasons are in `trialsieve/missing_fact.py`. That reading was done by the AI helper that
built the cases; a teammate should reread them. The other half of the plan's measure comes
from the physicians' data: criteria they call unknown.

## Dev results (Dec 3)

Details, the commands and every row are in `results/2026-12-03/evals/`. These runs rank
with MiniLM. With MPNet, the ranker since Dec 3, the full-list NDCG@10 is 0.631, 2.61
times keyword search (2.16 to 3.21), and 52.1% of the 5,570 eligible pairs rank below 100
(`results/2026-12-03/ranking`).

| Measure | Result (95% CI) | Target |
|---|---|---|
| NDCG@10, MiniLM embeddings vs keyword search, 75 patients | 0.594 (0.545 to 0.646) vs 0.241 (0.196 to 0.292); gain +0.353 (+0.289 to +0.416); 2.46 times (2.04 to 3.01) | met |
| Expert-eligible pairs the hard rules drop | 67 of 5,570 = 1.2% (0.8% to 1.6%) | 0: not met (mostly label errors, Nov 20) |
| Excluded shown as likely eligible, Gemini v2, patients 1-20 | 5/180 = 2.8% (0.0% to 7.1%) | met |
| Eligible we exclude, Gemini v2, patients 1-20 | 46/136 = 33.8% (26.1% to 41.5%); 11-20 alone 38.5% | not met |
| Excluded we catch, Gemini v2, patients 1-20 | 144/180 = 80.0% (73.6% to 85.6%) | |
| Quotes found word for word | 98.5% (97.3% to 99.4%); 28.2% of decisive answers had no quote | not met |
| Rule agreement with physicians (three labels) | 55.4% (50.7% to 59.7%); GPT-4 92.1% on the same rows | not met |
| Unknown when the fact is missing | labeled unknowns 89.1% (84.6% to 92.6%); deleted facts 15/20 = 75% (56% to 90%); together 88.2% | met overall |
| Cost per patient | $0.054 ($0.049 to $0.059) at list price; about 10 seconds with fresh calls | met |

What the numbers say:

- **Ranking is not the judge's problem, but it is where most eligible trials are lost.**
  Patients have about 74 expert-eligible trials each, so the top 20 shows a few: of 1,520
  eligible pairs for patients 1-20, 58% fall outside the top 100 and 32% outside the top
  20; 3% are excluded by the judge, 4% need information, 2% are likely eligible. Still, 19
  of 20 patients see at least one eligible trial as likely eligible or needs information.
- **Hard rules before the ranker** put 617 eligible trials in front of the coordinator
  instead of 548 (75 patients, 12.6% more), for 14% more judge calls. The app ranked first
  when this ran; it has filtered first since the evening of Dec 2, and `evaluate` does by
  default.
- **Agreement with physicians fails mainly on silent exclusions.** 363 of 452 disagreements
  are exclusion criteria the note never mentions: physicians say not excluded, our judge
  says unknown. That does not exclude anyone in the app. Our judge rules a patient out
  where physicians do not on 1.3% of criteria (13 of 981).
- **Silence read as "not met"** causes all 5 missing-fact failures, each with a real but
  irrelevant quote, so the quote check cannot catch them; 2 of them would wrongly exclude.
  Dec 4 (`results/2026-12-04/missing_fact`): the other 3 are exclusions the note never
  mentions, where physicians' labels say "not excluded" too, and every way tried to make the
  judge say unknown there lowered agreement with physicians. A check prompt for the 2 that
  exclude (prompt v4, opt-in) fixes one reliably and the other half the time, with no net
  gain on dev or against physicians, so prompt v3 stays the default.
- `--order rank-first` reproduces the Nov 26 and Nov 28 numbers exactly (code rules
  125/574 caught and 5/553 eligible excluded; v2 on patients 1-10, 21/70 and 77/95).

## Older scripts

`src/` holds the Nov 21 ranking scripts (they need numpy, pandas, scikit-learn and
rank-bm25, and TrialGPT 2.0 cloned to `data/raw/trialgpt2`). `trec-rank` and `evaluate`
replace them with the standard library and reproduce their numbers exactly. The shared
files they made (`data/shared/embedding_top20_2021.csv`, the 30 review pairs) are unchanged.
These results are for research and software evaluation, not clinical decisions.
