# TrialSieve

Clinical trial pre-screening for research coordinators. A coordinator pastes a de-identified
patient summary. TrialSieve finds trials recruiting near the patient on ClinicalTrials.gov,
ranks them by fit, splits each trial's eligibility text into rules, and marks every rule
**met**, **not met** or **unknown**, quoting the words in the note it relied on. Trials come
back in three groups (likely eligible, needs information, excluded) with a one-page worksheet
of what to check in the chart. Unknown never excludes a patient.

AI Engineering and Applications (IEOR E4577, section 005), Columbia, fall 2026. Team
ProfitScalers: Jules Lemée, Apoorva Ambulgekar, Nazgul Maksutkhan. A draft tool for research
staff: use only public or made-up notes, never real patient data.

## Demo Day deliverables

The three PDFs the course asks for are in `deliverables/`, and the demo video is on Google Drive:

- [Product brief](deliverables/TrialSieve%20-%20Product%20brief.pdf) (4 pages)
- [Demo Day deck](deliverables/TrialSieve%20-%20Demo%20Day%20deck.pdf)
- [Technical appendix](deliverables/TrialSieve%20-%20Technical%20appendix.pdf)
- [Demo video](https://drive.google.com/file/d/1xG83uF-LMq1ZV89CbstKzYKrFw_WNCfX/view?usp=drivesdk) (4 minutes, captioned, recorded from `python -m app --replay`; open it while signed in to a Columbia account)

## How it works

```
pasted note
  -> note reader   the condition, and the ZIP code or city, read from the
                   note (Gemini, or simple rules); the coordinator checks
                   both before screening                                app/extract.py
  -> live search   ClinicalTrials.gov: recruiting, inside the radius,
                   distance to each site measured in code               app/search.py
  -> code rules    age, sex and recruiting status from the trial's
                   own fields, never a model; they run before the
                   ranker, so its picks are trials the patient can join trialsieve/hard_rules.py
  -> ranker        MPNet embeddings keep the best N of the rest        app/ranker.py
  -> splitter      eligibility text into one rule per criterion        trialsieve/criteria.py
  -> judge         Gemini Flash-Lite, one call per trial: every rule
                   met / not met / unknown, with a quote; a second
                   call re-checks each rule that would exclude          trialsieve/judge.py, gemini.py
  -> quote check   a quote not found word for word, or one that says
                   the opposite of its verdict, becomes unknown         trialsieve/quotes.py
  -> three groups  page and worksheet                                  trialsieve/screen.py, app/serve.py
```

We evaluate on the TREC Clinical Trials 2021 patients (75, for development) and 2022 patients
(50, held out; run once on Dec 8), using the files TrialGPT released, with expert labels for each
patient-trial pair.

## Set up

Python 3.12 (we test on 3.12.12). On a Mac the built-in `python3` is 3.9, so use `python3.12`
(Homebrew). Every package is pinned, with its hashes, in a lock file.

```bash
git clone https://github.com/Apoorva7506/AI-Engineering-Applications---Project.git trialsieve
cd trialsieve
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt          # the tests' packages, checked by hash
.venv/bin/python -m pip install -r requirements-ranker.txt   # optional: adds the ranker (torch, about 1 GB)
.venv/bin/python -m pytest -q                                # a few seconds, no network, no key: 199 tests, 211 with the ranker
```

The screening code and the app need nothing beyond the standard library. Without the ranker's
packages the app keeps trials in distance order and says so, and the ranker's tests are
skipped. GitHub runs the same install and tests, plus the app end to end on recorded answers,
on every push (`.github/workflows/tests.yml`).

Model access is optional too. Without it the judge is a mock that answers unknown to every
rule, so everything still runs, at no cost.

```bash
# Copy a key from https://aistudio.google.com/apikey, then:
.venv/bin/python -m trialsieve set-key       # saves it to .env (git ignores it) and checks it
.venv/bin/python -m trialsieve check-model   # one real call on a four-rule example
```

## Run the app

```bash
.venv/bin/python -m app                      # then open http://127.0.0.1:8000
.venv/bin/python -m app --judge mock         # no model calls, even with a key
.venv/bin/python -m app --replay             # the thirteen recorded patients: no network, no key
.venv/bin/python -m app --panel              # screen all eight example patients live, one table
```

A picker offers eight made-up example patients, each a full referral note (breast, lung and
colorectal cancer, type 2 diabetes with kidney disease, heart failure, early Alzheimer's
disease, rheumatoid arthritis, depression; eight US cities). Choosing one, or pasting a note,
fills in the condition, the ZIP code or city, and the patient's age and sex (Gemini, or simple
rules without a key); check them, then press Screen. The page shows the screen's progress
while it runs, and a second click joins the same screen. The search reads every recruiting
trial within the radius (up to 1,000) and keeps those with a site near the patient that is
still recruiting, the ranker keeps the best 15, and the page opens with the next step: each
likely-eligible trial's nearest recruiting site, its contact and a Contact this site button,
then the rules to check for the others, the worksheet, and the three groups with every rule
and its quote. On start the server loads the ranker's model (a few seconds; about 440 MB to
download the first time). With Gemini, a first screen took 5 to 15 seconds and 7.6 cents on
average on Dec 9 (13 patients in a row, every call new). `--replay` is the Demo Day backup if
the Wi-Fi or the model fails; details in [app/README.md](app/README.md).

