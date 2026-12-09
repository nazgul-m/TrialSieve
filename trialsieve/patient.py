"""Read the patient's age and sex from a free-text note, with the exact words used.

No model: these feed the hard rules, which must not depend on one. Every fact keeps the
words it came from so the screen can quote them.

Whose age and sex. A note can name other people, and their age or sex is not the
patient's. Dec 8: with "Accompanied by her husband, a 47-year-old man." added to the
Brooklyn note, the app read the patient as a 47-year-old man and ruled out 73 trials
instead of 10. So a mention is skipped when it belongs to someone else:

- a word for a relative or companion comes before it in the same clause ("her husband, a
  47-year-old man", "Family history: mother, 70 years old", "accompanied by a 47-year-old
  man"); a clause ends at a full stop, a semicolon or a new line;
- it describes a relative ("her 70-year-old father", "male partner", "a 47-year-old man,
  her husband", "a 47-year-old man accompanied her").

Of the mentions left, the patient's is the first one, unless a later one is marked as the
patient ("The patient is a 45-year-old woman"). Pronouns cross-check the sex. When the
evidence conflicts (the note gives the patient both sexes, or its pronouns clearly say the
other one), the sex is left unknown, which never excludes a trial, and the reading says
why so the coordinator can confirm it.

The coordinator can also enter an age or sex on the page; `entered()` makes the facts the
code rules then use, marked as entered by the coordinator, with no quote.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, replace
from functools import lru_cache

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

# ---- someone else's age or sex -------------------------------------------------------------
# Words for a relative or companion. "family" is one, except in "family physician" and the like.
_RELATIVE = (
    r"husbands?|wife|wives|spouses?|partners?|boyfriends?|girlfriends?|fianc[eé]e?s?|"
    r"sons?|daughters?|mother|mothers|mom|mum|father|fathers|dad|parents?|"
    r"brothers?|sisters?|siblings?|twin\s+(?:brother|sister)|"
    r"grand(?:mother|father|parent|son|daughter|child|children)s?|"
    r"aunts?|uncles?|cousins?|nieces?|nephews?|"
    r"step(?:mother|father|son|daughter|parent|child|children)s?|in-laws?|"
    r"relatives?|caregivers?|carers?|friends?|neighbou?rs?|room-?mates?|donors?|companions?|guardians?|"
    r"family(?!\s+(?:physician|doctor|medicine|practi\w+|planning|nurse|clinic|health))"
)
# "her child", "his kids", "the patient's baby": someone else only with a possessive before it
# ("A 4-year-old child presents ..." is the patient).
_POSSESSIVE = r"(?:her|his|their|its|(?:the\s+)?(?:patient|pt)'s|(?:the\s+)?(?:patient|pt)s')"
_YOUNG = r"child(?:ren)?|kids?|bab(?:y|ies)|infants?|boys?|girls?"
_OWNED = rf"{_POSSESSIVE}\s+(?:[\w'-]+\s+){{0,2}}?(?:{_YOUNG})\b"
_OTHER_BEFORE = re.compile(rf"\b(?:{_RELATIVE})\b|\b{_OWNED}|\b(?:accompanied|escorted)\s+by\b", re.I)
_RELATIVE_HEAD = re.compile(rf"(?:{_RELATIVE})\b", re.I)
# The relative is the patient after all: "a 34-year-old mother of two", "a 60-year-old
# grandmother presents with ..."
_HEAD_IS_PATIENT = re.compile(
    r"\s+(?:of\b|presents?\b|presented\b|presenting\b|comes\b|came\b|complains?\b|complained\b|complaining\b|"
    r"(?:is|was)\s+(?:admitted|referred|seen|brought|evaluated)\b|reports?\b|reported\b)", re.I)
_STOP = {"with", "who", "and", "is", "was", "has", "had", "of", "in", "for", "to", "on", "at", "from", "by",
         "presents", "presented", "presenting", "that", "whose", "which", "complains", "complaining", "since"}
_PERSON = {"man", "woman", "male", "female", "boy", "girl", "gentleman", "lady", "patient", "pt", "person",
           "adult", "individual", "infant", "baby", "child", "kid", "teenager", "adolescent", "veteran"}
# "She has a 4-year-old child": a child the patient has
_HAS_A = re.compile(r"\b(?:has|have|had)\s+(?:a|an|one|two|three|four|five|\d+)\s+$", re.I)
# "a 47-year-old man, her husband"; "a 47-year-old man accompanied her" (active: he is the companion)
_APPOSITIVE_AFTER = re.compile(rf"\s*,\s*{_POSSESSIVE}\s+(?:\w+\s+)?(?:{_RELATIVE})\b", re.I)
_ESCORT_AFTER = re.compile(r"\s*,?\s*(?:(?:who|that)\s+)?(?:accompanied|accompanies|escorted|escorts)\b(?!\s+by)", re.I)
# Marks the patient as the subject: "The patient is a 45-year-old woman", "She is a ..."
_PATIENT_MARK = re.compile(
    r"\b(?:(?:the|this|our)\s+)?(?:patient|pt)(?:\s+(?:is|was)|\s*,)\s*(?:an?\s+)?$|\b(?:she|he)\s+is\s+an?\s+$|"
    r"\bthis\s+is\s+an?\s+$|\bcase\s+of\s+an?\s+$", re.I)
_CLAUSE_END = re.compile(r"[.!?](?=[\s\"')\]]|$)|[;\n]")


@dataclass(frozen=True)
class Fact:
    value: object  # age: (low, high) in years, high exclusive-ish; sex: "FEMALE" or "MALE"; None: left unknown
    quote: str | None  # the exact words from the note; None when the coordinator entered it
    basis: str = "explicit"  # "explicit", "pronouns" or "coordinator"
    start: int = -1  # where the quote starts in the note


@dataclass(frozen=True)
class Reading:
    """The patient's age and sex as the code rules use them, and what to tell the coordinator."""

    age: Fact | None = None
    sex: Fact | None = None
    problems: tuple[str, ...] = ()  # why something was left unknown: for the coordinator to confirm
    skipped: tuple[str, ...] = ()  # words about someone else, left out ("47-year-old man")

    def words(self, note: str) -> str:
        """The note's words for the age and sex together ("45-year-old woman"), when they touch."""
        a, s = self.age, self.sex
        if not (a and s and a.quote and s.quote and a.start >= 0 and s.start >= 0):
            return ""
        first, second = sorted((a, s), key=lambda f: f.start)
        gap = note[first.start + len(first.quote):second.start]
        if len(gap) <= 25 and not re.search(r"[.;,\n]", gap):
            return note[first.start:second.start + len(second.quote)]
        return ""


