"""One screen, end to end: a pasted note in, three groups out.

    note + condition + place (ZIP code, or city and state)
        -> geo.find_place              the place's coordinates (cached)
        -> search.search_near          every trial recruiting now inside the radius, page by
                                       page (up to 1,000), with its nearest recruiting site and
                                       that site's contacts; trials with no recruiting site
                                       inside the radius are dropped and counted
        -> code rules                  drop trials the patient's age or sex, or the trial's
                                       status, rules out (code, no model); the age and sex are
                                       the note's, or what the coordinator entered
        -> ranker.rank                 keep the best top_k of the rest (Nazgul's embedding ranker)
        -> trialsieve.screen_patient   hard rules, then rule-by-rule judging
        -> Result                      three groups, quotes, worksheet, cost and time

The code rules run before the ranker so its top_k holds only trials the patient can still
be in: on the 75 TREC dev patients that put 12.6% more expert-eligible trials into the top
20 than ranking first (617 against 548, with MiniLM), for 14% more judge calls
(results/2026-12-03/evals).

Cost and time per patient come from the call log (`trialsieve/calllog.py`): the judge's
client writes one record per model call under the screen's trace ID, and the Result
keeps that screen's records, so the page and the worksheet can say what it cost. The
Result also keeps where the time went (search, ranking, judging), the ranker's order of
the trials it kept, and each judged trial's calls and cost, so the panel
(`python -m app --panel`) can say at which ranks the useful trials land.

The app judges 8 trials at a time (APP_WORKERS; the evals keep screen_patient's 4), and
`progress(stage, done, total)` hears each step in plain words as it starts: "Finding the
place", "Searching ClinicalTrials.gov (page 2)", "Checking age, sex and status for 271
trials", "Ranking 261 trials", then "7 of 15 trials checked" as each trial finishes.
"""
from __future__ import annotations

import os
import time
from dataclasses import asdict, dataclass, field

from trialsieve import calllog
from trialsieve.costs import cost_usd
from trialsieve.judge import MockJudge
from trialsieve.hard_rules import run_hard_rules
from trialsieve.patient import Reading, age_text, entered, read_patient, sex_text
from trialsieve.quotes import QuoteFailure
from trialsieve.schema import Effect, Group, TrialScreen, effect
from trialsieve.screen import Policy, screen_patient
from trialsieve.worksheet import render

from .extract import extract_by_rules, zip_by_rules
from .geo import Place, find_place, parse_location
from .ranker import NearestFirst, Ranker
from .search import OPEN_NOW, SEARCH_CAP, Candidate, search_near

# Trials judged at once in one screen. At 4, the Dec 3 panel's first runs took 12 to 29 seconds
# a patient; the process-wide cap on calls in flight (trialsieve.gemini.IN_FLIGHT, 8) keeps
# several screens at once from tripping the rate limit. TRIALSIEVE_WORKERS overrides it.
APP_WORKERS = 8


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
    sites: dict = field(default_factory=dict)  # nct_id -> "where you would go" (kept so old recordings load)
    quote_failures: list = field(default_factory=list)  # (nct_id, QuoteFailure)
    judge_name: str = ""
    ranker_name: str = ""
    ranker_note: str = ""  # why the ranker fell back to nearest-first, if it did
    seconds: float = 0.0  # the whole screen: search, ranking and judging
    trace_id: str = ""
    started_at: str = ""  # UTC
    calls: list = field(default_factory=list)  # this screen's call-log records
    search_total: int | None = None  # trials ClinicalTrials.gov matched, by its own count
    search_pages: int = 0  # pages of 200 the search read
    search_capped: bool = False  # nearby trials left unread because of the search cap
    timings: dict = field(default_factory=dict)  # seconds: search, rank, judge; trials embedded, from cache
    ranked: list = field(default_factory=list)  # NCT IDs of the judged trials, in the ranker's order
    per_trial: dict = field(default_factory=dict)  # nct_id -> calls, rules, cost, list cost, seconds
    site_details: dict = field(default_factory=dict)  # nct_id -> the chosen site: facility, city, state,
    #                                                   zip, miles, status, contacts (search.Candidate.details)
    no_open_site: list = field(default_factory=list)  # NCT IDs found inside the radius with no recruiting site
    patient: dict = field(default_factory=dict)  # the age and sex the code rules used, and where they came from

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
        closed = (f" {len(self.no_open_site)} of the {self.searched} found had no recruiting site within "
                  f"{self.radius_miles:.0f} miles." if self.no_open_site else "")
        dropped = closed + (f" {self.ruled_out_by_code} of the {self.searched} found were ruled out by age, sex or "
                            f"status before ranking." if self.ruled_out_by_code else "")
        capped = (f" The search stopped at {self.searched} of the {self.search_total} trials it matched."
                  if self.search_capped and self.search_total else "")
        return (f"{len(self.screens)} trials screened in {self.seconds:.1f} seconds; {calls}. "
                f"Searched \"{self.condition}\" within {self.radius_miles:.0f} miles.{dropped}{capped}")

    def rank_of(self) -> dict[str, int]:
        """Each judged trial's place in the ranker's order, from 1."""
        return {nct: i + 1 for i, nct in enumerate(self.ranked)}

    def patient_line(self) -> str:
        """The age and sex the code rules used and where each came from, in one sentence."""
        return patient_line(self.patient)

    def worksheet(self) -> str:
        sheet = render(self.place.label(), self.screens, self.judge_name, sites=self.site_details,
                       patient=self.patient_line())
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
            "calls": self.calls, "search_total": self.search_total, "search_pages": self.search_pages,
            "search_capped": self.search_capped, "timings": self.timings, "ranked": self.ranked,
            "per_trial": self.per_trial, "site_details": self.site_details, "no_open_site": self.no_open_site,
            "patient": self.patient,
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
            search_total=d.get("search_total"), search_pages=d.get("search_pages", 0),
            search_capped=d.get("search_capped", False), timings=dict(d.get("timings") or {}),
            ranked=list(d.get("ranked") or []), per_trial=dict(d.get("per_trial") or {}),
            site_details=dict(d.get("site_details") or {}), no_open_site=list(d.get("no_open_site") or []),
            patient=dict(d.get("patient") or {}),
        )


