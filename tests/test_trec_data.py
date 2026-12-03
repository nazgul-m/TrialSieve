"""TREC data guarantees: the held-out 2022 labels never load by accident, and rankings
are built without labels. Fixture data only."""
import pytest

from trialsieve import cli, trec


def test_held_out_labels_do_not_load_by_accident(tmp_path, make_split):
    d = make_split(tmp_path / "t")
    with pytest.raises(trec.HeldOutError):
        trec.load_qrels(d)
    assert len(trec.load_qrels(d, allow_held_out=True)) == 6
    with pytest.raises(SystemExit, match="held-out"):  # an older command on the same folder refuses too
        cli.main(["trec-hard-rules", "--trec-dir", str(d), "--out", str(tmp_path / "hr")])
    assert len(trec.load_qrels(make_split(tmp_path / "dev", prefix="trec-2021"))) == 6


def test_trial_for_falls_back_to_trialgpt2_records(tmp_path, make_split):
    d = make_split(tmp_path / "t")
    records = trec.load_trial_records(d)
    t = trec.trial_for("NCT00000011", {}, {}, records)
    assert t.min_age == "18 Years" and t.criteria_text.startswith("Inclusion")
    with pytest.raises(KeyError):
        trec.trial_for("NCT99999999", {}, {}, records)


def test_rankings_are_built_without_labels(tmp_path, make_split):
    d = make_split(tmp_path / "t", with_qrels=False)  # no qrels file at all
    cli.main(["trec-rank", "--year", "2022", "--ranker", "bm25", "--trec-dir", str(d), "--out-dir", str(tmp_path)])
    ranking = trec.load_ranking(tmp_path / "trec2022_bm25.csv")
    assert set(ranking) == {"trec-2022901", "trec-2022902"} and all(len(v) == 3 for v in ranking.values())


def test_trec_rank_writes_the_apps_mpnet_ranking_without_labels(tmp_path, make_split, monkeypatch):
    """`trec-rank --ranker mpnet` loads the app's model (MPNetRanker) and needs no qrels; evaluate reads it."""
    st = pytest.importorskip("sentence_transformers")
    np = pytest.importorskip("numpy")
    from trialsieve import evaluate

    class Fixed:
        def encode(self, texts, **kwargs):
            return np.array([[len(t) % 7 + 1.0, sum(map(ord, t)) % 11 + 1.0] for t in texts])

    asked = []
    monkeypatch.setattr(st, "SentenceTransformer", lambda name, *a, **k: asked.append(name) or Fixed())
    d = make_split(tmp_path / "t", with_qrels=False)  # no qrels file at all
    cli.main(["trec-rank", "--year", "2022", "--ranker", "mpnet", "--trec-dir", str(d), "--out-dir", str(tmp_path)])
    assert asked == ["sentence-transformers/all-mpnet-base-v2"]
    ranking = trec.load_ranking(tmp_path / "trec2022_mpnet.csv")
    assert set(ranking) == {"trec-2022901", "trec-2022902"} and all(len(v) == 3 for v in ranking.values())
    assert evaluate.DEFAULT_RANKING.format(year=2022).endswith("trec2022_mpnet.csv")
