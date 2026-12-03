"""Rank each TREC patient's judged candidate trials, best first, using no labels.

The rankers all see the same candidates and the same trial text (TrialGPT 2.0's record
for every candidate, so no trial gets a different kind of text):

- keyword search: BM25 (Okapi; k1 1.5, b 0.75, epsilon 0.25), the scores of
  rank_bm25.BM25Okapi that src/bm25_baseline.py used, in plain Python;
- mpnet: the demo app's own ranker since Dec 3 (app/ranker.py MPNetRanker), so the eval
  scores the ranker the app runs, through the same class;
- embeddings: the app's earlier ranker, MiniLM (EmbeddingRanker), kept for comparison.
  Both embedding rankers need the optional sentence-transformers package.

`python -m trialsieve trec-rank` writes one CSV per year and ranker
(patient_id, trial_id, rank, score) to data/shared/rankings/. The evaluate command
reads those files, so it needs no model and no network for ranking. Nothing here
reads qrels: building the 2022 rankings never touches a test label.
"""
from __future__ import annotations

import csv
import math
import re
from collections import defaultdict
from pathlib import Path

from .trial import Trial

TOKEN_RE = re.compile(r"\b\w+\b")


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(str(text).lower())


def keyword_text(t: Trial) -> str:
    """The fields src/bm25_baseline.py searched: title, summary, conditions, criteria."""
    return " ".join([t.title or "", t.summary or "", " ".join(t.conditions or []), t.criteria_text or ""])


class BM25Okapi:
    """rank_bm25.BM25Okapi, same arithmetic in the same order, so the scores match it.

    Terms in more than half the documents would get a negative IDF; like rank_bm25,
    they get epsilon times the average IDF instead.
    """

    def __init__(self, corpus: list[list[str]], k1: float = 1.5, b: float = 0.75, epsilon: float = 0.25):
        self.k1, self.b, self.epsilon = k1, b, epsilon
        self.corpus_size = len(corpus)
        self.doc_len = [len(d) for d in corpus]
        self.avgdl = sum(self.doc_len) / self.corpus_size
        self.postings: dict[str, list[tuple[int, int]]] = defaultdict(list)  # term -> [(doc, count)]
        for i, doc in enumerate(corpus):
            counts: dict[str, int] = {}
            for w in doc:
                counts[w] = counts.get(w, 0) + 1
            for w, c in counts.items():
                self.postings[w].append((i, c))
        self.idf: dict[str, float] = {}
        idf_sum, negative = 0.0, []
        for w, docs in self.postings.items():
            idf = math.log(self.corpus_size - len(docs) + 0.5) - math.log(len(docs) + 0.5)
            self.idf[w] = idf
            idf_sum += idf
            if idf < 0:
                negative.append(w)
        self.average_idf = idf_sum / len(self.idf) if self.idf else 0.0
        for w in negative:
            self.idf[w] = self.epsilon * self.average_idf

    def get_scores(self, query: list[str]) -> list[float]:
        scores = [0.0] * self.corpus_size
        for q in query:  # repeated query words count each time, as in rank_bm25
            idf = self.idf.get(q) or 0
            for i, f in self.postings.get(q, ()):
                norm = f + self.k1 * (1 - self.b + self.b * self.doc_len[i] / self.avgdl)
                scores[i] += idf * (f * (self.k1 + 1) / norm)
        return scores


def bm25_ranking(note: str, trials: list[Trial]) -> list[tuple[str, float]]:
    """(nct_id, score), best first; ties broken by NCT ID."""
    if not trials:
        return []
    bm25 = BM25Okapi([tokenize(keyword_text(t)) for t in trials])
    scores = bm25.get_scores(tokenize(note))
    return sorted(((t.nct_id, s) for t, s in zip(trials, scores)), key=lambda x: (-x[1], x[0]))


class CachingEncoder:
    """Wraps a SentenceTransformer so each text is embedded once for all patients.

    `prime` embeds every text in one fixed order first, so the numbers do not depend
    on which patients a run covers.
    """

    def __init__(self, model):
        self.model = model
        self.vectors: dict[str, object] = {}

    def prime(self, texts: list[str], **kwargs) -> None:
        todo = list(dict.fromkeys(t for t in texts if t not in self.vectors))
        if todo:
            for t, v in zip(todo, self.model.encode(todo, **kwargs)):
                self.vectors[t] = v

    def encode(self, texts, **kwargs):
        import numpy as np

        self.prime(list(texts), **{k: v for k, v in kwargs.items() if k != "show_progress_bar"},
                   show_progress_bar=False)
        return np.array([self.vectors[t] for t in texts])


def embedding_rankings(notes: dict[str, str], candidates: dict[str, list[str]], trials: dict[str, Trial],
                       model=None, progress: bool = True, ranker_cls=None) -> dict[str, list[tuple[str, float]]]:
    """An app embedding ranker on every patient's candidates: {patient: [(nct_id, score), ...]}.

    `ranker_cls` is the app's class (default EmbeddingRanker, MiniLM; MPNetRanker for the app's
    ranker since Dec 3), so the ranking comes from the app's own rank().
    """
    from app.ranker import EmbeddingRanker
    from app.search import Candidate

    ranker_cls = ranker_cls or EmbeddingRanker
    if model is None:
        from sentence_transformers import SentenceTransformer

        model = SentenceTransformer(ranker_cls.MODEL_NAME)
    encoder = CachingEncoder(model)
    ranker = ranker_cls(model=encoder)
    ids = sorted({n for ns in candidates.values() for n in ns})
    wrap = {n: Candidate(trials[n], "", "", "", 0.0) for n in ids}
    # Same order and settings as src/embedding_baseline.py: trials sorted by ID, then the notes.
    encoder.prime([ranker.trial_text(wrap[n]) for n in ids], batch_size=32, normalize_embeddings=True,
                  show_progress_bar=progress)
    encoder.prime([notes[p] for p in candidates], normalize_embeddings=True, show_progress_bar=False)
    out = {}
    for pid, ncts in candidates.items():
        ranked = ranker.rank(notes[pid], [wrap[n] for n in ncts], top_k=len(ncts))
        note_vec = encoder.vectors[notes[pid]]
        out[pid] = [(c.trial.nct_id, float(encoder.vectors[ranker.trial_text(c)] @ note_vec)) for c in ranked]
    return out


def write_ranking(path: str | Path, ranking: dict[str, list[tuple[str, float]]]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["patient_id", "trial_id", "rank", "score"])
        for pid in ranking:
            for rank, (nct, score) in enumerate(ranking[pid], start=1):
                w.writerow([pid, nct, rank, f"{score:.6f}"])
