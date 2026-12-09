"""The ranking step: pick the trials worth a model call, best fit first.

`EmbeddingRanker` (Nazgul, workstream 1) is the same MiniLM setup as the eval in
`src/embedding_baseline.py`: the same four trial fields, normalized embeddings,
cosine similarity to the pasted note. It beat keyword search on the 75 TREC 2021
dev patients (NDCG@10 0.59 vs 0.24).

Since Dec 3 the app uses `MPNetRanker`: the same code with all-mpnet-base-v2, MiniLM's
110M-parameter sibling trained on the same data, which reads 384 word pieces instead of
256. It led the 21 alternatives tried on the dev patients where we chose (1-20) and it held
on the other 55: on all 75, NDCG@10 0.655 vs 0.620, and 12.0% vs 11.1% of the
expert-eligible trials in the top 20, rules-first. It ranks a screen of 194 trials in about
6 seconds on a Mac's GPU (the default device there) and 15 on an M5 Pro's CPU, against
under 2 for MiniLM (results/2026-12-03/ranking).

The app calls `default_ranker()` once at start, so the model loads before the
first patient, not during it. When sentence-transformers is not installed (it is
optional: pyproject's "ranker" list) or the model cannot load, the app falls back
to `NearestFirst`, which keeps the search order (closest site first), and says so.

Why top_k matters: every trial that survives ranking costs one model call, and
live cancer trials run 10 to 150 rules each (42 on average for the demo patient's
top 15). top_k is the dial for cost and time; the whole candidate list would blow
both.

Since the search reads every nearby trial (up to 1,000, not one page of 200), the
app's ranker keeps each trial's embedding on disk (`data/embedding_cache/`, git
ignores it), keyed by NCT ID, the trial's last update on ClinicalTrials.gov and a
hash of the text embedded. A trial is embedded once until it changes; the note is
embedded every time (one short text).
"""
from __future__ import annotations

import hashlib
import importlib.util
import os
import re
import threading
import time
from pathlib import Path
from typing import Protocol

from .search import Candidate

EMBED_CACHE = Path(__file__).resolve().parent.parent / "data" / "embedding_cache"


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

    def __init__(self, model=None, cache_dir: str | Path | None = None):
        self._model = model
        self.cache_dir = Path(cache_dir) if cache_dir else None  # None: embed every trial every time
        self._turn = threading.Lock()  # screens at once rank one at a time: one model, one GPU
        self._local = threading.local()  # `last` is per thread, so each screen reads its own
        self.last = {}  # the last rank(): trials embedded now, trials from the cache, seconds

    @property
    def last(self) -> dict:
        """What this thread's last rank() did: trials embedded now, trials from the cache, seconds."""
        if not hasattr(self._local, "last"):
            self._local.last = {}
        return self._local.last

    @last.setter
    def last(self, value: dict) -> None:
        self._local.last = value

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
        with self._turn:  # the app's screens share this ranker; its model runs one rank at a time
            return self._rank(note, candidates, top_k)

    def new_trials(self, candidates: list[Candidate]) -> int:
        """How many of these trials have no embedding on disk yet, so rank() embeds them first
        (the slow part of a first screen on a laptop CPU)."""
        if self.cache_dir is None:
            return len(candidates)
        return sum(1 for c in candidates if not self.cache_path(c, self.trial_text(c)).exists())

    def _rank(
        self,
        note: str,
        candidates: list[Candidate],
        top_k: int = 20,
    ) -> list[Candidate]:

        if not candidates or top_k <= 0:
            return []

        started = time.perf_counter()
        trial_embeddings = self.trial_vectors(candidates)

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
        self.last["seconds"] = round(time.perf_counter() - started, 3)

        return [candidate for candidate, _ in ranked[:top_k]]

    # ---- trial embeddings, cached on disk -------------------------------------------
    def _encode(self, texts: list[str]):
        return self.model.encode(texts, batch_size=32, normalize_embeddings=True, show_progress_bar=False)

    def cache_path(self, candidate: Candidate, text: str) -> Path:
        """<cache>/<model>/<NCT ID>_<last update>_<hash of the text>.npy"""
        trial = candidate.trial
        updated = re.sub(r"[^0-9A-Za-z-]", "", trial.last_update or "") or "none"
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
        return self.cache_dir / self.MODEL_NAME.replace("/", "--") / f"{trial.nct_id}_{updated}_{digest}.npy"

    def trial_vectors(self, candidates: list[Candidate]):
        """One normalized embedding per candidate, from the cache when it has one."""
        texts = [self.trial_text(c) for c in candidates]
        if self.cache_dir is None:
            self.last = {"embedded": len(texts), "from_cache": 0}
            return self._encode(texts)
        import numpy as np

        paths = [self.cache_path(c, t) for c, t in zip(candidates, texts)]
        vectors: list = [None] * len(paths)
        for i, path in enumerate(paths):
            try:
                vectors[i] = np.load(path, allow_pickle=False)
            except Exception:  # noqa: BLE001 - not cached yet, or a damaged file: embed it again
                pass
        missing = [i for i, v in enumerate(vectors) if v is None]
        if missing:
            for i, vector in zip(missing, self._encode([texts[i] for i in missing])):
                vectors[i] = vector
                self._save(paths[i], vector)
        self.last = {"embedded": len(missing), "from_cache": len(paths) - len(missing)}
        return np.stack(vectors)

    @staticmethod
    def _save(path: Path, vector) -> None:
        import numpy as np

        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_name(f".{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
            with open(tmp, "wb") as f:
                np.save(f, np.asarray(vector, dtype=np.float32), allow_pickle=False)
            os.replace(tmp, path)
        except OSError:
            pass  # a full or read-only disk must not stop a screen


class MPNetRanker(EmbeddingRanker):
    """The app's ranker: `EmbeddingRanker` with all-mpnet-base-v2 (384 word pieces; 438 MB)."""

    name = "embeddings-mpnet"
    MODEL_NAME = "sentence-transformers/all-mpnet-base-v2"
    TAG = "mpnet"  # its evals ranking is data/shared/rankings/trec<year>_mpnet.csv (trec-rank)


def default_ranker() -> Ranker:
    """The app's ranker with its model loaded, or `NearestFirst` with the reason why not."""
    if importlib.util.find_spec("sentence_transformers") is None:
        return NearestFirst("the embedding ranker is not installed")
    ranker = MPNetRanker(cache_dir=EMBED_CACHE)
    try:
        ranker.model  # load now: a few seconds once, instead of on the first patient
    except Exception as problem:  # noqa: BLE001 - e.g. offline before the first model download
        return NearestFirst(f"the embedding model did not load: {problem}")
    return ranker
