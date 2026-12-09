# TrialSieve demo app (workstreams 3 and 4)

The screen a coordinator uses: paste a de-identified patient summary, check the condition
and place read from it, and get trials recruiting near that patient in three groups, with
the quote behind every rule. Every model call is logged with its cost and time. Eight
made-up example patients, with full referral notes, are one click away in a picker.

## Set up from a clean clone

Python 3.12 (we test on 3.12.12; on a Mac the built-in `python3` is 3.9, so use Homebrew's
`python3.12`). Every package is pinned with its hashes in a lock file, and the app itself
needs none of them: they are for the tests and the optional ranker.

```bash
git clone https://github.com/Apoorva7506/AI-Engineering-Applications---Project.git trialsieve
cd trialsieve
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt   # pytest and what it needs, checked by hash
.venv/bin/python -m pytest -q                         # every test, a few seconds, no network, no key
.venv/bin/python -m pytest -q tests/test_smoke.py     # the app end to end, offline, mock judge
```

On Windows use `.venv\Scripts\python` instead of `.venv/bin/python`.

Optional extras:

```bash
.venv/bin/python -m pip install -r requirements-ranker.txt   # adds the embedding ranker
.venv/bin/python -m trialsieve set-key                       # Gemini key from the clipboard to .env
```

The ranker lock brings torch (about 1 GB on a Mac; on Linux it adds NVIDIA's CUDA
libraries, several GB). Without it the app keeps trials in distance order and says so.
Without a key the judge is a mock that answers unknown to every rule, at no cost.

The lock files are `requirements.txt` (tests; Python 3.10 or newer) and
`requirements-ranker.txt` (tests and ranker; Python 3.12 or newer). The command at the
top of each remakes it exactly from `pyproject.toml`.

## Run it

```bash
.venv/bin/python -m app                  # then open http://127.0.0.1:8000
.venv/bin/python -m app --judge mock     # no model calls, even with a key
.venv/bin/python -m app --replay         # the eight recorded example patients: no network, no key
.venv/bin/python -m app --panel          # screen all eight live, print a table, record each one
.venv/bin/python -m app --no-cache       # ask the model again on every screen: a first run's time and cost
```

On start the server loads the ranker's model (MPNet: about 4 seconds on an M5 Pro with
torch's import, 438 MB to download the first time) and prints which ranker and judge it
uses and where it logs model calls.

## The example patients

`examples.json` holds eight made-up patients, each a full referral or consult note of 386 to
472 words, the way a coordinator receives one: age and sex, diagnosis and date, stage and
markers, treatment by line with dates and response, current status, recent labs and tests
with dates, other conditions, medicines, allergies, the usual pertinent negatives (hepatitis
and HIV tests before chemotherapy, pregnancy status, brain MRI in metastatic cancer),
smoking, and the city, state and ZIP code.

| Picker title | Searched for (as Gemini read it) | Recruiting trials within 50 miles, Dec 3 |
|---|---|---|
| Breast cancer, HER2-positive, Brooklyn NY | breast cancer | 272 |
| Lung cancer, EGFR-mutant, after osimertinib, Los Angeles CA | non-small cell lung cancer | 205 |
| Colorectal cancer, metastatic, KRAS G12D, Houston TX | colorectal cancer | 154 |
| Type 2 diabetes with obesity and kidney disease, Washington DC | type 2 diabetes | 55 |
| Heart failure, reduced ejection fraction, Chicago IL | heart failure | 53 |
| Early Alzheimer's disease, Miami FL | Alzheimer disease | 38 |
| Rheumatoid arthritis, active on methotrexate, Dallas TX | rheumatoid arthritis | 21 |
| Depression, treatment-resistant, Boston MA | major depressive disorder | 58 |

They were written on Dec 3 from clinical knowledge, before any live screen and without
reading any trial's criteria, and describe no real person (no names, record numbers or
birthdates). A note is never edited to make a trial pass. If a note has a clinical mistake,
fix it, screen that patient again (`--panel --only <id>`) and say so in the results.

