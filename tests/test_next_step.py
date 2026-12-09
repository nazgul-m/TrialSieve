"""The TA's Dec 8 feedback, priorities 2 and 3, offline: a clear next step for each trial worth acting
on (the nearest site still recruiting, its contact, "Contact this site"), and the age and sex the code
rules use, read from the patient's own words, shown, and open to the coordinator's correction."""
from __future__ import annotations

import html
import json
import re
import urllib.parse

import pytest

from app import pipeline, replay, serve
from app.examples import by_id
from app.examples import load as load_examples
from app.geo import Place
from app.jobs import screen_key
from app.ranker import NearestFirst
from trialsieve.quotes import enforce_quotes
from trialsieve.schema import Group, Kind, Label, Rule, TrialScreen, Verdict
from trialsieve.trial import Trial

from test_smoke import app_server, field, post, recorded_web  # noqa: F401 - fixtures: the recorded Brooklyn search

BROOKLYN = by_id(load_examples(), "breast-her2-brooklyn").note
VINOD = "Accompanied by her husband, a 47-year-old man."


def with_vinod(where: str) -> str:
    """The Brooklyn note with the TA's sentence at the start, in the middle or at the end."""
    if where == "start":
        return f"{VINOD} {BROOKLYN}"
    if where == "end":
        return f"{BROOKLYN}\n\n{VINOD}"
    paragraphs = BROOKLYN.split("\n\n")
    half = len(paragraphs) // 2
    return "\n\n".join(paragraphs[:half] + [VINOD] + paragraphs[half:])


# ---- age and sex: the patient's, not her husband's ----------------------------------------------
@pytest.mark.parametrize("where", ["start", "middle", "end"])
def test_vinods_sentence_does_not_change_the_patient_anywhere_in_the_note(where, recorded_web):  # noqa: F811
    """Dec 8: with the husband's sentence added, the app read a 47-year-old man and ruled out 73 trials
    instead of 10. Now the reading stays 45, female, and the code rules out what it did without it."""
    note = with_vinod(where)
    assert note.count(VINOD) == 1 and BROOKLYN.replace("\n\n", " ") in note.replace("\n\n", " ").replace(VINOD + " ", "")
    run = lambda text, **entered: pipeline.screen(text, "breast cancer", "11215", top_k=1,  # noqa: E731
                                                  ranker=NearestFirst(), **entered)
    before, after = run(BROOKLYN), run(note)
    assert after.ruled_out_by_code == before.ruled_out_by_code
    assert (after.patient["age"]["text"], after.patient["sex"]["text"]) == ("45", "female")
    assert after.patient["skipped"] == ["47-year-old man"]
    # read as the husband (what the app did on Dec 8), far more trials are ruled out
    husband = run(note, age="47", sex="male")
    assert husband.ruled_out_by_code > 3 * before.ruled_out_by_code


def test_the_coordinator_can_correct_the_age_and_sex_for_the_code_rules():
    trials = [Trial("NCT00000001", "Up to 50", status="RECRUITING", min_age="18 Years", max_age="50 Years"),
              Trial("NCT00000002", "Women", status="RECRUITING", sex="FEMALE"),
              Trial("NCT00000003", "Men", status="RECRUITING", sex="MALE")]
    found = [pipeline.Candidate(t, "Site", "Brooklyn", "NY", 1.0 + i) for i, t in enumerate(trials)]
    import app.pipeline as module

    module_find, module_search = module.find_place, module.search_near
    try:
        module.find_place = lambda text: Place("11215", "Brooklyn", "NY", 40.67, -73.98)
        module.search_near = lambda *a, **k: found
        note = "45-year-old woman with metastatic breast cancer."
        as_read = pipeline.screen(note, "breast cancer", "11215", top_k=3)
        assert as_read.ruled_out_by_code == 1  # the men-only trial
        entered = pipeline.screen(note, "breast cancer", "11215", top_k=3, age="52", sex="male")
        with pytest.raises(ValueError, match="age in years"):
            pipeline.screen(note, "breast cancer", "11215", age="fifty")
    finally:
        module.find_place, module.search_near = module_find, module_search
    assert entered.ruled_out_by_code == 2  # over 50, and not a woman: only the men-only trial is left
    (scr,) = entered.screens
    age = scr.verdict_for("code-age")
    assert scr.nct_id == "NCT00000003" and age is None  # no age limit on that trial
    sex = scr.verdict_for("code-sex")
    assert sex.label == Label.MET and sex.quote is None and sex.reason.startswith("Sex male, entered by the coordinator")
    assert entered.patient["age"] == {"text": "52", "source": "coordinator", "words": ""}
    assert "Age 52, entered by the coordinator; sex male, entered by the coordinator." in entered.patient_line()


