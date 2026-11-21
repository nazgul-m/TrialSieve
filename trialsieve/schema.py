"""The output contract shared by every part of TrialSieve.

A trial's eligibility text is split into Rules. Each Rule gets one Verdict:
met, not_met, unknown or not_applicable, with a quote from the patient note.
The verdicts roll up into one TrialScreen per trial, in one of three groups.

What "met" means depends on the kind of rule:
- inclusion rule: the patient satisfies it (good for the patient).
- exclusion rule: the exclusion applies to the patient (the patient is out).
`effect()` turns (kind, label) into passes / fails / open so nobody has to
remember that.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any

SCHEMA_VERSION = "1"


class Kind(str, Enum):
    INCLUSION = "inclusion"
    EXCLUSION = "exclusion"


class Label(str, Enum):
    MET = "met"
    NOT_MET = "not_met"
    UNKNOWN = "unknown"
    NOT_APPLICABLE = "not_applicable"


class Effect(str, Enum):
    PASSES = "passes"  # this rule does not stand in the way
    FAILS = "fails"  # this rule rules the patient out
    OPEN = "open"  # the note does not say; a person must check


class Group(str, Enum):
    LIKELY_ELIGIBLE = "likely_eligible"
    NEEDS_INFO = "needs_info"
    EXCLUDED = "excluded"


@dataclass
class Rule:
    id: str  # "inc-3", "exc-1", "code-age"
    kind: Kind
    text: str
    context: str | None = None  # parent line, e.g. "Adequate organ function:"
    source: str = "criteria"  # "criteria" (split from text) or "code" (structured field)
    group: str | None = None  # "any" when the rule lists alternatives (one of them is enough)

    def display(self) -> str:
        return f"{self.context} {self.text}" if self.context else self.text


@dataclass
class Verdict:
    rule_id: str
    label: Label
    quote: str | None = None  # exact words from the patient note
    reason: str = ""
    source: str = ""  # "code", "model:<name>", "mock", "recorded", "skipped"
    quote_ok: bool | None = None  # set by quotes.enforce_quotes
    original_label: Label | None = None  # set when the quote check downgraded it


def effect(kind: Kind, label: Label) -> Effect:
    """What a verdict means for the patient, whatever the kind of rule."""
    if label == Label.UNKNOWN:
        return Effect.OPEN
    if label == Label.NOT_APPLICABLE:
        return Effect.PASSES
    if kind == Kind.INCLUSION:
        return Effect.PASSES if label == Label.MET else Effect.FAILS
    return Effect.FAILS if label == Label.MET else Effect.PASSES


@dataclass
class TrialScreen:
    """One trial screened for one patient: the unit the demo app shows."""

    nct_id: str
    title: str
    group: Group
    rules: list[Rule]
    verdicts: list[Verdict]
    why: list[str] = field(default_factory=list)  # rules that exclude the patient
    to_check: list[str] = field(default_factory=list)  # open rules to verify in the chart
    judge: str = ""
    schema_version: str = SCHEMA_VERSION

    def verdict_for(self, rule_id: str) -> Verdict | None:
        for v in self.verdicts:
            if v.rule_id == rule_id:
                return v
        return None

    def to_dict(self) -> dict[str, Any]:
        return _plain(asdict(self))

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "TrialScreen":
        rules = [
            Rule(
                id=r["id"],
                kind=Kind(r["kind"]),
                text=r["text"],
                context=r.get("context"),
                source=r.get("source", "criteria"),
                group=r.get("group"),
            )
            for r in d["rules"]
        ]
        verdicts = [
            Verdict(
                rule_id=v["rule_id"],
                label=Label(v["label"]),
                quote=v.get("quote"),
                reason=v.get("reason", ""),
                source=v.get("source", ""),
                quote_ok=v.get("quote_ok"),
                original_label=Label(v["original_label"]) if v.get("original_label") else None,
            )
            for v in d["verdicts"]
        ]
        return cls(
            nct_id=d["nct_id"],
            title=d.get("title", ""),
            group=Group(d["group"]),
            rules=rules,
            verdicts=verdicts,
            why=list(d.get("why", [])),
            to_check=list(d.get("to_check", [])),
            judge=d.get("judge", ""),
            schema_version=d.get("schema_version", SCHEMA_VERSION),
        )


def _plain(obj: Any) -> Any:
    """Turn enums into their string values so json.dumps works."""
    if isinstance(obj, Enum):
        return obj.value
    if isinstance(obj, dict):
        return {k: _plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_plain(v) for v in obj]
    return obj
