"""Rules in plain code: age and sex against the trial's structured fields.

A safety rule should never depend on a model (proposal, section 5). These
checks read the trial's own fields on ClinicalTrials.gov (minimum age,
maximum age, sex), not its free text, and return the same Verdict objects as
the model, with a quote from the note. The patient's age and sex come from
`patient.read_patient`, which skips anyone else's ("her husband, a 47-year-old man"); an
age or sex the coordinator entered replaces the note's, with no quote.

Recruiting status is here too but off by default: the TREC trials come from
an April 2021 snapshot, so their status today says nothing about the labels.
"""
from __future__ import annotations

import re

from .patient import Fact, Reading, age_text, read_patient, sex_text
from .schema import Kind, Label, Rule, Verdict
from .trial import Trial

AGE_RULE_ID = "code-age"
SEX_RULE_ID = "code-sex"
STATUS_RULE_ID = "code-status"
OPEN_STATUSES = {"RECRUITING", "NOT_YET_RECRUITING", "ENROLLING_BY_INVITATION"}

_CT_AGE_RE = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*(year|month|week|day|hour|minute)s?\s*$", re.I)
_PER_YEAR = {"year": 1.0, "month": 12.0, "week": 52.1775, "day": 365.25, "hour": 8766.0, "minute": 525960.0}


def parse_ct_age(value: str | None) -> tuple[float, float] | None:
    """ClinicalTrials.gov age ("18 Years", "6 Months") as (years, one unit in years).

    None means no limit. The unit matters for the upper limit: "65 Years"
    still takes a patient who is 65 and a half; "28 Days" does not take a
    six-week-old.
    """
    if not value:
        return None
    m = _CT_AGE_RE.match(value)
    if not m:
        return None
    unit = 1.0 / _PER_YEAR[m.group(2).lower()]
    return float(m.group(1)) * unit, unit


def _looks_gestational(value: str | None) -> bool:
    """An age field of 20 weeks or more is almost always gestational age."""
    m = _CT_AGE_RE.match(value or "")
    return bool(m) and m.group(2).lower() == "week" and float(m.group(1)) >= 20


def _age_text(trial: Trial) -> str:
    lo, hi = trial.min_age, trial.max_age
    if lo and hi:
        return f"Age {lo} to {hi} (trial's age limits)"
    if lo:
        return f"Age {lo} or older (trial's age limit)"
    return f"Age up to {hi} (trial's age limit)"


def _who(age: Fact) -> str:
    """How a reason names the patient's age: "Patient is 45-year-old", or "Age 52, entered by the coordinator"."""
    if age.basis == "coordinator":
        return f"Age {age_text(age)}, entered by the coordinator"
    return f"Patient is {age.quote}"


def check_age(trial: Trial, age: Fact | None) -> tuple[Rule, Verdict] | None:
    lo_p, hi_p = parse_ct_age(trial.min_age), parse_ct_age(trial.max_age)
    if lo_p is None and hi_p is None:
        return None  # no age limit: nothing to check
    lo = lo_p[0] if lo_p else None
    hi = hi_p[0] + hi_p[1] if hi_p else None  # first age that is too old
    rule = Rule(AGE_RULE_ID, Kind.INCLUSION, _age_text(trial), source="code")
    if _looks_gestational(trial.min_age) or _looks_gestational(trial.max_age):
        # e.g. "33 Weeks or older" on a jaundice trial: that is gestational age at birth,
        # not the baby's age today. Found on TREC 2021 (8 expert-eligible pairs dropped).
        reason = "The trial's age limit is in weeks of gestation, not age today; check by hand."
        return rule, Verdict(AGE_RULE_ID, Label.UNKNOWN, age.quote if age else None, reason, "code")
    if age is None or age.value is None:
        reason = ("The coordinator left the age blank." if age is not None and age.basis == "coordinator"
                  else "The note does not state the patient's age.")
        return rule, Verdict(AGE_RULE_ID, Label.UNKNOWN, None, reason, "code")
    a_lo, a_hi = age.value  # type: ignore[misc]
    if (lo is not None and a_hi < lo) or (hi is not None and a_lo >= hi):
        reason = f"{_who(age)}; the trial takes {trial.min_age or 'any age'} to {trial.max_age or 'no upper limit'}."
        return rule, Verdict(AGE_RULE_ID, Label.NOT_MET, age.quote, reason, "code")
    if (lo is None or a_lo >= lo) and (hi is None or a_hi < hi):
        reason = ("Within the trial's age limits." if age.basis != "coordinator"
                  else f"{_who(age)}: within the trial's age limits.")
        return rule, Verdict(AGE_RULE_ID, Label.MET, age.quote, reason, "code")
    reason = ("The stated age straddles the trial's age limit." if age.basis != "coordinator"
              else f"{_who(age)}: it straddles the trial's age limit.")
    return rule, Verdict(AGE_RULE_ID, Label.UNKNOWN, age.quote, reason, "code")


def check_sex(trial: Trial, sex: Fact | None) -> tuple[Rule, Verdict] | None:
    wanted = (trial.sex or "ALL").upper()
    if wanted not in ("FEMALE", "MALE"):
        return None  # open to all: nothing to check
    rule = Rule(SEX_RULE_ID, Kind.INCLUSION, f"Sex: {wanted.lower()} only (trial's field)", source="code")
    if sex is None or sex.value is None:
        reason = ("The coordinator left the sex blank." if sex is not None and sex.basis == "coordinator"
                  else "The note does not state the patient's sex.")
        return rule, Verdict(SEX_RULE_ID, Label.UNKNOWN, None, reason, "code")
    who = f"Sex {sex_text(sex)}, entered by the coordinator" if sex.basis == "coordinator" else ""
    if sex.value == wanted:
        reason = f"{who}: the trial takes {wanted.lower()} patients." if who else f"Patient is {wanted.lower()}."
        return rule, Verdict(SEX_RULE_ID, Label.MET, sex.quote, reason, "code")
    reason = f"{who}; the trial takes {wanted.lower()} patients only." if who else \
        f"The trial takes {wanted.lower()} patients only."
    return rule, Verdict(SEX_RULE_ID, Label.NOT_MET, sex.quote, reason, "code")


def check_status(trial: Trial) -> tuple[Rule, Verdict] | None:
    rule = Rule(STATUS_RULE_ID, Kind.INCLUSION, "Trial is open to enrollment", source="code")
    if not trial.status:
        return rule, Verdict(STATUS_RULE_ID, Label.UNKNOWN, None, "Status not known.", "code")
    label = Label.MET if trial.status.upper() in OPEN_STATUSES else Label.NOT_MET
    return rule, Verdict(STATUS_RULE_ID, label, None, f"Status on ClinicalTrials.gov: {trial.status}.", "code")


def run_hard_rules(note: str, trial: Trial, check_recruiting: bool = False,
                   facts: Reading | None = None) -> list[tuple[Rule, Verdict]]:
    """The code rules for one trial. `facts`: the patient's age and sex to use (the note's
    reading, perhaps with what the coordinator entered); None reads them from the note."""
    facts = facts if facts is not None else read_patient(note)
    out = []
    for item in (check_age(trial, facts.age), check_sex(trial, facts.sex)):
        if item:
            out.append(item)
    if check_recruiting:
        item = check_status(trial)
        if item:
            out.append(item)
    return out
