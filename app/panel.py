"""A clinic morning in one command: screen every example patient the way the page does.

    python -m app --panel                    # every example patient at the app's top_k; records each one
    python -m app --panel --outside          # the five notes written outside the team too: 13 screens
    python -m app --panel --top-k 30         # judge more trials per patient
    python -m app --panel --only lung-egfr-los-angeles,depression-boston
    python -m app --panel --judge mock       # free: no model calls, every rule stays unknown, nothing recorded
    python -m app --panel --max-usd 0.50     # no real model call once this run has spent 50 cents

Each patient goes through the page's own code: the note is read (one small Gemini call,
or the offline rules with the mock judge), then `pipeline.screen` searches
ClinicalTrials.gov near the patient, applies the code rules, ranks and judges. The panel
prints one row per patient, records each screen for `python -m app --replay`
(app/recordings/), and writes `summary.json`, `README.md` and the run's call log
(`model_calls.jsonl`) to results/<date>/demo-panel/ unless told otherwise.

The README's numbers sit between two marker lines; a later run replaces only what is
between them, so notes written above or below survive. A run of some patients only
(`--only`) updates their rows in the folder's summary and keeps the others, when the
earlier run used the same top_k and radius.

A screen with a failed or refused model call is flagged and is not recorded for the
replay: its trials would show rules as unknown that the model never judged. Nor is a screen
the mock judge answered, or one ranked nearest-first because the ranker is not installed
(Dec 9: on a laptop with no key, `python -m app --panel` replaced every Demo Day recording
with the mock's "unknown to every rule"); the panel says why.

The notes written outside the team (`--outside`, app/outside_notes.json) give no US place:
each is screened at the ZIP code it brings, for the condition a coordinator would search.

Time and cost are real only for answers the model had not given before: the first run of
a new note pays for every call; a rerun takes its answers from data/model_cache and says
so (the cost "without the cache" is the first run's).
"""
from __future__ import annotations

import json
import os
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from trialsieve import calllog, gemini
from trialsieve.gemini import REPO_ROOT, ModelError, _urllib_transport, make_judge
from trialsieve.judge import DEFAULT_PROMPT

from . import extract as reading
from . import replay as replaying
from .examples import Example
from .search import SEARCH_CAP

START, END = "<!-- panel:start -->", "<!-- panel:end -->"
TOP_K_STEPS = (5, 10, 15, 20, 25, 30, 35, 40)


# ---- the spending guard ------------------------------------------------------------------
class Budget:
    """Refuses real model calls once the run has spent `max_usd`, and all of them after an HTTP 402.

    It wraps the Gemini client's HTTP transport, so cached answers, retries and the judge's
    whole code path stay the page's own. Each call in flight has `reserve_usd` set aside, so
    calls running side by side cannot overshoot; near the limit a call waits for those in
    flight to finish and goes ahead if the money actually spent leaves room. A refused call
    fails like an unreachable model: that trial's rules come back unknown, the call log
    records the reason, and the panel flags the screen and does not record it.
    """

    def __init__(self, max_usd: float | None = None, reserve_usd: float = 0.02, transport=None):
        self.max_usd = max_usd
        self.reserve_usd = reserve_usd  # set aside for each call in flight (most calls cost under 1 cent)
        self.spent = 0.0
        self.calls = 0
        self.refused = 0
        self.stopped = ""
        self._in_flight = 0
        self._room = threading.Condition()
        self._send = transport or _urllib_transport

    def transport(self, url: str, headers: dict, body: bytes, timeout: float):
        with self._room:
            while True:
                if self.stopped:
                    self.refused += 1
                    raise ModelError(f"not called: {self.stopped}", code="budget")
                if self.max_usd is None or self.spent + (self._in_flight + 1) * self.reserve_usd <= self.max_usd:
                    break
                if self._in_flight == 0:
                    self.stopped = f"this run's budget of ${self.max_usd:.2f} is used up"
                    continue
                self._room.wait()  # calls in flight may cost less than set aside: wait, then look again
            self._in_flight += 1
        status, raw, out_headers = 0, b"", {}
        try:
            status, raw, out_headers = self._send(url, headers, body, timeout)
        finally:
            with self._room:
                self._in_flight -= 1
                self.calls += 1
                if status == 402:
                    self.stopped = "HTTP 402: the prepaid model credit is used up"
                elif status == 200:
                    self.spent += _reply_cost(raw, self.reserve_usd)
                self._room.notify_all()
        return status, raw, out_headers

    def summary(self) -> dict:
        return {"max_usd": self.max_usd, "spent_usd": round(self.spent, 4), "http_calls": self.calls,
                "refused_calls": self.refused, "stopped": self.stopped}


