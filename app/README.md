# TrialSieve demo app (workstreams 3 and 4)

The screen a coordinator uses: paste a de-identified patient summary, check the condition,
place, age and sex read from it, and get trials recruiting near that patient. The results
open with the next step: for each likely-eligible trial, the nearest site that is still
recruiting, whom to contact there, and a "Contact this site" button. The three groups
follow, with the quote behind every rule. Every model call is logged with its cost and
time. Eight made-up example patients, and five notes written by others (published case
reports), are one click away in a picker.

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
.venv/bin/python -m app --replay         # the thirteen recorded patients: no network, no key
.venv/bin/python -m app --panel          # screen all eight live, print a table, record each one
.venv/bin/python -m app --panel --outside  # the same with the five notes written by others: 13 screens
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

The picker shows them under "Made up by the team". Choosing one fills the note and reads
the condition, place, age and sex from it, as pasting a note does; without JavaScript, the
Use button reloads the page with the note read. The old five-sentence note is gone from
the page: it left so many rules open that no trial reached likely eligible.

### Five notes written by others

The TA asked for notes written outside the team (Dec 8). `outside_notes.json` holds five
patient summaries from published case reports, used unchanged: PMC-Patients (Zhao et al.,
Scientific Data, 2023), the Hugging Face dataset `zhengyun21/PMC-Patients`, CC BY-NC-SA
4.0. Each keeps its source: the dataset row, the PMID, the article and its license.

They were chosen on Dec 9 by a rule fixed before any summary was read. In the dataset's
own order (its CSV, patient 0 onward; the datasets-server rows API returned an error that
day), take the first five summaries that give one age of 18 to 89 years, run 150 to 600
words, name a condition the app's offline rules find and that is a cancer they know or
one of 16 common conditions with many recruiting US trials, and have a condition not
taken yet. They are rows 13, 15, 18, 20 and 24. None was swapped after reading.

| Picker title | Searched for | ZIP code | Recruiting trials within 50 miles, Dec 9 |
|---|---|---|---|
| Breast cancer, ER-positive, on ovarian suppression, New York NY | breast cancer | 10032 | 271 |
| Langerhans cell sarcoma of the skin, Boston MA | Langerhans cell sarcoma | 02215 | 1 |
| Endometrial cancer spread to the colon, Houston TX | endometrial cancer | 77030 | 80 |
| Merkel cell carcinoma in the liver, Baltimore MD | Merkel cell carcinoma | 21287 | 7 |
| Bladder cancer, non-muscle-invasive, San Francisco CA | bladder cancer | 94143 | 28 |

A case report names no US place, so each note brings the ZIP code of a major academic
medical center, in that order (Columbia, Dana-Farber, Texas Medical Center, Johns Hopkins,
UCSF). That is what a coordinator would type; choosing the note in the picker fills it.
The condition is what a coordinator would search after reading the note. The file also
gives the age and sex a careful reading finds, which the tests check against the code's
reading. The picker lists them under "Written by others (published case reports)".

## A screen, step by step

```
pasted note
  -> extract.py   condition, and ZIP code or city, read from the note (Gemini, or rules)
  -> patient.py   age and sex read from the note by code, never anyone else's
                  -> the coordinator checks the four fields, then presses Screen
  -> jobs.py      the screen starts in the background; the browser goes to its own page,
                  /screen/<trace>, which shows each step below and the seconds so far
  -> geo.py       ZIP or city to coordinates (Zippopotam.us, cached in data/zip_cache.json)
                  "Finding the place"
  -> search.py    ClinicalTrials.gov v2: condition + RECRUITING + radius, every page of
                  200 up to 1,000 trials, then distance to every listed site measured in code;
                  each trial keeps its nearest site that is itself recruiting, with its
                  contacts; a trial with no recruiting site inside the radius is dropped
                  "Searching ClinicalTrials.gov (page 2)"
  -> pipeline.py  the code rules drop trials the patient's age or sex, or the
                  trial's status, rules out (no model); the age and sex are the note's,
                  or what the coordinator entered; the page says how many
                  "Checking age, sex and status for 271 trials"
  -> ranker.py    Nazgul's embedding ranker, with MPNet since Dec 3, keeps the
                  best top_k ("Max trials to screen", 15 by default) of the rest; each
                  trial's embedding is kept in data/embedding_cache/; nearest-first
                  when sentence-transformers is missing
                  "Ranking 261 trials", and how many it embeds for the first time
  -> trialsieve   Jules's hard rules, rule splitting, judging (8 trials at a time),
                  quote checking
                  "7 of 15 trials checked", as each trial finishes
  -> serve.py     the next step (whom to contact, what to check first), the worksheet,
                  then three groups with the evidence per rule, and the screen's time,
                  model calls and cost
```

## The next step

