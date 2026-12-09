import pytest

from trialsieve.hard_rules import check_age, check_sex, check_status, parse_ct_age, run_hard_rules
from trialsieve.patient import (Fact, age_text, entered, entered_age, entered_sex, extract_age, extract_sex,
                                read_patient, sex_text)
from trialsieve.schema import Label
from trialsieve.trial import Trial


@pytest.mark.parametrize("note,quote,years", [
    ("Patient is a 45-year-old man with astrocytoma", "45-year-old", 45),
    ("48 M with a h/o HTN", "48 M", 48),
    ("74M hx of CAD s/p CABG", "74M", 74),
    ("A 32 yo woman who presents", "32 yo", 32),
    ("Pt is a 22yo F otherwise healthy with a 5 yr history", "22yo", 22),
    ("70 y/o with COPD on oxygen", "70 y/o", 70),
    ("57-year old farmer was diagnosed", "57-year old", 57),
    ("Fernandez is a 41 year man who plays soccer", "41 year", 41),
])
def test_age_formats(note, quote, years):
    fact = extract_age(note)
    assert fact.quote == quote and int(fact.value[0]) == years
    assert quote in note  # the quote is word for word


def test_infant_ages_in_days_and_months():
    days = extract_age("A 3-day-old Asian female infant presents with jaundice")
    months = extract_age("A 5 months old male brought to clinic")
    assert days.value[0] == pytest.approx(3 / 365.25)
    assert months.value[0] == pytest.approx(5 / 12)


def test_durations_are_not_ages():
    assert extract_age("He has had type 1 diabetes for 11 years. 10 pack-years of smoking.") is None


def test_sex_words_letters_and_pronouns():
    assert extract_sex("A 32 yo woman who presents").value == "FEMALE"
    assert extract_sex("60 yo M with cirrhosis").value == "MALE"
    assert extract_sex("A 12 year old girl came with her mother").value == "FEMALE"
    fact = extract_sex("70 y/o with COPD. She was seen by her PCP.")
    assert fact.value == "FEMALE" and fact.basis == "pronouns" and fact.quote.startswith("She")
    assert extract_sex("70 y/o with COPD, seen in clinic.") is None


def test_parse_ct_age():
    assert parse_ct_age("18 Years") == (18.0, 1.0)
    assert parse_ct_age("6 Months")[0] == pytest.approx(0.5)
    assert parse_ct_age(None) is None and parse_ct_age("N/A") is None


def _age(note, lo=None, hi=None):
    return check_age(Trial("NCT0", min_age=lo, max_age=hi), extract_age(note))


def test_age_boundaries():
    assert _age("A 17 year old boy", lo="18 Years")[1].label == Label.NOT_MET
    assert _age("An 18-year-old man", lo="18 Years")[1].label == Label.MET
    assert _age("A 65-year-old man", hi="65 Years")[1].label == Label.MET  # 65 and a half is still 65
    assert _age("A 66-year-old man", hi="65 Years")[1].label == Label.NOT_MET


def test_age_units_on_the_trial_side():
    # a neonatal trial (up to 28 days) must not take a 5-month-old, and must take a 3-day-old
    assert _age("A 5 months old male", hi="28 Days")[1].label == Label.NOT_MET
    assert _age("A 3-day-old female infant", hi="28 Days")[1].label == Label.MET
    assert _age("A 5 months old male", lo="6 Months")[1].label == Label.NOT_MET


def test_age_unknown_and_not_checked():
    rule, verdict = _age("Patient with asthma", lo="18 Years")
    assert verdict.label == Label.UNKNOWN and verdict.quote is None
    assert _age("A 40-year-old man") is None  # trial has no age limit


def test_sex_rule():
    trial = Trial("NCT0", sex="FEMALE")
    rule, v = check_sex(trial, extract_sex("A 48 year old man with prostate cancer"))
    assert v.label == Label.NOT_MET and v.quote == "man"
    assert check_sex(Trial("NCT0", sex="ALL"), extract_sex("a woman")) is None
    assert check_sex(trial, None)[1].label == Label.UNKNOWN


def test_status_rule_and_runner():
    assert check_status(Trial("NCT0", status="COMPLETED"))[1].label == Label.NOT_MET
    assert check_status(Trial("NCT0", status="RECRUITING"))[1].label == Label.MET
    t = Trial("NCT0", min_age="18 Years", sex="FEMALE", status="COMPLETED")
    ids = [r.id for r, _ in run_hard_rules("A 50-year-old woman", t)]
    assert ids == ["code-age", "code-sex"]  # status is off unless asked
    assert len(run_hard_rules("A 50-year-old woman", t, check_recruiting=True)) == 3


