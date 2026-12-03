# TrialSieve demo app (workstreams 3 and 4)

The screen a coordinator uses: paste a de-identified patient summary, check the condition
and place read from it, and get trials recruiting near that patient in three groups, with
the quote behind every rule. Every model call is logged with its cost and time.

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
.venv/bin/python -m app --replay         # the recorded demo patient: no network, no key
```

On start the server loads the ranker's model (MPNet: about 4 seconds on an M5 Pro with
torch's import, 438 MB to download the first time) and prints which ranker and judge it
uses and where it logs model calls.

## A screen, step by step

```
pasted note
  -> extract.py   condition, and ZIP code or city, read from the note (Gemini, or rules)
                  -> the coordinator checks both fields, then presses Screen
  -> geo.py       ZIP or city to coordinates (Zippopotam.us, cached in data/zip_cache.json)
  -> search.py    ClinicalTrials.gov v2: condition + RECRUITING + radius,
                  then distance to every listed site measured in code (up to 200)
  -> pipeline.py  the code rules drop trials the patient's age or sex, or the
                  trial's status, rules out (no model); the page says how many
  -> ranker.py    Nazgul's embedding ranker, with MPNet since Dec 4, keeps the
                  best top_k ("Max trials to screen") of the rest; nearest-first
                  when sentence-transformers is missing
  -> trialsieve   Jules's hard rules, rule splitting, judging, quote checking
  -> serve.py     three groups, evidence per rule, the screen's time, model calls
                  and cost, and a downloadable worksheet that repeats them
```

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

## Demo Day: the replay

If the Wi-Fi or the model fails, `python -m app --replay` serves the recorded demo patient
with no network and no key. Every page says REPLAY, with the time of the recording in ET,
and the numbers say "recorded". The recording is `recordings/demo_patient.json`: the note,
what was read from it, and the whole result (every rule, verdict and quote, the
worksheet, and the screen's model calls). Replay shows exactly that and runs nothing, so
a later prompt change cannot break it. Another note still gets the recorded patient, with
a line saying so.

Record again after the judge changes, so the replay shows the final version:

```bash
.venv/bin/python -m app --record-demo              # free when the answers are cached
.venv/bin/python -m app --record-demo --no-cache   # first-run time and cost, about 5 cents
```

The current recording (Dec 2, 10:58 PM ET, prompt v2) took its 11 answers from the cache:
the same 10 trials and tokens as the Dec 2 run in `results/2026-12-02`, $0.052 at list
price. Recording also saves the ClinicalTrials.gov answers it got
(`recordings/demo_patient_ctgov.json.gz`, trimmed to the fields the app reads and the
sites near the patient); the smoke test runs the real pipeline on them.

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
- **The replay shows one patient**, recorded with prompt v2 from the model cache, so its
  time is the cached one (about a second, not about 14). Record again after the judge freeze.
- **City lookups are approximate** (the middle of the city's ZIP codes); a ZIP code is better.

## Layout

| File | Lines | What |
|---|---|---|
| `extract.py` | 245 | Reading the condition and place from the note: model step, checks, offline rules |
| `geo.py` | 199 | ZIP and city lookup with cache, haversine distance |
| `search.py` | 97 | Live search, nearest site, distance filter |
| `ranker.py` | 148 | The `Ranker` protocol, Nazgul's embedding ranker (MiniLM, and MPNet, the app's since Dec 4), the nearest-first fallback |
| `pipeline.py` | 191 | One screen end to end, with its time, model calls and cost |
| `serve.py` | 537 | The web page, the command line, recording the demo |
| `replay.py` | 154 | Saving and loading a recorded screen |
| `prompts/extract_v1.txt` | | The note-reading prompt |
| `recordings/` | | The demo patient's recorded screen and ClinicalTrials.gov answers |
| `../trialsieve/calllog.py` | 159 | The call-log format, the price table, the writer |
| `../trialsieve/cost_report.py` | 271 | `python -m trialsieve cost-report` |