On Dec 8 the TA did not know what to do when a screen finished: no contact to call, and
the worksheet at the bottom. The results now open, under the numbers, with a **Next step**
panel, the worksheet's action part:

- **Age and sex used by the code rules**, and where each came from: "Age 45 and sex female,
  read from the note: "45-year-old woman"", or "Age 52, entered by the coordinator". If
  either is wrong, the coordinator changes it above and screens again.
- **Each likely-eligible trial:** its title (a link to ClinicalTrials.gov), the nearest
  site that is still recruiting and how far it is, the site's contact (name, phone,
  email), and a **Contact this site** button. With an email, the button opens an email
  with the subject "Possible referral for NCT... (pre-screened with TrialSieve)" and a
  short body: "I have a patient who may be eligible for <title> (<NCT>) at <site>. Could
  we talk about a referral? Rules we still need to confirm: ...". It has no patient
  details and nothing from the note. With only a phone, the button calls it. With no
  contact listed, it opens the trial's page.
- **Each trial that needs information** (the first five): the first 3 rules to check in
  the chart, then whom to contact.
- Then **Download worksheet**, and the worksheet itself, folded. It starts with the same
  next step: per trial, the nearest recruiting site, the miles, the contact, and what to
  do. It says which age and sex the code rules used and where they came from.

The three groups follow with their evidence, as before; each card also shows its site's
contact. The page says how many trials were dropped because no site within the radius is
recruiting.

**Which site, and whom.** ClinicalTrials.gov gives each site its own status (`locations[].
status`: RECRUITING, NOT_YET_RECRUITING, ACTIVE_NOT_RECRUITING, COMPLETED, WITHDRAWN,
SUSPENDED, TERMINATED; checked live on Dec 9). The app keeps the nearest site inside the
radius whose own status is recruiting. A trial that lists no site status at all keeps its
nearest site, marked "site status not listed". A trial whose sites inside the radius list
statuses but none is recruiting is dropped before the code rules and the ranker. Dec 9,
Brooklyn breast cancer: 19 of the 271 trials found within 50 miles were dropped this way.
The contacts are the site's own (name, role, phone, extension, email), those with a phone
or an email first. When the site lists no phone or email, the study's central contacts
follow, marked as such.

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
  running (note, condition, place, radius, top_k and every other field, Age and Sex
  included) joins that screen. Only a changed form, or a try after a failed screen, starts
  a new one.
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