def test_gestational_age_in_weeks_is_not_used_to_exclude():
    # TREC 2021: "33 Weeks or older" on newborn jaundice trials means gestational age
    rule, v = _age("A 3-day-old female infant", lo="33 Weeks")
    assert v.label == Label.UNKNOWN and "gestation" in v.reason
    assert _age("A 3-day-old female infant", hi="2 Weeks")[1].label == Label.MET  # short limits still apply


# ---- whose age and sex (Dec 8: "Accompanied by her husband, a 47-year-old man.") --------------------
@pytest.mark.parametrize("note, age, sex, skipped", [
    ("Accompanied by her husband, a 47-year-old man. 45-year-old woman with breast cancer.", "45", "female",
     ("47-year-old man",)),
    ("45-year-old woman with breast cancer. Her 70-year-old father has hypertension.", "45", "female",
     ("70-year-old",)),
    ("She came with her husband (47-year-old man). The patient is a 45-year-old woman.", "45", "female",
     ("47-year-old man",)),
    ("A 47-year-old man, her husband, brought her in. She is a 45-year-old woman with asthma.", "45", "female",
     ("47-year-old man",)),
    ("A 47-year-old man accompanied her to clinic. She is a 45-year-old woman with asthma.", "45", "female",
     ("47-year-old man",)),
    ("Accompanied by a 47-year-old man. She is a 45-year-old woman with asthma.", "45", "female",
     ("47-year-old man",)),
    ("Family history: mother, a 70-year-old woman with breast cancer. 50-year-old man with lung cancer.",
     "50", "male", ("70-year-old woman",)),
    ("62-year-old woman. She has a male partner and a 20-year-old daughter.", "62", "female",
     ("male", "20-year-old")),
    ("She has a 4-year-old child at home; 30-year-old woman with lupus.", "30", "female", ("4-year-old",)),
])
def test_someone_elses_age_or_sex_is_left_out(note, age, sex, skipped):
    reading = read_patient(note)
    assert (age_text(reading.age), sex_text(reading.sex)) == (age, sex)
    assert reading.skipped == skipped and reading.problems == ()


@pytest.mark.parametrize("note, age", [
    ("A 34-year-old mother of two presents with a breast lump.", "34"),  # the relative is the patient
    ("A 60-year-old grandmother presents with chest pain.", "60"),
    ("Brought in by EMS, a 70-year-old man was found down at home.", "70"),
    ("Seen by her family physician; a 52-year-old woman with diabetes.", "52"),  # not family
    ("A 45-year-old woman with abdominal pain accompanied by nausea.", "45"),  # accompanied by a symptom
    ("A 4-year-old child presents with fever.", "4"),
])
def test_the_patient_is_not_left_out(note, age):
    reading = read_patient(note)
    assert age_text(reading.age) == age and reading.skipped == ()


def test_conflicting_sex_is_left_blank_and_flagged_for_the_coordinator():
    both = read_patient("45-year-old woman with breast cancer. He is a 47-year-old man.")
    assert age_text(both.age) == "45" and both.sex is None
    assert both.problems == ('The note calls the patient both "woman" and "man", so the sex is left blank: '
                             'confirm it.',)
    pronouns = read_patient("70 y/o male with COPD. She reports dyspnea. She uses oxygen at home. Her inhaler "
                            "was changed. Her daughter says he is worse.")
    assert pronouns.sex is None and "mostly" in pronouns.problems[0]
    assert extract_sex("45-year-old woman with breast cancer. He is a 47-year-old man.") is None
    # a sex the code cannot settle never excludes a trial
    assert check_sex(Trial("NCT0", sex="MALE"), both.sex)[1].label == Label.UNKNOWN


def test_what_the_coordinator_enters_replaces_the_notes_reading():
    note = "45-year-old woman with breast cancer. He is a 47-year-old man."
    fixed = entered(read_patient(note), age="52", sex="female")
    assert fixed.age == Fact((52.0, 53.0 - 1e-9), None, basis="coordinator") and fixed.sex.value == "FEMALE"
    assert fixed.problems == ()  # the conflict is settled by the coordinator
    assert entered(read_patient(note), age="").age.value is None  # left blank on purpose: unknown
    assert age_text(entered_age("5 months")) == "5 months" and entered_age(52).value[0] == 52
    with pytest.raises(ValueError):
        entered_age("fifty")
    with pytest.raises(ValueError):
        entered_sex("x")
    rule, v = check_age(Trial("NCT0", min_age="18 Years"), fixed.age)
    assert (v.label, v.quote, v.reason) == (Label.MET, None, "Age 52, entered by the coordinator: within the "
                                                                "trial's age limits.")
    blank = check_age(Trial("NCT0", min_age="18 Years"), entered_age(""))[1]
    assert blank.label == Label.UNKNOWN and blank.reason == "The coordinator left the age blank."
    (r, v), = run_hard_rules(note, Trial("NCT0", sex="FEMALE"), facts=fixed)
    assert v.label == Label.MET and v.reason == "Sex female, entered by the coordinator: the trial takes female patients."