def code_rules_rule_out(note: str, trial, facts: Reading | None = None) -> bool:
    """True when a code rule (the patient's age or sex, the trial's recruiting status) rules the
    trial out. No model call; the same rules run again, and are shown, when a trial is screened.
    `facts`: the age and sex to use (None: read them from the note)."""
    return any(effect(r.kind, v.label) == Effect.FAILS
               for r, v in run_hard_rules(note, trial, check_recruiting=True, facts=facts))


def patient_facts(note: str, reading: Reading) -> dict:
    """What the Result keeps about the age and sex the code rules used (JSON)."""
    def one(fact, text: str) -> dict:
        if fact is None:
            return {"text": "", "source": "note", "words": ""}
        source = {"coordinator": "coordinator", "pronouns": "pronouns"}.get(fact.basis, "note")
        return {"text": text, "source": source, "words": fact.quote or ""}

    return {"age": one(reading.age, age_text(reading.age)), "sex": one(reading.sex, sex_text(reading.sex)),
            "words": reading.words(note), "problems": list(reading.problems), "skipped": list(reading.skipped)}


def patient_line(d: dict) -> str:
    """'Age 45 and sex female, read from the note: "45-year-old woman".' and the like; '' for an old recording."""
    if not d:
        return ""
    age, sex = d.get("age") or {}, d.get("sex") or {}

    def part(name: str, f: dict, quote: bool = True) -> str:
        if not f.get("text"):
            return (f"{name} left blank by the coordinator" if f.get("source") == "coordinator"
                    else f"{name} not stated in the note")
        value = f"{name} {f['text']}"
        if f.get("source") == "coordinator":
            return f"{value}, entered by the coordinator"
        where = "read from the note's pronouns" if f.get("source") == "pronouns" else "read from the note"
        return f'{value}, {where} ("{f["words"]}")' if quote and f.get("words") else f"{value}, {where}"

    both_note = all(f.get("text") and f.get("source") == "note" for f in (age, sex))
    if both_note and d.get("words"):
        line = f'Age {age["text"]} and sex {sex["text"]}, read from the note: "{d["words"]}".'
    else:
        line = f"{part('Age', age)}; {part('sex', sex)}."
    if d.get("skipped"):
        line += " Left out as someone else's: " + ", ".join(f'"{w}"' for w in d["skipped"]) + "."
    for problem in d.get("problems") or []:
        line += f" {problem}"
    return line


def per_trial_costs(traces) -> dict[str, dict]:
    """Each trial's model calls (both steps of prompt v3), rules, cost, list cost and call time."""
    out: dict[str, dict] = {}
    for t in traces:
        row = out.setdefault(t.nct_id, {"calls": 0, "rules": 0, "cost_usd": 0.0, "list_cost_usd": 0.0,
                                        "seconds": 0.0, "errors": 0, "cached": 0})
        price = 0.0 if t.error else cost_usd(t.input_tokens, t.output_tokens, t.thinking_tokens, model=t.model)
        row["calls"] += 1
        if t.step != "check":  # the check step re-reads some of the same rules
            row["rules"] += t.rules
        row["list_cost_usd"] = round(row["list_cost_usd"] + price, 6)
        row["cost_usd"] = round(row["cost_usd"] + (0.0 if t.cached else price), 6)
        row["seconds"] = round(row["seconds"] + t.seconds, 3)
        row["errors"] += 1 if t.error else 0
        row["cached"] += 1 if t.cached else 0
    return out


