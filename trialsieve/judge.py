"""The rule-by-rule judge: an interface, a mock, a replay, and the LLM version.

No model is called in this draft. `LLMJudge` builds the prompt and parses
the answer; the actual call is a function you pass in (`client`), so we can
plug in Gemini Flash-Lite on Vertex AI once the class credits are confirmed,
and test everything else today with a fake client.
"""
from __future__ import annotations

import json
import re
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Protocol

from .schema import Kind, Label, Rule, Verdict
from .trial import Trial

PROMPT_DIR = Path(__file__).parent / "prompts"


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
    """What one model call cost and returned; LLMOps logging can store these."""

    trace_id: str
    nct_id: str
    prompt_version: str
    model: str
    prompt_chars: int
    response_chars: int
    seconds: float
    parse_problems: list[str] = field(default_factory=list)


_LABELS = {
    "met": Label.MET, "not_met": Label.NOT_MET, "not met": Label.NOT_MET,
    "unknown": Label.UNKNOWN, "not_applicable": Label.NOT_APPLICABLE, "not applicable": Label.NOT_APPLICABLE,
    # TrialGPT's label words, in case a prompt borrows them
    "included": Label.MET, "not included": Label.NOT_MET, "excluded": Label.MET, "not excluded": Label.NOT_MET,
    "not enough information": Label.UNKNOWN, "no relevant information": Label.UNKNOWN,
}


class LLMJudge:
    """One model call per trial: all rules at once, JSON out."""

    def __init__(self, client: Callable[[str], str], model: str = "unset", prompt_version: str = "judge_v1"):
        self.client = client
        self.model = model
        self.prompt_version = prompt_version
        self.template = (PROMPT_DIR / f"{prompt_version}.txt").read_text()
        self.traces: list[Trace] = []
        self.name = f"model:{model}"

    def build_prompt(self, note: str, trial: Trial, rules: list[Rule]) -> str:
        lines = []
        for r in rules:
            tag = "INCLUSION" if r.kind == Kind.INCLUSION else "EXCLUSION"
            extra = " [alternatives: one is enough]" if r.group == "any" else ""
            lines.append(f"- {r.id} ({tag}){extra}: {r.display()}")
        return (
            self.template.replace("{{TITLE}}", trial.title or trial.nct_id)
            .replace("{{CONDITIONS}}", ", ".join(trial.conditions) or "not listed")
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
        if not rules:
            return []
        prompt = self.build_prompt(note, trial, rules)
        start = time.perf_counter()
        answer = self.client(prompt)
        seconds = time.perf_counter() - start
        verdicts, problems = self.parse(answer, rules)
        self.traces.append(Trace(uuid.uuid4().hex[:12], trial.nct_id, self.prompt_version, self.model,
                                 len(prompt), len(answer), round(seconds, 3), problems))
        return verdicts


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
