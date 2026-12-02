"""One screen, end to end: a pasted note in, three groups out.

    note + condition + ZIP
        -> search.search_near          up to 200 trials recruiting now, inside the radius
        -> ranker.rank                 keep the best top_k (Nazgul's embedding ranker)
        -> trialsieve.screen_patient   hard rules, then rule-by-rule judging
        -> Result                      three groups, quotes, worksheet

Timing and model-call counts are collected here because workstream 4 has to
report cost and time per patient. This records the two numbers that need no
model client; the full per-call log (tokens, cost, prompt version) wraps the
judge's client and is still to come.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field

from trialsieve.judge import MockJudge
from trialsieve.schema import Group
from trialsieve.screen import Policy, screen_patient
from trialsieve.worksheet import render

from .geo import Place, lookup_zip
from .ranker import NearestFirst, Ranker
from .search import OPEN_NOW, Candidate, search_near

ZIP_RE = re.compile(r"\b(\d{5})(?:-\d{4})?\b")


def zip_from_note(note: str) -> str | None:
    """First five-digit number in the note that looks like a US ZIP."""
    for match in ZIP_RE.finditer(note):
        return match.group(1)
    return None


@dataclass
class Result:
    place: Place
    condition: str
    radius_miles: float
    searched: int  # trials the search found inside the radius
    screens: list = field(default_factory=list)  # list[TrialScreen], best group first
    sites: dict = field(default_factory=dict)  # nct_id -> "where you would go"
    quote_failures: list = field(default_factory=list)
    model_calls: int = 0
    model_errors: int = 0  # calls that failed after retries; their rules show as unknown
    judge_name: str = ""
    ranker_name: str = ""
    ranker_note: str = ""  # why the ranker fell back to nearest-first, if it did
    seconds: float = 0.0

    def counts(self) -> dict[str, int]:
        out = {g.value: 0 for g in Group}
        for s in self.screens:
            out[s.group.value] += 1
        return out

    def worksheet(self) -> str:
        return render(self.place.label(), self.screens, self.judge_name)


def screen(note: str, condition: str, zip_code: str | None = None, radius_miles: float = 50.0,
           top_k: int = 20, judge=None, ranker: Ranker | None = None,
           statuses: tuple[str, ...] = OPEN_NOW, search_limit: int = 200) -> Result:
    """Screen one pasted note. Raises ValueError on input the app cannot use.

    `search_limit` is how many nearby trials the ranker chooses from (one API page);
    `top_k` is how many it keeps, so it is the dial for model calls and cost.
    """
    note = (note or "").strip()
    condition = (condition or "").strip()
    if not note:
        raise ValueError("Paste a patient summary first.")
    if not condition:
        raise ValueError("Enter a condition to search for, such as 'breast cancer'.")

    zip_code = (zip_code or "").strip() or zip_from_note(note) or ""
    place = lookup_zip(zip_code)
    if place is None:
        raise ValueError("Enter a five-digit US ZIP code for the patient's location.")

    judge = judge or MockJudge()
    ranker = ranker or NearestFirst()
    started = time.perf_counter()

    candidates: list[Candidate] = search_near(
        condition, place.lat, place.lon, radius_miles=radius_miles, limit=search_limit,
        statuses=statuses)
    kept = ranker.rank(note, candidates, top_k=top_k)

    run = screen_patient(note, [c.trial for c in kept], judge,
                         Policy(check_recruiting=True))

    return Result(
        place=place,
        condition=condition,
        radius_miles=radius_miles,
        searched=len(candidates),
        screens=run.screens,
        sites={c.trial.nct_id: c.where() for c in kept},
        quote_failures=run.quote_failures,
        model_calls=run.model_calls,
        model_errors=sum(1 for t in getattr(judge, "traces", []) if t.error),
        judge_name=judge.name,
        ranker_name=ranker.name,
        ranker_note=getattr(ranker, "reason", ""),
        seconds=time.perf_counter() - started,
    )