def screen(note: str, condition: str, location: str = "", radius_miles: float = 50.0,
           top_k: int = 20, judge=None, ranker: Ranker | None = None,
           statuses: tuple[str, ...] = OPEN_NOW, search_limit: int = SEARCH_CAP,
           call_log: calllog.CallLog | None = None, trace_id: str | None = None,
           progress=None, workers: int | None = None, age=None, sex=None) -> Result:
    """Screen one pasted note. Raises ValueError on input the app cannot use.

    `age` (years, or "5 months") and `sex` ("female", "male") are what the coordinator entered;
    when given they replace the note's reading for the code rules (the filter before ranking
    and the code-age and code-sex verdicts); "" or "unknown" leaves that one unknown. None
    keeps the note's reading.

    `location` is what the coordinator typed in the place box (a ZIP code, or "City, ST");
    empty means read it from the note. `search_limit` caps how many nearby trials the
    ranker chooses from (every page up to it); `top_k` is how many it keeps, so it is the
    dial for model calls and cost. With a `call_log`, the judge's calls are logged under
    `trace_id` (a new one if not given) and the Result carries this screen's calls, earlier
    ones under the same trace included (reading the note). `progress(stage, done, total)`
    hears each step as it starts (see the top of this file); `workers` is how many trials
    are judged at once (default TRIALSIEVE_WORKERS, else APP_WORKERS).
    """
    say = progress or (lambda stage, done=0, total=0: None)
    note = (note or "").strip()
    condition = (condition or "").strip()
    if not note:
        raise ValueError("Paste a patient summary first.")
    if not condition:
        raise ValueError("Enter a condition to search for, such as 'breast cancer'.")

    say("Finding the place")
    location = (location or "").strip() or place_from_note(note)
    place = find_place(location) if location else None
    if place is None:
        zip_code, city, state = parse_location(location)
        if city and not state and not zip_code:
            raise ValueError(f"Add the state to \"{city}\" (for example \"{city}, NY\"), or enter a ZIP code.")
        raise ValueError("Enter the patient's five-digit US ZIP code, or a city and state such as "
                         "\"Brooklyn, NY\".")

    reading = entered(read_patient(note), age=age, sex=sex)  # raises ValueError on an age it cannot read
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
        statuses=statuses,
        on_page=lambda n: say("Searching ClinicalTrials.gov" + (f" (page {n})" if n > 1 else "")))
    searched_at = time.perf_counter()
    say(f"Checking age, sex and status for {len(candidates)} trials")
    open_to = [c for c in candidates if not code_rules_rule_out(note, c.trial, facts=reading)]
    fresh = ranker.new_trials(open_to) if progress and hasattr(ranker, "new_trials") else 0
    say(f"Ranking {len(open_to)} trials" + (
        f" (the first time for {fresh} of them, which is slow on a laptop CPU)" if fresh else ""))
    kept = ranker.rank(note, open_to, top_k=top_k)
    ranked_at = time.perf_counter()

    traces = getattr(judge, "traces", None)
    first_trace = len(traces) if isinstance(traces, list) else 0
    run = screen_patient(note, [c.trial for c in kept], judge,
                         Policy(check_recruiting=True),
                         workers=workers or int(os.environ.get("TRIALSIEVE_WORKERS") or APP_WORKERS),
                         progress=lambda done, total: say(f"{done} of {total} trials checked", done, total),
                         facts=reading)
    judged_at = time.perf_counter()
    embedded = getattr(ranker, "last", None) or {}
    timings = {"search": round(searched_at - started, 3), "rank": round(ranked_at - searched_at, 3),
               "judge": round(judged_at - ranked_at, 3)}
    timings.update({k: embedded[k] for k in ("embedded", "from_cache") if k in embedded})

    no_open_site = list(getattr(candidates, "no_open_site", []))
    return Result(
        place=place,
        condition=condition,
        radius_miles=radius_miles,
        searched=len(candidates) + len(no_open_site),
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
        search_total=getattr(candidates, "total", None),
        search_pages=getattr(candidates, "pages", 0),
        search_capped=getattr(candidates, "capped", False),
        timings=timings,
        ranked=[c.trial.nct_id for c in kept],
        per_trial=per_trial_costs(traces[first_trace:]) if isinstance(traces, list) else {},
        site_details={c.trial.nct_id: c.details() for c in kept},
        no_open_site=no_open_site,
        patient=patient_facts(note, reading),
    )
