# TrialSieve demo app (workstream 3)

The screen a coordinator uses: paste a de-identified patient summary, get trials
recruiting near that patient in three groups, with the quote behind every rule.

## Run it

```bash
python3 -m app
```

Open http://127.0.0.1:8000. No install, no dependencies, Python 3.10 or newer.
`trialsieve` has no dependencies either, so a clean checkout runs as-is.

## What it does

```
pasted note + condition + ZIP
  -> geo.py       ZIP to coordinates (Zippopotam.us, cached to data/zip_cache.json)
  -> search.py    ClinicalTrials.gov v2: condition + RECRUITING + radius,
                  then distance to every listed site measured in code
  -> ranker.py    workstream 1's slot; today keeps the search order
  -> trialsieve   Jules's hard rules, rule splitting, judging, quote checking
  -> serve.py     three groups, evidence per rule, downloadable worksheet
```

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

- **The judge needs a Gemini key on each laptop** (`python3 -m trialsieve set-key`, see
  `trialsieve/README.md`). Without one the app falls back to the mock judge, every rule
  comes back `unknown` and nothing reaches "likely eligible"; the page says which judge ran.
- **Ranking is a pass-through** until workstream 1 is callable. See
  [NOTE_FOR_NAZGUL.md](../NOTE_FOR_NAZGUL.md).
- **Cost and token logging is not built** (workstream 4). The app times the run
  and counts model calls; the per-call log of tokens, cost and prompt version
  wraps the judge's client and is still to come.
- **The condition is typed, not extracted** from the note. Deciding whether to
  add a short structured form is a team decision due 2 Dec.

## Layout

| File | Lines | What |
|---|---|---|
| `geo.py` | 85 | ZIP lookup with cache, haversine distance |
| `search.py` | 100 | Live search, nearest site, distance filter |
| `ranker.py` | 55 | The `Ranker` protocol and the pass-through |
| `pipeline.py` | 105 | One screen end to end, with timing |
| `serve.py` | 265 | The web page |
