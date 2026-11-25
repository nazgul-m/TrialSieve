# TrialSieve

AI Engineering Apps, IEOR E4577 section 005 · Week 2 project proposal · November 13, 2026

Team name: ProfitScalers · Team: Jules Lemée, Apoorva Ambulgekar, Nazgul Maksutkhan

## 1. Problem

Before a patient can join a cancer trial, a clinical research coordinator checks the patient's chart against every eligibility rule of every trial that might fit, often 20 or more rules per trial. They do it by hand, one trial at a time, so screening one patient for several trials is slow and eligible patients get missed. Many trials run late or close early because they cannot enroll enough patients.

## 2. User

The users are clinical research coordinators at a hospital cancer center, such as Columbia's. The buyer is the center's clinical trials office: sponsors pay the site for each patient it enrolls, so faster screening and fewer missed patients bring in money and keep trials on schedule. Commercial matching tools exist, but they usually require an integration with the hospital's records system and a contract, and they tend to show a match score rather than the evidence; we think coordinators want the evidence for each rule and a plain "unknown" when the chart is silent. We still need to test that belief, and how long a screen takes today, with at least two coordinators before Week 5.

## 3. MVP

A coordinator pastes a de-identified patient summary: diagnosis, stage, past treatments, key lab values, age and location. TrialSieve finds recruiting trials near the patient on ClinicalTrials.gov, splits each trial's eligibility text into separate rules, and marks each rule met, not met or unknown, quoting the sentence from the summary it relied on. It returns the trials in three groups (likely eligible, needs information, excluded) and a one-page screening worksheet that lists exactly what to check in the chart.

Not in the MVP: reading the hospital's records system, real patient data, a version for patients, contacting trial sites, or deciding who enrolls.

## 4. Data

Real patient records are private health data, so we will use the public TREC Clinical Trials test collections from NIST instead: 125 patient descriptions (75 from 2021 and 50 from 2022), a snapshot of every trial on ClinicalTrials.gov from April 2021, and expert judgments marking trials eligible, excluded or not relevant for each patient. For the live demo we query the public ClinicalTrials.gov API for trials that are recruiting today.

## 5. Models and APIs

- Rules in code: age, sex, recruiting status and distance are hard filters in plain code, because a safety rule should never depend on a model.
- Retrieval: keyword search (BM25) and Vertex AI text embeddings over each trial's conditions and eligibility text, merged with reciprocal rank fusion. We keep the embeddings only if they beat keywords alone on our ranking test.
- Generation: Gemini Flash-Lite on Vertex AI splits each trial's eligibility text into rules once (cached for every later patient) and judges each rule against the patient. We switch a step to Gemini Flash only where the evaluation shows errors.
- Cost: about $0.09 per screened patient against 20 trials on Flash-Lite (about 3,800 input and 1,250 output tokens per trial, at $0.30 and $2.50 per million tokens), and roughly four times that on Flash. We will confirm it from the usage logs.

## 6. Evaluation

A correct screen ranks the trials the experts judged eligible above the rest, never calls a patient eligible for a trial whose exclusion rule clearly applies, quotes only sentences that are really in the summary, and says unknown when the summary is silent. We tune on the 75 patients from 2021 and keep the 50 from 2022 as a held-out test that we run only at the end. We add a hand-labeled set of 30 patient-trial pairs with every rule labeled by the team (about 600 rules), including 20 hard cases such as negations, time windows ("within 6 months") and missing lab values, and we report every number with a 95% confidence interval across patients.

| Measure | Target |
| --- | --- |
| Ranking quality on the held-out 2022 patients (NDCG@10) | 10% above keyword search alone |
| Excluded trials shown as likely eligible | Under 5% |
| Rule verdicts that match our labels | 90% or more |
| "Unknown" given when the summary lacks the fact | 85% or more |
| Evidence quotes found word for word in the summary | 100%, checked by code |
| Cost per screened patient | Under $0.40 |
| Time to screen one patient against 20 trials | Under 2 minutes |

## 7. Risks

| Risk | Fallback |
| --- | --- |
| The model marks a rule met without real evidence | Every verdict must quote the summary; code rejects any quote it cannot find word for word and turns that verdict into unknown |
| Eligibility text is long and nested ("unless" clauses, sub-lists) | Parse each trial once, check 50 parsed trials by hand, and judge the whole text at once when parsing fails |
| A coordinator trusts a wrong "likely eligible" | Label every result a draft, list what to verify in the chart, and keep the tool for staff only, never patients |
| We cannot reach coordinators before Week 5 | Ask the clinical trials office at Columbia's cancer center; fall back to classmates in public health or nursing, and to the expert labels |
