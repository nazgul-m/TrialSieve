"""Tests for workstream 3. No network: every case uses canned data."""
from __future__ import annotations

import json

import pytest

from app.geo import Place, lookup_zip, miles_between
from app.pipeline import zip_from_note
from app.ranker import NearestFirst
from app.search import Candidate, choose_site, site_contacts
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

def study_with(*points, statuses=None, contacts=None, central=None):
    """A study with one site per point; `statuses` per site (None: the trial lists no site status)."""
    locations = []
    for i, (lat, lon) in enumerate(points):
        loc = {"facility": f"Site {i}", "city": "Somewhere", "state": "New York", "zip": f"1120{i}",
               "geoPoint": {"lat": lat, "lon": lon}}
        if statuses is not None:
            loc["status"] = statuses[i]
        if contacts is not None:
            loc["contacts"] = contacts[i]
        locations.append(loc)
    module = {"locations": locations}
    if central is not None:
        module["centralContacts"] = central
    return {"protocolSection": {"identificationModule": {"nctId": "NCT00000009"}, "contactsLocationsModule": module}}


HERE = (40.6669, -73.9828)  # Brooklyn 11215


def test_the_site_kept_is_the_closest_of_several():
    study = study_with((41.3, -72.9), (40.67, -73.98), (42.9, -78.8))
    found, why = choose_site(study, *HERE, radius_miles=50)
    assert why == "" and found.site == "Site 1" and found.miles < 1
    assert found.status == "" and found.zip_code == "11201"  # no site status listed: kept, marked as such
    assert found.details()["status"] == "" and found.trial.nct_id == "NCT00000009"


def test_no_site_inside_the_radius_or_no_coordinates_is_too_far():
    assert choose_site(study_with((42.9, -78.8)), *HERE, radius_miles=50) == (None, "far")
    no_point = {"protocolSection": {"contactsLocationsModule": {"locations": [{"facility": "No point"}]}}}
    assert choose_site(no_point, *HERE, radius_miles=50) == (None, "far")
    assert choose_site({"protocolSection": {}}, *HERE, radius_miles=50) == (None, "far")


def test_the_nearest_site_that_is_recruiting_is_kept_not_the_nearest_site():
    """Dec 8 (Vinod): the app listed sites that had stopped recruiting; three likely-eligible trials had
    no open site within 50 miles."""
    study = study_with((40.67, -73.98), (40.84, -73.94), (40.9, -73.1),
                       statuses=["COMPLETED", "RECRUITING", "RECRUITING"])
    found, why = choose_site(study, *HERE, radius_miles=50)
    assert why == "" and found.site == "Site 1" and found.status == "RECRUITING" and 10 < found.miles < 15


def test_a_trial_whose_sites_nearby_are_not_recruiting_is_dropped():
    closed = study_with((40.67, -73.98), (40.84, -73.94), statuses=["ACTIVE_NOT_RECRUITING", "WITHDRAWN"])
    assert choose_site(closed, *HERE, radius_miles=50) == (None, "closed")
    # recruiting, but only 200 miles away: nothing open inside the radius either
    far_open = study_with((40.67, -73.98), (42.9, -78.8), statuses=["COMPLETED", "RECRUITING"])
    assert choose_site(far_open, *HERE, radius_miles=50) == (None, "closed")
    # "not yet recruiting" counts only when the search asks for trials opening soon
    soon = study_with((40.67, -73.98), statuses=["NOT_YET_RECRUITING"])
    assert choose_site(soon, *HERE, radius_miles=50)[1] == "closed"
    assert choose_site(soon, *HERE, radius_miles=50,
                       statuses=("RECRUITING", "NOT_YET_RECRUITING"))[0].status == "NOT_YET_RECRUITING"


