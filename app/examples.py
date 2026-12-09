"""The made-up example patients the page offers and the panel screens (app/examples.json).

Each example is a full referral note, the way a coordinator receives one: diagnosis and
date, stage and markers, treatment by line with dates and response, current status,
recent labs and tests, other conditions, medicines, allergies, the usual pertinent
negatives, smoking, and the city, state and ZIP code. They were written from clinical
knowledge before any live screen, never from a trial's criteria, and describe no real
person. A note is never edited to make a trial pass: a clinical mistake is fixed, that
patient is screened again, and the results say so.

Five more notes were written outside the team (app/outside_notes.json): patient summaries
from published case reports (PMC-Patients), chosen by a fixed rule and used unchanged. They
give no US place, so each carries the ZIP code a coordinator would type, and the condition
a coordinator would search; `load_outside()` reads them.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parent / "examples.json"
OUTSIDE = Path(__file__).resolve().parent / "outside_notes.json"


@dataclass(frozen=True)
class Example:
    id: str  # short and stable: names the recording (recordings/<id>.json)
    title: str  # what the picker shows, e.g. "Breast cancer, HER2-positive, Brooklyn NY"
    note: str
    made_up: bool = True
    condition: str = ""  # an outside note: what the coordinator searches (made-up notes: read from the note)
    place: str = ""  # an outside note: the ZIP code the coordinator types (its case report gives none)
    age: str = ""  # an outside note: the age and sex a careful reading gives ("36", "female")
    sex: str = ""
    source: str = ""  # an outside note: where it comes from, with its license

    def matches(self, note: str) -> bool:
        return " ".join((note or "").split()) == " ".join(self.note.split())


def load(path: str | Path = EXAMPLES) -> list[Example]:
    data = json.loads(Path(path).read_text())
    out = [Example(e["id"], e["title"], e["note"], bool(e.get("made_up", True))) for e in data["examples"]]
    ids = [e.id for e in out]
    if len(set(ids)) != len(ids):
        raise ValueError(f"{path}: example ids must be unique")
    return out


def load_outside(path: str | Path = OUTSIDE) -> list[Example]:
    """The notes written outside the team (published case reports), in the file's order."""
    data = json.loads(Path(path).read_text())
    return [Example(n["id"], n["title"], n["note"], made_up=False, condition=n["condition"], place=n["place"],
                    age=n["age"], sex=n["sex"], source=n["source"]["attribution"]) for n in data["notes"]]


def by_id(examples: list[Example], example_id: str) -> Example | None:
    return next((e for e in examples if e.id == example_id), None)


def find(examples: list[Example], note: str) -> Example | None:
    """The example whose note this is (spacing aside), or None."""
    return next((e for e in examples if e.matches(note)), None)
