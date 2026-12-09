# TrialSieve judging step

Workstream 2 of the plan: split each trial's eligibility text into rules, mark every rule
**met / not met / unknown** with a quote from the patient note, and sort trials into
**likely eligible / needs information / excluded**. Age and sex are checked in plain code.
The model step is Gemini Flash-Lite (see below); with no key set up it falls back to a mock
that answers unknown, so everything still runs offline.

## What is here

| File | What it does |
|---|---|
| `schema.py` | The output format every part shares: `Rule`, `Verdict`, `TrialScreen` (JSON in and out). |
| `criteria.py` | Splits eligibility text into rules, once, no model. Live API format and the TREC files. |
| `patient.py`, `hard_rules.py` | Age and sex from the note (with the exact words), checked against the trial's own age and sex fields. A relative's or companion's age or sex is left out, and a sex the note contradicts is left blank (Dec 9; no TREC 2021 reading changed). An age or sex the coordinator enters replaces the note's. |
| `judge.py`, `prompts/judge_v2.txt`, `prompts/judge_v3_check.txt` | The judge interface: `MockJudge`, `RecordedJudge` (hand labels or cached answers), `LLMJudge` (prompt + strict JSON parsing; you pass the model call in). `judge_v3`, the default since Dec 3 (`judge.DEFAULT_PROMPT`), is v2 plus a second look at every rule that would exclude the patient. v1 and v2 are kept for comparison. |
| `gemini.py` | The model call: Gemini API key or Vertex AI, JSON schema, retries, disk cache, token counts. `make_judge()` picks Gemini when set up, else the mock. |
| `label_tool.py` | The hand-labeling page (`python -m trialsieve label`). |
| `quotes.py` | Checks every quote word for word. A met / not met without a real quote becomes unknown, and the failure is logged first. So does one whose reason says the opposite, whose quote negates the rule, or that would exclude on a hedged quote ("likely"). |
| `screen.py` | The pipeline and the three groups. Code rules first; if they exclude, the model is never called. Unknown never excludes. `--likely strict` (default), `routine` or `one_open` sets how strict "likely eligible" is. |
| `metrics.py` | Missed eligible patients, excluded trials shown as likely eligible, the excluding AUROC TrialGPT reports, rule-level agreement with hand labels; 95% intervals by patient bootstrap. |
| `ctgov.py`, `trec.py` | ClinicalTrials.gov lookups by NCT ID (cached), and a small reader for TrialGPT's TREC files (swap for the team loader when it lands). |
| `worksheet.py` | The one-page worksheet a coordinator reads: the next step first (the nearest recruiting site, its contact, what to confirm), then the three groups. |

## Run it

Python 3.10 or newer. The code uses only the standard library; tests need pytest.

```bash
python -m venv .venv && .venv/bin/pip install pytest==8.3.4
.venv/bin/python -m pytest -q                                    # 199 tests, no network (211 with the ranker)

python -m trialsieve split NCT02008227                           # live trial -> rules
python -m trialsieve screen --nct NCT02008227 NCT03548207 \
    --note "58-year-old woman with metastatic breast cancer, ECOG 1" --worksheet out.md

python -m trialsieve trec-download --year 2021                   # TrialGPT's and TrialGPT 2.0's 2021 files, about 120 MB
python -m trialsieve split-report                                # splitter stats + hand-check sheet
python -m trialsieve trec-hard-rules                             # code rules vs every judged pair
python -m trialsieve trec-screen --patients trec-20211,trec-202161
python -m trialsieve label-sheet --pairs trec-20211:NCT03370926 ...   # CSV to hand-label rules
python -m trialsieve label --sheet labels/jules_10_pairs.csv          # label it in the browser
```

The first TREC run looks up about 26,000 trials on ClinicalTrials.gov (about 4 minutes,
cached in `data/ctgov_cache`). The downloads and the cache (`data/trec_*`, `data/ctgov_cache`) are ignored by git; `data/shared/` stays in git for files the team shares.

## The model (Gemini)

The judge calls Gemini Flash-Lite (`gemini-3.5-flash-lite` by default) with plain HTTP, no
extra packages. Set up model access once per laptop:

```bash
# 1. Make a free key at https://aistudio.google.com/apikey and copy it.
python -m trialsieve set-key        # saves the clipboard to .env (git ignores it), checks the key
python -m trialsieve check-model    # one real call: four rules, verdicts, tokens, seconds
```

If the key's project has prepaid billing, it needs credits first: at $0 every call fails with
"prepayment credits are depleted" (HTTP 402). Our dev runs cost about 5 cents a patient.

