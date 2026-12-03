# Rule-by-rule judging: fixes and results (Dec 3)

Workstream 2. Every number is on TREC 2021 dev patients, on Nazgul's top 20 trials per
patient (`data/shared/embedding_top20_2021.csv`), scored against the experts' labels.
Patients 1-20 were used to find and fix the failures. Patients 21-75 were run once, after
the code was frozen, to check that the fixes hold. No TREC 2022 patient was used.

## In short

- **Why v2 hides eligible trials** (`failure_analysis.md`, sorted by an AI model): of the 44
  expert-eligible trials v2 excluded on patients 1-20, 24 are lenient TREC labels (the note
  contradicts the rule as written). The other 20 are judge errors: over-reading 8, time
  windows 4, lists of alternatives 3, flipped negation 2, a missing fact 1, a lab substitute 1,
  a wrong trial record 1.
- **Prompt v3** (`--prompt judge_v3`) runs prompt v2 on every rule, then takes a second look,
  with a stricter prompt and only those rules in view, at each verdict that would exclude
  the patient. A trial is excluded only when both readings agree.
- **On patients 21-75, v3 excludes 15.6% of the eligible trials instead of 22.9%** (paired
  difference -7.3 points, 95% interval -10.1 to -5.1). It catches fewer of the trials the
  experts excluded: 70.8% instead of 75.6% (-4.9, from -6.9 to -2.8). Excluded trials shown
  as likely eligible stay at 4.9%. On patients 1-20: -6.2 points (-10.5 to -2.5) for -9.8
  points of excluded trials caught.
- **Physicians agree**: on TrialGPT's 1,014 physician-labeled criteria, v3 rules the patient
  out where physicians do not on 0.5% of criteria, against 1.3% for v2.
- **"Likely eligible": keep the strict rule.** The two looser settings defined on patients
  1-20 break the 5% limit on 21-75 (6.2% and 14.1%). On the 5-sentence demo note no setting
  that stays under the limit puts any trial in "likely eligible": the note leaves 2 to 9
  disease rules open in every trial. The fix for short notes is the input, not the rule.
- **Cost**: v3 adds 0.8 cents and about 2 seconds per patient (5.0 cents for 20 trials).
  Real calls for all of this work: $3.85 of the $4.50 cap.
- **Recommendation**: make v3 the default in the app and the CLI. Missed eligible trials are
  still above the 10% target, mostly because of lenient TREC labels.

## What changed in the code

| Change | Where |
|---|---|
| Prompt v3: prompt v2 on every rule, then one check call per trial on each rule that would exclude the patient and on any verdict that contradicts itself. The check prompt asks for every qualifier of the rule in the note (timing, degree, certainty, counts, the same test), writes its reason before its label and marks rules written in the negative. A rule the check leaves open is flagged "[first reading: not met]" and listed first to check. | `trialsieve/judge.py`, `prompts/judge_v3_check.txt` |
| Clear verdicts only, for every prompt: a met or not met becomes unknown, logged first, when its reason says the opposite, when its quote negates the rule's key word ("non-obstructing stone" for "Obstructing urolithiasis"), or when it would exclude on a hedged quote ("likely", "possible", "presumed"). | `trialsieve/quotes.py` |
| A rule that a first reading said excludes the patient, but that ended up open, keeps the trial out of "likely eligible". | `trialsieve/screen.py` |
| "Likely eligible" settings: `--likely strict` (default), `routine`, `one_open`. | `screen.py`, `cli.py` |
| `TRIALSIEVE_CHECK_MODEL` runs only the check step on another model; `TRIALSIEVE_THINKING` and `TRIALSIEVE_CHECK_THINKING` set the thinking level for models that refuse "minimal". | `judge.py` |

Prompt v2 is unchanged byte for byte (a test pins it), so every cached v2 answer still
applies, and v3's first step on patients 1-20 cost nothing. The regression tests replay the
recorded model answers of real failures (`tests/test_judge_v3.py`, no network).

