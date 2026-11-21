"""One clinical trial, with only the fields screening needs."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Trial:
    nct_id: str
    title: str = ""
    conditions: list[str] = field(default_factory=list)
    status: str | None = None  # e.g. "RECRUITING"
    min_age: str | None = None  # as ClinicalTrials.gov gives it, e.g. "18 Years"
    max_age: str | None = None
    sex: str | None = None  # "ALL", "FEMALE" or "MALE"
    criteria_text: str | None = None  # full eligibility text (live API format)
    inclusion_text: str | None = None  # set when the sections come pre-split (TREC files)
    exclusion_text: str | None = None
    summary: str = ""
    last_update: str | None = None  # YYYY-MM-DD
    source: str = ""  # "ctgov-api-v2" or "trialgpt-trec"

    def with_structured_fields(self, other: "Trial") -> "Trial":
        """Keep this trial's text, take age, sex and status from `other`.

        Used for TREC: the eligibility text comes from the April 2021 snapshot
        the experts judged, the age and sex fields from the live API.
        """
        return Trial(
            nct_id=self.nct_id,
            title=self.title or other.title,
            conditions=self.conditions or other.conditions,
            status=other.status,
            min_age=other.min_age,
            max_age=other.max_age,
            sex=other.sex,
            criteria_text=self.criteria_text,
            inclusion_text=self.inclusion_text,
            exclusion_text=self.exclusion_text,
            summary=self.summary or other.summary,
            last_update=other.last_update,
            source=f"{self.source}+{other.source}",
        )
