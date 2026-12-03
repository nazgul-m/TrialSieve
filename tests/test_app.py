"""Tests for workstream 3. No network: every case uses canned data."""
from __future__ import annotations

import json

import pytest

from app.geo import Place, lookup_zip, miles_between
from app.pipeline import zip_from_note
from app.ranker import NearestFirst
from app.search import Candidate, _nearest_site
from trialsieve.trial import Trial


def trial(nct="NCT00000001"):
    return Trial(nct_id=nct, title="A trial", conditions=["Breast Neoplasms"])


def candidate(nct, miles):
    return Candidate(trial(nct), "Site", "Brooklyn", "New York", miles)


# --- distance ---------------------------------------------------------------

def test_miles_between_is_zero_for_the_same_point():
    assert miles_between(40.6669, -73.9828, 40.6669, -73.9828) == pytest.approx(0, abs=1e-9)


def test_miles_between_matches_a_known_distance():
    # Brooklyn 11215 to Columbia's medical centre, about 9 miles.
    assert miles_between(40.6669, -73.9828, 40.8405, -73.9426) == pytest.approx(12.3, abs=1.5)


def test_miles_between_is_symmetric():
    there = miles_between(40.7, -74.0, 41.3, -72.9)
    back = miles_between(41.3, -72.9, 40.7, -74.0)
    assert there == pytest.approx(back)


# --- nearest site -----------------------------------------------------------

def study_with(*points):
    return {"protocolSection": {"contactsLocationsModule": {"locations": [
        {"facility": f"Site {i}", "city": "Somewhere", "state": "New York",
         "geoPoint": {"lat": lat, "lon": lon}}
        for i, (lat, lon) in enumerate(points)]}}}


def test_nearest_site_picks_the_closest_of_several():
    study = study_with((41.3, -72.9), (40.67, -73.98), (42.9, -78.8))
    found = _nearest_site(study, 40.6669, -73.9828)
    assert found is not None
    assert found[0] == "Site 1"
    assert found[3] < 1


def test_nearest_site_is_none_when_no_location_has_coordinates():
    study = {"protocolSection": {"contactsLocationsModule": {"locations": [{"facility": "No point"}]}}}
    assert _nearest_site(study, 40.0, -74.0) is None


def test_nearest_site_is_none_when_there_are_no_locations():
    assert _nearest_site({"protocolSection": {}}, 40.0, -74.0) is None


# --- reading the ZIP out of a note -----------------------------------------

def test_zip_is_read_from_a_note():
    assert zip_from_note("45-year-old woman. Lives in Brooklyn, NY 11215.") == "11215"


def test_zip_plus_four_keeps_only_the_first_five_digits():
    assert zip_from_note("Mailing address 11215-3821") == "11215"


def test_no_zip_in_the_note_gives_none():
    assert zip_from_note("45-year-old woman with ECOG 1 and no address") is None


def test_a_four_digit_number_is_not_a_zip():
    assert zip_from_note("diagnosed 2024, stage 4") is None


# --- ZIP lookup caching -----------------------------------------------------

def test_lookup_zip_reads_the_cache_without_touching_the_network(tmp_path):
    cache = tmp_path / "zip.json"
    cache.write_text(json.dumps({"11215": {"city": "Brooklyn", "state": "NY",
                                           "lat": 40.6669, "lon": -73.9828}}))
    place = lookup_zip("11215", cache_path=cache)
    assert place == Place("11215", "Brooklyn", "NY", 40.6669, -73.9828)
    assert place.label() == "Brooklyn, NY 11215"


def test_a_cached_failure_is_remembered_as_none(tmp_path):
    cache = tmp_path / "zip.json"
    cache.write_text(json.dumps({"00000": None}))
    assert lookup_zip("00000", cache_path=cache) is None


def test_a_zip_that_is_not_five_digits_never_reaches_the_network(tmp_path):
    assert lookup_zip("abc", cache_path=tmp_path / "zip.json") is None
    assert lookup_zip("", cache_path=tmp_path / "zip.json") is None


