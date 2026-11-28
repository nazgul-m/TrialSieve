import pytest

from trialsieve.hard_rules import check_age, check_sex, check_status, parse_ct_age, run_hard_rules
from trialsieve.patient import extract_age, extract_sex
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