def test_the_site_contact_comes_first_and_the_central_contact_only_when_the_site_lists_no_way_to_reach_it():
    pi = {"name": "Dr. A", "role": "PRINCIPAL_INVESTIGATOR"}
    office = {"name": "Trials office", "role": "CONTACT", "phone": "212-555-0100", "phoneExt": "12",
              "email": "trials@site.org"}
    central = [{"name": "Study desk", "role": "CONTACT", "phone": "800-555-0199", "email": "desk@sponsor.com"}]
    site = {"contacts": [pi, office]}
    reached = site_contacts(site, {"centralContacts": central})
    assert [c["name"] for c in reached] == ["Trials office", "Dr. A"]  # reachable first; no central contact
    assert reached[0] == {"name": "Trials office", "role": "CONTACT", "phone": "212-555-0100", "phone_ext": "12",
                          "email": "trials@site.org", "central": False}
    only_pi = site_contacts({"contacts": [pi]}, {"centralContacts": central})
    assert [(c["name"], c["central"]) for c in only_pi] == [("Dr. A", False), ("Study desk", True)]
    assert [c["name"] for c in site_contacts({}, {"centralContacts": central})] == ["Study desk"]
    assert site_contacts({}, {}) == []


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


def test_the_search_drops_and_counts_trials_with_no_recruiting_site_nearby(monkeypatch):
    import app.search as search

    def study(nct, statuses):
        found = study_with(*[HERE] * len(statuses), statuses=statuses)
        found["protocolSection"]["identificationModule"]["nctId"] = nct
        return found

    answer = {"studies": [study("NCT00000001", ["RECRUITING"]), study("NCT00000002", ["COMPLETED", "WITHDRAWN"]),
                          study("NCT00000003", [None]), study_with((42.9, -78.8))], "totalCount": 4}
    answer["studies"][2]["protocolSection"]["contactsLocationsModule"]["locations"][0].pop("status")
    monkeypatch.setattr(search, "_get", lambda url, *a, **k: answer)
    found = search.search_near("breast cancer", *HERE, radius_miles=50)
    assert [c.trial.nct_id for c in found] == ["NCT00000001", "NCT00000003"]
    assert found.no_open_site == ["NCT00000002"]  # counted, so the page can say how many
    assert [c.status for c in found] == ["RECRUITING", ""]  # the second lists no site status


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
    """Since Dec 3 the app's ranker is MPNet (results/2026-12-03/ranking); the evals score its file."""
    import app.ranker as ranker
    from trialsieve import evaluate

    monkeypatch.setattr(ranker.importlib.util, "find_spec", lambda name: object())
    monkeypatch.setattr(ranker.MPNetRanker, "model", property(lambda self: object()))  # no download
    chosen = ranker.default_ranker()
    assert isinstance(chosen, ranker.MPNetRanker) and chosen.name == "embeddings-mpnet"
    assert evaluate.DEFAULT_RANKING.format(year=2021) == f"data/shared/rankings/trec2021_{chosen.TAG}.csv"


# --- reading every page of the search ------------------------------------------

def paged_answers(total: int, far_every: int = 0):
    """A fake ClinicalTrials.gov: `total` trials in pages of 200, nearest last; every `far_every`-th is
    200 miles away. Returns (fetch, asked)."""
    asked: list[dict] = []

    def fetch(url: str, *args, **kwargs) -> dict:
        import urllib.parse

        query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
        asked.append(query)
        start = int(query.get("pageToken") or 0)
        rows = []
        for n in range(start, min(start + int(query["pageSize"]), total)):
            far = far_every and n % far_every == 0
            lat = 40.6669 + (3.0 if far else 0.0001 * (total - n))  # within about 10 miles
            rows.append({"protocolSection": {
                "identificationModule": {"nctId": f"NCT{n:08d}"},
                "contactsLocationsModule": {"locations": [{"facility": "Site", "geoPoint": {"lat": lat, "lon": -73.9828}}]}}})
        answer = {"studies": rows}
        if start + int(query["pageSize"]) < total:
            answer["nextPageToken"] = str(start + int(query["pageSize"]))
        if query.get("countTotal") == "true":
            answer["totalCount"] = total
        return answer

    return fetch, asked


