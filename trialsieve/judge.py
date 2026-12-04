"""The rule-by-rule judge: an interface, a mock, a replay, and the LLM version.

`LLMJudge` builds the prompt and parses the answer; the call itself is a
function you pass in (`client`). `gemini.GeminiClient` is the real one (Gemini
API key or Vertex AI), and `gemini.make_judge()` picks it whenever model access
is set up, so tests keep running with fake clients and no network.

Each prompt owns its answer format. `prompts/<name>.txt` is the prompt;
`prompts/<name>.schema.json`, when present, replaces the client's default
answer schema (the v3 check uses it so the model writes its reason before its
label). Prompts listed in `NEGATIVE_TAGS` mark rules written in the negative
("No brain stem tumors") in the rule list.

`judge_v3` is two steps (`TWO_STEP`): prompt v2 judges every rule, then a check
prompt looks again, with only those rules in view, at each verdict that would
exclude the patient. The trial is excluded only when both readings say so.
`judge_v4` is the same with a revised check prompt (opt-in; see `TWO_STEP`).

A trial with more rules than one answer can hold (`MAX_RULES_PER_CALL`) is judged
in parts, with the same prompt, and the verdicts are merged; both steps do this.
"""
from __future__ import annotations

import inspect
import json
import os
import re
import time
import types
import uuid
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Callable, Protocol

from .criteria import is_negative_rule
from .quotes import SELF_CONTRADICTIONS, quote_in_note, verdict_problem
from .schema import Effect, Kind, Label, Rule, Verdict, effect
from .trial import Trial

PROMPT_DIR = Path(__file__).parent / "prompts"

# Prompts whose rule list marks negative rules. v1 and v2 stay byte for byte as they were,
# so their cached answers still match.
NEGATIVE_TAGS = {"judge_v3_check", "judge_v4_check"}

# Two-step versions: (prompt that judges every rule, prompt that re-checks exclusions).
# v4 (Dec 4, opt-in) keeps v3's steps and changes only the check prompt: a finding counts
# against a rule only if it cannot be true together with what the rule asks for, a list in the
# note is not complete unless it says so, and a diagnosis does not rule out a second condition
# the note's signs point to. It targets the two missing-fact failures that hid an eligible
# trial. Measured: the treatment-history case unknown in 4 of 4 samples (v3: 3 of 4), the
# second-diagnosis case in 2 of 4 (v3: 0 of 4); but physician agreement 560 against 563 of
# 1,014 criteria, and on dev patients 1-20 eligible trials excluded 35 against 34 of 129. Not
# better on balance, so v3 stays the default (results/2026-12-04/missing_fact).
TWO_STEP = {"judge_v3": ("judge_v2", "judge_v3_check"), "judge_v4": ("judge_v2", "judge_v4_check")}

# The prompt the app and every eval use unless told otherwise. v3 replaced v2 on Dec 3: on the
# 55 dev patients nobody had looked at (21-75) it wrongly excluded 15.6% of expert-eligible
# trials against v2's 22.9% (paired -7.3 points, 95% CI -10.1 to -5.1), kept "excluded shown as
# likely eligible" at 4.9%, caught fewer expert-excluded trials (70.8% against 75.6%), and
# costs 0.8 cents more per patient (results/2026-12-03/judge). Hiding a trial the patient could
# join is the costlier mistake for a coordinator, so v3 wins.
DEFAULT_PROMPT = "judge_v3"

# The most rules one model call judges. A trial with more is judged in parts of at most this
# many rules, in order and as even as possible, and the verdicts are merged. A trial with this
# many or fewer gets the same single call as before, so its cached answer still applies.
# Chosen from the data on Dec 3, 2026: an answer must fit in the client's 8,192 output tokens
# (gemini.py). Of the 791 judge answers in the model cache with 15 or more rules, none used more
# than 81 output tokens per rule (the demo panel's long notes; TREC notes average 57), so 80
# rules need at most about 6,500 tokens, 79% of the limit. The largest complete answer had 72
# rules. Only 4 of the dev run's 1,500 pairs (83 to 93 rules, none answered yet) and 1 of the
# panel's 160 judged trials (NCT04802759: 147 rules, cut off at the limit) have more than 80.
MAX_RULES_PER_CALL = 80