def test_a_code_verdict_entered_by_the_coordinator_passes_the_quote_check_without_a_quote():
    from trialsieve.hard_rules import check_age
    from trialsieve.patient import entered_age

    rule, verdict = check_age(Trial("NCT0", min_age="18 Years", max_age="50 Years"), entered_age("52"))
    assert verdict.label == Label.NOT_MET and verdict.quote is None
    assert verdict.reason == "Age 52, entered by the coordinator; the trial takes 18 Years to 50 Years."
    (checked,), failures = enforce_quotes([verdict], "a note that never says 52")
    assert failures == [] and checked.label == Label.NOT_MET and checked.quote_ok is None


# ---- the form: age and sex read from the note, kept when the coordinator changes them ----------------
def test_the_form_fills_age_and_sex_from_the_note_and_keeps_what_the_coordinator_changed():
    page = serve.form({"note": with_vinod("start")})
    assert (field(page, "age"), field(page, "age_read")) == ("45", "45")
    assert '<option value="female" selected>Female</option>' in page
    hint = html.unescape(re.search(r"<span id=patienthint class=hint>(.*?)</span>", page).group(1))
    assert hint.startswith('Read from "45-year-old woman". Left out as someone else\'s: "47-year-old man".')
    changed = serve.form({"note": BROOKLYN, "age": "52", "age_read": "45", "sex": "female", "sex_read": "female"})
    assert (field(changed, "age"), field(changed, "age_read")) == ("52", "45")
    assert "You changed the age" in changed
    assert serve.entered_values({"note": BROOKLYN, "age": "52", "age_read": "45", "sex": "female",
                                 "sex_read": "female"}) == {"age": "52"}
    assert serve.entered_values({"age": "", "age_read": "", "sex": "", "sex_read": ""}) == {}  # never filled


def test_changing_the_age_starts_a_new_screen_not_the_old_one(app_server):  # noqa: F811
    """The jobs' "same inputs" key covers Age and Sex: a coordinator who corrects either gets a new screen."""
    base, _ = app_server
    form = dict(note=BROOKLYN, condition="breast cancer", location="11215", radius="50", top_k="3",
                age="45", age_read="45", sex="female", sex_read="female")
    assert screen_key(form, 50, 3) != screen_key(dict(form, age="52"), 50, 3)
    first = post(base + "/", trace="a" * 16, **form)
    again = post(base + "/", trace="a" * 16, **dict(form, age="52"))  # the same form, the age corrected
    assert "entered by the coordinator" not in html.unescape(first)
    assert "Age 52, entered by the coordinator; sex female, read from the note" in html.unescape(again)


# ---- the next step ---------------------------------------------------------------------------------
SITE = {"facility": "Brooklyn Cancer Center", "city": "Brooklyn", "state": "New York", "zip": "11201",
        "miles": 2.4, "status": "RECRUITING",
        "contacts": [{"name": "Trials Office", "role": "CONTACT", "phone": "718-555-0100", "phone_ext": "",
                      "email": "trials@bcc.org", "central": False}]}


def likely(nct: str, to_check=("No active brain metastases",)) -> TrialScreen:
    rules = [Rule("inc-1", Kind.INCLUSION, "Metastatic breast cancer"), Rule("exc-1", Kind.EXCLUSION, to_check[0])]
    verdicts = [Verdict("inc-1", Label.MET, "metastatic breast cancer", "", "model"),
                Verdict("exc-1", Label.UNKNOWN, None, "", "model")]
    return TrialScreen(nct, f"Trial {nct}", Group.LIKELY_ELIGIBLE, rules, verdicts, [], list(to_check))


def result_with(*screens, sites=None, note=BROOKLYN) -> pipeline.Result:
    from trialsieve.patient import read_patient

    return pipeline.Result(place=Place("11215", "Brooklyn", "NY", 40.67, -73.98), condition="breast cancer",
                           radius_miles=50, searched=40, screens=list(screens), site_details=sites or {},
                           no_open_site=["NCT09999999"], judge_name="model:x", ranker_name="nearest-first",
                           patient=pipeline.patient_facts(note, read_patient(note)))


def test_each_likely_eligible_trial_says_where_whom_and_how_to_contact_the_site():
    scr = likely("NCT00000001")
    page = serve.results(result_with(scr, sites={"NCT00000001": SITE}))
    next_step = page[page.index("<h2>Next step</h2>"):page.index("<h2>Screening worksheet</h2>")]
    text = html.unescape(re.sub(r"<[^>]+>", "", next_step))  # what the coordinator reads
    assert "Nearest recruiting site: Brooklyn Cancer Center, Brooklyn, New York · 2 miles · recruiting" in text
    assert "Contact: Trials Office (contact), 718-555-0100, trials@bcc.org" in text
    href = html.unescape(re.search(r"<a class=cta href='([^']+)'[^>]*>Contact this site</a>", next_step).group(1))
    to, _, query = href.partition("?")
    asked = dict(urllib.parse.parse_qsl(query))
    assert to == "mailto:trials@bcc.org"
    assert asked["subject"] == "Possible referral for NCT00000001 (pre-screened with TrialSieve)"
    # the whole body: the trial, the site and the open rule, nothing about the patient and nothing from the note
    assert asked["body"] == ("I have a patient who may be eligible for Trial NCT00000001 (NCT00000001) at Brooklyn "
                             "Cancer Center. Could we talk about a referral?\r\n\r\nRules we still need to confirm:"
                             "\r\n- No active brain metastases")
    assert "1 trial was dropped: no site within 50 miles is recruiting (NCT09999999)" in re.sub(r"<[^>]+>", "", page)