Tried and dropped, on 120 pairs from patients 1-20: one call with all the stricter rules in
the prompt moved 12 of 43 wrongly excluded eligible pairs out of "excluded", but also 10 of
39 correctly excluded ones, and it often left the quote empty on a decisive answer. A "low"
thinking level for the Flash-Lite check produced no thinking tokens and changed 1 of 21 pairs.

## Results

| Patients | Judge | Eligible trials we exclude (target under 10%) | Excluded trials we catch | Excluded shown as likely eligible (target under 5%) | AUROC |
|---|---|---|---|---|---|
| 1-20 | v2 as of Nov 28 | 44/130 = 33.8% | 150/184 = 81.5% | 5/184 = 2.7% | 0.75 |
| 1-20 | v2 with the Dec 3 checks | 43/130 = 33.1% (25.6 to 40.6) | 150/184 = 81.5% (74.7 to 87.6) | 5/184 = 2.7% (0.0 to 6.9) | 0.75 |
| 1-20 | v3 | 35/130 = 26.9% (20.7 to 34.1) | 132/184 = 71.7% (61.7 to 80.3) | 5/184 = 2.7% (0.0 to 6.9) | 0.75 |
| 21-75 | v2 with the Dec 3 checks | 97/423 = 22.9% (18.0 to 29.0) | 295/390 = 75.6% (68.6 to 82.0) | 19/390 = 4.9% (2.5 to 7.5) | 0.78 |
| 21-75 | v3 | 66/423 = 15.6% (11.8 to 20.3) | 276/390 = 70.8% (62.5 to 78.2) | 19/390 = 4.9% (2.5 to 7.5) | 0.79 |

95% intervals by bootstrap over patients. v2 on 21-75 is v3's first step, so the paired
comparison there cost nothing extra.

| Paired, v3 minus v2 (same pairs) | Eligible trials we exclude | Excluded trials we catch |
|---|---|---|
| Patients 1-20 | -6.2 points (-10.5 to -2.5) | -9.8 points (-16.2 to -3.9) |
| Patients 21-75 | -7.3 points (-10.1 to -5.1) | -4.9 points (-6.9 to -2.8) |

What it means:

- v3 hides fewer eligible trials, and the gain holds on the 55 patients nobody had looked
  at. There the check moved 31 expert-eligible trials and 19 expert-excluded ones out of
  "excluded". Of the trials v2 excluded that the experts labeled, only 1 in 4 is eligible, so
  the check picks out the wrongly excluded ones far better than chance.
- The price is a smaller "excluded" group: about one in twenty expert-excluded trials moves
  to "needs information", with the doubted rule listed first to check.
- On patients 1-20, v3 removed 9 of v2's 44 misses: over-reading 3 of 8, time windows 2 of
  4, flipped negation 1 of 2, the missing fact and the lab substitute, and 1 lenient label (a
  hedged quote). It fixed none of the 3 splitter errors. Some over-reads survive even though
  the check prompt names them ("involvement of the heart" read as compromised function).
- Under 10% looks out of reach on TREC for a judge that follows the trial's text: about half
  of the remaining misses are lenient labels.

Other checks of v3 (same code, commands below):