The page says they are made up ("Example patients (made up)"). Choosing one in the picker
fills the note and reads the condition and place from it, as pasting a note does; without
JavaScript, the Use button reloads the page with the note read. The old five-sentence note
is gone from the page: it left so many rules open that no trial reached likely eligible.

## A screen, step by step

```
pasted note
  -> extract.py   condition, and ZIP code or city, read from the note (Gemini, or rules)
                  -> the coordinator checks both fields, then presses Screen
  -> jobs.py      the screen starts in the background; the browser goes to its own page,
                  /screen/<trace>, which shows each step below and the seconds so far
  -> geo.py       ZIP or city to coordinates (Zippopotam.us, cached in data/zip_cache.json)
                  "Finding the place"
  -> search.py    ClinicalTrials.gov v2: condition + RECRUITING + radius, every page of
                  200 up to 1,000 trials, then distance to every listed site measured in code
                  "Searching ClinicalTrials.gov (page 2)"
  -> pipeline.py  the code rules drop trials the patient's age or sex, or the
                  trial's status, rules out (no model); the page says how many
                  "Checking age, sex and status for 271 trials"
  -> ranker.py    Nazgul's embedding ranker, with MPNet since Dec 3, keeps the
                  best top_k ("Max trials to screen", 15 by default) of the rest; each
                  trial's embedding is kept in data/embedding_cache/; nearest-first
                  when sentence-transformers is missing
                  "Ranking 261 trials", and how many it embeds for the first time
  -> trialsieve   Jules's hard rules, rule splitting, judging (8 trials at a time),
                  quote checking
                  "7 of 15 trials checked", as each trial finishes
  -> serve.py     three groups, evidence per rule, the screen's time, model calls
                  and cost, and a downloadable worksheet that repeats them
```

## Progress, and one screen per click

On Dec 8 the TA's first live run took a few minutes and the page showed nothing while it
ran, so it looked broken. He kept clicking, and every click started another screen. Now:

- **Screen this patient** starts the screen in the background and sends the browser to the
  screen's own page. That page shows what the screen is doing now, in plain words, the
  seconds so far, and a bar for the trials checked. The page asks the server about every
  0.7 seconds (`GET /api/screen/<trace>`, JSON) and shows the results when they are ready.
  Without JavaScript it reloads itself every 2 seconds.
- **One click, one screen.** The first click greys out the button and it reads
  "Screening...". On the server, the same form sent twice (a double click) goes to the
  screen it started, running or done. A form with the same inputs as a screen still
  running (note, condition, place, radius, top_k and every other field) joins that
  screen. Only a changed form, or a try after a failed screen, starts a new one.
- The server keeps the last 50 finished screens in memory, so their pages keep working
  until it stops.
- An error (a place it cannot find, the model, the network) shows on the screen's page
  with the form, as before. The replay is unchanged: it answers at once, with no screen in
  the background.

## Several screens at once, rate limits and the free tier

- **8 trials at a time.** A screen judges 8 trials at once (it was 4).
  `TRIALSIEVE_WORKERS` changes it; the evals keep 4.
- **At most 8 model calls in flight**, for the whole server: every screen, and the call
  that reads a pasted note, take turns (`TRIALSIEVE_MAX_INFLIGHT` changes it). The TA ran
  12 screens at once, about 48 calls together, and 31 of 194 calls failed on rate limits.
  Now extra calls wait for a turn, and the page says when other screens are running.
- **A rate limit slows a screen instead of failing it.** On HTTP 429 a call waits as long
  as the API asks (Retry-After, or RetryInfo in the answer) and tries again, for up to
  about 90 seconds per call. Every call to that model waits out the same pause. Other
  errors keep their 4 attempts.
- **The free tier.** A key on Google's free tier allows only a few model calls a minute,
  so a screen of 15 trials (20 to 29 calls on the Dec 3 panel) cannot finish in under a
  minute. When a 429 names a free-tier quota, the console says so once, and the progress
  and the results say: "This Gemini key is on Google's free tier, which allows only a few
  model calls a minute, so screens are slow. A key with billing turned on screens a
  patient in under a minute." Our key is not on the free tier: it has prepaid billing (an
  HTTP 402 when the credit runs out), and on Dec 9 a screen sent 21 calls in 7 seconds,
  8 at a time, with no rate limit.
