"""Screen one patient note against trials and sort them into three groups.

Order of work for each trial:
1. Hard rules in code (age, sex; status in live mode).
2. If a hard rule already excludes the patient, stop: no model call, no cost.
3. Otherwise split the eligibility text into rules (cached per trial) and ask
   the judge for a verdict on each.
4. Check every quote word for word; a decisive verdict without a real quote
   becomes "unknown". So does one that is not clear: its reason says the
   opposite of its label, its quote negates the rule's key word, or it would
   exclude the patient on a hedged quote ("likely", "possible").
5. Group the trial:
   - excluded: at least one rule rules the patient out, with a quote;
   - needs_info: nothing rules them out, but inclusion rules are still open, or a rule
     that a first reading said excludes the patient was left open on a closer look;
   - likely_eligible: nothing rules them out and every inclusion rule is met (the
     Policy sets how many open inclusion rules are allowed).
   Unknown never excludes (plan, workstream 2).
"""
from __future__ import annotations

import os
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Callable

from .criteria import SplitResult, is_routine_check, split_trial
from .hard_rules import run_hard_rules
from .judge import Judge
from .quotes import QuoteFailure, VerdictProblem, check_consistency, enforce_quotes
from .schema import Effect, Group, Kind, Label, Rule, TrialScreen, Verdict, effect
from .trial import Trial

GROUP_ORDER = {Group.LIKELY_ELIGIBLE: 0, Group.NEEDS_INFO: 1, Group.EXCLUDED: 2}


# Settings for "likely eligible" (a product decision; see results/2026-12-03/judge/README.md).
LIKELY_SETTINGS = {
    "strict": {},  # every inclusion rule met (the default)
    "routine": {"routine_checks_open": True},  # open rules may only be routine chart checks
    "one_open": {"max_open_inclusion": 1},  # at most one inclusion rule left open
}


@dataclass
class Policy:
    """How strict "likely eligible" is. A product decision; tune it on dev data."""

    max_open_inclusion: int = 0  # more open inclusion rules than this -> needs_info
    open_exclusion_blocks: bool = False  # True: any open exclusion rule -> needs_info
    routine_checks_open: bool = False  # True: open routine chart checks (labs, consent...) do not count
    skip_model_when_code_excludes: bool = True
    check_recruiting: bool = False  # live mode only; TREC trials are a 2021 snapshot

    @classmethod
    def likely(cls, setting: str = "strict", **kw) -> "Policy":
        """A Policy from a named "likely eligible" setting (LIKELY_SETTINGS) plus overrides."""
        if setting not in LIKELY_SETTINGS:
            raise ValueError(f"unknown setting {setting!r}; choose from {', '.join(LIKELY_SETTINGS)}")
        return cls(**{**LIKELY_SETTINGS[setting], **kw})


@dataclass
class ScreenRun:
    screens: list[TrialScreen]
    quote_failures: list[tuple[str, QuoteFailure]] = field(default_factory=list)  # (nct_id, failure)
    model_calls: int = 0
    verdict_problems: list[tuple[str, VerdictProblem]] = field(default_factory=list)  # (nct_id, problem)


class SplitCache:
    """Split each trial once and reuse it for every patient."""

    def __init__(self) -> None:
        self._cache: dict[str, SplitResult] = {}

    def get(self, trial: Trial) -> SplitResult:
        if trial.nct_id not in self._cache:
            self._cache[trial.nct_id] = split_trial(trial)
        return self._cache[trial.nct_id]


def decide(rules: list[Rule], verdicts: list[Verdict], policy: Policy) -> tuple[Group, list[str], list[str]]:
    kinds = {r.id: r for r in rules}
    why, open_inc, open_exc, doubted = [], [], [], []
    for v in verdicts:
        rule = kinds[v.rule_id]
        eff = effect(rule.kind, v.label)
        if eff == Effect.FAILS:
            why.append(rule.display())
        elif eff == Effect.OPEN and v.source != "skipped":
            (open_inc if rule.kind == Kind.INCLUSION else open_exc).append(rule.display())
            if v.original_label is not None and effect(rule.kind, v.original_label) == Effect.FAILS:
                doubted.append(rule.display())  # excluded on a first reading, not clearly
    if why:
        return Group.EXCLUDED, why, []
    to_check = doubted + [x for x in open_inc + open_exc if x not in doubted]
    counted = [x for x in open_inc if not (policy.routine_checks_open and is_routine_check(x))]
    if doubted or len(counted) > policy.max_open_inclusion or (policy.open_exclusion_blocks and open_exc):
        return Group.NEEDS_INFO, [], to_check
    return Group.LIKELY_ELIGIBLE, [], to_check


