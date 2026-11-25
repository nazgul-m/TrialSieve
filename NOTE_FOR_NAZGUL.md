# Nazgul: where your ranker plugs into the app

Apoorva, 24 Nov. The demo app now runs end to end on live ClinicalTrials.gov
data. There is one slot left for workstream 1, and this note is the whole ask.

## What the app does today

```
pasted note + condition + ZIP
  -> app/search.py      trials recruiting now with a site inside the radius
  -> app/ranker.py      <-- your slot. Right now: keeps the search order.
  -> trialsieve.screen  Jules's hard rules + rule-by-rule judging
  -> app/serve.py       three groups, every rule with its quote, worksheet
```

Try it: `python3 -m app`, then open http://127.0.0.1:8000.

A Brooklyn breast-cancer note finds 60 trials within 25 miles in under a second.
It screens the first 15 of them **in the order the search returned**, which is by
distance. That is not a sensible order, and it is the only thing missing.

## The ask

One class with one method:

```python
class EmbeddingRanker:
    name = "embeddings-minilm"

    def rank(self, note: str, candidates: list[Candidate], top_k: int = 20) -> list[Candidate]:
        ...  # return at most top_k candidates, best fit first
```

Drop it in `app/ranker.py` next to `NearestFirst`, and the app picks it up with
a one-line change in `app/pipeline.py`. Nothing else needs to move.

## What a Candidate is

`app.search.Candidate` wraps one trial plus the nearest site:

| Field | Example |
|---|---|
| `c.trial.nct_id` | `"NCT06312176"` |
| `c.trial.title` | `"A Study of Sacituzumab Tirumotecan..."` |
| `c.trial.conditions` | `["Breast Neoplasms"]` |
| `c.trial.summary` | brief summary text |
| `c.trial.criteria_text` | the full eligibility text |
| `c.miles` | `2.0` |

Those four text fields are exactly the ones `trial_text()` already joins in
`src/embedding_baseline.py`, so the encoding side should be a copy-paste. The
difference is the input: live `Trial` objects in memory, not
`data/raw/trialgpt2/.../trials/*.json` read off disk.

**Please return the `Candidate` objects, not dicts or NCT IDs** — the app needs
`c.miles` and the site name further down to tell the coordinator where to go.

## Two things worth knowing

**Loading the model costs more than ranking with it.** `all-MiniLM-L6-v2` takes
a few seconds to load and milliseconds to encode 60 trials. Load it once when
the class is constructed, not inside `rank()`, or the demo will feel broken.

**`top_k` is the cost dial, not a display limit.** Every trial that survives
ranking becomes one model call of roughly 10 rules. Twenty trials is about 9
cents and under two minutes; sixty is neither. Your ranker is what keeps the
project inside its own cost target, which makes it the opposite of optional.

## Not a criticism of the eval

Your NDCG numbers measure reranking on TREC 2021 and they stand as they are —
that is the right place to measure ranking quality, and the target is already
beaten. This is only about making the same logic callable from a live app.

Any questions, message me. If you would rather I wrote the adapter myself, say
so and I will, but it is your workstream and your model choice.