- **Timing a first run.** Answers in `data/model_cache` come back at once and cost
  nothing, so a repeated screen says little about speed. `python -m app --no-cache`, or
  `TRIALSIEVE_NO_CACHE=1`, asks the model again on every screen (it costs money: about 5
  to 14 cents a patient). Dec 9, the depression patient with every call new: the note
  was read in 0.7 seconds, then the screen took 7.5 seconds (search, code rules and
  ranking 0.7, judging 6.8), 21 calls, 5.5 cents. On Dec 3, 4 at a time, judging took 11.4.

## Reading the note

Pasting a note fills the condition and the place. The coordinator can change both before
the search; nothing is searched until they press **Screen this patient**.

- With a key, one small Gemini call reads the note (`prompts/extract_v1.txt`, a JSON
  schema, under 0.02 cents). Its answers are cached in `data/model_cache/` like the
  judge's, and it is logged as step `extract` under the screen's trace.
- With the mock judge, with no key, or when that call fails, simple rules read it
  instead: a ZIP code next to a state ("NY 11215"), a city after "lives in", and the first
  disease from a list of common ones.
- Either way, code checks the answer: a ZIP code or city must appear in the note as
  written, so a model cannot invent a place, and the state must be a real one.
- The place box takes a ZIP code or a city and state ("Brooklyn, NY"). A city is placed
  at the middle of its ZIP codes.

## Cost, time and the call log

Every model call, in the app and in the evals, leaves one JSON line: trace ID (one per
patient screen), call ID, UTC time, step, model, prompt version, tokens in and out, cost
in USD, latency in ms, cache hit, and outcome or error code. Prices live in one table,
`trialsieve/calllog.py` (Gemini 3.5 Flash-Lite: $0.30 in and $2.50 out per million
tokens, checked Dec 2, 2026). The app appends to `logs/model_calls.jsonl` (git ignores it;
`TRIALSIEVE_CALL_LOG` moves it); the evals write `model_calls.jsonl` next to their
results. Each results page and worksheet says what the screen took: time, model calls,
cost, and the cost without the cache when answers came from it.

```bash
.venv/bin/python -m trialsieve cost-report                     # the app's log
.venv/bin/python -m trialsieve cost-report results/2026-11-28  # every log in a folder
.venv/bin/python -m trialsieve cost-report LOG --screens --json report.json
```

The report gives, per patient screen, p50 and p95 of cost and time, plus totals, the
cache-hit rate and errors by code. Time is the span of the screen's judge calls. Logs
from before Dec 3 have no screen IDs; the report splits them by patient with the run's
metrics file. On the Nov 28 logs it gives the published costs: $0.56 and $0.45 for prompt
v2 on patients 1-10 and 11-20, a median of 5.0 and 4.3 cents per patient.

## A clinic morning: the panel

`python -m app --panel` screens every example patient through the page's own code (read
the note, then `pipeline.screen`), prints a table, and writes `summary.json`, `README.md`
and the run's call log to `results/<date>/demo-panel/`: per patient, trials searched, ruled
out by code, judged, likely eligible, needs information, excluded, quote failures, time,
model calls and cost, with totals and per-patient averages, the rank of every judged trial,
and what a smaller top_k would have kept and cost. It also records each screen for the
replay.

```bash
.venv/bin/python -m app --panel                          # all eight, top_k 15, recorded
.venv/bin/python -m app --panel --top-k 20 --no-record --out FOLDER
.venv/bin/python -m app --panel --only depression-boston # one patient again; its row is updated
.venv/bin/python -m app --panel --max-usd 0.50           # no real model call past 50 cents
.venv/bin/python -m app --panel --judge mock             # free: every rule stays unknown
```

- Answers already in `data/model_cache` cost nothing, so a rerun of the same notes and
  trials is free; its time and cost then say "from the cache". `--no-cache` asks again
  (about 70 cents for all eight).