def _reply_cost(raw: bytes, fallback: float) -> float:
    try:
        d = json.loads(raw)
        usage = d.get("usageMetadata") or {}
        cost = calllog.token_cost(d.get("modelVersion") or "gemini-3.5-flash-lite", usage.get("promptTokenCount"),
                                  usage.get("candidatesTokenCount"), usage.get("thoughtsTokenCount"))
        return fallback if cost is None else cost
    except (ValueError, AttributeError):
        return fallback


# ---- one patient -------------------------------------------------------------------------
@dataclass
class Settings:
    judge_pref: str = "auto"  # "auto", "gemini" or "mock", as for the page
    top_k: int = 15
    radius_miles: float = 50.0
    record_dir: Path | None = replaying.RECORDINGS  # None: do not record for the replay
    no_cache: bool = False  # ask the model again instead of using the model cache (costs money)
    budget: Budget = field(default_factory=Budget)
    cache_dir: Path | None = None  # the model cache; None: data/model_cache, as for the page
    command: str = ""  # the command line, for the README ("python -m app --panel --only ...")

    def model_cache(self) -> Path | None:
        return None if self.no_cache else (self.cache_dir or gemini.DEFAULT_CACHE)


def screen_example(example: Example, settings: Settings, ranker, call_log: calllog.CallLog) -> dict:
    """Read the note and screen it, as the page does; record it; return its row for the summary."""
    trace = calllog.new_id()
    guard = {"transport": settings.budget.transport, "cache_dir": settings.model_cache()}
    client = reading.model_client(call_log, trace, **guard) if settings.judge_pref != "mock" else None
    started = time.perf_counter()
    ex = reading.extract(example.note, client)
    read_seconds = time.perf_counter() - started
    # an outside note: the coordinator searches its stated condition and types its ZIP code
    condition, location = example.condition or ex.condition, example.place or ex.location()
    if not condition or not location:
        raise ValueError(f"{example.id}: the note gave no condition or place ({ex.to_dict()})")
    inputs = {"condition": condition, "location": location, "radius_miles": settings.radius_miles,
              "top_k": settings.top_k}
    judge = make_judge(settings.judge_pref, **guard)
    folder = settings.record_dir
    demo = folder is not None and Path(folder).resolve() == Path(replaying.RECORDINGS).resolve()
    rec = replaying.record(example.note, inputs, ex, judge, ranker, call_log, trace,
                           out=replaying.recording_path(example.id, folder) if folder else None,
                           ctgov_out=replaying.ctgov_path(example.id, folder) if folder else None,
                           example_id=example.id, title=example.title,
                           save_if=lambda result: not not_recordable(result, demo))
    row = row_for(example, rec, read_seconds)
    row["read_condition"] = ex.condition  # what the note's reading said, when the coordinator searched another
    why = not_recordable(rec.result, demo) if folder else ""
    row["recorded"] = bool(folder) and not why
    row["not_recorded"] = why
    return row


def not_recordable(result, demo: bool = True) -> str:
    """Why this screen must not be recorded for the replay, or "" when it may be.

    Never one with a failed or refused model call. And the Demo Day recordings (`demo`:
    app/recordings) take only a screen a model judged, with the embedding ranker's choice of
    trials: not the mock's "unknown to every rule", nor a nearest-first fallback."""
    if result.model_errors:
        return f"{result.model_errors} model calls failed or were refused"
    if not demo:
        return ""
    if result.judge_name == "mock":
        return "the mock judge answered, so every rule is unknown"
    if result.ranker_name == "nearest-first":
        return "the ranker is not installed, so trials were taken nearest first (requirements-ranker.txt)"
    return ""


