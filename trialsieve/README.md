# TrialSieve judging step

Workstream 2 of the plan: split each trial's eligibility text into rules, mark every rule
**met / not met / unknown** with a quote from the patient note, and sort trials into
**likely eligible / needs information / excluded**. Age and sex are checked in plain code.
The model step sits behind an interface: today it runs with a mock (no model calls, no cost);
Gemini Flash-Lite plugs in as one function.

## What is here

| File | What it does |
|---|---|
| `schema.py` | The output format every part shares: `Rule`, `Verdict`, `TrialScreen` (JSON in and out). |
| `criteria.py` | Splits eligibility text into rules, once, no model. Live API format and the TREC files. |
| `patient.py`, `hard_rules.py` | Age and sex from the note (with the exact words), checked against the trial's own age and sex fields. |
| `judge.py`, `prompts/judge_v1.txt` | The judge interface: `MockJudge`, `RecordedJudge` (hand labels or cached answers), `LLMJudge` (prompt + strict JSON parsing; you pass the model call in). |
| `quotes.py` | Checks every quote word for word. A met / not met without a real quote becomes unknown, and the failure is logged first. |
| `screen.py` | The pipeline and the three groups. Code rules first; if they exclude, the model is never called. Unknown never excludes. |
| `metrics.py` | Missed eligible patients, excluded trials shown as likely eligible, the excluding AUROC TrialGPT reports, rule-level agreement with hand labels; 95% intervals by patient bootstrap. |
| `ctgov.py`, `trec.py` | ClinicalTrials.gov lookups by NCT ID (cached), and a small reader for TrialGPT's TREC files (swap for the team loader when it lands). |
| `worksheet.py` | The one-page worksheet a coordinator reads. |

## Run it

Python 3.10 or newer. The code uses only the standard library; tests need pytest.

```bash
python -m venv .venv && .venv/bin/pip install pytest==8.3.4
.venv/bin/python -m pytest -q                                    # 47 tests, no network

python -m trialsieve split NCT02008227                           # live trial -> rules
python -m trialsieve screen --nct NCT02008227 NCT03548207 \
    --note "58-year-old woman with metastatic breast cancer, ECOG 1" --worksheet out.md

python -m trialsieve trec-download --year 2021                   # TrialGPT's TREC 2021 files, ~47 MB
python -m trialsieve split-report                                # splitter stats + hand-check sheet
python -m trialsieve trec-hard-rules                             # code rules vs every judged pair
python -m trialsieve trec-screen --patients trec-20211,trec-202161
python -m trialsieve label-sheet --pairs trec-20211:NCT03370926 ...   # CSV to hand-label rules
```

The first TREC run looks up about 26,000 trials on ClinicalTrials.gov (about 10 minutes,
cached in `data/ctgov_cache`). The downloads and the cache (`data/trec_*`, `data/ctgov_cache`) are ignored by git; `data/shared/` stays in git for files the team shares.

## Plugging in the model

```python
from trialsieve.judge import LLMJudge

def call_gemini(prompt: str) -> str:   # any function that returns the model's text
    ...                                 # e.g. Gemini Flash-Lite on Vertex AI, JSON output mode

judge = LLMJudge(call_gemini, model="gemini-flash-lite")
```

`LLMJudge` builds the prompt (one call per trial, all rules at once), parses the JSON,
turns anything malformed into "unknown" and keeps a trace per call (prompt version, size,
time, parse problems) for the LLMOps logging.

## Results so far (Nov 20, TREC 2021 dev patients, no model)

- Age and sex in code exclude 17.4% of the expert-excluded pairs before any model call, and
  1.20% of the expert-eligible ones; read one by one, 54 of those 67 look like expert-label
  errors and 6 are real misses (0.11%).
- The splitter turns 13,142 trials into 178,714 rules; 18 of 20 hand-checked trials were clean.
- The full pipeline runs on two dev patients (522 trials) with the mock judge: no
  expert-eligible trial excluded.

Details: `results/2026-11-20/RESULTS.md`.

## Known limits

- Inclusion lists of alternatives in the flattened TREC text are grouped by a heuristic
  (stop at a line that starts a new criterion). Indented live-API text does not need it.
- Rules written for one cohort (adult or pediatric, Part A or B) are separate rules; the
  prompt tells the model to call the other cohort's rules not applicable.
- TREC age and sex limits come from ClinicalTrials.gov today, not the April 2021 snapshot
  the experts saw; 31% of those trials were updated since.
- Conditions are not a code rule: matching a diagnosis needs judgment, so it stays with
  retrieval and the model.
