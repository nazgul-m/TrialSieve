"""Offline unit and regression tests for retrieval experiments."""

import csv
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/2026-12-07/retrieval"


def read_rows(filename):
    with (OUT / filename).open(newline="") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module")
def benchmark():
    return read_rows("benchmark_pairs.csv")


@pytest.fixture(scope="module")
def ranking():
    return read_rows("mpnet_rules_first.csv")


def test_benchmark_size(benchmark):
    assert len(benchmark) == 35832
    assert len({r["patient_id"] for r in benchmark}) == 75


def test_benchmark_unique_pairs(benchmark):
    pairs = {
        (r["patient_id"], r["trial_id"])
        for r in benchmark
    }
    assert len(pairs) == len(benchmark)


def test_benchmark_labels(benchmark):
    assert {int(r["label"]) for r in benchmark} == {0, 1, 2}


def test_eligible_label_consistency(benchmark):
    for r in benchmark:
        assert (r["eligible"] == "True") == (int(r["label"]) == 2)


def test_eligible_count(benchmark):
    assert sum(int(r["label"]) == 2 for r in benchmark) == 5570


def test_hard_filter_count(ranking):
    assert len(ranking) == 30683
    assert sum(int(r["label"]) == 2 for r in ranking) == 5504


def test_hard_filter_integrity(benchmark, ranking):
    expected = {
        (r["patient_id"], r["trial_id"])
        for r in benchmark
        if r["hard_filter_pass"] == "True"
    }
    actual = {
        (r["patient_id"], r["trial_id"])
        for r in ranking
    }
    assert expected == actual
    assert len(actual) == len(ranking)


def test_filtered_ranks_are_contiguous(ranking):
    groups = {}

    for r in ranking:
        groups.setdefault(r["patient_id"], []).append(
            int(r["filtered_rank"])
        )

    for ranks in groups.values():
        assert sorted(ranks) == list(range(1, len(ranks) + 1))


@pytest.mark.parametrize(
    "k,expected",
    [(15, 508), (20, 671), (50, 1501), (100, 2603)]
)
def test_fixed_depth_regression(ranking, k, expected):
    count = sum(
        int(r["label"]) == 2
        and int(r["filtered_rank"]) <= k
        for r in ranking
    )
    assert count == expected


def test_recall_is_monotonic(ranking):
    counts = [
        sum(
            int(r["label"]) == 2
            and int(r["filtered_rank"]) <= k
            for r in ranking
        )
        for k in [5, 10, 15, 20, 30, 50, 100, 200]
    ]
    assert counts == sorted(counts)


@pytest.fixture(scope="module")
def algorithms():
    pytest.importorskip("numpy")
    pytest.importorskip("pandas")

    sys.path.insert(0, str(OUT))

    from compare_multi_query import (
        rank_indices, reciprocal_rank, ndcg
    )
    from multi_query import split_note

    return rank_indices, reciprocal_rank, ndcg, split_note


def test_rank_tie_breaking(algorithms):
    import numpy as np

    rank_indices = algorithms[0]

    scores = np.array([0.5, 0.9, 0.9])
    ids = np.array(["NCT003", "NCT002", "NCT001"])

    assert rank_indices(scores, ids).tolist() == [2, 1, 0]


def test_reciprocal_rank(algorithms):
    import numpy as np

    reciprocal_rank = algorithms[1]

    scores = np.array([0.2, 0.9, 0.5])
    ids = np.array(["A", "B", "C"])

    result = reciprocal_rank(scores, ids)

    assert result == pytest.approx(
        [1 / 63, 1 / 61, 1 / 62]
    )


def test_ndcg_perfect_ranking(algorithms):
    ndcg = algorithms[2]

    assert ndcg([2, 1, 0], [2, 1, 0]) == pytest.approx(1.0)


def test_ndcg_imperfect_ranking(algorithms):
    ndcg = algorithms[2]

    assert 0 < ndcg([0, 1, 2], [2, 1, 0]) < 1


def test_ndcg_no_relevant_trials(algorithms):
    ndcg = algorithms[2]

    assert ndcg([0, 0], [0, 0]) == 0.0


def test_short_note_single_chunk(algorithms):
    split_note = algorithms[3]

    assert split_note("Patient with lung cancer") == [
        "Patient with lung cancer"
    ]


def test_chunk_overlap(algorithms):
    split_note = algorithms[3]

    words = [f"word{i}" for i in range(100)]
    chunks = split_note(" ".join(words))

    assert len(chunks) == 2
    assert chunks[0].split() == words[:60]
    assert chunks[1].split() == words[40:100]


def test_empty_note_rejected(algorithms):
    split_note = algorithms[3]

    with pytest.raises(ValueError):
        split_note("   ")
