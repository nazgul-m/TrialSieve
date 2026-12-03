# TrialSieve: work plan to Demo Day

Draft by Jules, Sun Nov 15. Owners are proposals: swap anything. Feedback by Tue Nov 17, 9 PM ET.

**Demo Day goal (Sat Dec 12):** a coordinator pastes a patient note and within 2 minutes sees nearby recruiting trials in three groups, with the evidence for every rule; we back it with held-out results on 50 patients, including how many eligible patients we miss, and with what three real stakeholders told us.

## Talking to real users: one call each

With coding agents, code is easy; real conversations are the hard part. One call each, by Fri Dec 4:

- **Nazgul:** a coordinator who screens cancer patients (the user), ideally through research contacts.
- **Apoorva:** a second coordinator, ideally at another hospital, so one site doesn't set the design.
- **Jules:** someone in a clinical trials office (the buyer: would they pay, and for what).

Each of us sends at least 5 requests by Fri Nov 20 (Columbia's cancer center, nursing and public health classmates, LinkedIn, our networks), logs them in one shared sheet, and puts notes in the repo within a day. [One guide for all calls](CALL-GUIDE.md): how long a screen takes, what they have in hand, what they do with "unknown", and what would make them trust or pay for a tool.

## Workstreams

I tried to play to our backgrounds: Nazgul's research and data analysis, Apoorva's full-stack and ML work, my LLM and product work (tell me if I got that wrong). We each still label 10 of the 30 pairs and commit our own code.

| # | Workstream | Owner | Done means | First task (by Sat Nov 21) |
|---|---|---|---|---|
| 1 | Data, evals and ranking | Nazgul | One command scores any version on 75 dev patients (TREC 2021) and once on 50 test patients (2022), with 95% intervals. Top 20 per patient; embeddings stay if they beat keywords. 30 labeled pairs. | Load TREC 2021 and 2022 from TrialGPT's ready-made files. Score keyword (BM25) search. |
| 2 | Rule-by-rule judging | Jules | Criteria split into rules once, cached. Each rule met, not met or unknown, with a quote; a quote not found word for word becomes unknown. Three groups; unknown never excludes. | Split 10 trials into rules, check them by hand, judge 2 dev patients. |
| 3 | Demo app, live search, hard filters | Apoorva | Paste a note, get the three groups, quotes and a one-page worksheet, for recruiting trials near the patient. Age, sex, status and distance filters in code drop no expert-eligible trial. | Live ClinicalTrials.gov search near a ZIP code with the four filters. |
| 4 | LLMOps: logging, cost, tests | Apoorva | Every model call logged (trace id, prompt version, tokens, cost, time). Tests on every push. A clean checkout runs, versions pinned. | After Lesson 4, log every model call and add a cost report. |
| 5 | Product story | Jules | The three calls turned into a before-and-after journey, the input decided, and the deck story. | Request message and call guide, end of day Tue Nov 17. |

## Timeline

| Week | Done by the end of the week | Calendar |
|---|---|---|
| Nov 15 to 21 | Plan agreed. 5 requests each by Fri Nov 20. TREC loaded, first keyword score. 10 trials split. | Lesson 4 (LLMOps) Sat Nov 21 |
| Nov 22 to 29 | Calls booked for Nov 30 to Dec 4. First end-to-end run on 10 dev patients and a first full dev score. Model calls logged. 10 pairs labeled. | Jules in France Nov 24 to 29 (async). Thanksgiving. No class Nov 28 |
| Nov 30 to Dec 5 | Three calls done by Fri Dec 4. First repo version by Thu Dec 3 (README, how to run, status). Top two failure types fixed; 30 pairs labeled. | Week 5 checkpoint (by Sat Dec 5). Lesson 5 Sat Dec 5 |
| Dec 6 to 12 | Freeze Tue Dec 8. Held-out test once, Wed Dec 9. Video, brief, deck and appendix done Thu Dec 10, then a dry run. | Lesson 6 Fri Dec 11 (time TBC). Demo Day Sat Dec 12, 11 AM ET |

**Weekly check-in:** Wednesdays, 20 minutes on Zoom, 6 PM ET or a time you prefer: Nov 18, Dec 2 and Dec 9, with written updates on Nov 25 (I'm in France). Each of us covers calls, done, next and blocked; then the eval numbers. Notes go in the repo.

## How we measure the targets

The 75 dev patients until Dec 9, then the 50 test patients once; 95% bootstrap intervals across patients.

- **NDCG@10, 10% above keyword search:** paired on the same patients. Unjudged trials count as not relevant, so we also report judged trials only.
- **Excluded trials shown as likely eligible, under 5%:** share of expert-excluded pairs we put there.
- **Rule verdicts match our labels, 90%:** per rule on the 30 pairs (450 rules in the label sheets), after two of us label the same 5 pairs to measure our own agreement.
- **"Unknown" when the fact is missing, 85%:** labeled unknowns, plus 20 notes with one fact deleted.
- **Quotes word for word (100%), under $0.40 and 2 minutes per patient:** code checks every quote and logs failures before the fallback hides them; cost and time come from the logs.

**Missed patients (new measure).** We follow every expert-eligible pair through the pipeline and count where it is lost: hard filters drop none; ranking keeps a measured share in its top 100; judging marks under 10% excluded; an unknown never excludes. Hard cases aim at misses: negations, time windows, abbreviations, lab units, missing facts.

## How we use the professor's feedback (Nov 15)

- **Real users and the journey:** three calls instead of two, one with the buyer; the demo follows their journey.
- **Evals that catch missed patients:** the new measure above, next to the "wrongly likely eligible" rate.
- **The input is open:** we start with a pasted note (TREC notes are free text). On Dec 2, from the calls and the facts behind most unknowns, we decide whether to add a short form.
- **TrialGPT:** we build on its released TREC files and prompts, and compare on the same 2022 patients using its released retrieval lists, not its headline numbers (an average of three cohorts). Its GPT-4 rule accuracy (87.3%) was close to physicians' (88.7 to 90.0%), so our 90% target is physician level. We add hard filters in code, word-for-word quotes, live trials and measured cost on a cheaper model.

## Top risks

- **A call falls through:** 15 requests for 3 calls, follow-ups after 3 days, and intros from Ciro or Vinod.
- **Judging stalls below target:** fix the top failure type first; move only the failing step to Gemini Flash.
- **The live demo breaks:** cached live results for the demo patient, and the backup video by Thu Dec 10.
