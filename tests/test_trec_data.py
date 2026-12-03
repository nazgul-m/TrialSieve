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