Then the demo app (`python3 -m app`) and every command with `--judge gemini` use it; with no
key they fall back to the mock judge and say so. Vertex AI works too, if class credits come:
set `TRIALSIEVE_VERTEX_PROJECT` instead of a key. Other settings: `TRIALSIEVE_MODEL` (model ID),
`TRIALSIEVE_WORKERS` (trials judged at once, default 4; the app's default is 8),
`TRIALSIEVE_MAX_INFLIGHT` (model calls on the wire at once in one process, default 8).

How a call works (`gemini.py`, `judge.py`):

- One call per trial, all of its rules at once; JSON out, enforced by a response schema
  (`responseJsonSchema`) and parsed again by `LLMJudge`, which turns anything malformed into
  unknown. Thinking is set to `minimal` to keep cost and time down.
- A trial with more than 80 rules (`judge.MAX_RULES_PER_CALL`) is judged in parts of at most
  80, with the same prompt, and the verdicts are merged; the check step of prompt v3 reads the
  merged verdicts. One answer for all 147 rules of NCT04802759 was cut off at the 8,192-token
  output limit. Trials with 80 rules or fewer send the same single request as before.
- Retries with backoff on server errors (4 attempts in all). A rate limit (HTTP 429) waits as
  long as the API asks (Retry-After or RetryInfo) and tries again, for up to about 90 seconds
  per call, and every call to that model waits out the same pause. A 429 that names a
  free-tier quota sets `gemini.FREE_TIER`; the app then says the key is on the free tier. A
  call that still fails marks that trial's rules unknown and records the error, so one bad
  call never sinks a screen.
- At most 8 calls are on the wire at once in one process (`gemini.IN_FLIGHT`), whatever
  the number of screens or threads; the others wait for a turn.
- Answers are cached in `data/model_cache/` by a hash of model and request: rerunning an
  eval or the demo patient is free and instant. `--no-cache` forces fresh calls.
- Every call is logged in one format (`calllog.py`): trace per patient screen, model, prompt
  version, tokens in/out/thinking, cost, time, cache hit, outcome or error code. CLI runs write
  `model_calls.jsonl` next to their results and the app appends to `logs/model_calls.jsonl`;
  `python -m trialsieve cost-report` reads either. The judge's own parse details stay in
  `judge.Trace`.

The free tier lets Google use prompts to improve its products: use it only with public,
de-identified notes such as TREC's, never with real patient data.

```bash
# The product's path on dev patients: Nazgul's top 20 per patient, then the judge
python -m trialsieve trec-screen --judge gemini --ranking data/shared/embedding_top20_2021.csv \
    --top 20 --patients all --max-patients 10 --out results/screen_gemini
# Rule-by-rule agreement with our hand labels, plus every disagreement in a CSV
python -m trialsieve agree --labels labels/*_10_pairs.csv --judge gemini
```

## Batch Mode: the evals at half price

`evaluate --batch` makes every model call a run needs through Gemini Batch Mode, then scores
the run as usual, from the cache. Batch Mode costs half the standard price: for Flash-Lite,
$0.15 per million tokens in and $1.25 out, against $0.30 and $2.50. Google's target is an
answer within 24 hours; small jobs usually take minutes.

```bash
# What the run still needs, and its cost. Without --max-usd nothing is sent.
python -m trialsieve evaluate --split dev --judge gemini --batch
# Send it, with a cap. Same results folder and files as a normal run.
python -m trialsieve evaluate --split dev --judge gemini --batch --max-usd 2
```

How it works (`batch.py`):

- A collect pass runs the evaluate code on every patient with a client that answers from
  `data/model_cache` and writes down each request it cannot answer, exactly as a standard
  call would send it. It reads no labels and writes no results, cache or call log.
- The cost is estimated before anything is sent: input tokens from the requests, output
  tokens from the average cached answer. If the estimate would take the run above
  `--max-usd`, nothing is sent.
- The requests go to Google as one batch job, in a file. (Not inline: on Dec 3 inline
  requests lost the answer format and came back as empty verdicts; the same requests in a
  file came back right.) The command waits and prints the job's state, how many requests
  are done and the minutes waited.
- An answer with no verdict at all is never cached; it is sent again like a failed one.
- Each answer goes into `data/model_cache`, written exactly as a standard call writes it,
  and into `batch_calls.jsonl` in the results folder, with tier "batch" and the batch
  price. `cost-report` shows standard and batch spend apart.
- Prompt v3 takes two rounds, because its check step needs the v2 answers first. A
  request that fails is sent once more in the next round, never a third time.
- Then the normal evaluate runs from the cache and makes no standard call. A request still
  without an answer counts as a failed call, and the run says incomplete. With
  `--standard-fallback`, those are made as standard calls instead, within `--max-usd`.

If the command stops (Ctrl-C, a closed laptop, a lost connection), the job keeps running at
Google. Run the same command again: the job's name is saved in `data/batch_jobs/` (git
ignores it), so the command picks the job up instead of paying for it twice.

The held-out test works the same way, and its rule holds. The collect passes read no labels
and never touch the ledger. The scoring pass starts only when every request has an answer,
and only that pass is recorded in `results/held_out_ledger.jsonl`. A run the ledger would
refuse (no reason, or a second run without `--rerun-reason`) stops before anything is sent.

## Hand labels (the 30 pairs)

