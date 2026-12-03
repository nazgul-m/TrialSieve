"""One screen, end to end: a pasted note in, three groups out.

    note + condition + place (ZIP code, or city and state)
        -> geo.find_place              the place's coordinates (cached)
        -> search.search_near          up to 200 trials recruiting now, inside the radius
        -> code rules                  drop trials the patient's age or sex, or the trial's
                                       status, rules out (code, no model)
        -> ranker.rank                 keep the best top_k of the rest (Nazgul's embedding ranker)
        -> trialsieve.screen_patient   hard rules, then rule-by-rule judging

The code rules run before the ranker so its top_k holds only trials the patient can still
be in: on the 75 TREC dev patients that put 14% more expert-eligible trials into the top 20
than ranking first (results/2026-12-03/evals).
        -> Result                      three groups, quotes, worksheet, cost and time

Cost and time per patient come from the call log (`trialsieve/calllog.py`): the judge's
client writes one record per model call under the screen's trace ID, and the Result
keeps that screen's records, so the page and the worksheet can say what it cost.
"""
from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field

from trialsieve import calllog
from trialsieve.judge import MockJudge
from trialsieve.hard_rules import run_hard_rules
from trialsieve.quotes import QuoteFailure
from trialsieve.schema import Effect, Group, TrialScreen, effect
from trialsieve.screen import Policy, screen_patient
from trialsieve.worksheet import render

from .extract import extract_by_rules, zip_by_rules
from .geo import Place, find_place, parse_location
from .ranker import NearestFirst, Ranker
from .search import OPEN_NOW, Candidate, search_near


def zip_from_note(note: str) -> str | None:
    """A US ZIP code written in the note, or None (see extract.zip_by_rules)."""
    return zip_by_rules(note) or None


def place_from_note(note: str) -> str:
    """The place box's value read from the note by the offline rules: a ZIP, or "City, ST"."""
    return extract_by_rules(note).location()