# --- the ranking slot -------------------------------------------------------

def test_pass_through_ranker_keeps_the_search_order():
    given = [candidate("NCT1", 2), candidate("NCT2", 5), candidate("NCT3", 9)]
    kept = NearestFirst().rank("a note", given, top_k=3)
    assert [c.trial.nct_id for c in kept] == ["NCT1", "NCT2", "NCT3"]


def test_pass_through_ranker_respects_top_k():
    given = [candidate(f"NCT{i}", i) for i in range(10)]
    assert len(NearestFirst().rank("a note", given, top_k=4)) == 4


def test_candidate_describes_where_the_patient_would_go():
    assert candidate("NCT1", 2.4).where() == "Site (Brooklyn, New York) - 2 miles"


# --- which ranker the app uses ---------------------------------------------

def test_app_keeps_distance_order_when_the_ranker_is_not_installed(monkeypatch):
    import app.ranker as ranker

    monkeypatch.setattr(ranker.importlib.util, "find_spec", lambda name: None)
    chosen = ranker.default_ranker()
    assert chosen.name == "nearest-first"
    assert "not installed" in chosen.reason


def test_app_keeps_distance_order_when_the_model_cannot_load(monkeypatch):
    import app.ranker as ranker

    def offline(self):
        raise OSError("no network for the first model download")

    monkeypatch.setattr(ranker.importlib.util, "find_spec", lambda name: object())
    monkeypatch.setattr(ranker.EmbeddingRanker, "model", property(offline))
    chosen = ranker.default_ranker()
    assert chosen.name == "nearest-first"
    assert "did not load" in chosen.reason


# --- code rules before the ranker -------------------------------------------

def test_code_rules_run_before_the_ranker_so_top_k_holds_trials_the_patient_can_be_in(monkeypatch):
    """A men-only trial nearest the patient must not take one of a woman's top_k slots: with the
    ranker first it did, and the trial she could join was never judged (results/2026-12-03/evals)."""
    import app.pipeline as pipeline

    men_only = Trial(nct_id="NCT00000001", title="Men only", conditions=["Breast Neoplasms"],
                     status="RECRUITING", sex="MALE")
    open_to_her = Trial(nct_id="NCT00000002", title="Women", conditions=["Breast Neoplasms"],
                        status="RECRUITING", sex="ALL", min_age="18 Years")
    found = [Candidate(men_only, "Site", "Brooklyn", "New York", 1.0),
             Candidate(open_to_her, "Site", "Brooklyn", "New York", 5.0)]
    monkeypatch.setattr(pipeline, "find_place", lambda text: Place(zip_code="11215", city="Brooklyn", state="NY", lat=40.67, lon=-73.98))
    monkeypatch.setattr(pipeline, "search_near", lambda *a, **k: found)

    result = pipeline.screen("A 45-year-old woman with metastatic breast cancer.", "breast cancer",
                             "11215", top_k=1, ranker=NearestFirst())

    assert [s.nct_id for s in result.screens] == ["NCT00000002"]
    assert result.searched == 2 and result.ruled_out_by_code == 1
    assert "1 of the 2 found were ruled out by age, sex or status" in result.stats_line()


def test_app_ranks_with_mpnet_when_its_model_loads(monkeypatch):
    """Since Dec 4 the app's ranker is MPNet (results/2026-12-04/ranking); the evals score its file."""
    import app.ranker as ranker
    from trialsieve import evaluate

    monkeypatch.setattr(ranker.importlib.util, "find_spec", lambda name: object())
    monkeypatch.setattr(ranker.MPNetRanker, "model", property(lambda self: object()))  # no download
    chosen = ranker.default_ranker()
    assert isinstance(chosen, ranker.MPNetRanker) and chosen.name == "embeddings-mpnet"
    assert evaluate.DEFAULT_RANKING.format(year=2021) == f"data/shared/rankings/trec2021_{chosen.TAG}.csv"
