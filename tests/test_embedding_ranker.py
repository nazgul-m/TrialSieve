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


# --- the app's ranker since Dec 4: MPNet through the same code ----------------------------

def test_the_app_ranks_with_mpnet_through_the_embedding_rankers_code():
    """MPNet beat MiniLM on the dev patients (results/2026-12-04/ranking); only the model differs."""
    from app.ranker import MPNetRanker

    assert issubclass(MPNetRanker, EmbeddingRanker)
    assert MPNetRanker.MODEL_NAME == "sentence-transformers/all-mpnet-base-v2"
    assert MPNetRanker.name == "embeddings-mpnet"
    found = [candidate("NCT001", "Breast cancer trial"), candidate("NCT002", "Lung cancer trial")]
    ranked = MPNetRanker(model=FakeModel()).rank("Patient with lung cancer", found)
    assert [c.trial.nct_id for c in ranked] == ["NCT002", "NCT001"]


class TextHashModel:
    """A different, fixed vector for every text, so trials get distinct scores."""

    def encode(self, texts, **kwargs):
        rows = []
        for text in texts:
            v = np.array([sum(ord(ch) * (i + 1) for ch in text) % 97 + 1.0 for i in range(4)])
            rows.append(v / np.linalg.norm(v) if kwargs.get("normalize_embeddings") else v)
        return np.array(rows)


def test_the_evals_mpnet_ranking_is_the_apps_order(tmp_path, make_split):
    """trec-rank's mpnet file comes from the app's own rank(), so evaluate scores what the app runs."""
    from app.ranker import MPNetRanker
    from trialsieve import rankers, trec

    d = make_split(tmp_path / "t", with_qrels=False)  # no labels needed, as for the 2022 rankings
    notes, cands, records = trec.load_queries(d), trec.load_candidates(d), trec.load_trial_records(d)
    got = rankers.embedding_rankings(notes, cands, records, model=TextHashModel(), progress=False,
                                     ranker_cls=MPNetRanker)
    for pid, ncts in cands.items():
        app = MPNetRanker(model=TextHashModel()).rank(
            notes[pid], [Candidate(records[n], "", "", "", 0.0) for n in ncts], top_k=len(ncts))
        assert [n for n, _ in got[pid]] == [c.trial.nct_id for c in app]