def complete(result) -> bool:
    """No model call failed or was refused, so every rule the screen shows was judged."""
    return result.model_errors == 0


def row_for(example: Example, rec: replaying.Recording, read_seconds: float = 0.0) -> dict:
    r = rec.result
    counts = r.counts()
    group = {s.nct_id: s.group.value for s in r.screens}
    reading_calls = [c for c in r.calls if c.get("step") == "extract"]
    trials = []
    for rank, nct in enumerate(r.ranked, start=1):
        cost = r.per_trial.get(nct, {})
        trials.append({"rank": rank, "nct_id": nct, "group": group.get(nct, ""), "rules": cost.get("rules", 0),
                       "calls": cost.get("calls", 0), "cached_calls": cost.get("cached", 0),
                       "failed_calls": cost.get("errors", 0), "cost_usd": cost.get("cost_usd", 0.0),
                       "list_cost_usd": cost.get("list_cost_usd", 0.0), "call_seconds": cost.get("seconds", 0.0)})
    return {
        "id": example.id, "title": example.title, "condition": r.condition, "place": r.place.label(),
        "radius_miles": r.radius_miles, "top_k": rec.inputs.get("top_k"),
        "searched": r.searched, "search_total": r.search_total, "search_pages": r.search_pages,
        "search_capped": r.search_capped, "no_open_site": len(r.no_open_site),
        "no_open_site_ids": list(r.no_open_site), "ruled_out_by_code": r.ruled_out_by_code,
        "judged": len(r.screens), "likely_eligible": counts["likely_eligible"],
        "needs_info": counts["needs_info"], "excluded": counts["excluded"],
        "quote_failures": len(r.quote_failures), "seconds": round(r.seconds, 1),
        "read_seconds": round(read_seconds, 1), "timings": r.timings,
        "model_calls": r.model_calls, "cache_hits": r.cache_hits, "model_errors": r.model_errors,
        "cost_usd": round(r.cost_usd, 4), "list_cost_usd": round(r.list_cost_usd, 4),
        "reading_list_cost_usd": round(calllog.totals(reading_calls)["list_cost_usd"], 6),
        "reading_cached": any(c.get("cache_hit") for c in reading_calls),
        "incomplete_calls": sum(1 for c in r.calls if c.get("outcome") == "incomplete"),
        "judge": r.judge_name, "ranker": r.ranker_name, "recorded_at": rec.recorded_at, "trace_id": r.trace_id,
        "made_up": example.made_up, "patient": r.patient_line(), "trials": trials,
    }