@dataclass
class Result:
    place: Place
    condition: str
    radius_miles: float
    searched: int  # trials the search found inside the radius
    ruled_out_by_code: int = 0  # of those, dropped by age, sex or status before ranking
    screens: list = field(default_factory=list)  # list[TrialScreen], best group first
    sites: dict = field(default_factory=dict)  # nct_id -> "where you would go"
    quote_failures: list = field(default_factory=list)  # (nct_id, QuoteFailure)
    judge_name: str = ""
    ranker_name: str = ""
    ranker_note: str = ""  # why the ranker fell back to nearest-first, if it did
    seconds: float = 0.0  # the whole screen: search, ranking and judging
    trace_id: str = ""
    started_at: str = ""  # UTC
    calls: list = field(default_factory=list)  # this screen's call-log records

    # ---- what the page and the worksheet show ------------------------------------------
    @property
    def model_calls(self) -> int:
        return len(self.calls)

    @property
    def model_errors(self) -> int:
        """Calls that failed after retries; their trials show every rule as unknown."""
        return sum(1 for r in self.calls if r.get("outcome") == "error")

    @property
    def cache_hits(self) -> int:
        return sum(1 for r in self.calls if r.get("cache_hit"))

    @property
    def cost_usd(self) -> float:
        return calllog.totals(self.calls)["cost_usd"]

    @property
    def list_cost_usd(self) -> float:
        """The cost at list price, as if no answer had come from the cache."""
        return calllog.totals(self.calls)["list_cost_usd"]

    def counts(self) -> dict[str, int]:
        out = {g.value: 0 for g in Group}
        for s in self.screens:
            out[s.group.value] += 1
        return out

    def stats_line(self) -> str:
        """Time, model calls and cost of this screen, in one sentence."""
        if not self.calls:
            calls = "no model calls ($0)"
        else:
            cached = (f", {self.cache_hits} from cache (${self.list_cost_usd:.3f} without the cache)"
                      if self.cache_hits else "")
            failed = f", {self.model_errors} failed" if self.model_errors else ""
            calls = f"{self.model_calls} model calls, ${self.cost_usd:.3f}{cached}{failed}"
        dropped = (f" {self.ruled_out_by_code} of the {self.searched} found were ruled out by age, sex or "
                   f"status before ranking." if self.ruled_out_by_code else "")
        return (f"{len(self.screens)} trials screened in {self.seconds:.1f} seconds; {calls}. "
                f"Searched \"{self.condition}\" within {self.radius_miles:.0f} miles.{dropped}")

    def worksheet(self) -> str:
        sheet = render(self.place.label(), self.screens, self.judge_name)
        head, sep, rest = sheet.partition("\n## ")
        return f"{head.rstrip()}\nThis screen: {self.stats_line()}\n\n## {rest}" if sep else sheet

    # ---- saving a screen (the replay mode) -----------------------------------------------
    def to_dict(self) -> dict:
        return {
            "place": asdict(self.place), "condition": self.condition, "radius_miles": self.radius_miles,
            "searched": self.searched, "ruled_out_by_code": self.ruled_out_by_code,
            "screens": [s.to_dict() for s in self.screens], "sites": self.sites,
            "quote_failures": [{"nct_id": nct, **asdict(f)} for nct, f in self.quote_failures],
            "judge_name": self.judge_name, "ranker_name": self.ranker_name, "ranker_note": self.ranker_note,
            "seconds": self.seconds, "trace_id": self.trace_id, "started_at": self.started_at,
            "calls": self.calls,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Result":
        return cls(
            place=Place(**d["place"]), condition=d["condition"], radius_miles=d["radius_miles"],
            searched=d["searched"], ruled_out_by_code=d.get("ruled_out_by_code", 0),
            screens=[TrialScreen.from_dict(s) for s in d["screens"]],
            sites=dict(d.get("sites") or {}),
            quote_failures=[(q["nct_id"], QuoteFailure(q["rule_id"], q["label"], q.get("quote"), q.get("source", "")))
                            for q in d.get("quote_failures") or []],
            judge_name=d.get("judge_name", ""), ranker_name=d.get("ranker_name", ""),
            ranker_note=d.get("ranker_note", ""), seconds=d.get("seconds", 0.0),
            trace_id=d.get("trace_id", ""), started_at=d.get("started_at", ""), calls=list(d.get("calls") or []),
        )


def code_rules_rule_out(note: str, trial) -> bool:
    """True when a code rule (the patient's age or sex, the trial's recruiting status) rules the
    trial out. No model call; the same rules run again, and are shown, when a trial is screened."""
    return any(effect(r.kind, v.label) == Effect.FAILS
               for r, v in run_hard_rules(note, trial, check_recruiting=True))


def screen(note: str, condition: str, location: str = "", radius_miles: float = 50.0,
           top_k: int = 20, judge=None, ranker: Ranker | None = None,
           statuses: tuple[str, ...] = OPEN_NOW, search_limit: int = 200,
           call_log: calllog.CallLog | None = None, trace_id: str | None = None) -> Result:
    """Screen one pasted note. Raises ValueError on input the app cannot use.

    `location` is what the coordinator typed in the place box (a ZIP code, or "City, ST");
    empty means read it from the note. `search_limit` is how many nearby trials the ranker
    chooses from (one API page); `top_k` is how many it keeps, so it is the dial for model
    calls and cost. With a `call_log`, the judge's calls are logged under `trace_id` (a new
    one if not given) and the Result carries this screen's calls, earlier ones under the
    same trace included (reading the note).
    """
    note = (note or "").strip()
    condition = (condition or "").strip()
    if not note:
        raise ValueError("Paste a patient summary first.")
    if not condition:
        raise ValueError("Enter a condition to search for, such as 'breast cancer'.")

    location = (location or "").strip() or place_from_note(note)
    place = find_place(location) if location else None
    if place is None:
        zip_code, city, state = parse_location(location)
        if city and not state and not zip_code:
            raise ValueError(f"Add the state to \"{city}\" (for example \"{city}, NY\"), or enter a ZIP code.")
        raise ValueError("Enter the patient's five-digit US ZIP code, or a city and state such as "
                         "\"Brooklyn, NY\".")

    judge = judge or MockJudge()
    ranker = ranker or NearestFirst()
    trace_id = trace_id or calllog.new_id()
    client = getattr(judge, "client", None)
    if call_log is not None and hasattr(client, "call_log"):
        client.call_log, client.trace_id = call_log, trace_id
    started_at = calllog.utc_now()
    started = time.perf_counter()

    candidates: list[Candidate] = search_near(
        condition, place.lat, place.lon, radius_miles=radius_miles, limit=search_limit,
        statuses=statuses)
    open_to = [c for c in candidates if not code_rules_rule_out(note, c.trial)]
    kept = ranker.rank(note, open_to, top_k=top_k)

    run = screen_patient(note, [c.trial for c in kept], judge,
                         Policy(check_recruiting=True))

    return Result(
        place=place,
        condition=condition,
        radius_miles=radius_miles,
        searched=len(candidates),
        ruled_out_by_code=len(candidates) - len(open_to),
        screens=run.screens,
        sites={c.trial.nct_id: c.where() for c in kept},
        quote_failures=run.quote_failures,
        judge_name=judge.name,
        ranker_name=ranker.name,
        ranker_note=getattr(ranker, "reason", ""),
        seconds=time.perf_counter() - started,
        trace_id=trace_id,
        started_at=started_at,
        calls=call_log.for_trace(trace_id) if call_log else [],
    )
