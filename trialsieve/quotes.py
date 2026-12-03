"""Check every quote against the patient note, word for word.

A verdict that decides something (met or not met) must quote the note. If the
quote is missing or cannot be found, the verdict becomes unknown, and the
failure is recorded first so the fallback never hides it (plan: "code checks
every quote and logs failures before the fallback hides them").

Matching ignores case, spacing, curly vs straight quotes and dash styles, and
lets a quote skip words with "..." as long as each piece appears in order.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, replace

from .criteria import _NEGATIVE_RULE_RE, is_negative_rule
from .schema import Effect, Kind, Label, Rule, Verdict, effect

_TRANS = str.maketrans({
    "‘": "'", "’": "'", "“": '"', "”": '"',
    "–": "-", "—": "-", "−": "-", " ": " ",
})
_ELLIPSIS_RE = re.compile(r"\s*(?:\.\.\.|…|\[\.\.\.\])\s*")


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(_TRANS).lower()
    return " ".join(text.split())


def quote_in_note(quote: str | None, note: str) -> bool:
    if not quote or not quote.strip():
        return False
    hay = normalize(note)
    pos = 0
    pieces = [p for p in _ELLIPSIS_RE.split(quote.strip().strip("\"'")) if p.strip()]
    if not pieces:
        return False
    for piece in pieces:
        needle = normalize(piece).strip(" .,;:")
        if not needle:
            continue
        found = hay.find(needle, pos)
        if found < 0:
            return False
        pos = found + len(needle)
    return True


@dataclass
class QuoteFailure:
    rule_id: str
    label: str
    quote: str | None
    source: str


def enforce_quotes(verdicts: list[Verdict], note: str) -> tuple[list[Verdict], list[QuoteFailure]]:
    """Return checked verdicts and the list of quote failures found."""
    out: list[Verdict] = []
    failures: list[QuoteFailure] = []
    for v in verdicts:
        if v.label == Label.NOT_APPLICABLE:
            out.append(v)
            continue
        ok = quote_in_note(v.quote, note)
        if v.label in (Label.MET, Label.NOT_MET) and not ok:
            if v.source == "code" and v.quote is None:
                out.append(replace(v, quote_ok=None))  # code rules on trial fields (status) need no quote
                continue
            failures.append(QuoteFailure(v.rule_id, v.label.value, v.quote, v.source))
            why = "no quote given" if not v.quote else "quote not found word for word in the note"
            out.append(replace(
                v,
                label=Label.UNKNOWN,
                original_label=v.label,
                quote_ok=False,
                reason=f"{v.reason} [changed to unknown: {why}]".strip(),
            ))
            continue
        if v.label == Label.UNKNOWN and v.quote and not ok:
            failures.append(QuoteFailure(v.rule_id, v.label.value, v.quote, v.source))
            out.append(replace(v, quote=None, quote_ok=False))
            continue
        out.append(replace(v, quote_ok=ok if v.quote else None))
    return out, failures


# ---- Verdicts that are not clear -------------------------------------------------------
#
# Three narrow checks, each turning a decisive verdict into "unknown" (plan: exclude only on
# a rule clearly not met, or an exclusion clearly met). Each one is logged first.
#
# 1. The reason says the opposite of the label. Dec 2 live demo: "No stage IV (metastatic)
#    breast cancer" came back met with the reason "... so this rule is NOT met".
# 2. The quote negates the rule's own key word while the verdict says the patient has it.
#    TREC 2021 patient 13: "Obstructing urolithiasis" marked met from "a non-obstructing
#    stone in the L ureter".
# 3. A verdict that would exclude the patient rests on a hedged quote. TREC 2021 patient 15:
#    "CT scan showing abscess" marked met from "likely diverticular abscess".

_SAYS_NOT_MET = re.compile(
    r"\bnot\s+(?:been\s+)?met\b|\b(?:does|do|did)\s+not\s+(?:meet|satisfy|fulfil+)\b"
    r"|\bis\s+not\s+(?:satisfied|fulfil+ed)\b|\bfails\s+(?:this|the)\s+(?:rule|criterion|requirement)\b",
    re.I,
)
_SAYS_MET = re.compile(
    r"\b(?:is|are|was|were|has\s+been)\s+met\b"
    r"|\b(?:meets|satisfies|fulfil+s)\s+(?:this|the)\s+(?:rule|criterion|criteria|requirement)\b",
    re.I,
)
_NEGATED_BEFORE = re.compile(r"\b(?:no|not|none|neither|never|nor)\b[^.;]{0,40}$", re.I)


def _says_met(reason: str) -> bool:
    """"... is met" not negated just before ("no other exclusion criteria are met")."""
    return any(not _NEGATED_BEFORE.search(reason[:m.start()]) for m in _SAYS_MET.finditer(reason))


_EXCLUSION_SAYS_NOT = re.compile(r"\b(?:does|do)\s+not\s+apply\b|\b(?:is|would)\s+not\s+(?:be\s+)?excluded\b", re.I)

# Words that make a finding uncertain. "Consistent with" is left out: pathology reports use it
# for a firm diagnosis.
_HEDGE = re.compile(
    r"\b(?:likely|unlikely|possible|possibly|presumed|presumptive|presumably|suspected|suspicious\s+for|"
    r"suspicion\s+of|concern\s+for|concerning\s+for|questionable|probable|probably|might|may\s+have|maybe|"
    r"cannot\s+(?:be\s+)?ruled?\s+out|rule\s+out|r/o)\b|\?",
    re.I,
)


def is_hedged(quote: str | None) -> bool:
    return bool(quote and _HEDGE.search(quote))


# Words that negate what follows in a quote; and the short words that may stand between
# the negation and the rule's key word ("no evidence of active infection").
_NEGATORS = {"no", "not", "non", "without", "denies", "denied", "never"}
_NEGATOR_PAIRS = {("negative", "for"), ("absence", "of"), ("free", "of")}
_FILLERS = {"any", "the", "a", "an", "known", "prior", "recent", "active", "current", "further",
            "obvious", "significant", "evidence", "signs", "sign", "history", "of", "h/o"}
# Rules with a negation or an exception inside are too subtle for this check.
_INNER_NEGATION = re.compile(
    r"\b(?:no|not|non|without|never|neither|nor|none|fail\w*|unable|inability|lack\w*|refractory|"
    r"resistant|intoleran\w*|unresponsive|absence|absent|except|unless|other\s+than|negative|poor\w*|"
    r"inadequate\w*|insufficient\w*|unwilling\w*|incomplete\w*|suboptimal\w*|partial\w*)\b",
    re.I,
)
_GENERIC = {"patients", "patient", "subjects", "subject", "participants", "history", "prior", "previous",
            "known", "other", "including", "following", "current", "currently", "within", "months",
            "weeks", "years", "days", "study", "trial", "treatment", "therapy", "disease", "diseases",
            "condition", "conditions", "diagnosis", "diagnosed", "evidence", "clinical", "clinically",
            "significant", "severe", "documented", "defined", "requiring", "require", "required",
            "should", "would", "could", "their", "there", "which", "these", "those", "after", "before",
            "during", "least", "greater", "higher", "lower", "level", "levels", "presence", "present"}


def _key_prefixes(rule_text: str) -> set[str]:
    words = re.findall(r"[a-z]+", rule_text.lower())
    return {w[:6] for w in words if len(w) >= 5 and w not in _GENERIC}


def _strip_leading_negation(text: str) -> str:
    m = _NEGATIVE_RULE_RE.match(text)
    return text[m.end():] if m else text


def quote_negates_rule(rule: Rule, quote: str | None) -> bool:
    """True when the quote negates one of the rule's key words ("non-obstructing" for
    "Obstructing urolithiasis"). Skips rules with a negation or exception inside."""
    if not quote:
        return False
    body = _strip_leading_negation(rule.text) if is_negative_rule(rule.text) else rule.text
    if _INNER_NEGATION.search(body):
        return False
    keys = _key_prefixes(body)
    if not keys:
        return False
    tokens = re.findall(r"[a-z0-9/]+", normalize(quote))
    i = 0
    while i < len(tokens):
        j = None
        if tokens[i] in _NEGATORS:
            j = i + 1
        elif i + 1 < len(tokens) and (tokens[i], tokens[i + 1]) in _NEGATOR_PAIRS:
            j = i + 2
        if j is not None:
            skipped = 0
            while j < len(tokens) and tokens[j] in _FILLERS and skipped < 3:
                j += 1
                skipped += 1
            if j < len(tokens) and len(tokens[j]) >= 5 and tokens[j][:6] in keys:
                return True
        i += 1
    return False


@dataclass
class VerdictProblem:
    rule_id: str
    label: str
    problem: str  # "reason contradicts label", "quote negates the rule" or "hedged quote would exclude"
    quote: str | None
    reason: str


def check_consistency(verdicts: list[Verdict], rules: list[Rule]) -> tuple[list[Verdict], list[VerdictProblem]]:
    """Turn decisive verdicts that are not clear into unknown; return them and what was wrong.

    Run after `enforce_quotes`: only verdicts that are still met or not met are checked.
    Code rules (age, sex, status) are never touched.
    """
    by_id = {r.id: r for r in rules}
    out: list[Verdict] = []
    problems: list[VerdictProblem] = []
    for v in verdicts:
        rule = by_id.get(v.rule_id)
        problem = verdict_problem(v, rule) if rule is not None and v.source != "code" else None
        if problem is None:
            out.append(v)
            continue
        reason = v.reason or ""
        problems.append(VerdictProblem(v.rule_id, v.label.value, problem, v.quote, reason))
        out.append(replace(v, label=Label.UNKNOWN, original_label=v.label,
                           reason=f"{reason} [changed to unknown: {problem}]".strip()))
    return out, problems


# The problems where the verdict says one thing and its own reason or quote the other.
SELF_CONTRADICTIONS = {"reason contradicts label", "quote negates the rule"}


def verdict_problem(v: Verdict, rule: Rule) -> str | None:
    """Why a decisive verdict is not clear, or None. See the checks listed above."""
    if v.label not in (Label.MET, Label.NOT_MET):
        return None
    reason = v.reason or ""
    if v.label == Label.MET and (_SAYS_NOT_MET.search(reason)
                                 or (rule.kind == Kind.EXCLUSION and _EXCLUSION_SAYS_NOT.search(reason))):
        return "reason contradicts label"
    if v.label == Label.NOT_MET and _says_met(reason) and not _SAYS_NOT_MET.search(reason):
        return "reason contradicts label"
    says_present = (v.label == Label.MET) != is_negative_rule(rule.text)
    if says_present and quote_negates_rule(rule, v.quote):
        return "quote negates the rule"
    if effect(rule.kind, v.label) == Effect.FAILS and is_hedged(v.quote):
        return "hedged quote would exclude"
    return None
