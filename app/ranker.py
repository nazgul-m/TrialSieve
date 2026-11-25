"""The ranking slot: workstream 1 plugs in here.

Nazgul's embedding ranker beats keyword search by a wide margin on the 75 dev
patients (NDCG@10 0.59 vs 0.24), but it runs as a batch script over TrialGPT's
2021 files and writes CSVs. The app needs a function it can call with one live
patient and the trials we just found.

Until that function exists the app uses `NearestFirst`, which keeps the order
the search returned (closest site first). The app works; it just is not ordered
by how well the trial fits the patient.

To plug the real one in, implement `Ranker` and pass it to `pipeline.screen`:

    class EmbeddingRanker:
        name = "embeddings-minilm"
        def rank(self, note, candidates, top_k=20):
            ...  # return at most top_k candidates, best fit first

`candidates` are `app.search.Candidate` objects, so the trial text is at
`c.trial.title`, `c.trial.conditions`, `c.trial.summary` and
`c.trial.criteria_text` - the same four fields `trial_text()` already joins in
`src/embedding_baseline.py`. Return the Candidate objects, not raw dicts, so the
rest of the pipeline keeps the distance and site information.

Why top_k matters: every trial that survives ranking costs one model call of
about 10 rules. Twenty trials is roughly 9 cents and under two minutes; the
whole candidate list would be neither.
"""
from __future__ import annotations

from typing import Protocol

from .search import Candidate


class Ranker(Protocol):
    name: str

    def rank(self, note: str, candidates: list[Candidate], top_k: int = 20) -> list[Candidate]: ...


class NearestFirst:
    """Pass-through: keeps the search order (closest site first).

    Not a fit ranker. It exists so the app runs end to end before workstream 1
    is callable, and so swapping in the real ranker changes one line.
    """

    name = "nearest-first"

    def rank(self, note: str, candidates: list[Candidate], top_k: int = 20) -> list[Candidate]:
        return candidates[:top_k]
