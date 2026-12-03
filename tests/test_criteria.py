from trialsieve.criteria import split_criteria, split_sections
from trialsieve.schema import Kind

API_TEXT = """Inclusion Criteria:

* Age \\>= 18 years
* Histologically confirmed breast cancer
* Adequate organ function:

  * ANC \\>= 1500/uL
  * Platelets \\>= 100,000/uL
* Must have one of the following:
  * Stage IIIB
  * Stage IV

Exclusion Criteria:

Subjects meeting any of the following criteria must not be enrolled in the study:

* Pregnant or breastfeeding
* Any of the following cardiac conditions:
  1. Myocardial infarction within 6 months
  2. NYHA class III or IV heart failure
"""


def texts(res):
    return [(r.id, r.context, r.text, r.group) for r in res.rules]


def test_api_format_sections_bullets_and_escapes():
    res = split_criteria(API_TEXT)
    assert res.has_inclusion_heading and res.has_exclusion_heading
    inc = res.inclusion()
    assert inc[0].text == "Age >= 18 years"  # "\>=" unescaped
    assert [r.id for r in inc] == ["inc-1", "inc-2", "inc-3", "inc-4", "inc-5"]
    assert all(r.kind == Kind.EXCLUSION for r in res.exclusion())


def test_header_becomes_context_not_a_rule():
    res = split_criteria(API_TEXT)
    organ = [r for r in res.rules if r.context == "Adequate organ function:"]
    assert [r.text for r in organ] == ["ANC >= 1500/uL", "Platelets >= 100,000/uL"]
    assert not any(r.text == "Adequate organ function:" for r in res.rules)


def test_inclusion_alternatives_stay_one_rule():
    res = split_criteria(API_TEXT)
    alt = [r for r in res.rules if r.group == "any"]
    assert len(alt) == 1 and res.merged_groups == 1
    assert "Stage IIIB" in alt[0].text and "Stage IV" in alt[0].text
    assert not any(r.text == "Stage IV" for r in res.rules)


def test_exclusion_sub_items_split_and_preamble_dropped():
    res = split_criteria(API_TEXT)
    exc = res.exclusion()
    assert [r.text for r in exc] == [
        "Pregnant or breastfeeding",
        "Myocardial infarction within 6 months",
        "NYHA class III or IV heart failure",
    ]
    assert exc[0].context is None  # the "must not be enrolled" preamble is not context
    assert exc[1].context == "Any of the following cardiac conditions:"


def test_exclusion_none_gives_no_rules():
    res = split_criteria("Inclusion Criteria:\n\n* Adults with asthma\n\nExclusion Criteria: None")
    assert len(res.inclusion()) == 1 and res.exclusion() == []


def test_trec_flattened_sections():
    inc = ("inclusion criteria: \n\n Patient is at least 18 years old \n\n Patient is either: \n\n "
           "Symptomatic with carotid stenosis >=50%; OR \n\n Asymptomatic with carotid stenosis >=80% \n\n "
           "Patient must be considered high risk for surgery \n\n Note: Additional inclusion criteria may apply \n\n ")
    exc = ": \n\n Life expectancy of less than one year. \n\n Age: \n\n 18 and over"
    res = split_sections(inc, exc)
    got = texts(res)
    assert got[0] == ("inc-1", None, "Patient is at least 18 years old", None)
    assert got[1][3] == "any" and "Symptomatic" in got[1][2] and "Asymptomatic" in got[1][2]
    assert got[2][2] == "Patient must be considered high risk for surgery"  # not swallowed by "either"
    assert len(res.inclusion()) == 3  # boilerplate note dropped
    assert ("exc-2", "Age:", "18 and over", None) in got


def test_cohort_heading_inside_exclusion_text_switches_kind():
    exc = (": \n\n Smoking within 3 months \n\n inclusion criteria HEALTHY VOLUNTEERS: \n\n "
           "Research volunteers between 18 and 75 years of age")
    res = split_sections("inclusion criteria: \n\n Asthma for at least one year", exc)
    vol = [r for r in res.rules if "volunteers" in r.text]
    assert vol[0].kind == Kind.INCLUSION and vol[0].context == "(HEALTHY VOLUNTEERS)"