Each of us labels 10 of the 30 pairs in `data/shared/manual_review_30.csv` (rows 1-10
Apoorva, 11-20 Jules, 21-30 Nazgul; swap freely). The sheets are in `labels/`:

```bash
python -m trialsieve label --sheet labels/jules_10_pairs.csv   # open http://127.0.0.1:8010
```

One rule at a time: keys 1-4 for met / not met / unknown / not applicable, select the words
in the note to quote them, and every label is saved to the CSV as you go. The page never shows
the experts' verdict or a model answer. What each label means, with examples from our sheets,
is in `labels/README.md` (Dec 9: unknown only when nothing in the note bears on the rule, even
by clear implication). To label a sheet's unknowns again with those definitions:

```bash
python -m trialsieve label --sheet labels/apoorva_10_pairs.csv --relabel   # saves labels/apoorva_10_pairs_relabel.csv
python -m trialsieve agree --labels labels/apoorva_10_pairs.csv labels/apoorva_10_pairs_relabel.csv --judge gemini
```

Relabel mode shows only the rules marked unknown and keeps the first label in its own column;
the first sheet does not change. In `agree`, a later sheet's label replaces an earlier one's for
the same rule, and an empty one does not. Two pairs use today's ClinicalTrials.gov text because
TrialGPT's file lacks them.

## Results so far (Nov 20, TREC 2021 dev patients, no model)

- Age and sex in code exclude 17.4% of the expert-excluded pairs before any model call, and
  1.20% of the expert-eligible ones; read one by one, 54 of those 67 look like expert-label
  errors and 6 are real misses (0.11%).
- The splitter turns 13,142 trials into 178,714 rules; 18 of 20 hand-checked trials were clean.
- The full pipeline runs on two dev patients (522 trials) with the mock judge: no
  expert-eligible trial excluded.

Details: `results/2026-11-20/RESULTS.md`.

## Results with the model (Nov 28, first 20 dev patients, top 20 trials each)

| Judge | Eligible trials we excluded (target < 10%) | Excluded trials caught | Excluded shown as likely eligible (target < 5%) |
|---|---|---|---|
| Code rules only | 0% to 1.4% | 9.5% to 13.5% | 0% |
| Prompt v1 | 45.7% / 51.7% | 82.1% / 92.1% | 3.2% / 0% |
| Prompt v2 | 30.0% / 38.3% | 81.1% / 82.0% | 4.2% / 1.1% |

Pairs are patients 1-10 / 11-20; v2 was written from 1-10, so 11-20 is the fair check. About
5 cents and 10 seconds per patient. What is left, and why: `results/2026-11-28/README.md`.

## Prompt v3 (Dec 3)

Why v2 still excluded eligible trials, case by case: `results/2026-12-03/judge/failure_analysis.md`.
About half were lenient TREC labels; the rest were the model deciding rules the note does
not settle. `--prompt judge_v3` runs v2 on every rule, then re-judges each rule that would
exclude the patient with a stricter check prompt, and excludes only when both agree. It is the
default since Dec 3; `--prompt judge_v2` runs v2 alone.

| Patients | Judge | Eligible trials we exclude | Excluded trials caught | Excluded shown as likely eligible |
|---|---|---|---|---|
| 1-20 | v2 / v3 | 33.1% / 26.9% | 81.5% / 71.7% | 2.7% / 2.7% |
| 21-75 (never looked at) | v2 / v3 | 22.9% / 15.6% | 75.6% / 70.8% | 4.9% / 4.9% |

On 21-75 the paired difference in eligible trials excluded is -7.3 points (95% interval -10.1
to -5.1). v3 costs about 0.8 cents more per patient (5.0 cents for 20 trials). Details, the
"likely eligible" settings and a Flash comparison: `results/2026-12-03/judge/README.md`.

## Prompt v4 (Dec 4, opt-in)

`--prompt judge_v4` is v3 with a revised check prompt: a different diagnosis or value counts
against a rule only if it cannot be true together with what the rule asks for, a list in the
note is complete only if the note says so, and a diagnosis does not rule out a second
condition the note's signs point to. It came from the missing-fact test's two failures that
hid a trial. It fixes one of them reliably and the other half the time (missing facts 16 of
20 against 15), but scores 560 against 563 of 1,014 physician criteria and, on dev patients
1-20, excludes 36 against 35 of 130 eligible trials. v3 stays the default. Details:
`results/2026-12-04/missing_fact/README.md`.

## Known limits

- Inclusion lists of alternatives in the flattened TREC text are grouped by a heuristic
  (stop at a line that starts a new criterion). Indented live-API text does not need it.
  Prompt v2 also shows the model the original text, so it can spot lists the heuristic missed.
- Rules written for one cohort (adult or pediatric, Part A or B) are separate rules; the
  prompt tells the model to call the other cohort's rules not applicable.
- TREC age and sex limits come from ClinicalTrials.gov today, not the April 2021 snapshot
  the experts saw; 31% of those trials were updated since.
- Conditions are not a code rule: matching a diagnosis needs judgment, so it stays with
  retrieval and the model.