def test_a_site_with_only_a_phone_gets_a_call_and_one_with_nothing_the_trials_page():
    phone_only = dict(SITE, contacts=[dict(SITE["contacts"][0], email="", phone_ext="4")])
    nothing = dict(SITE, contacts=[{"name": "Dr. A", "role": "PRINCIPAL_INVESTIGATOR", "phone": "",
                                    "phone_ext": "", "email": "", "central": False}])
    central = dict(SITE, contacts=[{"name": "Study desk", "role": "CONTACT", "phone": "", "phone_ext": "",
                                    "email": "desk@sponsor.com", "central": True}])
    page = serve.results(result_with(likely("NCT00000001"), likely("NCT00000002"), likely("NCT00000003"),
                                     sites={"NCT00000001": phone_only, "NCT00000002": nothing,
                                            "NCT00000003": central}))
    ctas = re.findall(r"<a class=cta href='([^']+)'", page)
    assert ctas[0] == "tel:7185550100;ext=4"
    assert ctas[1] == "https://clinicaltrials.gov/study/NCT00000002"
    assert html.unescape(ctas[2]).startswith("mailto:desk@sponsor.com?subject=")
    text = html.unescape(re.sub(r"<[^>]+>", "", page))
    assert "The site lists no contact: this opens the trial's page on ClinicalTrials.gov." in text
    assert "Study desk (contact, the study's central contact)" in text


def test_the_worksheet_starts_with_the_next_step_and_the_age_and_sex_used():
    sheet = result_with(likely("NCT00000001"), sites={"NCT00000001": SITE}).worksheet()
    head, _, rest = sheet.partition("## Next step")
    assert 'Age and sex used by the code rules: Age 45 and sex female, read from the note: "45-year-old woman".' in head
    first = rest.split("## Likely eligible")[0]
    assert "1. NCT00000001: Trial NCT00000001" in first
    assert "Nearest recruiting site: Brooklyn Cancer Center, Brooklyn, New York 11201 (2 miles, recruiting)" in first
    assert "Contact: Trials Office (contact), 718-555-0100, trials@bcc.org" in first
    assert "Next step: email or call the site contact about a referral. Confirm: No active brain metastases." in first


def test_a_result_keeps_the_site_details_the_dropped_trials_and_the_age_and_sex_used():
    result = result_with(likely("NCT00000001"), sites={"NCT00000001": SITE})
    again = pipeline.Result.from_dict(json.loads(json.dumps(result.to_dict())))
    assert (again.site_details, again.no_open_site, again.patient) == (result.site_details, ["NCT09999999"],
                                                                        result.patient)
    assert again.worksheet() == result.worksheet()
    old = result.to_dict()
    for key in ("site_details", "no_open_site", "patient"):
        old.pop(key)
    assert pipeline.Result.from_dict(old).site_details == {}  # a recording from before Dec 9 still loads


def test_search_recordings_keep_each_sites_status_and_contacts():
    contact = {"name": "Trials Office", "role": "CONTACT", "phone": "718-555-0100", "email": "trials@bcc.org"}
    study = {"protocolSection": {"identificationModule": {"nctId": "NCT00000001"}, "contactsLocationsModule": {
        "centralContacts": [contact], "overallOfficials": [{"name": "Dr. B"}],
        "locations": [{"facility": "Near", "status": "RECRUITING", "city": "Brooklyn", "state": "New York",
                       "zip": "11201", "country": "United States", "contacts": [contact],
                       "geoPoint": {"lat": 40.69, "lon": -73.99}},
                      {"facility": "Far", "status": "RECRUITING", "geoPoint": {"lat": 34.0, "lon": -118.0}}]}}}
    kept = replay._trim_study(study, 40.67, -73.98, keep_miles=75)["protocolSection"]["contactsLocationsModule"]
    assert kept["centralContacts"] == [contact] and "overallOfficials" not in kept
    assert [s["facility"] for s in kept["locations"]] == ["Near"]
    assert kept["locations"][0]["status"] == "RECRUITING" and kept["locations"][0]["contacts"] == [contact]