def chunk_rules(rules: list[Rule], limit: int = MAX_RULES_PER_CALL) -> list[list[Rule]]:
    """The rules in order, in the fewest parts of at most `limit` rules, as even as possible.

    80 rules or fewer stay one part; 147 make two parts of 74 and 73.
    """
    limit = max(1, limit)
    if len(rules) <= limit:
        return [rules]
    count = -(-len(rules) // limit)
    size, extra = divmod(len(rules), count)
    parts, start = [], 0
    for i in range(count):
        end = start + size + (1 if i < extra else 0)
        parts.append(rules[start:end])
        start = end
    return parts


def load_answer_schema(prompt_version: str) -> dict | None:
    path = PROMPT_DIR / f"{prompt_version}.schema.json"
    return json.loads(path.read_text()) if path.exists() else None


class _Variant:
    """The same client with a few settings changed (answer schema, model, log labels).

    Everything else is read from and written to the original object, so state it shares
    across calls stays one: the call log and its trace id, retry pauses, the evals'
    budget. Its methods run with the variant as `self`, so they see the changed settings.
    """

    def __init__(self, base: object, overrides: dict):
        object.__setattr__(self, "_base", base)
        object.__setattr__(self, "_over", overrides)

    def __getattr__(self, name: str):
        over = object.__getattribute__(self, "_over")
        if name in over:
            return over[name]
        base = object.__getattribute__(self, "_base")
        raw = inspect.getattr_static(type(base), name, None)
        if isinstance(raw, types.FunctionType):
            return types.MethodType(raw, self)
        return getattr(base, name)

    def __setattr__(self, name: str, value) -> None:
        over = object.__getattribute__(self, "_over")
        if name in over:
            over[name] = value
        else:
            setattr(object.__getattribute__(self, "_base"), name, value)

    def __call__(self, prompt: str):
        base = object.__getattribute__(self, "_base")
        return type(base).__call__(self, prompt)


def client_variant(client, **settings):
    """`client` with some settings changed, for one step or prompt; the original is untouched.

    Only settings the client has are changed. A wrapper that holds the real client in
    `.client` (the evals' MeteredClient) keeps its own state and gets a variant inside.
    A variant of a variant is one variant of the original, with both sets of changes.
    """
    if isinstance(client, _Variant):
        base = object.__getattribute__(client, "_base")
        over = dict(object.__getattribute__(client, "_over"))
    else:
        base, over = client, {}
    inner = over.get("client", getattr(base, "client", None))
    if inner is not None and callable(inner):
        over["client"] = client_variant(inner, **settings)
        if "model" in settings and hasattr(base, "model"):
            over["model"] = settings["model"]
        return _Variant(base, over)
    over.update({k: v for k, v in settings.items() if hasattr(base, k)})
    if "model" in over:
        # What one model's API refused, or a rate-limit pause, says nothing about another
        # model: keep those apart (a shared one sent v2's calls without their thinking setting).
        over.update({k: v for k, v in (("_dropped", set()), ("_pause_until", 0.0)) if hasattr(base, k)})
    return _Variant(base, over) if over else client


class Judge(Protocol):
    name: str

    def judge(self, note: str, trial: Trial, rules: list[Rule]) -> list[Verdict]: ...


class MockJudge:
    """Says "unknown" to every rule. Lets the whole pipeline run with no model."""

    name = "mock"

    def judge(self, note: str, trial: Trial, rules: list[Rule]) -> list[Verdict]:
        return [Verdict(r.id, Label.UNKNOWN, None, "Mock judge: no model call.", "mock") for r in rules]


class RecordedJudge:
    """Replays saved verdicts: hand labels, or cached model answers.

    File format: JSON lines, one verdict per line, with keys patient_id,
    nct_id, rule_id, label, quote, reason. Rules with no saved verdict get
    "unknown".
    """

    name = "recorded"

    def __init__(self, rows: dict[tuple[str, str], Verdict], patient_id: str | None = None):
        self.rows = rows  # (nct_id, rule_id) -> Verdict, for one patient
        self.patient_id = patient_id

    @classmethod
    def from_jsonl(cls, path: str | Path, patient_id: str) -> "RecordedJudge":
        rows: dict[tuple[str, str], Verdict] = {}
        for line in Path(path).read_text().splitlines():
            if not line.strip():
                continue
            d = json.loads(line)
            if d.get("patient_id") != patient_id:
                continue
            rows[(d["nct_id"], d["rule_id"])] = Verdict(
                d["rule_id"], Label(d["label"]), d.get("quote"), d.get("reason", ""), "recorded"
            )
        return cls(rows, patient_id)

    @classmethod
    def from_csv(cls, path: str | Path, patient_id: str) -> "RecordedJudge":
        """Read a filled-in label sheet (see `python -m trialsieve label-sheet`)."""
        import csv

        rows: dict[tuple[str, str], Verdict] = {}
        with open(path, newline="") as f:
            for d in csv.DictReader(f):
                label = (d.get("label") or "").strip().lower().replace(" ", "_")
                if d.get("patient_id") != patient_id or not label:
                    continue
                rows[(d["nct_id"], d["rule_id"])] = Verdict(
                    d["rule_id"], Label(label), (d.get("quote") or "").strip() or None,
                    (d.get("comment") or "").strip(), "recorded")
        return cls(rows, patient_id)

    def judge(self, note: str, trial: Trial, rules: list[Rule]) -> list[Verdict]:
        out = []
        for r in rules:
            v = self.rows.get((trial.nct_id, r.id))
            out.append(v if v else Verdict(r.id, Label.UNKNOWN, None, "No saved verdict.", "recorded"))
        return out


@dataclass
class Trace:
    """What one model call cost and returned; LLMOps logging can store these.

    Token counts are filled when the client returns them (`gemini.Reply` does);
    `cached` means the answer came from the disk cache, so the call cost nothing.
    """

    trace_id: str
    nct_id: str
    prompt_version: str
    model: str
    prompt_chars: int
    response_chars: int
    seconds: float
    parse_problems: list[str] = field(default_factory=list)
    rules: int = 0
    input_tokens: int | None = None
    output_tokens: int | None = None
    thinking_tokens: int | None = None
    cached: bool = False
    error: str | None = None
    step: str = "judge"  # "judge" (every rule) or "check" (second look at exclusions)

    def to_dict(self) -> dict:
        from dataclasses import asdict

        return asdict(self)


_LABELS = {
    "met": Label.MET, "not_met": Label.NOT_MET, "not met": Label.NOT_MET,
    "unknown": Label.UNKNOWN, "not_applicable": Label.NOT_APPLICABLE, "not applicable": Label.NOT_APPLICABLE,
    # TrialGPT's label words, in case a prompt borrows them
    "included": Label.MET, "not included": Label.NOT_MET, "excluded": Label.MET, "not excluded": Label.NOT_MET,
    "not enough information": Label.UNKNOWN, "no relevant information": Label.UNKNOWN,
}


class LLMJudge:
    """One model call per trial: all rules at once (in parts for a very long trial), JSON out.

    `client(prompt)` returns the model's text, or an object with `.text` and token
    counts (`gemini.Reply`). A call that fails after the client's retries does not
    stop the screen: every rule of that trial comes back unknown, and the trace
    keeps the error so the page and the logs can say so.

    A trial with more than `max_rules` rules (default `MAX_RULES_PER_CALL`) is judged in
    parts (`chunk_rules`), one call each, with the same prompt and only that part's rules
    listed; the verdicts are merged in rule order. A failed or cut-off part leaves only
    its own rules unknown.

    For a two-step version (`TWO_STEP`), a second call per trial re-judges the rules
    the first call marked as excluding the patient (only those whose quote is in the
    note: the others become unknown anyway), and any decisive verdict that contradicts
    itself. The second reading replaces the first for those rules. Trials with
    nothing to check cost one call, as before. The check reads the merged verdicts of
    every part and is itself split the same way when it has more than `max_rules` rules.
    """

    def __init__(self, client: Callable[[str], object], model: str = "unset", prompt_version: str = "judge_v1",
                 _step: str = "judge", max_rules: int = MAX_RULES_PER_CALL):
        self.model = model
        self.prompt_version = prompt_version
        self.max_rules = max_rules
        first, check = TWO_STEP.get(prompt_version, (prompt_version, None))
        self.prompt_name = first  # the prompt file this judge fills in
        self.template = (PROMPT_DIR / f"{first}.txt").read_text()
        self.schema = load_answer_schema(first)
        given = client
        if self.schema is not None:
            client = client_variant(client, schema=self.schema)
        thinking = os.environ.get("TRIALSIEVE_THINKING")  # e.g. "low" for a model that refuses "minimal"
        if thinking and _step == "judge":
            client = client_variant(client, thinking_level=thinking)
        self.client = client
        self.step = _step
        self.traces: list[Trace] = []
        self.name = f"model:{model}"
        self.checker: LLMJudge | None = None
        if check:
            # TRIALSIEVE_CHECK_MODEL runs only the check step on another model (a stronger one
            # costs little there: few rules per call, and only for trials that would be excluded);
            # TRIALSIEVE_CHECK_THINKING sets its thinking level (default: TRIALSIEVE_THINKING).
            check_model = os.environ.get("TRIALSIEVE_CHECK_MODEL") or model
            settings = {"step": "check", "prompt_version": check}
            if check_model != model:
                settings["model"] = check_model
            check_thinking = os.environ.get("TRIALSIEVE_CHECK_THINKING") or thinking
            if check_thinking:  # e.g. "low" where "minimal" is refused
                settings["thinking_level"] = check_thinking
            self.checker = LLMJudge(client_variant(given, **settings), check_model, check, _step="check",
                                    max_rules=max_rules)
            self.checker.traces = self.traces  # one log for both steps
            self.checker.name = f"model:{check_model}, checked"

    def build_prompt(self, note: str, trial: Trial, rules: list[Rule]) -> str:
        lines = []
        mark_negative = self.prompt_name in NEGATIVE_TAGS
        for r in rules:
            tag = "INCLUSION" if r.kind == Kind.INCLUSION else "EXCLUSION"
            extra = " [alternatives: one is enough]" if r.group == "any" else ""
            if mark_negative and is_negative_rule(r.text):
                extra += " [negative]"
            lines.append(f"- {r.id} ({tag}){extra}: {r.display()}")
        return (
            self.template.replace("{{TITLE}}", trial.title or trial.nct_id)
            .replace("{{CONDITIONS}}", ", ".join(trial.conditions) or "not listed")
            .replace("{{CRITERIA}}", criteria_for_prompt(trial))
            .replace("{{RULES}}", "\n".join(lines))
            .replace("{{NOTE}}", note.strip())
        )

    def parse(self, text: str, rules: list[Rule]) -> tuple[list[Verdict], list[str]]:
        """Turn the model's answer into one verdict per rule, never crashing."""
        problems: list[str] = []
        data = _first_json(text)
        items = data.get("verdicts") if isinstance(data, dict) else data if isinstance(data, list) else None
        if not isinstance(items, list):
            problems.append("no JSON list of verdicts")
            items = []
        by_id: dict[str, Verdict] = {}
        known = {r.id for r in rules}
        for it in items:
            if not isinstance(it, dict):
                problems.append("verdict is not an object")
                continue
            rid = str(it.get("rule_id", "")).strip()
            if rid not in known:
                problems.append(f"unknown rule id {rid!r}")
                continue
            label = _LABELS.get(str(it.get("label", "")).strip().lower())
            if label is None:
                problems.append(f"bad label {it.get('label')!r} for {rid}")
                label = Label.UNKNOWN
            quote = it.get("quote") or None
            by_id[rid] = Verdict(rid, label, str(quote) if quote else None, str(it.get("reason", "")), self.name)
        out = []
        for r in rules:
            if r.id in by_id:
                out.append(by_id[r.id])
            else:
                problems.append(f"no verdict for {r.id}")
                out.append(Verdict(r.id, Label.UNKNOWN, None, "The model gave no verdict for this rule.", self.name))
        return out, problems

    def judge(self, note: str, trial: Trial, rules: list[Rule]) -> list[Verdict]:
        verdicts = self._judge_all(note, trial, rules)
        if self.checker is None or not verdicts:
            return verdicts
        kinds = {r.id: r for r in rules}
        to_check = [kinds[v.rule_id] for v in verdicts if self._needs_check(v, kinds[v.rule_id], note)]
        if not to_check:
            return verdicts
        second = {v.rule_id: v for v in self.checker._judge_all(note, trial, to_check)}
        out = []
        for v in verdicts:
            c = second.get(v.rule_id)
            if c is None:
                out.append(v)
                continue
            first = f"[first reading: {v.label.value.replace('_', ' ')}]"
            kind = kinds[v.rule_id].kind
            if effect(kind, v.label) == Effect.FAILS and effect(kind, c.label) != Effect.FAILS:
                # The second reading does not confirm the exclusion: keep the doubt visible, so
                # the rule is checked first and the trial never shows as likely eligible.
                c = replace(c, original_label=v.label, reason=f"{c.reason} {first}".strip())
            elif c.label != v.label:
                c = replace(c, reason=f"{c.reason} {first}".strip())
            out.append(c)
        return out

    @staticmethod
    def _needs_check(v: Verdict, rule: Rule, note: str) -> bool:
        """A second look for every verdict that would exclude the patient (with a real quote),
        and for any decisive verdict that contradicts itself (Dec 2 demo: "No stage IV" met,
        with the reason "this rule is NOT met")."""
        if effect(rule.kind, v.label) == Effect.FAILS and quote_in_note(v.quote, note):
            return True
        return verdict_problem(v, rule) in SELF_CONTRADICTIONS

    def _judge_all(self, note: str, trial: Trial, rules: list[Rule]) -> list[Verdict]:
        """One verdict per rule, in rule order: one call when the rules fit (`max_rules`), as
        always, else one call per part (`chunk_rules`)."""
        return [v for part in chunk_rules(rules, self.max_rules) for v in self._call(note, trial, part)]

    def _call(self, note: str, trial: Trial, rules: list[Rule]) -> list[Verdict]:
        if not rules:
            return []
        prompt = self.build_prompt(note, trial, rules)
        start = time.perf_counter()
        error = None
        try:
            answer = self.client(prompt)
        except Exception as e:  # noqa: BLE001 - one failed call must not sink the whole screen
            answer, error = "", f"{type(e).__name__}: {e}"
        seconds = time.perf_counter() - start
        text = answer if isinstance(answer, str) else str(getattr(answer, "text", "") or "")
        if error:
            verdicts = [Verdict(r.id, Label.UNKNOWN, None, "The model call failed, so this rule was not judged.",
                                self.name) for r in rules]
            problems = ["model call failed"]
        else:
            verdicts, problems = self.parse(text, rules)
            problems += list(getattr(answer, "notes", []) or [])
        self.traces.append(Trace(
            uuid.uuid4().hex[:12], trial.nct_id, self.prompt_name, self.model, len(prompt), len(text),
            round(seconds, 3), problems, rules=len(rules),
            input_tokens=getattr(answer, "input_tokens", None), output_tokens=getattr(answer, "output_tokens", None),
            thinking_tokens=getattr(answer, "thinking_tokens", None), cached=bool(getattr(answer, "cached", False)),
            error=error, step=self.step))
        return verdicts


def answer_problem(text: str) -> str | None:
    """Why a judge answer holds no verdict at all, or None when it holds one.

    The judge never asks about zero rules, so a real answer has at least one verdict with a
    rule id (each of the 2,923 cached answers on Dec 3, 2026 did). `evaluate --batch` keeps
    an answer that fails this out of the cache: Batch Mode sent back {"verdicts": [null]}
    for inline requests on Dec 3 (batch.py).
    """
    data = _first_json(text)
    items = data.get("verdicts") if isinstance(data, dict) else data if isinstance(data, list) else None
    if not isinstance(items, list):
        return "no JSON list of verdicts"
    if not any(isinstance(it, dict) and it.get("rule_id") for it in items):
        return "no verdict with a rule id"
    return None


def criteria_for_prompt(trial: Trial, limit: int = 12000) -> str:
    """The trial's own eligibility text, compacted, so the model can see lists and cohorts.

    The splitter cannot always tell a list of alternatives from separate rules (the TREC
    files lose the indentation), so prompts from judge_v2 on show the original text too.
    """
    if trial.inclusion_text or trial.exclusion_text:
        text = (f"Inclusion criteria:\n{(trial.inclusion_text or '').strip()}\n\n"
                f"Exclusion criteria:\n{(trial.exclusion_text or '').strip()}")
    else:
        text = (trial.criteria_text or "").strip()
    text = "\n".join(line.strip() for line in text.splitlines() if line.strip())
    return text if len(text) <= limit else text[:limit] + "\n[... cut for length]"


def _first_json(text: str):
    """The first JSON object or list in a model answer (code fences allowed)."""
    text = re.sub(r"```(?:json)?", "", text)
    decoder = json.JSONDecoder()
    for m in re.finditer(r"[\[{]", text):
        try:
            return decoder.raw_decode(text[m.start():])[0]
        except json.JSONDecodeError:
            continue
    return None