@dataclass
class _Mention:
    start: int
    end: int
    fact: Fact
    other: bool = False  # someone else's
    marked: bool = False  # marked as the patient (the subject)
    strong: bool = False  # a sex word tied to an age ("47-year-old man", "48 M")
    kind: str = "age"  # "age" or "sex"


def _clause_start(note: str, pos: int) -> int:
    start = 0
    for m in _CLAUSE_END.finditer(note, 0, pos):
        start = m.end()
    return start


def _head_word(note: str, end: int) -> tuple[str, int]:
    """The noun a mention describes: the first word after it that is a person or a relative.
    ('', -1) when a stop word, a punctuation mark or three other words come first."""
    pos = end
    for _ in range(3):
        m = re.match(r"[ \t]+([A-Za-z][\w'-]*)", note[pos:])
        if not m:
            return "", -1
        word, at = m.group(1), pos + m.start(1)
        lower = word.lower()
        if lower in _STOP:
            return "", -1
        if _is_relative(note, at, word) or lower in _PERSON or lower.rstrip("s") in _PERSON:
            return word, at
        pos += m.end()
    return "", -1


def _is_relative(note: str, at: int, word: str) -> bool:
    """True when the word at note[at:] is one for a relative or companion, read in place
    (so "family physician" is not one)."""
    m = _RELATIVE_HEAD.match(note, at)
    return bool(m) and m.end() >= at + len(word)


def _someone_else(note: str, start: int, end: int) -> bool:
    """True when the age or sex at note[start:end] belongs to a relative or companion."""
    before = note[_clause_start(note, start):start]
    if _OTHER_BEFORE.search(before):
        return True
    possessive = re.search(rf"\b{_POSSESSIVE}\s+(?:[\w'-]+\s+){{0,3}}$", before, re.I)
    own = note[start:end]
    if possessive and re.fullmatch(rf"(?:{_YOUNG})", own, re.I):
        return True  # "her 12-year-old girl"
    head, at = _head_word(note, end)
    if head and _is_relative(note, at, head):
        if possessive or not _HEAD_IS_PATIENT.match(note, at + len(head)):
            return True  # "her 70-year-old father", "male partner", "a 47-year-old husband"
    elif head and re.fullmatch(rf"(?:{_YOUNG})", head, re.I) and (possessive or _HAS_A.search(before)):
        return True  # "her 4-year-old child", "she has a 4-year-old son"
    tail = end if not head else at + len(head)
    return bool(_APPOSITIVE_AFTER.match(note, tail) or _ESCORT_AFTER.match(note, tail))


