"""The made-up example patients the page offers and the panel screens (app/examples.json).

Each example is a full referral note, the way a coordinator receives one: diagnosis and
date, stage and markers, treatment by line with dates and response, current status,
recent labs and tests, other conditions, medicines, allergies, the usual pertinent
negatives, smoking, and the city, state and ZIP code. They were written from clinical
knowledge before any live screen, never from a trial's criteria, and describe no real
person. A note is never edited to make a trial pass: a clinical mistake is fixed, that
patient is screened again, and the results say so.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parent / "examples.json"


@dataclass(frozen=True)
class Example:
    id: str  # short and stable: names the recording (recordings/<id>.json)
    title: str  # what the picker shows, e.g. "Breast cancer, HER2-positive, Brooklyn NY"
    note: str
    made_up: bool = True

    def matches(self, note: str) -> bool:
        return " ".join((note or "").split()) == " ".join(self.note.split())


def load(path: str | Path = EXAMPLES) -> list[Example]:
    data = json.loads(Path(path).read_text())
    out = [Example(e["id"], e["title"], e["note"], bool(e.get("made_up", True))) for e in data["examples"]]
    ids = [e.id for e in out]
    if len(set(ids)) != len(ids):
        raise ValueError(f"{path}: example ids must be unique")
    return out


def by_id(examples: list[Example], example_id: str) -> Example | None:
    return next((e for e in examples if e.id == example_id), None)


def find(examples: list[Example], note: str) -> Example | None:
    """The example whose note this is (spacing aside), or None."""
    return next((e for e in examples if e.matches(note)), None)