def test_nih_double_dash_sub_items():
    text = "Inclusion Criteria:\n\nAdult subjects with:\n--confirmed solid tumors\n--measurable disease"
    res = split_criteria(text)
    assert [(r.context, r.text) for r in res.rules] == [
        ("Adult subjects with:", "confirmed solid tumors"),
        ("Adult subjects with:", "measurable disease"),
    ]


def test_numbered_and_lettered_levels_without_indentation():
    text = "Inclusion Criteria:\n1. Adequate labs:\na. Hemoglobin >= 9 g/dL\nb. Creatinine <= 1.5 mg/dL\n2. ECOG 0-1"
    res = split_criteria(text)
    assert [(r.context, r.text) for r in res.rules] == [
        ("Adequate labs:", "Hemoglobin >= 9 g/dL"),
        ("Adequate labs:", "Creatinine <= 1.5 mg/dL"),
        (None, "ECOG 0-1"),
    ]


def test_wrapped_lines_join_and_no_heading_defaults_to_inclusion():
    res = split_criteria("* Signed informed consent\n  obtained before screening\n* ECOG 0-1")
    assert [r.text for r in res.rules] == ["Signed informed consent obtained before screening", "ECOG 0-1"]
    assert all(r.kind == Kind.INCLUSION for r in res.rules)


def test_empty_text():
    assert split_criteria("").rules == []
    assert split_sections(None, None).rules == []


def test_negated_any_is_not_alternatives():
    text = "Inclusion Criteria:\n\n* Must not have any of the following:\n  * Active infection\n  * Prior chemotherapy"
    res = split_criteria(text)
    assert [r.group for r in res.rules] == [None, None]
    assert res.rules[0].context == "Must not have any of the following:"


# Dec 3 panel, NCT06435429: the exclusion section opens with a sentence, not "Exclusion Criteria:".
SENTENCE_HEADINGS = """Participants are eligible to be included in the study only if all of the following criteria apply:

1. Is 18 years of age or older.
2. Has measurable disease per RECIST version 1.1.

Participants are excluded from the study if any of the following criteria apply:

1. Has clinically confirmed leptomeningeal disease.
2. Has uncontrolled or significant cardiovascular disease.
"""


def test_a_sentence_can_open_the_exclusion_section():
    res = split_criteria(SENTENCE_HEADINGS)
    assert [(r.kind, r.text) for r in res.rules] == [
        (Kind.INCLUSION, "Is 18 years of age or older."),
        (Kind.INCLUSION, "Has measurable disease per RECIST version 1.1."),
        (Kind.EXCLUSION, "Has clinically confirmed leptomeningeal disease."),
        (Kind.EXCLUSION, "Has uncontrolled or significant cardiovascular disease."),
    ]
    assert res.has_exclusion_heading
    # A sentence about one kind of finding, inside an inclusion list, does not switch the section.
    text = ("Patients with HIV and 10-350 CD4+ T cells.\n\n"
            "Patients will be excluded if they have any one of the following hematologic abnormalities:\n\n"
            "Hb less than 10.0 gm per dl, or\n\nPlatelets less than 75,000 per mm(3).\n\n"
            "No history of hepatic cirrhosis.")
    assert {r.kind for r in split_criteria(text).rules} == {Kind.INCLUSION}