def test_the_search_reads_every_page_not_only_the_first_200(monkeypatch):
    """Dec 3: 272 breast cancer trials were recruiting within 50 miles of Brooklyn; one page held 200."""
    import app.search as search

    fetch, asked = paged_answers(450, far_every=10)
    monkeypatch.setattr(search, "_get", fetch)
    found = search.search_near("breast cancer", 40.6669, -73.9828, radius_miles=50)
    assert len(found) == 405  # 45 of the 450 are 200 miles away: dropped in code
    assert (found.total, found.pages, found.capped) == (450, 3, False)
    assert [q.get("pageToken") for q in asked] == [None, "200", "400"]
    assert [q.get("countTotal") for q in asked] == ["true", None, None]  # the total is asked for once
    assert all(q["pageSize"] == "200" and q["filter.overallStatus"] == "RECRUITING" for q in asked)
    assert [c.miles for c in found] == sorted(c.miles for c in found)


def test_the_cap_stops_the_search_and_says_trials_were_left(monkeypatch):
    import app.search as search

    fetch, asked = paged_answers(1500)
    monkeypatch.setattr(search, "_get", fetch)
    found = search.search_near("cancer", 40.6669, -73.9828, radius_miles=50, limit=300)
    assert (len(found), found.total, found.pages, found.capped) == (300, 1500, 2, True)
    assert len(asked) == 2  # no third page once the cap is reached
    found = search.search_near("cancer", 40.6669, -73.9828, radius_miles=50)  # the app's cap, 1,000
    assert (len(found), found.pages, found.capped) == (search.SEARCH_CAP, 5, True)


def test_a_screen_says_how_the_search_went_and_in_which_order_it_judged(monkeypatch):
    import app.pipeline as pipeline
    from app.search import Found

    trials = [Trial(nct_id=f"NCT0000000{i}", title="A trial", status="RECRUITING", sex="ALL") for i in range(1, 4)]
    found = Found([Candidate(t, "Site", "Brooklyn", "NY", float(i)) for i, t in enumerate(trials)],
                  total=1234, pages=5, capped=True)
    monkeypatch.setattr(pipeline, "find_place", lambda text: Place("11215", "Brooklyn", "NY", 40.67, -73.98))
    monkeypatch.setattr(pipeline, "search_near", lambda *a, **k: found)
    result = pipeline.screen("A 45-year-old woman with breast cancer.", "breast cancer", "11215", top_k=2,
                             ranker=NearestFirst())
    assert (result.search_total, result.search_pages, result.search_capped) == (1234, 5, True)
    assert result.ranked == ["NCT00000001", "NCT00000002"] and result.rank_of()["NCT00000002"] == 2
    assert set(result.timings) >= {"search", "rank", "judge"}
    assert "The search stopped at 3 of the 1234 trials it matched." in result.stats_line()
    again = pipeline.Result.from_dict(result.to_dict())
    assert (again.ranked, again.search_total, again.timings) == (result.ranked, 1234, result.timings)


def test_a_contact_name_that_is_really_a_note_is_not_shown_as_a_name():
    """Dec 9: Roche's central contact on ClinicalTrials.gov has a note in its name field."""
    from app.serve import contact_action, contact_html
    from trialsieve.worksheet import contact_name, contact_text

    roche = {"name": "Reference Study ID Number: WO46069 https://forpatients.roche.com/ No attachments to email below.",
             "role": "CONTACT", "phone": "888-662-6728 (U.S. only)", "phone_ext": "",
             "email": "global-roche-genentech-trials@gene.com", "central": True}
    assert contact_name(roche) == "" and contact_name({"name": "Cheng Quah, MD"}) == "Cheng Quah, MD"
    assert "forpatients" not in contact_html([roche]) and "Study contact" in contact_html([roche])
    assert "forpatients" not in contact_text([roche]) and contact_text([roche]).startswith("Study contact")

    class Scr:
        nct_id, title, to_check = "NCT07413939", "RO7771950 versus tucatinib", []

    href, what = contact_action(Scr, {"facility": "Montefiore", "contacts": [roche]})
    assert href.startswith("mailto:global-roche-genentech-trials@gene.com")
    assert what.startswith("Emails global-roche-genentech-trials@gene.com (the study's central contact)")
