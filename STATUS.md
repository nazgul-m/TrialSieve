# TrialSieve: week 5 status (Thu Dec 3)

**Done**
- One path works end to end, from a clean checkout. Paste a note: the condition and ZIP code
  are read from it, trials recruiting nearby come from ClinicalTrials.gov, age, sex and status
  rules drop clear mismatches, the MPNet ranker keeps the best 15, and the judge marks every rule met,
  not met or unknown with a quote. Trials come back in three groups with a worksheet and the
  screen's time and cost. A replay of the demo patient is the backup for Demo Day.
- Evals in one command, with 95% intervals: the whole pipeline on the TREC 2021 dev patients,
  a funnel of where eligible trials are lost, rule-level agreement with physicians (TrialGPT's
  1,014 labeled criteria) and a 20-case missing-fact test. The 2022 held-out set runs once; a
  ledger enforces it.
- Every model call is logged with its tokens, cost and time. Packages are pinned, and 150
  offline tests run on GitHub on every push.

**Numbers** (TREC 2021 dev; details in the README)
- Ranking: NDCG@10 0.655 with MPNet (MiniLM 0.620), against 0.378 for the best keyword search
  (target 10% better: met).
- Excluded trials shown as likely eligible: 4.9% on patients 21-75 (target under 5%: met).
- Eligible trials we exclude: 15.6% on patients 21-75 with prompt v3, down from 22.9% with v2
  (target under 10%: not met). On patients 1-20, most of what remains looks like lenient labels.
- About 5 cents and 20 to 35 seconds per patient (targets 40 cents and 2 minutes: met).
- Physicians: 55% agreement on met / not met / unknown, with v2 and v3 alike. Most gaps are
  exclusions the note never mentions, which physicians call not excluded and we leave to
  check. With v3 we rule a patient out where they don't on 0.5% of criteria.

**Next** (freeze Tue Dec 8, held-out run Wed Dec 9)
- Decide how exclusions the note never mentions count. This is also why a short note never
  reaches "likely eligible".
- Unknown when a fact is missing: 15 of 20 deleted facts, target 17.
- Hand labels for the 30 review pairs; the stakeholder calls, one per member by Fri Dec 4, with
  notes in the repo.
- Re-record the demo replay on the frozen version; brief, deck, appendix and video by Thu Dec 10.

**Blocked or at risk**
- Model credit: the prepaid Gemini credit is nearly used up; it needs a top-up before the
  held-out run and Demo Day.
- Ranking is where most eligible trials are lost: only each patient's top 20 are judged, and
  58% of eligible trials rank below 100.