def test_headings_in_other_words_switch_the_section_and_name_the_group():
    text = ("Donor Inclusion Criteria:\n\n* Age 18 to 60\n\nDonor Exclusion Criteria:\n\n* HIV infection\n\n"
            "Recipient Inclusion Criteria:\n\n* Acute leukemia\n\nRecipient Exclusion Criteria:\n\n* Active infection\n"
            "* Thrombolysis before inclusion\n")
    got = [(r.kind, r.context, r.text) for r in split_criteria(text).rules]
    assert got == [
        (Kind.INCLUSION, "Donor Inclusion Criteria:", "Age 18 to 60"),  # agrees with the section: as before
        (Kind.EXCLUSION, "(Donor)", "HIV infection"),
        (Kind.INCLUSION, "(Recipient)", "Acute leukemia"),
        (Kind.EXCLUSION, "(Recipient)", "Active infection"),
        (Kind.EXCLUSION, "(Recipient)", "Thrombolysis before inclusion"),  # a rule, not a heading
    ]
    french = split_criteria("Inclusion criteria:\n\n* Adults\n\nNon-inclusion criteria:\n\n* Pregnancy")
    assert [r.kind for r in french.rules] == [Kind.INCLUSION, Kind.EXCLUSION]
    # Under a usual heading, a named heading of the same kind stays a line of context, as before.
    usual = split_criteria("Exclusion Criteria:\n\n* Prior stroke\n\n"
                           "Angiographic exclusion criteria:\n\n* Left main disease")
    assert [(r.kind, r.context) for r in usual.rules] == [
        (Kind.EXCLUSION, None), (Kind.EXCLUSION, "Angiographic exclusion criteria:")]


# Dec 3 panel, NCT05390892 (shortened): "active smoking" is one of three risk features a patient
# needs one of, and ASCVD is defined by one of three diseases; both lists were split into rules.
RISK_FEATURES = """Inclusion Criteria:

* Type 2 diabetes
* Secondary prevention cohort:

  * Age 40 to 80 years
  * Evidence of established atherosclerotic cardiovascular disease (ASCVD), as defined by one or more of the following
  * Coronary heart disease defined by at least one of the following: prior myocardial infarction, or stenosis;
  * Cerebrovascular disease defined by at least one of the following: prior ischemic stroke;
  * Symptomatic peripheral artery disease defined by at least one of the following: an ABI of 0.9 or less.
* Primary prevention cohort:

  * Age 60-80 years and at least 1 additional high-risk feature:
  * Cardiovascular risk factors/high-risk features:
  * Active smoking (combustible tobacco or marijuana)
  * HbA1c of 8% or more measured within 12 months prior to screening. The most recent value available at the time of screening will be used for screening and to determine eligibility.
  * Stage 3a CKD, eGFR 45-59 ml/min/1.73m2 measured within 12 months prior to screening. The most recent value available at screening will be used for screening and to determine eligibility.
* Willingness to be randomly assigned to medication class
"""


def test_alternatives_said_in_other_words_stay_one_rule():
    rules = split_criteria(RISK_FEATURES).rules
    assert [(r.group, r.text[:26]) for r in rules] == [
        (None, "Type 2 diabetes"),
        (None, "Age 40 to 80 years"),
        ("any", "Evidence of established at"),
        ("any", "Age 60-80 years and at lea"),
        (None, "Willingness to be randomly"),
    ]
    assert "(3) Symptomatic peripheral artery disease" in rules[2].text
    assert all(f"({k}) {w}" in rules[3].text for k, w in ((1, "Active smoking"), (2, "HbA1c"), (3, "Stage 3a")))
    template = ("Inclusion Criteria:\n\n* A female participant is eligible to participate if she is not pregnant, not "
                "breastfeeding, and at least one of the following conditions applies:\n\n  * Is not a woman of "
                "childbearing potential (WOCBP)\n  * Is a WOCBP and using a highly effective contraceptive method\n")
    assert [r.group for r in split_criteria(template).rules] == ["any"]


def test_lists_that_need_every_item_or_several_are_not_alternatives():
    for intro in ("Must not have any of the following:",
                  "Patient presenting with at least one thyroid nodule with no signs of malignancy:",
                  "At least 5 of the following symptoms, with at least one of the main symptoms:",
                  "Patients must meet at least 1 of the above inclusion criteria and the following:"):
        text = f"Inclusion Criteria:\n\n* {intro}\n  * Benign cytology on biopsy\n  * Normal serum calcitonin\n"
        assert [r.group for r in split_criteria(text).rules] == [None, None], intro
