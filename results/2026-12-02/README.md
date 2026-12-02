# End to end on the live path (Dec 2)

One made-up patient through the demo app, the path a coordinator uses: the app's example
note (45-year-old woman, HER2-positive metastatic breast cancer, ECOG 1, prior trastuzumab
and pertuzumab, no brain metastases, Brooklyn 11215), condition "breast cancer", within 50
miles. This checks that the pieces connect. It is not an eval: one note, live trials, no
expert labels.

| | Mock judge | Gemini Flash-Lite, prompt v2 |
|---|---|---|
| Recruiting trials found (the search stops at 200) | 200 | 200 |
| Kept by the embedding ranker ("Max trials to screen") | 15 | 10 |
| Likely eligible / needs information / excluded | 0 / 15 / 0 | 0 / 7 / 3 |
| Time for the whole screen | 2.7 s | 14.0 s |
| Model calls, tokens in, tokens out | none | 10, 35,257, 16,683 |
| Cost ($0.30 in, $2.50 out per million tokens) | $0 | $0.052 |
| Quotes not found word for word, turned into unknown | none | 8 |

The same request again took 1.1 s and cost nothing: the answers come from
`data/model_cache/`. The worksheet the app produced is in
`demo_patient_gemini_worksheet.md`.

What it shows:

- **The path works**: live search, Nazgul's ranker (the 10 it kept reach 31 miles; the old
  cap of the 60 closest trials kept only ones within 3 miles), the age, sex and status rules
  in code, the Gemini judge, the quote check, the three groups and the worksheet.
- **Each exclusion cites a rule and a quote.** Two are right: a trial for triple-negative or
  ER-positive HER2-negative cancer, and one for HER2 IHC 0, for a HER2-positive patient. One
  is right for the wrong reason: ShortStop-HER2 (early-stage patients) was excluded because
  the model read "severe, uncontrolled systemic disease" as the patient's metastatic cancer,
  an over-read. Its rule "No stage IV (metastatic) breast cancer" came back met, although the
  model's own reason says it is not met: a flipped negation.
- **Nothing reaches likely eligible.** Live cancer trials have 10 to 150 rules each (42 on
  average for this patient's top 15), and a five-sentence note leaves many open. This
  bears on the decision about adding a short form to the input.
- **Cost per trial is higher than on TREC**, because live criteria are longer: 5.2 cents for
  10 trials here, against about 5 cents for 20 TREC trials. Twenty live trials would be
  about 10 cents, still under the 40-cent target.

Rerun: `python -m app` with sentence-transformers installed and a Gemini key set up, paste
the example note from the text box, condition "breast cancer", 50 miles, 10 trials.

## The earlier results still reproduce (Dec 2, fresh clone)

- Nov 26 code-rules baseline (`trec-screen --judge mock`, 75 patients, top 20): the same
  125/574 excluded trials caught and 5/553 eligible ones dropped, in 12 seconds.
- Nov 28 prompt v2 on patients 1-10 and 11-20: the same numbers to the pair (21/70, 77/95,
  4/95 and 23/60, 73/89, 1/89). All 370 answers came from the model cache, so it cost $0.
  The cache is not in git: on a laptop without it, the same runs cost about $1.