# ---- the whole panel ---------------------------------------------------------------------
def run(examples: list[Example], settings: Settings, ranker, out_dir: Path | None,
        call_log: calllog.CallLog | None = None, echo=print, merge: bool = False) -> dict:
    """Screen each example in turn and write the summary; stops early if the budget runs out.

    merge: keep the rows of patients not screened now from the folder's earlier summary
    (same top_k and radius), as `--only` does."""
    if call_log is None:
        call_log = calllog.CallLog(Path(out_dir) / "model_calls.jsonl" if out_dir else None)
    rows, problems = [], []
    started = calllog.utc_now()
    echo(f"Screening {len(examples)} patient{'' if len(examples) == 1 else 's'}: judge {settings.judge_pref}, "
         f"top_k {settings.top_k}, "
         f"within {settings.radius_miles:.0f} miles, ranker {ranker.name}"
         + (f", at most ${settings.budget.max_usd:.2f} of model calls" if settings.budget.max_usd else ""))
    for example in examples:
        if settings.budget.stopped:
            problems.append(f"{example.id}: not screened, {settings.budget.stopped}")
            echo(f"  {example.id}: not screened ({settings.budget.stopped})")
            continue
        try:
            row = screen_example(example, settings, ranker, call_log)
        except (ValueError, OSError) as problem:  # a note the app cannot use, or the network
            problems.append(f"{example.id}: {problem}")
            echo(f"  {example.id}: failed: {problem}")
            continue
        rows.append(row)
        echo(f"  {row['title']}: {row['searched']} searched, {row['no_open_site']} with no recruiting site near, "
             f"{row['ruled_out_by_code']} ruled out by code, {row['judged']} judged, "
             f"{row['likely_eligible']} likely eligible, {row['needs_info']} need information, "
             f"{row['excluded']} excluded; {row['seconds']:.0f} s, ${row['cost_usd']:.3f}"
             + (f" (${row['list_cost_usd']:.3f} without the cache)" if row["cache_hits"] else ""))
        if row["model_errors"]:
            echo(f"  {example.id}: {row['model_errors']} model calls failed or were refused, so this screen is "
                 f"incomplete")
        if row.get("not_recorded"):
            echo(f"  {example.id}: not recorded for the replay: {row['not_recorded']}")
        if any(c.get("error_code") == "http_402" for c in call_log.for_trace(row["trace_id"])):
            settings.budget.stopped = settings.budget.stopped or "HTTP 402: the prepaid model credit is used up"
    if merge and out_dir:
        rows, earlier = merged_rows(rows, Path(out_dir) / "summary.json", settings, echo)
        if earlier:
            started = earlier
    now = [r["id"] for r in rows]
    summary = summarize(rows, settings, ranker, started, problems)
    summary["screened_now"] = now
    summary["log"] = shown_path(call_log.path) if call_log.path else None
    summary["updated_at"] = calllog.utc_now()
    if out_dir:
        write(summary, Path(out_dir))
    return summary


def merged_rows(rows: list[dict], path: Path, settings: Settings, echo) -> tuple[list[dict], str]:
    """These rows, plus the earlier summary's rows for the other patients (in the examples' order)."""
    try:
        old = json.loads(path.read_text())
    except (OSError, ValueError):
        return rows, ""
    same = (old.get("settings", {}).get("top_k") == settings.top_k
            and old.get("settings", {}).get("radius_miles") == settings.radius_miles)
    if not same:
        echo(f"  {path} has other settings (top_k, radius): it is replaced, not updated")
        return rows, ""
    from .examples import load as load_examples
    from .examples import load_outside

    order = {e.id: i for i, e in enumerate(load_examples() + load_outside())}
    now = {r["id"] for r in rows}
    kept = [r for r in old.get("patients", []) if r["id"] not in now]
    for r in rows:
        r["rescreened_at"] = r.get("recorded_at")
    return sorted(kept + rows, key=lambda r: order.get(r["id"], len(order))), old.get("made_at", "")


def shown_path(path: Path) -> str:
    """A path as the summary keeps it: from the repo root when it is inside the repo, so no
    laptop's folders end up in a committed file."""
    try:
        return Path(path).resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError:
        return str(path)


def _sum(rows: list[dict], key: str) -> float:
    return sum(r.get(key) or 0 for r in rows)


def by_top_k(rows: list[dict], top_k: int) -> list[dict]:
    """What a smaller top_k would have kept and cost, from this run's ranks and per-trial costs.

    Time is estimated: each patient's judging time scaled by the share of its call time the
    first k trials took (calls run 4 at a time, so this keeps the run's own overlap). Answers
    from the cache take no time, so with any of them the time is not estimated (None)."""
    out = []
    timed = not any(t.get("cached_calls") for r in rows for t in r["trials"])
    for k in [s for s in TOP_K_STEPS if s < top_k] + [top_k]:
        kept = [t for r in rows for t in r["trials"] if t["rank"] <= k]
        costs, times = [], []
        for r in rows:
            mine = [t for t in r["trials"] if t["rank"] <= k]
            costs.append(sum(t["list_cost_usd"] for t in mine) + r.get("reading_list_cost_usd", 0.0))
            all_secs = sum(t["call_seconds"] for t in r["trials"]) or 1.0
            judge = r["timings"].get("judge", 0.0) * sum(t["call_seconds"] for t in mine) / all_secs
            times.append(r["timings"].get("search", 0.0) + r["timings"].get("rank", 0.0) + judge)
        n = len(rows) or 1
        out.append({"k": k, "likely_eligible": sum(1 for t in kept if t["group"] == "likely_eligible"),
                    "needs_info": sum(1 for t in kept if t["group"] == "needs_info"),
                    "excluded": sum(1 for t in kept if t["group"] == "excluded"),
                    "list_cost_usd_per_patient": round(sum(costs) / n, 4),
                    "most_list_cost_usd": round(max(costs, default=0.0), 4),
                    "seconds_per_patient": round(sum(times) / n, 1) if timed else None,
                    "most_seconds": round(max(times, default=0.0), 1) if timed else None})
    return out