## Run the judge alone

```bash
.venv/bin/python -m trialsieve split NCT02008227          # a live trial, split into rules
.venv/bin/python -m trialsieve screen --nct NCT02008227 NCT03548207 \
    --note "58-year-old woman with metastatic breast cancer, ECOG 1" --judge gemini --worksheet out.md
```

## Run the evals

```bash
.venv/bin/python -m trialsieve trec-download --year 2021   # TrialGPT's and TrialGPT 2.0's files, about 120 MB, into data/trec_2021
.venv/bin/python -m trialsieve trec-download --year 2022   # the held-out patients; their labels stay locked

# The whole pipeline (code rules, the ranker's top 20, the judge, three groups) on dev patients,
# with the missed-patients funnel. Mock: free. Gemini, prompt v3: about 5 to 6 cents a patient
# (v2: 5.4 cents), free on reruns.
.venv/bin/python -m trialsieve evaluate --split dev --judge mock
.venv/bin/python -m trialsieve evaluate --split dev --judge gemini --max-patients 20 --max-usd 1.50

# The same in Gemini Batch Mode: half price, results usually within minutes (Google's target
# is 24 hours). Without --max-usd it only prints what it would send and the estimate.
.venv/bin/python -m trialsieve evaluate --split dev --judge gemini --batch --max-usd 2

# Rule by rule against physicians: TrialGPT's 1,014 labeled criteria (SIGIR patients), about 20 cents
.venv/bin/python -m trialsieve agree --source trialgpt --judge gemini --max-usd 0.40

# Unknown when the fact is missing: 20 dev notes with one fact deleted
.venv/bin/python -m trialsieve missing-fact --judge gemini

# Rule by rule against our hand labels, once the sheets are filled in
.venv/bin/python -m trialsieve agree --labels labels/*_10_pairs.csv --judge gemini
```

The held-out test, `evaluate --split test --held-out-reason "..."`, runs once: the run is
recorded in `results/held_out_ledger.jsonl`, and a second run is refused unless it is given a
written reason.