def _marked(note: str, start: int, first_end: int) -> bool:
    """True when the mention is in the note's first sentence or follows "the patient is a"."""
    if start < first_end:
        return True
    return bool(_PATIENT_MARK.search(note[_clause_start(note, start):start]))


def _age_mentions(note: str) -> list[_Mention]:
    found: list[_Mention] = []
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
        quote = m.group(0).strip()
        found.append(_Mention(m.start(), m.start() + len(quote), Fact((low, high), quote, start=m.start())))
    bm = _BARE_RE.match(note)
    if bm:
        num = float(bm.group("num"))
        quote = note[bm.start("num"):bm.end()].strip()
        found.append(_Mention(bm.start("num"), bm.start("num") + len(quote),
                              Fact((num, num + 1 - 1e-9), quote, start=bm.start("num"))))
    dm = _DECADE_RE.search(note)
    if dm:
        dec = float(dm.group("dec"))
        found.append(_Mention(dm.start(), dm.end(), Fact((dec, dec + 10 - 1e-9), dm.group(0), start=dm.start())))
    return found


def _sex_mentions(note: str, ages: list[_Mention]) -> list[_Mention]:
    found: list[_Mention] = []
    lm = _SEX_LETTER_RE.search(note[:200])
    if lm:
        quote = lm.group(0).strip()
        start = lm.start() + (len(lm.group(0)) - len(lm.group(0).lstrip()))
        found.append(_Mention(start, start + len(quote),
                              Fact("FEMALE" if lm.group("l") == "F" else "MALE", quote, start=start), strong=True,
                              kind="sex"))
    age_ends = [a.end for a in ages]
    for wm in _SEX_RE.finditer(note):
        tied = any(0 <= wm.start() - e <= 25 and not re.search(r"[.;,\n]", note[e:wm.start()]) for e in age_ends)
        found.append(_Mention(wm.start(), wm.end(), Fact(_SEX_WORDS[wm.group(1).lower()], wm.group(0),
                                                         start=wm.start()), strong=tied, kind="sex"))
    return found


def _pronouns(note: str) -> tuple[int, int]:
    """He and she pronouns outside clauses about a relative or companion."""
    he = she = 0
    start = 0
    for end in [m.end() for m in _CLAUSE_END.finditer(note)] + [len(note)]:
        clause = note[start:end]
        start = end
        if _OTHER_BEFORE.search(clause):
            continue
        he += len(_HE_RE.findall(clause))
        she += len(_SHE_RE.findall(clause))
    return he, she


def _first(mentions: list[_Mention]) -> _Mention | None:
    mine = [m for m in mentions if not m.other]
    if not mine:
        return None
    marked = [m for m in mine if m.marked]
    return min(marked or mine, key=lambda m: m.start)


def _skipped_words(note: str, mentions: list[_Mention]) -> tuple[str, ...]:
    """Someone else's mentions as phrases, in the note's order: an age and the sex word right
    after it together ("47-year-old man")."""
    spans = sorted((m.start, m.end, m.kind) for m in mentions if m.other)
    merged: list[list] = []
    for s, e, kind in spans:
        last = merged[-1] if merged else None
        if (last and last[2] == "age" and kind == "sex" and s - last[1] <= 25
                and not re.search(r"[.;,\n]", note[last[1]:s])):
            last[1], last[2] = max(last[1], e), "both"
        elif last and s < last[1]:
            continue  # the same words seen twice ("48 M" as an age and a sex)
        else:
            merged.append([s, e, kind])
    return tuple(dict.fromkeys(note[s:e] for s, e, _ in merged))


@lru_cache(maxsize=512)
def read_patient(note: str) -> Reading:
    """The patient's age and sex from the note, skipping anyone else's (see the module's notes)."""
    first_end = next((m.end() for m in _CLAUSE_END.finditer(note)), len(note))
    ages = _age_mentions(note)
    sexes = _sex_mentions(note, ages)
    for m in ages + sexes:
        m.other = _someone_else(note, m.start, m.end)
        m.marked = not m.other and _marked(note, m.start, first_end)
    problems: list[str] = []
    age_m = _first(ages)
    age = age_m.fact if age_m else None

    sex_m = _first(sexes)
    sex = sex_m.fact if sex_m else None
    he, she = _pronouns(note)
    if sex is not None:
        # the patient given both sexes: in words tied to an age, or in the subject's place
        theirs = [m for m in sexes if not m.other and (m.strong or m.marked) and m.fact.value != sex.value]
        same, other = (he, she) if sex.value == "MALE" else (she, he)
        if theirs:
            problems.append(f'The note calls the patient both "{sex.quote}" and "{theirs[0].fact.quote}", '
                            f"so the sex is left blank: confirm it.")
            sex = None
        elif other >= 3 and other > 2 * same:
            word = "she and her" if sex.value == "MALE" else "he and his"
            problems.append(f'The note says "{sex.quote}" but mostly "{word}", so the sex is left blank: confirm it.')
            sex = None
    elif not problems:
        hes = list(_HE_RE.finditer(note))
        shes = list(_SHE_RE.finditer(note))
        if len(hes) >= 2 and not shes:
            sex = Fact("MALE", _snippet(note, hes[0].start()), basis="pronouns", start=hes[0].start())
        elif len(shes) >= 2 and not hes:
            sex = Fact("FEMALE", _snippet(note, shes[0].start()), basis="pronouns", start=shes[0].start())
    return Reading(age=age, sex=sex, problems=tuple(problems), skipped=_skipped_words(note, ages + sexes))


