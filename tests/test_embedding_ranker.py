import pytest

# numpy comes with the optional ranker packages (pyproject: ranker); without
# them these tests skip and the rest of the suite still runs.
np = pytest.importorskip("numpy")

from app.ranker import EmbeddingRanker
from app.search import Candidate
from trialsieve.trial import Trial


class FakeModel:
    def encode(self, texts, **kwargs):
        return np.array([
            [1.0, 0.0] if "lung" in text.lower()
            else [0.0, 1.0]
            for text in texts
        ])


def candidate(nct_id, title, miles=5):
    trial = Trial(
        nct_id=nct_id,
        title=title,
        conditions=[],
    )
    return Candidate(trial, "Hospital", "New York", "NY", miles)


def test_embedding_ranker_orders_by_similarity():
    candidates = [
        candidate("NCT001", "Breast cancer trial"),
        candidate("NCT002", "Lung cancer trial"),
    ]

    ranker = EmbeddingRanker(model=FakeModel())
    ranked = ranker.rank("Patient with lung cancer", candidates)

    assert ranked[0].trial.nct_id == "NCT002"
    assert ranked[1].trial.nct_id == "NCT001"


def test_embedding_ranker_respects_top_k():
    candidates = [
        candidate("NCT001", "Breast cancer trial"),
        candidate("NCT002", "Lung cancer trial"),
    ]

    ranker = EmbeddingRanker(model=FakeModel())
    ranked = ranker.rank("Lung cancer", candidates, top_k=1)

    assert len(ranked) == 1
    assert ranked[0].trial.nct_id == "NCT002"


def test_embedding_ranker_handles_empty_candidates():
    ranker = EmbeddingRanker(model=FakeModel())

    assert ranker.rank("Lung cancer", []) == []


def test_embedding_ranker_handles_zero_top_k():
    ranker = EmbeddingRanker(model=FakeModel())
    candidates = [candidate("NCT001", "Lung cancer trial")]

    assert ranker.rank("Lung cancer", candidates, top_k=0) == []


def test_embedding_ranker_preserves_candidate():
    original = candidate("NCT001", "Lung cancer trial", miles=12)

    ranker = EmbeddingRanker(model=FakeModel())
    ranked = ranker.rank("Lung cancer", [original])

    assert ranked[0] is original
    assert ranked[0].miles == 12


def test_embedding_ranker_breaks_ties_by_trial_id():
    candidates = [
        candidate("NCT002", "Lung cancer trial"),
        candidate("NCT001", "Lung cancer trial"),
    ]

    ranker = EmbeddingRanker(model=FakeModel())
    ranked = ranker.rank("Lung cancer", candidates)

    assert [c.trial.nct_id for c in ranked] == [
        "NCT001", "NCT002"
    ]