def summarize(rows: list[dict], settings: Settings, ranker, started: str, problems: list[str]) -> dict:
    keys = ("searched", "no_open_site", "ruled_out_by_code", "judged", "likely_eligible", "needs_info", "excluded",
            "quote_failures", "seconds", "read_seconds", "model_calls", "cache_hits", "model_errors",
            "cost_usd", "list_cost_usd")
    totals = {k: round(_sum(rows, k), 4) for k in keys}
    n = len(rows) or 1
    averages = {k: round(totals[k] / n, 4 if "cost" in k else 1) for k in keys}
    timing_avg = {k: round(sum(r["timings"].get(k, 0) for r in rows) / n, 1)
                  for k in ("search", "rank", "judge", "embedded", "from_cache")}
    judge_names = sorted({r["judge"] for r in rows})
    return {
        "made_at": started, "made_at_et": replaying.eastern(started), "finished_at": calllog.utc_now(),
        "code_version": replaying._code_version(),
        "settings": {"judge": settings.judge_pref, "judges": judge_names, "prompt": DEFAULT_PROMPT,
                     "ranker": ranker.name, "top_k": settings.top_k, "radius_miles": settings.radius_miles,
                     "search_cap": SEARCH_CAP, "recorded": settings.record_dir is not None,
                     "no_cache": settings.no_cache, "command": settings.command},
        "patients": rows, "totals": totals, "averages": averages, "timings_average": timing_avg,
        "by_top_k": by_top_k(rows, settings.top_k), "budget": settings.budget.summary(), "problems": problems,
    }


# ---- what it prints and writes -----------------------------------------------------------
COLUMNS = [("Patient", "title"), ("Searched", "searched"), ("No recruiting site near", "no_open_site"),
           ("Ruled out by code", "ruled_out_by_code"),
           ("Judged", "judged"), ("Likely eligible", "likely_eligible"), ("Needs information", "needs_info"),
           ("Excluded", "excluded"), ("Quote failures", "quote_failures"), ("Seconds", "seconds"),
           ("Model calls", "model_calls"), ("Cents", "cost_usd")]


def _cell(key: str, value) -> str:
    if key == "cost_usd":
        return f"{value * 100:.1f}"
    if key in ("seconds", "read_seconds"):
        return f"{value:.0f}"
    if isinstance(value, float):
        return f"{value:.1f}"
    return str(value)


def table_rows(summary: dict) -> list[list[str]]:
    rows = [[_cell(k, p.get(k, 0)) for _, k in COLUMNS] for p in summary["patients"]]
    rows.append(["Total"] + [_cell(k, summary["totals"].get(k, 0)) for _, k in COLUMNS[1:]])
    avg = summary["averages"]
    rows.append(["Average per patient"] + [
        f"{avg.get(k, 0) * 100:.1f}" if k == "cost_usd" else f"{avg.get(k, 0):.1f}" for _, k in COLUMNS[1:]])
    return rows


def text_table(summary: dict) -> str:
    head = ["Patient", "Searched", "No site", "Code out", "Judged", "Likely", "Needs info", "Excl.", "Quote fail",
            "Seconds", "Calls", "Cents"]
    body = table_rows(summary)
    widths = [max(len(str(r[i])) for r in [head] + body) for i in range(len(head))]
    widths[0] = min(widths[0], 46)
    line = lambda r: "  ".join((str(c)[:widths[0]].ljust(widths[0]) if i == 0 else str(c).rjust(widths[i]))
                               for i, c in enumerate(r))
    return "\n".join([line(head), "  ".join("-" * w for w in widths)] + [line(r) for r in body])