- Physician labels (TrialGPT's criterion annotations, 53 SIGIR patients): three-label
  agreement 55.5% (v2: 55.4%). Our judge rules the patient out where physicians do not on 5
  of 981 criteria (v2: 13); physicians rule the patient out where we do not on 25 of 33 (v2:
  22). Most disagreements are exclusions the note never mentions: physicians call them not
  excluded, we say unknown, which does not exclude.
- Missing facts (20 dev notes with the quoted sentence deleted): 15 of 20 unknown, as v2. The
  two answers that would wrongly exclude stay "not met": the check read the rest of the
  treatment history as complete.
- The Dec 2 demo note: ShortStop-HER2 is now excluded for the right reason ("No stage IV
  (metastatic) breast cancer": not met, quote "metastatic breast cancer") instead of an
  over-read; the groups stay 0 / 7 / 3; 3 check calls, half a cent.

## "Likely eligible"

Where the expert-eligible trials end with v3 and the strict rule:

| | Patients 1-20 | Patients 21-75 |
|---|---|---|
| Excluded | 26.9% | 15.6% |
| Likely eligible | 23.1% | 25.5% |
| Needs information: an exclusion left in doubt | 8.5% | 6.6% |
| Needs information: only routine chart checks open (labs, consent, pregnancy test) | 4.6% | 3.5% |
| Needs information: one other inclusion rule open | 15.4% | 18.9% |
| Needs information: two other inclusion rules open | 12.3% | 19.6% |
| Needs information: three or more other inclusion rules open | 9.2% | 10.2% |

The strict rule is not what holds most eligible trials back: open disease-specific rules
are. On TREC notes about a quarter of eligible trials reach "likely eligible". On the Dec 2
demo note none of 10 live trials do: they have 10 to 150 rules, and the note leaves 2 to 9
disease rules open in each.

Two looser settings, defined on patients 1-20 before 21-75 was run:

| Setting | Eligible trials shown as likely eligible (1-20 / 21-75) | Excluded trials shown as likely eligible (1-20 / 21-75; target under 5%) | Demo note |
|---|---|---|---|
| strict (default): every inclusion rule met | 23.1% / 25.5% | 2.7% / 4.9% | 0 of 10 |
| routine: the open rules may only be routine chart checks | 27.7% / 29.1% | 3.3% / 6.2% | 0 of 10 |
| one_open: at most one inclusion rule open | 40.8% / 47.5% | 4.9% / 14.1% | 0 of 10 |

Recommendation: keep strict as the default. Both looser settings break the 5% limit on the
patients they were not tuned on. Rules loose enough to move demo trials into "likely
eligible" (for example "at least as many disease rules met as open") put 7% of expert-excluded
TREC trials there, and on the demo they would promote a trial for HER2-low cancer for a
HER2-positive patient. The lever for short notes is the input: a short form for the few
facts most rules ask (stage, receptor status, prior lines of therapy, ECOG, brain metastases,
key labs). Until then, "needs information" is sorted by how few rules are left to check. The
settings stay available (`--likely`) for exploring.

## Cost and time

| Judge | Cost per patient, top 20 (patients 21-75) | Model calls per patient |
|---|---|---|
| v2 | 4.2 cents | 17 |
| v3 | 5.0 cents | 17, plus 8 checks |

A check call reads about 2,100 tokens and writes 130, in about 0.8 seconds. It runs in the
trial's own slot, 4 trials at a time, so by the call times a 20-trial screen takes about 2
seconds longer: about 12 seconds in all, against about 10 with v2. Flash-Lite prices: $0.30
in and $2.50 out per million tokens.

Real calls for this work: $3.85 of the $4.50 cap, 1,997 calls, every one in
`real_calls.jsonl`. v3 on patients 21-75: $2.74 (v2 on those patients is its first step).
Iteration on patients 1-20: $0.49. v3 checks on 1-20: $0.15. The Flash comparison: $0.45,
of which $0.21 was a probe that hit a bug (fixed in commit "Check step on another model").
Physician agreement, missing facts, the demo and three re-checks: $0.03.

## Model choice: Flash-Lite against Flash in the check step

The plan's fallback is "move only the failing step to Gemini Flash". The next model up with a
published price is gemini-3.8-flash: $0.75 in and $3.75 out per million tokens until Dec 31,
2026, then $1.50 and $7.50. It refuses thinking level "minimal"; at its default thinking a
check call took 22 seconds and 1.1 cents, so we ran it at "low". Dev patients 1-10, with the
first step on Flash-Lite in both arms:

| Check step | Eligible trials excluded | Excluded trials caught | Excluded shown as likely | Cost per check call | Seconds per check call |
|---|---|---|---|---|---|
| Flash-Lite (v3) | 18/70 = 25.7% | 64/95 = 67.4% | 4/95 | 0.10 cents | 0.8 |
| Flash, thinking low | 15/70 = 21.4% | 62/95 = 65.3% | 4/95 | 0.23 cents | 4.7 |
| Flash minus Flash-Lite | -4.3 points (-8.5 to 0.0) | -2.1 points (-8.8 to +7.0) | 0 | | |

Promising, not settled on 10 patients: Flash in the check fixed 3 more eligible trials for
about 1.4 cents more per patient. Ten patients with both steps on Flash would cost about $1.20,
which did not fit the cap. The comparisons to run next:

```bash
# Flash in the check step only, patients 11-20 (about $0.27; the v2 step comes from the cache)
TRIALSIEVE_CHECK_MODEL=gemini-3.8-flash TRIALSIEVE_CHECK_THINKING=low python -m trialsieve trec-screen \
    --judge gemini --prompt judge_v3 --ranking data/shared/embedding_top20_2021.csv --top 20 \
    --patients trec-202111,trec-202112,trec-202113,trec-202114,trec-202115,trec-202116,trec-202117,trec-202118,trec-202119,trec-202120 \
    --out results/screen_v3_flashcheck_11-20
# Both steps on Flash, patients 1-10 (about $1.20)
TRIALSIEVE_MODEL=gemini-3.8-flash TRIALSIEVE_THINKING=low python -m trialsieve trec-screen \
    --judge gemini --prompt judge_v3 --ranking data/shared/embedding_top20_2021.csv --top 20 \
    --patients all --max-patients 10 --out results/screen_v3_flash
```

`calllog.PRICES` has gemini-3.8-flash's price ($0.75 in and $3.75 out per million tokens,
half in Batch Mode), so the cost line prices those calls as Flash, not Flash-Lite.

## Commands

```bash
P2175=$(python -c "import json; ids=[json.loads(l)['_id'] for l in open('data/trec_2021/queries.jsonl')]; print(','.join(ids[20:]))")
# v2 and v3 on dev patients 1-20 (first 20 in the query file), then on 21-75
python -m trialsieve trec-screen --judge gemini --prompt judge_v2 --ranking data/shared/embedding_top20_2021.csv \
    --top 20 --patients all --max-patients 20 --out out/v2_01-20
python -m trialsieve trec-screen --judge gemini --prompt judge_v3 --ranking data/shared/embedding_top20_2021.csv \
    --top 20 --patients all --max-patients 20 --out out/v3_01-20
python -m trialsieve trec-screen --judge gemini --prompt judge_v2 --ranking data/shared/embedding_top20_2021.csv \
    --top 20 --patients "$P2175" --out out/v2_21-75
python -m trialsieve trec-screen --judge gemini --prompt judge_v3 --ranking data/shared/embedding_top20_2021.csv \
    --top 20 --patients "$P2175" --out out/v3_21-75
# Another "likely eligible" setting: the same command with --likely routine or --likely one_open
python -m trialsieve trec-screen --judge gemini --prompt judge_v3 --ranking data/shared/embedding_top20_2021.csv \
    --top 20 --patients "$P2175" --likely one_open --out out/v3_21-75_one_open
# Paired comparison: a pairs CSV from each run folder, then B minus A
python results/2026-12-03/judge/paired.py export out/v2_21-75.csv out/v2_21-75
python results/2026-12-03/judge/paired.py export out/v3_21-75.csv out/v3_21-75
python results/2026-12-03/judge/paired.py compare out/v2_21-75.csv out/v3_21-75.csv
# Physician agreement and missing facts with v3
python -m trialsieve agree --source trialgpt --judge gemini --prompt judge_v3 --max-usd 0.05
python -m trialsieve missing-fact --judge gemini --prompt judge_v3 --max-usd 0.02
```

Every answer is in the shared model cache, so these reruns cost nothing on a laptop that has
it. `runs/` holds each run's metrics (with intervals), its pairs CSV and the paired
comparisons named above.
