
from __future__ import annotations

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