def extract_age(note: str) -> Fact | None:
    """The patient's stated age, as a (low, high) range in years (someone else's is skipped)."""
    return read_patient(note).age


def extract_sex(note: str) -> Fact | None:
    """The patient's sex from explicit words first ("woman", "48 M"), then from pronouns.
    None when the note does not say, or when what it says conflicts."""
    return read_patient(note).sex


def _snippet(note: str, start: int, width: int = 60) -> str:
    """A short exact quote starting at `start`, cut at a word boundary."""
    chunk = note[start : start + width]
    if start + width < len(note) and " " in chunk:
        chunk = chunk[: chunk.rfind(" ")]
    return chunk.strip()


# ---- what the coordinator enters -----------------------------------------------------------
_ENTERED_AGE = re.compile(r"^\s*(?P<num>\d{1,3}(?:\.\d+)?)\s*(?P<unit>y(?:ears?|rs?)?|m(?:onths?|os?)?|"
                          r"w(?:eeks?|ks?)?|d(?:ays?)?)?\s*(?:old)?\s*$", re.I)
_SEX_ENTRIES = {"female": "FEMALE", "f": "FEMALE", "woman": "FEMALE", "male": "MALE", "m": "MALE", "man": "MALE"}
_UNKNOWN_ENTRIES = {"", "unknown", "not stated", "not known", "none", "-"}


def entered_age(value) -> Fact:
    """The age the coordinator typed: "52", "52 years", "5 months", or 52. Blank: left unknown.
    Raises ValueError on anything else."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        text = f"{value:g}"
    else:
        text = " ".join(str(value or "").split())
    if text.lower() in _UNKNOWN_ENTRIES:
        return Fact(None, None, basis="coordinator")
    m = _ENTERED_AGE.match(text)
    if not m:
        raise ValueError(f"Enter the patient's age in years, such as 52 (not \"{text[:20]}\").")
    num = float(m.group("num"))
    step = _UNIT_YEARS[(m.group("unit") or "y")[0].lower()]
    low = num * step
    high = (num + 1) * step - 1e-9 if num == int(num) else low
    if high > 120:
        raise ValueError(f"An age of {text} is not possible: enter it in years, such as 52.")
    return Fact((low, high), None, basis="coordinator")


def entered_sex(value) -> Fact:
    """The sex the coordinator chose: female or male (or f, m). Blank or "unknown": left unknown."""
    text = " ".join(str(value or "").split()).lower()
    if text in _UNKNOWN_ENTRIES:
        return Fact(None, None, basis="coordinator")
    if text not in _SEX_ENTRIES:
        raise ValueError(f"Choose female, male or not stated for the sex (not \"{text[:20]}\").")
    return Fact(_SEX_ENTRIES[text], None, basis="coordinator")


def entered(reading: Reading, age=None, sex=None) -> Reading:
    """The note's reading with what the coordinator entered in place of it. None keeps the note's."""
    out = reading
    if age is not None:
        out = replace(out, age=entered_age(age))
    if sex is not None:
        out = replace(out, sex=entered_sex(sex),
                      problems=tuple(p for p in out.problems if "the sex is left blank" not in p))
    return out


def age_text(fact: Fact | None) -> str:
    """An age as a person says it: "45", "5 months", "3 days"; "" when unknown."""
    if fact is None or fact.value is None:
        return ""
    low = fact.value[0]  # type: ignore[index]
    if low >= 2:
        return f"{low:g}" if low != int(low) else str(int(low))
    months = low * 12
    if months >= 1:
        return f"{round(months)} months" if round(months) != 1 else "1 month"
    days = round(low * 365.25)
    return f"{days} days" if days != 1 else "1 day"


def sex_text(fact: Fact | None) -> str:
    """"female", "male", or "" when unknown."""
    return str(fact.value).lower() if fact is not None and fact.value else ""