- `--max-usd` guards the Gemini transport: a call goes ahead only if what the run has
  spent, plus 2 cents for each call in flight, stays under the limit; near it, calls wait
  for those in flight. An HTTP 402 (prepaid credit used up) stops every later call.
- A screen with a failed or refused call is flagged and not recorded, so the replay never
  shows rules as unknown that the model did not judge.
- The README's numbers sit between two marker lines; a rerun replaces only those, so notes
  written around them stay.

The Dec 3 run, a first run with Gemini (`results/2026-12-03/demo-panel`):

| Patient | Searched | Ruled out by code | Judged | Likely eligible | Needs information | Excluded | Seconds | Cents |
|---|---|---|---|---|---|---|---|---|
| Breast cancer, HER2-positive, Brooklyn NY | 272 | 11 | 15 | 1 | 5 | 9 | 29 | 13.8 |
| Lung cancer, EGFR-mutant, after osimertinib, Los Angeles CA | 205 | 0 | 15 | 0 | 6 | 9 | 23 | 9.3 |
| Colorectal cancer, metastatic, KRAS G12D, Houston TX | 154 | 3 | 15 | 1 | 3 | 11 | 23 | 10.0 |
| Type 2 diabetes with obesity and kidney disease, Washington DC | 55 | 5 | 15 | 1 | 4 | 10 | 16 | 6.7 |
| Heart failure, reduced ejection fraction, Chicago IL | 53 | 2 | 15 | 0 | 4 | 11 | 17 | 8.0 |
| Early Alzheimer's disease, Miami FL | 38 | 1 | 15 | 2 | 6 | 7 | 18 | 7.3 |
| Rheumatoid arthritis, active on methotrexate, Dallas TX | 21 | 1 | 15 | 2 | 4 | 9 | 15 | 7.4 |
| Depression, treatment-resistant, Boston MA | 58 | 5 | 15 | 6 | 5 | 4 | 12 | 5.3 |
| Average per patient | 107 | 3.5 | 15 | 1.6 | 4.6 | 8.8 | 19 | 8.5 |

## Scope: how many trials, and how long

- **Search: every nearby trial, not one page.** ClinicalTrials.gov answers 200 trials a
  page; the app now reads every page, up to 1,000 trials, and the page says when the cap
  leaves trials unread. A page takes about half a second. Two of the eight searches needed
  a second page (Brooklyn breast cancer: 272 trials, of which one page held 200).
- **Ranking: each trial embedded once.** MPNet embedded the 261 breast cancer trials the
  code rules kept in 4.2 s on an M5 Pro's GPU. At that rate a full 1,000 takes about 16 s,
  and on a laptop CPU over a minute (from the Dec 3 CPU timing, 15 s for 194 trials). So
  the app keeps each trial's embedding in `data/embedding_cache/` (git ignores it), keyed
  by NCT ID, the trial's last update and the text embedded: a trial is embedded again only
  when it changes, and with the cache a screen ranks in 0.1 s. Reading every page added
  about half a second and one more page for two of the eight patients.
- **Judging: top_k 15.** Judging 20 trials per patient found 65 likely eligible or
  needs-information trials; the top 15 hold 77% of them and the top 10 only 49%. Top 20
  would cost 11.2 cents per patient on average, over the 10-cent limit; top 15 costs 8.5
  cents and 19 seconds on a first run (the most: 13.8 cents and 29 seconds). The evidence
  is in `results/2026-12-03/demo-panel/README.md`.

## Demo Day: the replay

If the Wi-Fi or the model fails, `python -m app --replay` serves the eight recorded example
patients with no network and no key. The picker lists them; every page says REPLAY with
the time of its recording in ET, and the numbers say "recorded". A note that was not
recorded is told so. `python -m app --replay FILE` serves one recording, for any note, as
before.