def screen_trial(note: str, trial: Trial, judge: Judge, policy: Policy | None = None,
                 cache: SplitCache | None = None, run: ScreenRun | None = None, facts=None) -> TrialScreen:
    """`facts`: the patient's age and sex for the code rules (patient.Reading); None reads the note."""
    policy = policy or Policy()
    cache = cache or SplitCache()
    code = run_hard_rules(note, trial, check_recruiting=policy.check_recruiting, facts=facts)
    rules = [r for r, _ in code]
    verdicts = [v for _, v in code]
    split = cache.get(trial)
    code_fails = any(effect(r.kind, v.label) == Effect.FAILS for r, v in code)
    if code_fails and policy.skip_model_when_code_excludes:
        model_verdicts = [Verdict(r.id, Label.UNKNOWN, None, "Not judged: a code rule already excludes.", "skipped")
                          for r in split.rules]
    else:
        model_verdicts = judge.judge(note, trial, split.rules) if split.rules else []
        if run is not None and split.rules:
            run.model_calls += 1
    rules += split.rules
    checked, failures = enforce_quotes(verdicts + model_verdicts, note)
    checked, problems = check_consistency(checked, rules)
    if run is not None:
        run.quote_failures.extend((trial.nct_id, f) for f in failures)
        run.verdict_problems.extend((trial.nct_id, p) for p in problems)
    group, why, to_check = decide(rules, checked, policy)
    return TrialScreen(trial.nct_id, trial.title, group, rules, checked, why, to_check, judge=judge.name)


def _counter(progress: Callable[[int, int], None] | None, total: int) -> Callable[[], None]:
    """What to call as each trial finishes: `progress(done, total)`, in order, from any thread.
    `progress(0, total)` is called here, before the first trial."""
    if progress is None:
        return lambda: None
    lock, done = threading.Lock(), [0]
    progress(0, total)

    def tick() -> None:
        with lock:
            done[0] += 1
            progress(done[0], total)

    return tick


def screen_patient(note: str, trials: list[Trial], judge: Judge, policy: Policy | None = None,
                   cache: SplitCache | None = None, workers: int | None = None,
                   progress: Callable[[int, int], None] | None = None, facts=None) -> ScreenRun:
    """Screen every trial; model calls run `workers` at a time (TRIALSIEVE_WORKERS, default 4).

    One call per trial takes a few seconds, so twenty trials one after another would
    take most of the two minutes the plan allows per patient. `progress(done, total)`, when
    given, hears 0 first and then each trial as it finishes (the app's "7 of 15 trials checked").
    `facts`: the patient's age and sex for the code rules (patient.Reading, perhaps with what
    the coordinator entered); None reads them from the note.
    """
    run = ScreenRun([])
    cache = cache or SplitCache()
    workers = workers or int(os.environ.get("TRIALSIEVE_WORKERS", "4"))
    tick = _counter(progress, len(trials))
    if workers <= 1 or len(trials) <= 1:
        for t in trials:
            run.screens.append(screen_trial(note, t, judge, policy, cache, run, facts=facts))
            tick()
    else:
        for t in trials:  # split up front, so threads only read the cache
            cache.get(t)
        parts = [ScreenRun([]) for _ in trials]

        def one(tp) -> TrialScreen:
            screened = screen_trial(note, tp[0], judge, policy, cache, tp[1], facts=facts)
            tick()
            return screened

        with ThreadPoolExecutor(max_workers=workers) as pool:
            run.screens = list(pool.map(one, zip(trials, parts)))
        for p in parts:
            run.model_calls += p.model_calls
            run.quote_failures.extend(p.quote_failures)
            run.verdict_problems.extend(p.verdict_problems)
    run.screens.sort(key=lambda s: (GROUP_ORDER[s.group], len(s.to_check)))
    return run
