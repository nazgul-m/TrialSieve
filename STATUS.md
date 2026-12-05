# TrialSieve: week 5 status (Sat Dec 5)

**Done**
- One path works end to end, from a clean checkout. Paste a note or pick one of eight made-up
  patients with full referral notes: the condition and ZIP code or city are read from it, every
  recruiting trial nearby comes from ClinicalTrials.gov (up to 1,000), code rules drop age, sex
  and status mismatches, the MPNet ranker keeps the best 15, and the judge marks every rule met,
  not met or unknown with a quote. Three groups come back, with a worksheet, time and cost.
- `python -m app --panel` screens all eight. On Dec 3: 13 trials likely eligible for 6 of the 8
  patients at the app's 15 judged trials, about 8.5 cents and 19 seconds per patient. A replay
  of all eight, with no network or key, is the Demo Day backup.
- Fixes from that run: a trial with more than 80 rules is judged in parts (one with 147 had
  its answer cut off), exclusion sections that open with other words are found, and "at least
  one of" lists stay one rule.
- Evals in one command, with 95% intervals: the whole pipeline on the TREC 2021 dev patients,
  a funnel of where eligible trials are lost, rule-level agreement with physicians (TrialGPT's
  1,014 labeled criteria) and a 20-case missing-fact test. The 2022 held-out set runs once; a
  ledger enforces it. Batch Mode makes an eval's model calls at half price.
- Every model call is logged with its tokens, cost and time. Packages are pinned, and 199
  offline tests run on GitHub on every push.

**Numbers** (TREC 2021 dev; details in the README)
- Ranking: NDCG@10 0.655 with MPNet (MiniLM 0.620), against 0.378 for the best keyword search
  (target 10% better: met). Still, 52.1% of expert-eligible trials rank below 100.
- The whole pipeline (hard rules first, MPNet's top 20, prompt v3) on all 75 patients, run in
  Batch Mode on Dec 4 for $1.44: 72 of 75 patients see at least one expert-eligible trial as
  likely eligible or needs information.
- Excluded trials shown as likely eligible: 4.6% on all 75 (4.8% on patients 21-75; Dec 3:
  4.9%). Target under 5%: met on the point estimate, but the 95% interval runs to 6.8%.
- Eligible trials we exclude: 20.0% on all 75; 16.2% on patients 21-75 (Dec 3: 15.6% with v3,
  22.9% with v2). Target under 10%: not met. On patients 1-20, 23 of the 35 left on Dec 3 look
  like lenient labels.
- 6.3 cents per TREC patient for 20 trials at list price, half in Batch Mode; live, see above
  (targets 40 cents, 2 minutes: met).
- Physicians: 55% agreement on met / not met / unknown, with v2 and v3 alike. Most gaps are
  exclusions the note never mentions, which physicians call not excluded and we leave to
  check. With v3 we rule a patient out where they don't on 0.5% of criteria.

**Next** (freeze Tue Dec 8, held-out run Wed Dec 9)
- The dev run in Batch Mode is done (Dec 4, above); it runs again only if the judge or the
  ranker changes before the freeze. Then the held-out test once on Wed Dec 9, also in Batch
  Mode, and the replay recorded again.
- Still open: whether an exclusion the note never mentions counts as not excluded; unknown for
  15 of 20 deleted facts (target 17): 3 of the 5 misses are such exclusions, and a fix for the
  other 2 (prompt v4, Dec 4) settles one without a net gain elsewhere, so v3 stays; hand
  labels for the 30 review pairs (none in the repo yet); notes from the stakeholder calls
  (one per member, due Fri Dec 4).
- Brief, deck, appendix and video by Thu Dec 10.

**Blocked or at risk**
- Model credit is prepaid. The Dec 4 runs used $1.71 ($1.44 of it the dev run); the held-out
  run needs about $1.50 more in Batch Mode.
- Ranking loses many eligible trials before the judge: over half rank below 100, and only each
  patient's top 20 is judged in the evals, 15 in the app.
