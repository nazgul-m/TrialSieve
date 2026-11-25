"""Read age and sex from a free-text patient note, with the exact words used.

No model: these feed the hard rules, which must not depend on one. Every
fact keeps the words it came from so the screen can quote them.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_UNIT_YEARS = {"y": 1.0, "m": 1 / 12, "w": 7 / 365.25, "d": 1 / 365.25}

# "45-year-old", "44 year old", "57-year old", "70 year-old", "5 months old",
# "3-day-old", "32 yo", "55yo", "70 y/o", "22 y.o.", "41 year man"
_AGE_RE = re.compile(
    r"(?<![\d.])(?P<num>\d{1,3}(?:\.\d)?)\s*-?\s*"
    r"(?:(?P<unit>years?|yrs?|months?|mos?|weeks?|wks?|days?)\s*-?\s*(?P<old>old)\b"
    r"|(?P<yo>yo|y/o|y\.o\.|yr\.?\s*old)(?![a-z])"
    r"|(?P<yunit>years?|yrs?|months?|weeks?|days?)\s+(?=(?:man|woman|male|female|boy|girl|gentleman|lady|infant|baby)\b))",
    re.I,
)
# "48 M with ...", "74M hx ...", "60 yo M", "22yo F" at the start of a note
_BARE_RE = re.compile(r"^\W*(?:(?:pt|patient)\s+is\s+an?\s+)?(?P<num>\d{1,3})\s*(?:yo|y/o)?\s*(?P<sex>[MF])\b", re.I)
_DECADE_RE = re.compile(r"\bin\s+(?:his|her|their)\s+(?:early\s+|mid\s+|late\s+)?(?P<dec>[1-9]0)'?s\b", re.I)

_SEX_WORDS = {
    "female": "FEMALE", "woman": "FEMALE", "girl": "FEMALE", "lady": "FEMALE",
    "male": "MALE", "man": "MALE", "boy": "MALE", "gentleman": "MALE",
}
_SEX_RE = re.compile(r"\b(female|woman|girl|lady|male|man|boy|gentleman)\b", re.I)
_SEX_LETTER_RE = re.compile(r"\b\d{1,3}\s*(?:yo|y/o|y\.o\.|-?year-?old)?\s*(?P<l>[MF])\b")
_HE_RE = re.compile(r"\b(he|his|him)\b", re.I)
_SHE_RE = re.compile(r"\b(she|her|hers)\b", re.I)


@dataclass
class Fact:
    value: object  # age: (low, high) in years, high exclusive-ish; sex: "FEMALE" or "MALE"
    quote: str  # the exact words from the note
    basis: str = "explicit"  # "explicit" or "pronouns"


def extract_age(note: str) -> Fact | None:
    """Earliest stated age, as a (low, high) range in years."""
    found: list[tuple[int, Fact]] = []
    for m in _AGE_RE.finditer(note):
        unit = (m.group("unit") or m.group("yunit") or "y").lower()
        if m.group("yo"):
            unit = "y"
        num = float(m.group("num"))
        step = _UNIT_YEARS[unit[0]]
        low = num * step
        # "45-year-old" means 45.0 up to (not including) 46; "5 months old" means 5 to 6 months
        high = (num + 1) * step - 1e-9 if num == int(num) else low
        if high > 120:
            continue
        found.append((m.start(), Fact((low, high), m.group(0).strip())))
    bm = _BARE_RE.match(note)
    if bm:
        num = float(bm.group("num"))
        found.append((bm.start("num"), Fact((num, num + 1 - 1e-9), note[bm.start("num") : bm.end()].strip())))
    dm = _DECADE_RE.search(note)
    if dm:
        dec = float(dm.group("dec"))
        found.append((dm.start(), Fact((dec, dec + 10 - 1e-9), dm.group(0))))
    if not found:
        return None
    return min(found, key=lambda x: x[0])[1]


def extract_sex(note: str) -> Fact | None:
    """Sex from explicit words first ("woman", "48 M"), then from pronouns."""
    head = note[:200]
    lm = _SEX_LETTER_RE.search(head)
    wm = _SEX_RE.search(note)
    candidates = []
    if lm:
        candidates.append((lm.start("l"), Fact("FEMALE" if lm.group("l") == "F" else "MALE", lm.group(0).strip())))
    if wm:
        candidates.append((wm.start(), Fact(_SEX_WORDS[wm.group(1).lower()], wm.group(0))))
    if candidates:
        return min(candidates, key=lambda x: x[0])[1]
    he = list(_HE_RE.finditer(note))
    she = list(_SHE_RE.finditer(note))
    if len(he) >= 2 and not she:
        return Fact("MALE", _snippet(note, he[0].start()), basis="pronouns")
    if len(she) >= 2 and not he:
        return Fact("FEMALE", _snippet(note, she[0].start()), basis="pronouns")
    return None


def _snippet(note: str, start: int, width: int = 60) -> str:
    """A short exact quote starting at `start`, cut at a word boundary."""
    chunk = note[start : start + width]
    if start + width < len(note) and " " in chunk:
        chunk = chunk[: chunk.rfind(" ")]
    return chunk.strip()
