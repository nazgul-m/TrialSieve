"""The ranking step: pick the trials worth a model call, best fit first.

`EmbeddingRanker` (Nazgul, workstream 1) is the same MiniLM setup as the eval in
`src/embedding_baseline.py`: the same four trial fields, normalized embeddings,
cosine similarity to the pasted note. It beat keyword search on the 75 TREC 2021
dev patients (NDCG@10 0.59 vs 0.24).

Since Dec 4 the app uses `MPNetRanker`: the same code with all-mpnet-base-v2, MiniLM's
110M-parameter sibling trained on the same data, which reads 384 word pieces instead of
256. It led the 21 alternatives tried on the dev patients where we chose (1-20) and it held
on the other 55: on all 75, NDCG@10 0.655 vs 0.620, and 12.0% vs 11.1% of the
expert-eligible trials in the top 20, rules-first. It ranks a screen of 194 trials in about
6 seconds on a Mac's GPU (the default device there) and 15 on an M5 Pro's CPU, against
under 2 for MiniLM (results/2026-12-04/ranking).

The app calls `default_ranker()` once at start, so the model loads before the
first patient, not during it. When sentence-transformers is not installed (it is
optional: pyproject's "ranker" list) or the model cannot load, the app falls back
to `NearestFirst`, which keeps the search order (closest site first), and says so.

Why top_k matters: every trial that survives ranking costs one model call, and
live cancer trials run 10 to 150 rules each (42 on average for the demo patient's
top 15). top_k is the dial for cost and time; the whole candidate list would blow
both.
"""
from __future__ import annotations

import importlib.util
from typing import Protocol

from .search import Candidate


class Ranker(Protocol):
    name: str

    def rank(
        self,
        note: str,
        candidates: list[Candidate],
        top_k: int = 20,
    ) -> list[Candidate]: ...


class NearestFirst:
    """Pass-through ranker: keeps the original search order."""

    name = "nearest-first"

    def __init__(self, reason: str = ""):
        self.reason = reason  # why the app is not using the embedding ranker, if it tried

    def rank(
        self,
        note: str,
        candidates: list[Candidate],
        top_k: int = 20,
    ) -> list[Candidate]:
        return candidates[:top_k]


class EmbeddingRanker:
    """Rank candidate trials by semantic similarity to the patient note."""

    name = "embeddings-minilm"
    MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

    def __init__(self, model=None):
        self._model = model

    @property
    def model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.MODEL_NAME)

        return self._model

    @staticmethod
    def trial_text(candidate: Candidate) -> str:
        trial = candidate.trial
        conditions = trial.conditions or []

        if isinstance(conditions, list):
            conditions = " ".join(conditions)

        return " ".join([
            str(trial.title or ""),
            str(conditions),
            str(trial.summary or ""),
            str(trial.criteria_text or ""),
        ])

    def rank(
        self,
        note: str,
        candidates: list[Candidate],
        top_k: int = 20,
    ) -> list[Candidate]:

        if not candidates or top_k <= 0:
            return []

        trial_embeddings = self.model.encode(
            [self.trial_text(c) for c in candidates],
            batch_size=32,
            normalize_embeddings=True,
            show_progress_bar=False,
        )

        patient_embedding = self.model.encode(
            [note],
            normalize_embeddings=True,
            show_progress_bar=False,
        )[0]

        scores = trial_embeddings @ patient_embedding

        ranked = sorted(
            zip(candidates, scores),
            key=lambda item: (
                -float(item[1]),
                item[0].trial.nct_id,
            ),
        )

        return [candidate for candidate, _ in ranked[:top_k]]


class MPNetRanker(EmbeddingRanker):
    """The app's ranker: `EmbeddingRanker` with all-mpnet-base-v2 (384 word pieces; 438 MB)."""

    name = "embeddings-mpnet"
    MODEL_NAME = "sentence-transformers/all-mpnet-base-v2"
    TAG = "mpnet"  # its evals ranking is data/shared/rankings/trec<year>_mpnet.csv (trec-rank)


def default_ranker() -> Ranker:
    """The app's ranker with its model loaded, or `NearestFirst` with the reason why not."""
    if importlib.util.find_spec("sentence_transformers") is None:
        return NearestFirst("the embedding ranker is not installed")
    ranker = MPNetRanker()
    try:
        ranker.model  # load now: a few seconds once, instead of on the first patient
    except Exception as problem:  # noqa: BLE001 - e.g. offline before the first model download
        return NearestFirst(f"the embedding model did not load: {problem}")
    return ranker
