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

from .schema import Label, Verdict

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