**Age and sex.** The code rules check the trial's age and sex fields against the patient's
age and sex. Code reads them from the note (`trialsieve/patient.py`), never a model, and
the form shows them in two fields, Age and Sex, with the words they came from ("Read from
"45-year-old woman""). On Dec 8 the TA added "Accompanied by her husband, a 47-year-old
man." to the Brooklyn note: the app read a 47-year-old man and ruled out 73 trials
instead of 10. Now:

- A mention that belongs to someone else is left out, and the form says so ("Left out as
  someone else's: "47-year-old man""). That is one in a clause about a relative or a
  companion (husband, wife, partner, mother, daughter, family history, accompanied by,
  caregiver, friend, donor and the like), or one that describes one ("her 70-year-old
  father", "male partner", "a 47-year-old man, her husband"). The patient as the subject
  wins ("The patient is a 45-year-old woman").
- Pronouns cross-check the sex. When the evidence conflicts (the note calls the patient
  both a woman and a man, or says "male" but mostly "she"), the sex is left blank, which
  never rules out a trial, and the form asks the coordinator to confirm it.
- The coordinator can change either field before pressing Screen. What they changed
  replaces the note's reading for the code rules: the filter before ranking and the
  code-age and code-sex verdicts. The verdict then says, for example, "Age 52, entered by
  the coordinator", with no quote. A changed age or sex starts a new screen.
- Vinod's sentence at the start, in the middle or at the end of the Brooklyn note leaves
  the reading at 45, female, and 10 trials ruled out by code, as without it (the tests
  check all three). On the 75 TREC 2021 notes, no age or sex reading changed.
- `/api/extract` returns `age`, `sex` and `patient_hint` with the condition and place;
  the page fills Age and Sex unless the coordinator typed there.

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
.venv/bin/python -m app --panel --judge mock             # free: every rule stays unknown; nothing recorded
.venv/bin/python -m app --panel --outside                # the five notes written by others too: 13 screens
```

- Answers already in `data/model_cache` cost nothing, so a rerun of the same notes and
  trials is free; its time and cost then say "from the cache". `--no-cache` asks again
  (about 70 cents for all eight).
- `--max-usd` guards the Gemini transport: a call goes ahead only if what the run has
  spent, plus 2 cents for each call in flight, stays under the limit; near it, calls wait
  for those in flight. An HTTP 402 (prepaid credit used up) stops every later call.
- A screen with a failed or refused call is flagged and not recorded, so the replay never
  shows rules as unknown that the model did not judge.
- The Demo Day recordings (`app/recordings`) only take a screen a model judged with the
  embedding ranker's choice of trials. Before Dec 9, `python -m app --panel` on a laptop
  with no key fell back to the mock judge and recorded its "unknown to every rule" over
  the eight Gemini recordings; with no ranker installed it recorded nearest-first screens.
  Now neither is recorded, and the panel prints why.
- The table's "No recruiting site near" column counts the trials dropped because no site
  inside the radius is recruiting, so the numbers add up: searched = no recruiting site
  near + ruled out by code + the rest, from which the ranker picks the trials it judges.
- `--outside` adds the five notes written by others. Each is searched for its stated
  condition at its stated ZIP code, as a coordinator would type them; `--only` takes their
  ids too. The panel's README names the command that made it.
- The README's numbers sit between two marker lines; a rerun replaces only those, so notes
  written around them stay.

The Dec 9 run, after the TA's feedback (`results/2026-12-09/demo-panel`): `python -m app --panel --outside --no-cache`, thirteen screens in a row with every model call new, 3:02 to 3:04 AM ET. Each took 5 to 15 seconds (the TA's bar: under a minute), with 312 model calls, none failed, $0.99 in all:

| Patient | Searched | No recruiting site near | Ruled out by code | Judged | Likely eligible | Needs information | Excluded | Seconds | Cents |
|---|---|---|---|---|---|---|---|---|---|
| Breast cancer, HER2-positive, Brooklyn NY | 271 | 19 | 10 | 15 | 2 | 1 | 12 | 15 | 12.2 |
| Lung cancer, EGFR-mutant, after osimertinib, Los Angeles CA | 206 | 26 | 0 | 15 | 1 | 2 | 12 | 10 | 8.3 |
| Colorectal cancer, metastatic, KRAS G12D, Houston TX | 155 | 13 | 3 | 15 | 1 | 1 | 13 | 14 | 10.5 |
| Type 2 diabetes with obesity and kidney disease, Washington DC | 55 | 12 | 5 | 15 | 2 | 2 | 11 | 8 | 6.4 |
| Heart failure, reduced ejection fraction, Chicago IL | 54 | 7 | 2 | 15 | 0 | 5 | 10 | 10 | 8.5 |
| Early Alzheimer's disease, Miami FL | 38 | 5 | 1 | 15 | 2 | 7 | 6 | 9 | 7.5 |
| Rheumatoid arthritis, active on methotrexate, Dallas TX | 21 | 1 | 1 | 15 | 2 | 4 | 9 | 12 | 8.3 |
| Depression, treatment-resistant, Boston MA | 58 | 5 | 5 | 15 | 6 | 4 | 5 | 8 | 5.5 |
| Breast cancer, ER-positive, on ovarian suppression, New York NY | 271 | 19 | 15 | 15 | 1 | 3 | 11 | 13 | 10.6 |
| Langerhans cell sarcoma of the skin, Boston MA | 1 | 0 | 0 | 1 | 0 | 1 | 0 | 6 | 1.1 |
| Endometrial cancer spread to the colon, Houston TX | 80 | 4 | 2 | 15 | 0 | 7 | 8 | 9 | 7.0 |
| Merkel cell carcinoma in the liver, Baltimore MD | 7 | 0 | 0 | 7 | 1 | 3 | 3 | 5 | 3.4 |
| Bladder cancer, non-muscle-invasive, San Francisco CA | 28 | 6 | 1 | 15 | 2 | 5 | 8 | 13 | 9.8 |
| Average, the eight made-up patients | 107 | 11.0 | 3.4 | 15 | 2.0 | 3.2 | 9.8 | 11 | 8.4 |
| Average, all thirteen | 96 | 9.0 | 3.5 | 13.3 | 1.5 | 3.5 | 8.3 | 10 | 7.6 |

On Dec 3, before checking 8 trials at a time, the eight made-up patients took 19 seconds each on average (the most 29) and 8.5 cents (`results/2026-12-03/demo-panel`). Twelve of these screens sent to the page at the same moment all finished, 294 calls with none failed, the slowest in 88 seconds because they share 8 call slots (`results/2026-12-09/load-test`; on Dec 8 the TA saw 31 of 194 calls fail).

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

If the Wi-Fi or the model fails, `python -m app --replay` serves the thirteen recorded
patients (eight made up, five written outside the team) with no network and no key. The picker lists them; every page says REPLAY with
the time of its recording in ET, and the numbers say "recorded". A note that was not
recorded is told so. `python -m app --replay FILE` serves one recording, for any note, as
before.

Each recording is `recordings/<id>.json.gz`: the note, what was read from it, and the whole
result (every rule, verdict and quote, the worksheet, the screen's model calls, the ranks
and each trial's cost). Replay shows exactly that and runs nothing, so a later prompt
change cannot break it. Next to it, `recordings/<id>_ctgov.json.gz` keeps every
ClinicalTrials.gov answer its search got: the fields the app reads, and the sites near the
patient with their own status and contacts, plus the study's central contacts (public on
ClinicalTrials.gov; since Dec 9). The smoke test runs the real pipeline offline on the
Brooklyn patient's two pages, with site statuses and contacts.

The current recordings are the Dec 9 panel run (3:02 to 3:04 AM ET, code de4fbc8): Gemini with prompt
v3, MPNet, code rules first, top_k 15, every call new, $0.99 for the thirteen (the eight made-up
patients and the five notes written outside the team). They show the next step with each site's
contact, and the age and sex used. The Dec 3 recordings are in git history.
`recordings/demo_patient.json` is the Dec 2 recording of the old five-sentence note; the
replay no longer serves it by default, and the ranking latency script reads its 200 trials.

## The four hard filters

The plan gives workstream 3 four filters that must be code, never a model, and
must drop no expert-eligible trial.

| Filter | Where | Status |
|---|---|---|
| Age | `trialsieve/hard_rules.py`, read by `trialsieve/patient.py` | Jules, measured; someone else's age left out since Dec 9 |
| Sex | `trialsieve/hard_rules.py`, read by `trialsieve/patient.py` | Jules, measured; conflicts left blank since Dec 9 |
| Recruiting status | the trial's: `trialsieve/hard_rules.py`; each site's: `app/search.py` | Jules; on via `Policy(check_recruiting=True)`. Site status checked since Dec 9 |
| **Distance** | `app/search.py` | **this app** |

Distance is filtered twice on purpose. ClinicalTrials.gov narrows by radius
server-side, then `choose_site()` measures the great-circle distance to every
listed site and drops anything outside the radius. The miles the app shows are
ones we computed, not ones we were told. Recruiting status is checked twice too: the
search asks for recruiting trials, and `choose_site()` keeps only a site inside the radius
that is itself recruiting (or a trial that lists no site status, marked so). The chosen
site travels with the trial, with its contacts, so the page and the worksheet can say
where the patient would go and whom to call.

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
- **What the coordinator enters reaches the code rules only.** The model still reads the
  note for age or sex rules in the trial's text. If the note itself is wrong, fix the note.
- **Age and sex rules are rules, not understanding.** A note narrated by a relative ("The
  mother reports her 4-year-old son ...") can leave the age or sex blank. Blank never rules
  out a trial, and the form asks the coordinator to fill it in.
- **Contacts are as ClinicalTrials.gov lists them.** Some sites list only an investigator's
  name; then the study's central contact is shown, marked. A site's status can lag behind
  the truth by weeks.
- **Contact this site needs a mail app** for the email; otherwise copy the address shown.

## Layout

| File | Lines | What |
|---|---|---|
| `examples.json`, `examples.py` | 64 | The eight made-up example patients, and loading them and the outside notes |
| `outside_notes.json` | | Five notes written by others (PMC-Patients case reports), with source, license, condition, ZIP code, age and sex |
| `extract.py` | 247 | Reading the condition and place from the note: model step, checks, offline rules |
| `geo.py` | 199 | ZIP and city lookup with cache, haversine distance |
| `search.py` | 189 | Live search, every page up to 1,000 trials, the nearest site that is recruiting and its contacts, distance filter |
| `ranker.py` | 237 | The `Ranker` protocol, Nazgul's embedding ranker (MiniLM, and MPNet, the app's since Dec 3) with the embedding cache, the nearest-first fallback |
| `pipeline.py` | 361 | One screen end to end, with its progress, time, model calls, cost, ranks, each trial's cost and site, and the age and sex used |
| `jobs.py` | 122 | Screens in the background: one screen per click, the last 50 kept |
| `serve.py` | 1099 | The web page and its picker, Age and Sex, the next step, a screen's progress page, replay mode, the command line |
| `panel.py` | 542 | `python -m app --panel`: every example patient (and the outside notes), the table, the summary, the spending guard, what may be recorded |
| `replay.py` | 231 | Saving and loading recorded screens, and the search answers with site status and contacts |
| `prompts/extract_v1.txt` | | The note-reading prompt |
| `recordings/` | | The example patients' recorded screens and ClinicalTrials.gov answers; the Dec 2 recording |
| `../trialsieve/patient.py` | 400 | The patient's age and sex from the note, never anyone else's; what the coordinator enters |
| `../trialsieve/worksheet.py` | 156 | The worksheet: the next step first, then the three groups |
| `../trialsieve/calllog.py` | 187 | The call-log format, the price table, the writer |
| `../trialsieve/cost_report.py` | 285 | `python -m trialsieve cost-report` |
