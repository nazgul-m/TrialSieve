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

## How it works

```
pasted note
  -> note reader   the condition, and the ZIP code or city, read from the
                   note (Gemini, or simple rules); the coordinator checks
                   both before screening                                app/extract.py
  -> live search   ClinicalTrials.gov: recruiting, inside the radius,
                   distance to each site measured in code               app/search.py
  -> ranker        MiniLM embeddings keep the best N of up to 200      app/ranker.py
  -> code rules    age, sex and recruiting status from the trial's
                   own fields, never a model                           trialsieve/hard_rules.py
  -> splitter      eligibility text into one rule per criterion        trialsieve/criteria.py
  -> judge         Gemini Flash-Lite, one call per trial: every rule
                   met / not met / unknown, with a quote                trialsieve/judge.py, gemini.py
  -> quote check   a quote not found word for word becomes unknown     trialsieve/quotes.py
  -> three groups  page and worksheet                                  trialsieve/screen.py, app/serve.py
```

We evaluate on the TREC Clinical Trials 2021 patients (75, for development) and 2022 patients
(50, held out until Dec 9), using the files TrialGPT released, with expert labels for each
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
.venv/bin/python -m pytest -q                                # a few seconds, no network, no key: 121 tests, 127 with the ranker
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
.venv/bin/python -m app --replay             # the recorded demo patient: no network, no key
```

The text box shows an example note. Pasting a note fills in the condition and the ZIP code or
city (Gemini, or simple rules without a key); check both, then press Screen. The page says
which ranker and judge ran, shows the three groups with every rule and its quote, shows the
screen's time, model calls and cost, and offers the worksheet as a download. On start the
server loads the ranker's model (10 to 30 seconds; about 90 MB to download the first time).
With Gemini, 10 trials take about 15 seconds and 5 cents. `--replay` is the Demo Day backup if
the Wi-Fi or the model fails.

## Run the judge alone

```bash
.venv/bin/python -m trialsieve split NCT02008227          # a live trial, split into rules
.venv/bin/python -m trialsieve screen --nct NCT02008227 NCT03548207 \
    --note "58-year-old woman with metastatic breast cancer, ECOG 1" --judge gemini --worksheet out.md
```

## Run the evals

```bash
.venv/bin/python -m trialsieve trec-download --year 2021   # TrialGPT's TREC files, 47 MB, into data/trec_2021

# Code rules alone on each dev patient's top 20 trials from the ranker: about 12 seconds
.venv/bin/python -m trialsieve trec-screen --judge mock --ranking data/shared/embedding_top20_2021.csv \
    --top 20 --patients all --out results/screen_mock_top20

# The Gemini judge on the first 10 dev patients: about 56 cents, free on reruns (data/model_cache)
.venv/bin/python -m trialsieve trec-screen --judge gemini --ranking data/shared/embedding_top20_2021.csv \
    --top 20 --patients all --max-patients 10 --out results/screen_gemini

# Rule by rule against our hand labels, once the sheets are filled in
.venv/bin/python -m trialsieve agree --labels labels/*_10_pairs.csv --judge gemini
```

Each run writes its metrics with 95% intervals (bootstrap by patient), and for Gemini every
model call with its trace, tokens, cost and time (the app logs its calls to
`logs/model_calls.jsonl`). `python -m trialsieve cost-report <log or folder>` gives the median
and 95th percentile cost and time per patient. The ranking evals (keyword search against embeddings, NDCG@10) are
in [README_DATA_EVALS.md](README_DATA_EVALS.md); more commands are in
[trialsieve/README.md](trialsieve/README.md) and [app/README.md](app/README.md).

## Results so far

All on TREC 2021 development patients, except the last row. Details and the commands that made
each number are in the folder named.

| Date | What we ran | Result | Where |
|---|---|---|---|
| Nov 20 | Age and sex rules in code, every judged pair | Exclude 17.4% of expert-excluded pairs; wrongly drop 1.20% of eligible ones, mostly label errors (6 real misses, 0.11%) | `results/2026-11-20` |
| Nov 20 | Splitter, 13,142 trials | 178,714 rules; 18 of 20 hand-checked trials split cleanly | `results/2026-11-20` |
| Nov 21 | Ranking, 75 patients | NDCG@10 0.594 with embeddings, 0.241 with keyword search (gain 0.353, 95% CI 0.294 to 0.414) | `README_DATA_EVALS.md` |
| Nov 26 | Code rules alone, each patient's top 20 (1,500 pairs) | Catch 21.8% of expert-excluded trials; wrongly exclude 0.9% of eligible ones | `results/2026-11-26` |
| Nov 28 | Gemini, prompt v2, patients 1-10 / 11-20 (11-20 held back while writing v2) | Eligible trials we exclude: 30.0% / 38.3%. Excluded trials caught: 81.1% / 82.0%. Excluded shown as likely eligible: 4.2% / 1.1%. About 5 cents and 10 seconds per patient | `results/2026-11-28` |
| Dec 2 | Cost per patient, from the Nov 28 call logs | Prompt v2: median 5.0 / 4.3 cents, 95th percentile 7.4 / 6.2 cents (target under 40) | `results/2026-11-28` |
| Dec 2 | Live end to end, one made-up patient | 200 trials found, 10 ranked and judged: 0 likely eligible, 7 need information, 3 excluded; 14 seconds, 5.2 cents | `results/2026-12-02` |

On Dec 2 the Nov 26 and Nov 28 numbers reproduced exactly from a fresh clone (the Nov 28 ones
from the cached model answers, at no cost).

Against the plan's targets: ranking and "excluded shown as likely eligible" meet them on dev
data; cost (target under 40 cents) and time (under 2 minutes) do too. The judge still excludes
about a third of the trials the experts call eligible (target under 10%), which hides trials
from the coordinator. Rule-level agreement with our own labels (target 90%) is not measured
yet. The held-out 2022 test runs once, on Dec 9.

## What works today, and what does not yet

- Works: the app end to end on live trials, reading the condition and place from the note; a
  replay of the demo patient with no network or key; the judge with prompt v2; the TREC 2021
  evals for code rules, the judge and ranking; a log of every model call with its cost and
  time, and a cost report; pinned packages; 127 offline tests, run by GitHub on every push.
- Not yet: the hand labels for the 30 review pairs (none in the repo yet); the held-out 2022
  run.
- `labels/jules_10_pairs_ai.csv` holds labels made by an AI model (Claude) for Jules's 10
  pairs, marked in every row. They are kept apart and are not hand labels.

## Who owns what

| Workstream | Owner | Where |
|---|---|---|
| Data, evals and ranking | Nazgul | `src/`, `data/shared/`, `EmbeddingRanker` in `app/ranker.py`, `README_DATA_EVALS.md` |
| Rule-by-rule judging | Jules | `trialsieve/`, `results/` |
| Demo app, live search, distance filter | Apoorva | `app/` |
| Logging, cost, tests (LLMOps) | Apoorva | `trialsieve/calllog.py`, `trialsieve/cost_report.py`, `.github/workflows/tests.yml`, `requirements*.txt` |
| Product story and user journey | Jules | `PLAN.md`, `CALL-GUIDE.md` |
| Stakeholder calls | One each: Nazgul a coordinator, Apoorva a second coordinator, Jules a trials office | `stakeholder_outreach.csv`, notes after each call |

Each of us labels 10 of the 30 review pairs (`labels/`). The plan, timeline and targets are in
[PLAN.md](PLAN.md); the Week 2 proposal is in [PROPOSAL.md](PROPOSAL.md).