`--batch` makes every model call the run needs in Gemini Batch Mode first, at half price
($0.15 per million tokens in and $1.25 out for Flash-Lite, against $0.30 and $2.50), then
scores the run from the cache with no standard call. It estimates the cost before sending
anything and refuses to go above `--max-usd`. The command waits for Google and prints the
job's progress; if it stops, run the same command again and it picks up the job already
sent (saved in `data/batch_jobs/`) instead of paying twice. On the held-out test, the
batch step reads no labels and does not touch the ledger; only the scoring pass that
follows is recorded, and it starts only once every request has an answer. Details:
[trialsieve/README.md](trialsieve/README.md#batch-mode-the-evals-at-half-price).

Each run writes its metrics with 95% intervals (bootstrap by patient), and for Gemini every
model call with its trace, tokens, cost and time (the app logs its calls to
`logs/model_calls.jsonl`). `python -m trialsieve cost-report <log or folder>` gives the median
and 95th percentile cost and time per patient, and shows standard and Batch Mode spend apart
(a `--batch` run logs its batch answers in `batch_calls.jsonl`). The ranking evals (keyword search against embeddings, NDCG@10) are
in [README_DATA_EVALS.md](README_DATA_EVALS.md); more commands are in
[trialsieve/README.md](trialsieve/README.md) and [app/README.md](app/README.md).

## Results so far

All on TREC 2021 development patients, except the two live runs and the physicians' labels.
Details and the commands that made each number are in the folder named.

| Date | What we ran | Result | Where |
|---|---|---|---|
| Nov 20 | Age and sex rules in code, every judged pair | Exclude 17.4% of expert-excluded pairs; wrongly drop 1.20% of eligible ones, mostly label errors (6 real misses, 0.11%) | `results/2026-11-20` |
| Nov 20 | Splitter, 13,142 trials | 178,714 rules; 18 of 20 hand-checked trials split cleanly | `results/2026-11-20` |
| Nov 21 | Ranking, 75 patients | NDCG@10 0.594 with embeddings, 0.241 with keyword search (gain 0.353, 95% CI 0.289 to 0.416) | `README_DATA_EVALS.md` |
| Nov 26 | Code rules alone, each patient's top 20 (1,500 pairs) | Catch 21.8% of expert-excluded trials; wrongly exclude 0.9% of eligible ones | `results/2026-11-26` |
| Nov 28 | Gemini, prompt v2, patients 1-10 / 11-20 (11-20 held back while writing v2) | Eligible trials we exclude: 30.0% / 38.3%. Excluded trials caught: 81.1% / 82.0%. Excluded shown as likely eligible: 4.2% / 1.1%. About 5 cents and 10 seconds per patient | `results/2026-11-28` |
| Dec 2 | Cost per patient, from the Nov 28 call logs | Prompt v2: median 5.0 / 4.3 cents, 95th percentile 7.4 / 6.2 cents (target under 40) | `results/2026-11-28` |
| Dec 2 | Live end to end, one made-up patient | 200 trials found, 10 ranked and judged: 0 likely eligible, 7 need information, 3 excluded; 14 seconds, 5.2 cents | `results/2026-12-02` |
| Dec 3 | Live, eight made-up patients with full notes (`python -m app --panel`), top 15 each | 856 trials found nearby (21 to 272 each), 120 judged: 13 likely eligible for 6 of the 8 patients, 37 need information, 70 excluded; 19 seconds and 8.5 cents per patient on a first run. Judging 20 instead finds 65 likely eligible or needs-information trials, not 50, but averages 11.2 cents, so top_k stays 15 | `results/2026-12-03/demo-panel` |
| Dec 3 | Whole pipeline, Gemini, prompt v2, patients 1-20 | Eligible trials we exclude 33.8% (95% CI 26.1% to 41.5%). Excluded shown as likely eligible 2.8%. 19 of 20 patients see at least one eligible trial. 5.4 cents per patient | `results/2026-12-03/evals` |
| Dec 3 | Where eligible trials are lost, patients 1-20 (1,520 expert-eligible pairs) | 1.1% dropped by code rules, 58.2% ranked below 100, 31.8% ranked 21 to 100, 3.0% excluded by the judge, 3.8% need information, 2.2% likely eligible | `results/2026-12-03/evals` |
| Dec 3 | Rule by rule against physicians (TrialGPT's labels, 1,014 criteria) | 55.4% agree (50.7% to 59.7%), against 92.1% for GPT-4 on the same rows. Most gaps are exclusions the note never mentions: physicians call them not excluded, we leave them unknown. We rule a patient out where physicians don't on 1.3% of criteria. Prompt v3: 55.5% agree, 0.5% ruled out wrongly | `results/2026-12-03/evals` |
| Dec 3 | Why the judge excludes eligible trials, patients 1-20 (causes sorted by an AI model) | Of 44: 24 look like lenient TREC labels; 20 are judge errors, mostly over-reading and time windows | `results/2026-12-03/judge` |
| Dec 3 | Prompt v3 (v2, then a second look at each rule that would exclude), patients 21-75, run once | Eligible trials we exclude 15.6% against 22.9% with v2 (paired -7.3 points, 95% CI -10.1 to -5.1). Excluded caught 70.8% against 75.6%. Shown as likely eligible 4.9% with both (95% CI 2.5% to 7.5%). 5.0 cents per patient | `results/2026-12-03/judge` |
| Dec 3 | Ranking: 21 alternatives to MiniLM, chosen on dev patients 1-20, checked on 21-75 | MPNet on all 75: NDCG@10 0.655 against 0.620 for MiniLM (+0.034, 95% CI +0.001 to +0.066); eligible trials in the top 20, 12.0% against 11.1% (+1.0 points, +0.2 to +1.9), and below rank 100, 52.1% against 53.2%; the best keyword search scores 0.378. Now the app's and the evals' ranker: about 6 seconds a screen on a Mac's GPU, 15 on a laptop CPU | `results/2026-12-03/ranking` |
| Dec 3 | Unknown when the fact is missing | 89.1% on the physicians' unknowns; 15 of 20 notes with one fact deleted (target 85%) | `results/2026-12-03/evals` |
| Dec 4 | Why 5 of those 20 fail, and a fix tried (prompt v4) | All 5 are "not met" drawn from what the note leaves out, with real but unrelated quotes. 3 are exclusions the note never mentions, which physicians call not excluded too; 2 hide a trial. v4's check fixes 1 of the 2 reliably, the other half the time: 16 of 20. But physicians 560 against 563 of 1,014, and dev 1-20 one more eligible trial excluded: v3 stays the default | `results/2026-12-04/missing_fact` |
| Dec 4 | Whole pipeline as the app runs it (hard rules first, MPNet's top 20, prompt v3), all 75 patients, in Batch Mode | Excluded shown as likely eligible 4.6% (95% CI 2.7% to 6.8%). Eligible trials we exclude 20.0% (15.7% to 24.1%); on patients 21-75 16.2%, as on Dec 3 (15.6%). Excluded caught 63.7%. 72 of 75 patients see at least one eligible trial as likely eligible or needs information, 64 as likely eligible. 6.3 cents per patient at list price; the run cost $1.44 in Batch Mode | `results/2026-12-04/evals` |
| Dec 8 | Held-out TREC 2022 test, 50 patients, run once on the frozen pipeline (Batch Mode) | Eligible trials we exclude 6.4% (3.1% to 10.0%), under the 10% target. Excluded shown as likely eligible 10.3% (5.9% to 14.9%), above the 5% target. Ranker 2.72 times keyword search. 49 of 50 patients see an eligible trial as likely eligible or needs information. 4.9 cents per patient at list price | `results/2026-12-08/evals` |
| Dec 9 | Those 47 held-out errors read one by one, grouped by cause (one AI reader; reading only) | 18 look like expert-label slips, 16 are the judge misreading a rule (9 skipped a qualifier such as "without cholesteatoma"), 6 rest on a requirement found only in the trial's summary or design, 4 on a diagnosis the note gives as findings, 3 on rules split wrongly | `results/2026-12-08/evals/error_causes` |
| Dec 9 | The app after the TA's feedback: 13 patients in a row (8 made up, 5 written outside the team), every call new | 5 to 15 seconds each, 312 model calls, none failed, $0.99. 117 of 1,245 trials found had no recruiting site near the patient and were dropped. 12 screens sent at once: all finished, 294 calls, none failed, the slowest in 88 s | `results/2026-12-09/demo-panel`, `results/2026-12-09/load-test` |
| Dec 10 | Judge against Nazgul's labels before and after relabeling (10 pairs, 161 rules) | Agreement on model-judged rules: 81.2% to 77.2%. Unknown agreement: 80.3% to 87.9%. The judge often stays unknown where the revised labels give an answer | `results/2026-12-10/agree` |
| Dec 11 | Judge against Apoorva's labels before and after relabeling (10 pairs, 150 rules) | Agreement: 66.0% to 73.0%. Unknown agreement: 64.8% to 77.8%. Combined agreement across both sheets: 73.8% to 75.2% (218 of 290 model-judged rules), below the 90% target. Judge answers unchanged | `results/2026-12-11/agree` |

On Dec 2 the Nov 26 and Nov 28 numbers reproduced exactly from a fresh clone (the Nov 28 ones
from the cached model answers, at no cost).

Against the plan's targets: ranking meets its target on dev data, and so do cost (under 40
cents) and time (under 2 minutes). "Excluded shown as likely eligible" meets it on the point
estimate only: 4.6% on all 75 dev patients with the whole pipeline (Dec 4), but the 95%
interval runs to 6.8% (target under 5%). With prompt v3, the default, the judge excludes 20%
of the trials the experts call eligible on all 75 patients, and 16% on the 55 nobody had
looked at while writing it (v2: 23%; target under 10%), which hides trials from the
coordinator. On patients 1-20, 23 of the 35 that remained on Dec 3 look like lenient TREC
labels. Against physicians, the judge rarely rules a patient out wrongly but often says
unknown where they decide, mostly on exclusions the note never mentions; it says unknown for
15 of 20 deleted facts (target 85%), and 3 of the 5 misses are those same silent exclusions,
where physicians say not excluded. Ranking is where most eligible trials are lost: with
MPNet, 52.1% of them rank below 100, and only each patient's top 20 is judged in the evals
(15 in the app). The held-out 2022 test ran once, on Dec 8 (`results/2026-12-08/evals`): on 50
new patients we exclude 6.4% of eligible trials but show 10.3% of excluded ones as likely eligible.

## What works today, and what does not yet

- Works: the app end to end on live trials. It reads the condition and place from the note,
  searches every recruiting trial within the radius (up to 1,000) and judges the best 15.
  Eight made-up example patients with full notes, and five notes from published case
  reports, are in a picker; `python -m app --panel --outside` screens all thirteen in one
  command (Dec 9: 16 trials likely eligible for 7 of the 8 made-up patients, 8.4 cents and
  11 seconds each on average), and `--replay` shows all thirteen with no network or key. The judge with prompt v3 (v2 still runs with `--prompt judge_v2`, and
  v4, an opt-in check prompt measured on Dec 4, with `--prompt judge_v4`). The
  TREC 2021 evals for code rules, the judge and ranking, and one command that scores the
  whole pipeline with the missed-patients funnel, agreement with physicians and the
  missing-fact test, with a guard that lets the held-out test run only once. Batch Mode for
  those evals (`evaluate --batch`): every model call at half price, and a stopped run picks
  up its job instead of paying twice. A log of every model call with its cost and time, and
  a cost report. Pinned packages; 294 offline tests pass with the ranker installed (Dec 9),
  run by GitHub on every push.
- On Dec 8 the TA noted that some rules marked unknown could be answered from
  the note. `labels/README.md` defines unknown narrowly, and
  `python -m trialsieve label --sheet labels/<name>_10_pairs.csv --relabel`
  shows only those rules for review.
- Hand labels: Nazgul and Apoorva reviewed all 230 rules they had first marked unknown
  (122 and 108, respectively). Both relabels are merged and scored. Agreement on
  model-judged rules went from 81.2% to 77.2% on Nazgul's sheet and from 66.0% to
  73.0% on Apoorva's. Together: 218 of 290 rules (75.2%), against 214 (73.8%)
  before the relabel, below the 90% target. The judge's answers stayed the same;
  only the reference labels changed. The judge often stays unknown where a
  reader finds an answer, leaving more chart checks for the coordinator.
  Details and disagreements are in `results/2026-12-10/agree` and
  `results/2026-12-11/agree`. Hand labels for Jules's 10 review pairs remain pending.
- `labels/jules_10_pairs_ai.csv` holds labels made by an AI model (Claude) for Jules's 10
  pairs, marked in every row. They are kept apart and are not hand labels.

## Stakeholder validation

The team reached out to 11 potential stakeholders (5 by Nazgul, 6 by Apoorva),
including clinical research coordinators, clinical data scientists and research
operations staff.

On Dec 7, Nazgul interviewed Aditya Dixit, a data scientist at Mount Sinai
working on clinical AI in prostate cancer. Key findings:

- Access to EHR data and patient privacy are major barriers to deployment.
- Cancer-specific ranking may improve matching performance.
- Additional public datasets, sensitivity, PPV, NPV and confusion matrices
  could strengthen evaluation, with particular attention to missed eligible
  patients.
- Pharmaceutical companies may represent a second customer group.
- Model performance should improve before clinical workflow integration.

Aditya offered further technical support and potential connections to Mount
Sinai's AI department and Tisch Cancer Institute.

These are recommendations for future work, not implemented features.
Aditya works on clinical AI but is not directly involved in trial screening
or recruitment. Interviews with clinical research coordinators and trials
office decision-makers remain a next step.

See [stakeholder outreach](stakeholder_outreach.csv) and
[interview notes](docs/stakeholder_interviews/aditya_dixit.md).

## Who owns what

| Workstream | Owner | Where |
|---|---|---|
| Data, evals and ranking | Nazgul | `src/`, `data/shared/`, `EmbeddingRanker` and `MPNetRanker` in `app/ranker.py`, `trialsieve/evaluate.py`, `physician_agreement.py`, `missing_fact.py`, `heldout.py`, `README_DATA_EVALS.md` |
| Rule-by-rule judging | Jules | `trialsieve/`, `results/` |
| Demo app, live search, distance filter | Apoorva | `app/` |
| Logging, cost, tests (LLMOps) | Apoorva | `trialsieve/calllog.py`, `trialsieve/cost_report.py`, `.github/workflows/tests.yml`, `requirements*.txt` |
| Product story and user journey | Jules | `PLAN.md`, `CALL-GUIDE.md` |
| Stakeholder calls | One each: Nazgul a coordinator, Apoorva a second coordinator, Jules a trials office | `stakeholder_outreach.csv`, notes after each call |

Each of us labels 10 of the 30 review pairs (`labels/`). The plan, timeline and targets are in
[PLAN.md](PLAN.md); the Week 2 proposal is in [PROPOSAL.md](PROPOSAL.md). The week 5 status note is [STATUS.md](STATUS.md).
