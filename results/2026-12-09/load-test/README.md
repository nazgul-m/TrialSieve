# Twelve screens at once, live (Dec 9)

On Dec 8 the TA sent 12 screens to the app at once and 31 of 194 model calls failed. Since then
a screen runs as a background job, one click is one screen, the whole server sends at most 8
model calls at a time, and a rate limit waits instead of failing (app/README.md). This run asks
the same of the new code, with real model calls.

## What ran

- The app on this Mac at commit de4fbc8, Gemini 3.5 Flash-Lite with prompt v3, MPNet, top 15,
  within 50 miles, the in-flight cap at its default of 8, and the model cache off
  (`TRIALSIEVE_NO_CACHE=1`), so every call was new and paid.
- 12 screens sent in the same instant, one thread each (`load_test.py`, kept here): the eight
  made-up example patients and four of the five notes written outside the team (the Langerhans
  case was left out: it has 1 trial within 50 miles). Each form carried its own trace, as eight
  coordinators in eight browsers would.
- Dec 9, 3:05 to 3:07 AM ET. Every call is in `model_calls.jsonl`; `summary.json` has each screen.

## What happened

| | Dec 8, the TA | Dec 9, this run |
|---|---|---|
| Screens sent at once | 12 | 12 |
| Screens finished | not stated | 12 of 12 |
| Model calls | 194 | 294 (172 first readings, 122 second looks) |
| Calls that failed | 31 | 0 |
| Calls retried | not stated | 0 |
| Slowest screen | not stated | 88 s |
| Cost | | $0.97, every call new |

Each screen took 42 to 88 seconds (median 85), because the 12 screens share 8 call slots:
each waits its turn instead of tripping the key's rate limit. One screen at a time, as a
coordinator works, the same notes took 5 to 15 seconds each (`../demo-panel`, 13 screens in a
row, every call new).

## What it does not show

- The key is a paid one (prepaid credit), so this run met no rate limit. On a free-tier key,
  rate limits now make the screens wait (up to about 90 seconds per call) rather than fail,
  and the page says the key is on the free tier; that path is tested offline only
  (`tests/test_jobs.py`).
- A cap above 8 would finish 12 at once sooner on a paid key (`TRIALSIEVE_MAX_INFLIGHT`). It
  was not tried live.

## Run it again

```bash
TRIALSIEVE_NO_CACHE=1 TRIALSIEVE_CALL_LOG=/tmp/calls.jsonl .venv/bin/python -m app --port 8765 &
python3 results/2026-12-09/load-test/load_test.py --port 8765 --cases cases.json \
    --log /tmp/calls.jsonl --out summary.json --wait 120
```

`cases.json` is a list of `{id, note, condition, location}`; about 8 cents a screen.