def markdown(summary: dict) -> str:
    s, t, avg = summary["settings"], summary["totals"], summary["averages"]
    cached = t["cache_hits"]
    merged = any(p.get("rescreened_at") for p in summary["patients"])
    command = s.get("command") or f"python -m app --panel --top-k {s['top_k']}"
    lines = [
        f"Made by `{command}` on {summary['made_at_et']} "
        f"(code {summary['code_version'] or 'unknown'}). Judge: {', '.join(s['judges']) or s['judge']}, prompt "
        f"{s['prompt']}; ranker: {s['ranker']}; the best {s['top_k']} of the trials the code rules keep are "
        f"judged; within {s['radius_miles']:.0f} miles; the search reads up to {s['search_cap']:,} trials."
        + (" Each screen was recorded for the replay." if s["recorded"] else " Nothing was recorded for the replay."),
        "",
        "| " + " | ".join(name for name, _ in COLUMNS) + " |",
        "|" + "---|" * len(COLUMNS),
    ]
    lines += ["| " + " | ".join(r) + " |" for r in table_rows(summary)]
    ta = summary["timings_average"]
    lines += [
        "",
        "Searched is every trial found within the radius. Of those, \"No recruiting site near\" had sites inside "
        "the radius but none of them recruiting, and \"Ruled out by code\" failed the patient's age or sex, or "
        "the trial's status; the ranker chose the judged trials from the rest.",
        "",
        f"Time is the screen as the page times it: search, code rules, ranking and judging. On average "
        f"the search took {ta['search']:.1f} s, ranking {ta['rank']:.1f} s ({ta['embedded']:.0f} trials embedded, "
        f"{ta['from_cache']:.0f} from the embedding cache) and judging {ta['judge']:.1f} s. "
        + ("The notes' readings came from the model cache. "
           if all(p.get("reading_cached") for p in summary["patients"]) else
           f"Reading the note before the screen took {avg['read_seconds']:.1f} s more. ")
        + f"Cents are what the model calls cost, reading the note included"
        + (f"; {cached:.0f} of the {t['model_calls']:.0f} calls came from the model cache, so "
           f"{'these screens' if merged else 'this run'} cost "
           f"${t['cost_usd']:.3f} against ${t['list_cost_usd']:.3f} without the cache." if cached else
           f"; every call was new, so time and cost are a first run's: ${t['cost_usd']:.3f} in all."),
        "",
        "Where the judged trials ranked (1 is the ranker's best fit):",
        "",
        "| Patient | Likely eligible | Needs information | Excluded |",
        "|---|---|---|---|",
    ]
    for p in summary["patients"]:
        ranks = {g: [str(x["rank"]) for x in p["trials"] if x["group"] == g]
                 for g in ("likely_eligible", "needs_info", "excluded")}
        lines.append(f"| {p['title']} | " + " | ".join(", ".join(ranks[g]) or "none" for g in ranks) + " |")
    lines += [
        "",
        "With a smaller top_k, from the same ranks and each trial's own calls (time estimated):",
        "",
        "| top_k | Likely eligible kept | Needs information kept | Excluded kept | Cost per patient | Most for one patient | Time per patient | Longest |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in summary["by_top_k"]:
        secs = (f"{row['seconds_per_patient']:.0f} s | {row['most_seconds']:.0f} s"
                if row["seconds_per_patient"] is not None else "n/a (answers from the cache) | n/a")
        lines.append(f"| {row['k']} | {row['likely_eligible']} | {row['needs_info']} | {row['excluded']} | "
                     f"{row['list_cost_usd_per_patient'] * 100:.1f} cents | {row['most_list_cost_usd'] * 100:.1f} cents | "
                     f"{secs} |")
    b = summary["budget"]
    lines += ["", ("Real model calls in the last run into this folder (`--only`): " if merged else
                   "Real model calls in this run: ") + f"${b['spent_usd']:.3f}"
              + (f" of a ${b['max_usd']:.2f} limit" if b["max_usd"] else "")
              + (f"; stopped: {b['stopped']}" if b["stopped"] else "") + "."
              + (" The cents column is each patient's own screen." if merged else "")]
    failed = [p for p in summary["patients"] if p["model_errors"]]
    if failed:
        lines += ["", "Incomplete screens (model calls failed or refused; their rules show as unknown, and "
                  "they were not recorded for the replay): " + "; ".join(
                      f"{p['title']}, {p['model_errors']} calls" for p in failed) + "."]
    cut = [p for p in summary["patients"] if p.get("incomplete_calls")]
    if cut:
        lines += ["", "Answers cut off at the model's output limit (that trial's rules stay unknown): " + "; ".join(
            f"{p['title']}, {p['incomplete_calls']}" for p in cut) + "."]
    again = [p for p in summary["patients"] if p.get("rescreened_at")]
    if again:
        lines += ["", "Screened again later with `--only`: " + "; ".join(
            f"{p['title']} ({replaying.eastern(p['rescreened_at'])})" for p in again) + "."]
    unrecorded = [p for p in summary["patients"] if p.get("not_recorded")]
    if unrecorded:
        lines += ["", "Not recorded for the replay: " + "; ".join(
            f"{p['title']} ({p['not_recorded']})" for p in unrecorded) + "."]
    outside = [p for p in summary["patients"] if p.get("made_up") is False]
    if outside:
        lines += ["", "Written outside the team (published case reports, app/outside_notes.json): " + "; ".join(
            p["title"] for p in outside) + ". Each was searched for its stated condition at its stated ZIP code."]
    if summary["problems"]:
        lines += ["", "Not screened: " + "; ".join(summary["problems"])]
    lines += ["", "Every number is in `summary.json`; every model call is in `model_calls.jsonl` "
              "(`python -m trialsieve cost-report <folder>`)."]
    return "\n".join(lines)


def write(summary: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    readme = out_dir / "README.md"
    block = f"{START}\n{markdown(summary)}\n{END}"
    if readme.exists() and START in (text := readme.read_text()) and END in text:
        head, _, rest = text.partition(START)
        _, _, tail = rest.partition(END)
        readme.write_text(head + block + tail)
    else:
        readme.write_text(f"# The demo panel: every example patient, screened as the page does\n\n{block}\n")


def default_out() -> Path:
    """results/<today in New York>/demo-panel"""
    try:
        from zoneinfo import ZoneInfo

        today = datetime.now(ZoneInfo("America/New_York")).date()
    except Exception:  # noqa: BLE001 - no time zone data
        today = datetime.now().date()
    return REPO_ROOT / "results" / today.isoformat() / "demo-panel"


def main(examples: list[Example], judge_pref: str, top_k: int, out_dir: Path | None, max_usd: float | None,
         record: bool = True, no_cache: bool = False, merge: bool = False, command: str = "") -> dict:
    from .ranker import default_ranker

    ranker = default_ranker()
    settings = Settings(judge_pref=judge_pref, top_k=top_k, record_dir=replaying.RECORDINGS if record else None,
                        no_cache=no_cache, budget=Budget(max_usd), command=command)
    summary = run(examples, settings, ranker, out_dir, merge=merge)
    print()
    print(text_table(summary))
    log = Path(out_dir) / "model_calls.jsonl" if out_dir else None
    if log is not None and log.exists():
        records = [json.loads(line) for line in log.read_text().splitlines() if line.strip()]
        mine = [r for r in records if r["trace_id"] in {p["trace_id"] for p in summary["patients"]}]
        print("\n" + calllog.summary_line(mine))
    if out_dir:
        print(f"Wrote {Path(out_dir) / 'summary.json'} and README.md; model calls in {summary['log']}")
    if record:
        now = set(summary.get("screened_now") or [])
        done = [p for p in summary["patients"] if p.get("recorded") and p["id"] in now]
        print(f"Recorded {len(done)} of the {len(now)} screens in {replaying.RECORDINGS} for --replay")
    if summary["budget"]["stopped"]:
        print(f"Stopped early: {summary['budget']['stopped']}")
    return summary


if __name__ == "__main__":  # pragma: no cover - run through python -m app --panel
    raise SystemExit("Run it as: python -m app --panel")