Each recording is `recordings/<id>.json.gz`: the note, what was read from it, and the whole
result (every rule, verdict and quote, the worksheet, the screen's model calls, the ranks
and each trial's cost). Replay shows exactly that and runs nothing, so a later prompt
change cannot break it. Next to it, `recordings/<id>_ctgov.json.gz` keeps every
ClinicalTrials.gov answer its search got (the fields the app reads, sites near the patient,
no contact details); the smoke test runs the real pipeline offline on the Brooklyn
patient's two pages.

The current recordings are the Dec 3 panel run (12:19 to 12:22 PM ET): Gemini with prompt
v3, MPNet, code rules first, top_k 15, every call new, $0.678 for the eight. Record again
after the judge freezes (`python -m app --panel`; free when the answers are cached).
`recordings/demo_patient.json` is the Dec 2 recording of the old five-sentence note; the
replay no longer serves it by default, and the ranking latency script reads its 200 trials.

## The four hard filters

The plan gives workstream 3 four filters that must be code, never a model, and
must drop no expert-eligible trial.

| Filter | Where | Status |
|---|---|---|
| Age | `trialsieve/hard_rules.py` | Jules, measured |
| Sex | `trialsieve/hard_rules.py` | Jules, measured |
| Recruiting status | `trialsieve/hard_rules.py` | Jules; on via `Policy(check_recruiting=True)` |
| **Distance** | `app/search.py` | **this app** |

Distance is filtered twice on purpose. ClinicalTrials.gov narrows by radius
server-side, then `_nearest_site()` measures the great-circle distance to every
listed site and drops anything outside the radius. The miles the app shows are
ones we computed, not ones we were told, and the nearest site travels with the
trial so the worksheet can say where the patient would go.

## Known gaps

- **The judge needs a Gemini key on each laptop** (`python -m trialsieve set-key`). Without
  one the app falls back to the mock judge, every rule comes back `unknown` and nothing
  reaches "likely eligible"; the page says which judge ran.
- **The ranker is optional.** Without sentence-transformers the app keeps the distance
  order and says so. Inside each group, trials are listed by fewest rules left to check,
  not by ranker score.
- **One answer can be too long.** A trial with very many rules (150 for one of the
  Brooklyn patient's trials) gets its answer cut off at the model's 8,192 output tokens, so
  its rules stay unknown; the page says so. A cut-off answer is not cached, so it is paid
  again on every screen (2.4 cents).
- **Cost varies with the cancer.** At top_k 15 the breast cancer patient costs 13.8 cents
  and the colorectal one 10.0; the six others cost 5 to 9.
- **The examples have no expert labels.** The panel shows what the app does with full
  notes, not how accurate it is; a few exclusions look wrong
  (`results/2026-12-03/demo-panel/README.md`).
- **City lookups are approximate** (the middle of the city's ZIP codes); a ZIP code is better.

## Layout

| File | Lines | What |
|---|---|---|
| `examples.json`, `examples.py` | 46 | The eight made-up example patients, and loading them |
| `extract.py` | 247 | Reading the condition and place from the note: model step, checks, offline rules |
| `geo.py` | 199 | ZIP and city lookup with cache, haversine distance |
| `search.py` | 129 | Live search, every page up to 1,000 trials, nearest site, distance filter |
| `ranker.py` | 237 | The `Ranker` protocol, Nazgul's embedding ranker (MiniLM, and MPNet, the app's since Dec 3) with the embedding cache, the nearest-first fallback |
| `pipeline.py` | 291 | One screen end to end, with its progress, time, model calls, cost, ranks and each trial's cost |
| `jobs.py` | 122 | Screens in the background: one screen per click, the last 50 kept |
| `serve.py` | 824 | The web page and its picker, a screen's progress page, replay mode, the command line |
| `panel.py` | 487 | `python -m app --panel`: every example patient, the table, the summary, the spending guard |
| `replay.py` | 210 | Saving and loading recorded screens |
| `prompts/extract_v1.txt` | | The note-reading prompt |
| `recordings/` | | The example patients' recorded screens and ClinicalTrials.gov answers; the Dec 2 recording |
| `../trialsieve/calllog.py` | 187 | The call-log format, the price table, the writer |
| `../trialsieve/cost_report.py` | 285 | `python -m trialsieve cost-report` |
