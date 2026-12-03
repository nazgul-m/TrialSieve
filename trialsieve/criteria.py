"""Split a trial's eligibility text into separate rules, once, with no model.

Handles the two formats we meet:
- the live ClinicalTrials.gov API: "Inclusion Criteria:" headings, "*" bullets,
  indented sub-bullets, numbered and lettered lists, stray paragraphs;
- the TREC 2021/2022 files from TrialGPT: sections already separated, one
  criterion per paragraph, bullets and indentation stripped.

Choices that matter for missed patients:
- a section starts at "Inclusion Criteria:" / "Exclusion Criteria:" and their usual
  variants, and also at a heading in other words when it changes the kind: a named one
  ("Donor exclusion criteria:", "Non-inclusion criteria:") or a sentence in general words
  ("Participants are excluded from the study if any of the following criteria apply:").
  Otherwise a trial's exclusions would be judged as inclusions.
- an inclusion line that lists alternatives ("one of the following:",
  "either:", "at least 1 additional high-risk feature:", "as defined by one or
  more of the following") stays ONE rule with its sub-items. Splitting it would
  make the patient fail every alternative they do not have.
- an exclusion line with sub-items ("any of the following:") is split: each
  sub-item excludes on its own.
- a header line ("Adequate organ function:") is kept as context for the
  rules under it, not judged as a rule itself.
- when nothing can be parsed, the whole text becomes one rule (the
  proposal's fallback: judge the whole text at once).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .schema import Kind, Rule
from .trial import Trial

_UNESCAPE_RE = re.compile(r"\\([<>=*_#\[\]()~`|.+!-])")

_SECTION_RE = re.compile(
    r"^(?:(?:key|main|general|specific|additional|major|minor|other|study)\s+)?"
    r"(?P<kind>inclusion|exclusion|eligibility)"
    r"(?:\s*(?:and|&|/)\s*(?:inclusion|exclusion))?"
    r"(?:\s+criteri(?:a|on|as))?"
    r"(?P<rest>\W.*|)$",
    re.I,
)

# Section headings in other words. Dec 3 panel: NCT06435429 wrote "Participants are excluded
# from the study if any of the following criteria apply:" instead of "Exclusion Criteria", so
# every exclusion was filed as an inclusion. Named headings ("Patient exclusion criteria:",
# "Donor exclusion criteria:", "Part 2 inclusion criteria:", "Criteria for exclusion:",
# "Non-inclusion criteria:") start a section when they change the kind, and after that every
# named heading of the text does; a name that is not a general word ("Donor", "Part 2") becomes
# the rules' context, as "Inclusion Criteria (Part B):" does. A named heading that agrees with
# the section it is in ("Angiographic exclusion criteria:" under "Exclusion Criteria:") stays
# a line of context, as before.
_NAMED_SECTION_RE = re.compile(
    r"^(?P<name>(?:\S+\s+){0,4}?)"
    r"(?P<kind>exclusion|inclusion|non-?\s?inclusion|ineligibility)(?P<plural>s?)"
    r"(?P<criteria>\s+crit+e?r(?:ia|ion|ias|a)(?:'s)?)?"
    r"(?P<rest>\W.*|)$",
    re.I,
)
_CRITERIA_FOR_RE = re.compile(
    r"^(?P<name>(?:\S+\s+){0,2}?)(?P<criteria>crit+e?r(?:ia|ion|ias|a))\s+(?:for|of)\s+"
    r"(?P<kind>exclusion|inclusion|non-?\s?inclusion)(?P<rest>\W.*|)$",
    re.I,
)
# What may follow the kind word when the heading only introduces its list.
_LIST_VERB_RE = re.compile(
    r"^(?:are|is|were|was|will\s+be|will\s+include|includes?|included|"
    r"(?:are|is|were|was)\s+(?:as\s+)?follows?|(?:are|were|will\s+be)\s+the\s+following|"
    r"includes?,?\s+but\s+(?:is|are)\s+not\s+limited\s+to)\s*[:.]?$",
    re.I,
)
# Words a heading may put before the kind word without naming a group ("Patient exclusion
# criteria:"), and words that show the line is a sentence or a rule, not a heading
# ("Absence of exclusion criteria", "Patients meeting the inclusion criteria").
_PLAIN_NAME_WORDS = frozenset(
    "the key main general specific additional major minor other study patient patients subject "
    "subjects participant participants primary principal basic common overall protocol summarized "
    "summary detailed relevant standard important essential all".split())
_NAME_STOP_WORDS = frozenset(
    "no not non none any absence absent without with meet meets meeting met has have having of if "
    "see list lists listed also further satisfy satisfies satisfying fulfil fulfill fulfils fulfills "
    "fulfilling below above following these those this that who which whom must should will shall "
    "are is be been may can could would per as to by from at on into upon before after prior since "
    "until within during".split())

# A sentence that opens the exclusion criteria ("Participants are excluded from the study if any
# of the following criteria apply:", "A subject will not be eligible for inclusion in this study if
# any of the following criteria apply:"). It counts only on a line of its own (not a list item),
# in an inclusion section, and only when every word in it is a general one, so a line about one
# condition never switches the section ("Patients will be excluded if they have any one of the
# following hematologic abnormalities:" sits inside an inclusion list).
_EXCLUDES_RE = re.compile(
    r"\b(?:excluded|exclude[sd]?|exclusion|ineligible|not\s+(?:be\s+)?eligible|not\s+qualify|"
    r"(?:not|cannot)\s+be\s+(?:enrolled|included|randomi[sz]ed|entered)|"
    r"(?:must|should|will|may|shall|do|does)\s+not\s+(?:meet|have|satisfy|fulfil+)\s+any)\b",
    re.I,
)
# ... unless it also says who is included ("Participants fulfilling any one of the following
# criteria will be excluded. Participants who fulfill the following criteria will be included.").
_INCLUDES_RE = re.compile(r"\b(?:will|shall|would|are|is)\s+(?:be\s+)?(?:included|eligible)\b", re.I)
_SENTENCE_WORDS = frozenset(
    "a an the this that these who whom which if when any one or more of following below listed "
    "criteria criterion conditions condition reasons reason apply applies applied present met true "
    "participant participants patient patients subject subjects individual individuals person persons "
    "people candidate candidates potential prospective volunteer volunteers they he she he/she them "
    "will be are is was were been being shall would should must may can cannot could not do does "
    "have has having meet meets meeting fulfil fulfill fulfils fulfills fulfilling satisfy satisfies "
    "satisfying present presenting with from in into for to at on as by based "
    "excluded exclude excludes exclusion ineligible eligible eligibility qualify enrolled enrolment "
    "enrollment enroll enrol included inclusion entry entered randomized randomised randomization "
    "randomisation participation participate participating study trial protocol clinical research "
    "and also additionally further time screening baseline".split())

_BULLET_RE = re.compile(
    r"^(?P<indent>[ \t]*)(?P<marker>"
    r"[*\-•·●○◦▪■►‣⁃–—+]"
    r"|o(?=\s)"
    r"|\(?\d{1,2}(?:\.\d{1,2})*[.)](?!\d)"
    r"|\(?(?:i|ii|iii|iv|v|vi|vii|viii|ix|x|xi|xii)[.)]"
    r"|\(?[a-zA-Z][.)](?![a-zA-Z])"
    r")\s+(?P<text>\S.*)$"
)

# A header that lists alternatives: one of the sub-items is enough.
_ANY_RE = re.compile(
    r"\b(?:one|any|either|at\s+least\s+(?:one|1)|1)\s+(?:or\s+more\s+)?(?:of\s+)?(?:the\s+)?"
    r"(?:following|below|these|criteria)\b"
    r"|\beither\b"
    r"|\bone\s+of\s*:",
    re.I,
)
# Other ways to say it (Dec 3 panel, NCT05390892: "Age 60-80 years and at least 1 additional
# high-risk feature:" was split into required rules): "one of the three following", "at least 1
# criterion", and "at least one <kind of thing>:" or "one or more <kind of thing>:" on a line that
# ends with a colon. These count only when the line does not ask for several options (see
# `_SEVERAL_RE`) or point at the list above.
_ANY_MORE_RE = re.compile(
    r"\b(?:one|any|either|at\s+least\s+(?:one|1)|1)\s+(?:or\s+more\s+)?(?:of\s+)?(?:the\s+)?"
    r"(?:(?:two|three|four|five|2|3|4|5)\s+)?(?:following|below|these|criteria|criterion)\b",
    re.I,
)
_ANY_NOUN_RE = re.compile(
    r"\b(?:at\s+least\s+(?:one|1)|a\s+minimum\s+of\s+(?:one|1)|one\s+or\s+more)\s+(?:of\s+(?:the\s+)?)?"
    r"(?:(?!(?:with|without|no|not|for|in|on|at|by|from|that|which|who|whose|than|to)\b)[\w()/-]+\s+){0,4}?"
    r"(?:features?|factors?|criteri(?:on|a)|conditions?|characteristics?|signs?|symptoms?|findings?|"
    r"indicators?|items?)\b[^:]*:\s*$",
    re.I,
)
# Lines that need more than one option ("At least 5 of the following symptoms ..., with at least
# one of the main symptoms:", "in three of the four following categories", "at least one
# criterion from each list") or that point elsewhere ("at least 1 of the above ... and the
# following:").
_SEVERAL_RE = re.compile(
    r"\b(?:at\s+least|a\s+minimum\s+of|any)\s+(?:two|three|four|five|six|seven|eight|nine|ten|[2-9]|\d\d)\b"
    r"|\bmore\s+than\s+(?:one|1)\b|\b(?:two|2)\s+or\s+more\b"
    r"|\b(?:two|three|four|five|six|[2-6])\s+of\s+(?:the|these)\b"
    r"|\b(?:from|in)\s+each\b|\babove\b|\band\s+the\s+following\b",
    re.I,
)
# An alternatives line whose options follow it without a colon: "as defined by one or more of
# the following".
_ANY_END_RE = re.compile(
    r"\b(?:one|any|either|at\s+least\s+(?:one|1)|1)\s+(?:or\s+more\s+)?(?:of\s+)?(?:the\s+)?"
    r"(?:(?:two|three|four|five|2|3|4|5)\s+)?(?:following|below)(?:\s+[\w()/-]+){0,3}\s*[.;]?\s*$",
    re.I,
)
# A header that only introduces the list ("must meet all of the following").
_PREAMBLE_RE = re.compile(
    r"following\s+(?:inclusion\s+|exclusion\s+|eligibility\s+)?criteria"
    r"|(?:must|should|need\s+to)\s+(?:meet|fulfil+|satisfy|have)\s+(?:all\s+)?(?:of\s+)?the\s+following"
    r"|(?:will\s+be|are|is)\s+(?:excluded|ineligible|not\s+eligible)\b.*following"
    r"|\ball\s+of\s+the\s+following",
    re.I,
)
# Words that usually start a new top-level criterion, used to stop a header
# from swallowing the rest of a flattened list.
_NEW_CRITERION_RE = re.compile(
    r"^(?:patients?|subjects?|participants?|individuals?|persons?|women|men|females?|males?|"
    r"must|age|aged|willing|able|ability|signed|written|informed|provide|note|has|have|having|"
    r"history|prior|previous|current|known|any|no|not|other|pregnan|breast[- ]?feeding|lactating)\b",
    re.I,
)
_CONNECTOR_END_RE = re.compile(r"(?:\bor|\band/or|\band|[;,])\s*$", re.I)
_TRIVIAL = {"none", "n/a", "na", "nil", "not applicable", "no exclusion criteria", "no inclusion criteria"}
_BOILERPLATE_RE = re.compile(r"^note:?\s+(?:additional|other)\s+(?:\w+\s+)?criteria\s+may\s+apply", re.I)


# A rule written in the negative: "No brain stem tumors", "Not pregnant or nursing",
# "Patients must have no residual disease", "Without prior chemotherapy". "Non-" is left
# out on purpose: "Non-small cell lung cancer" and "non-Hodgkin lymphoma" are diseases.
_NEGATIVE_RULE_RE = re.compile(
    r"^\W*(?:(?:patients?|subjects?|participants?|individuals?)\s+"
    r"(?:(?:who|must|should|will|may|can)\s+)?(?:(?:have|be|has|had)\s+)?)?"
    r"(?:no|not|without|never|neither|none\s+of|absence\s+of|free\s+of|"
    r"(?:must|may|should|can|could|will|did|does|do)\s*not|cannot)\b",
    re.I,
)


def is_negative_rule(text: str) -> bool:
    """True when the rule itself is phrased as an absence ("No X", "Not X", "Without X")."""
    return bool(_NEGATIVE_RULE_RE.match(text or ""))


# Routine chart checks: labs and organ function, pregnancy and contraception, performance
# status, life expectancy, consent and follow-up, measurable disease. A coordinator checks
# these for every trial at the screening visit; the "routine" setting for "likely eligible"
# lets them stay open.
_ROUTINE_RE = re.compile(
    r"platelet|neutrophil|\banc\b|h(?:a)?emoglobin|\bhgb\b|\bhb\b|hematocrit|\bwbc\b|white (?:blood )?cell|"
    r"leukocyte|bilirubin|\bast\b|\balt\b|sgot|sgpt|transaminase|alkaline phosphat|creatinine|clearance|"
    r"\begfr\b|\bgfr\b|albumin|\binr\b|laborator|lab values|blood counts?|hematopoietic|hepatic function|"
    r"renal function|organ function|marrow function|pregnan|nursing|breast-?feeding|lactat|contracept|"
    r"child-?bearing|birth control|fertile|ecog|karnofsky|zubrod|lansky|performance status|who performance|"
    r"life expectancy|consent|willing|comply|compliance|telephone|measurable|evaluable|recist",
    re.I,
)


def is_routine_check(text: str) -> bool:
    """True for a rule a coordinator checks in the chart for every trial (labs, consent...)."""
    return bool(_ROUTINE_RE.search(text or ""))


@dataclass
class SplitResult:
    rules: list[Rule]
    has_inclusion_heading: bool = False
    has_exclusion_heading: bool = False
    fallback: bool = False  # nothing parsed: the whole text is one rule
    merged_groups: int = 0  # alternatives kept together as one rule

    def inclusion(self) -> list[Rule]:
        return [r for r in self.rules if r.kind == Kind.INCLUSION]

    def exclusion(self) -> list[Rule]:
        return [r for r in self.rules if r.kind == Kind.EXCLUSION]


@dataclass
class _Item:
    text: str
    kind: Kind
    level: int
    bulleted: bool
    mtype: str = ""
    indent: int = 0
    section: int = 0  # index of the section this item belongs to
    context: str | None = None  # section qualifier, e.g. "(Part B)"
    children: list["_Item"] = field(default_factory=list)
    alternatives: bool = False  # took its options with a title line (`_subtitle`)


_DASH_ITEM_RE = re.compile(r"^([ \t]*)(-{2,3})(?=[A-Za-z(<>])", re.M)


def clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _UNESCAPE_RE.sub(r"\1", text)
    # NIH-style "--sub item" / "---sub sub item" lines become indented bullets
    return _DASH_ITEM_RE.sub(lambda m: m.group(1) + "  " * (len(m.group(2)) - 1) + "* ", text)


def _section_name(name: str) -> tuple[bool, str | None]:
    """(is it a heading's name, the name as context or None) for the words before the kind word."""
    if not name.strip():
        return True, None
    words = [w.strip("()[],.;:'’").lower() for w in name.split()]
    words = [w[:-2] if w.endswith("'s") else w for w in words if w]
    if not words or len(name) > 60 or any(w in _NAME_STOP_WORDS for w in words):
        return False, None
    if any(re.match(r"(?:in|ex)clu|criteri|eligib", w) for w in words) or "the" in words[1:]:
        return False, None
    plain = all(w in _PLAIN_NAME_WORDS or re.fullmatch(r"[\d.]+|[a-z]|[ivx]+", w) for w in words)
    return True, None if plain else name.strip(" :-–,")


def _clean_heading(line: str) -> str:
    t = line.strip().strip("*_#").strip().replace("：", ":")
    wrapped = re.fullmatch(r"[\[<【](.+)[\]>】]\s*:?", t)  # "[Exclusion criteria]"
    return wrapped.group(1).strip() if wrapped else t


def _heading(line: str) -> tuple[Kind, str | None, str | None] | None:
    """(kind, inline content, qualifier) if the line is a section heading."""
    t = _clean_heading(line)
    m = _SECTION_RE.match(t)
    return _section_heading(t, m, None, loose=False) if m else None


def _named_heading(line: str) -> tuple[Kind, str | None, str | None] | None:
    """The same for a heading in other words (`_NAMED_SECTION_RE`); see `_parse_items` for when
    it starts a section."""
    t = _clean_heading(line)
    for m in (_NAMED_SECTION_RE.match(t), _CRITERIA_FOR_RE.match(t)):
        if m is None or re.search(r"(?:in|ex)clu", m.group("rest"), re.I):
            continue
        ok, name = _section_name(m.group("name"))
        if not ok or (name and not t.endswith(":") and len(t) > 60):
            continue
        rest = m.group("rest").strip()
        bare = not (m.group("criteria") or m.groupdict().get("plural"))  # no "criteria", no plural
        if bare and (rest not in ("", ":") or (name and rest != ":")):
            continue  # "Laboratory inclusion values:" and "Thrombolysis before inclusion" are rules
        head = _section_heading(t, m, name, loose=True)
        if head:
            return head
    return None


def _section_heading(t: str, m: re.Match, name: str | None,
                     loose: bool) -> tuple[Kind, str | None, str | None] | None:
    """The heading `m` matched, or None. `loose` (headings in other words) also takes "Exclusion
    criteria are:" and "Exclusion criteria for the control group" without a colon."""
    word = m.group("kind").lower()
    kind = Kind.EXCLUSION if word.startswith(("exclusion", "non", "inelig")) else Kind.INCLUSION
    rest = m.group("rest").strip()
    if rest in ("", ":", "-", "–", ".", "*:") or (loose and _LIST_VERB_RE.match(rest)):
        return kind, None, name
    if rest.startswith(":"):
        after = rest[1:].strip().strip("*_").strip()
        if not after or after.lower().strip(" .") in _TRIVIAL:
            return kind, None, name
        return kind, after, name
    qual = rest.rstrip(":").strip(" -–()")
    if name:
        qual = f"{name}, {qual}"
    if len(t) <= 120 and rest.endswith(":") and rest.lower().startswith(("for ", "(", "- ", "– ", "in ", "-", "–")):
        return kind, None, qual
    if len(t) <= 80 and rest.endswith(":") and not re.search(r"\b(?:is|are|was|were|must|will|should|may)\b", rest, re.I):
        return kind, None, qual  # "inclusion criteria HEALTHY VOLUNTEERS:" (a cohort heading)
    starts = ("-", "–", "(", "for ") if loose else ("-", "–", "(")
    if len(t) <= 60 and rest.startswith(starts) and not rest.endswith((".", ";")):
        return kind, None, qual
    return None


def _opens_exclusions(text: str) -> bool:
    """True for a sentence that opens the exclusion criteria in general words (`_EXCLUDES_RE`)."""
    t = text.strip().strip("*_#").strip().replace("：", ":").lower()
    if len(t) > 200 or not _EXCLUDES_RE.search(t) or _INCLUDES_RE.search(t):
        return False
    if not (t.endswith(":") or "following" in t or re.search(r"\b(?:if|who|they|he/she)\s*\.?$", t)):
        return False
    return all(w in _SENTENCE_WORDS for w in re.findall(r"[a-z]+(?:/[a-z]+)?|\d+", t))


def _marker_type(marker: str) -> str:
    paren = "p" if marker.startswith("(") else ""
    m = marker.strip("()")
    if re.fullmatch(r"\d{1,2}(?:\.\d{1,2})*[.)]", m):
        depth = m.rstrip(".)").count(".")
        return f"num{depth}{m[-1]}{paren}"
    if re.fullmatch(r"(?:i|ii|iii|iv|v|vi|vii|viii|ix|x|xi|xii)[.)]", m):
        return f"roman{m[-1]}{paren}"
    if re.fullmatch(r"[a-z][.)]", m):
        return f"lower{m[-1]}{paren}"
    if re.fullmatch(r"[A-Z][.)]", m):
        return f"upper{m[-1]}{paren}"
    return f"sym{marker}"


def _is_trivial(text: str) -> bool:
    t = text.strip().strip("*_").strip()
    alnum = len(re.sub(r"[^A-Za-z0-9]", "", t))
    if alnum < 3 or (alnum < 4 and not t.endswith(":")):  # keep short headers such as "Age:"
        return True
    if t.lower().strip(" .:;") in _TRIVIAL:
        return True
    return bool(_BOILERPLATE_RE.match(t))


def _parse_items(text: str, default_kind: Kind) -> tuple[list[_Item], bool, bool]:
    items: list[_Item] = []
    kind = default_kind
    section = 0
    section_ctx: str | None = None
    saw_inc = saw_exc = False
    named_sections = False  # a heading in other words has started a section
    stack: list[tuple[int, str]] = []
    prev_blank = True
    for raw in clean_text(text).split("\n"):
        line = raw.expandtabs(4).rstrip()
        if not line.strip():
            prev_blank = True
            continue
        bm = _BULLET_RE.match(line)
        body = bm.group("text") if bm else line.strip()
        head, sentence = _heading(body), False
        if head is None:
            named = _named_heading(body)
            if named and (named[0] != kind or named_sections):
                head, named_sections = named, True
            elif not bm and kind == Kind.INCLUSION and _opens_exclusions(body):
                head, sentence = (Kind.EXCLUSION, None, None), True
        if head:
            kind, inline, qual = head
            if kind == Kind.EXCLUSION:
                saw_exc = True
            else:
                saw_inc = True
            section += 1
            if not sentence:  # a sentence names no cohort: the section's qualifier still applies
                generic = qual and re.search(r"\b(?:must|all|following|criteria|met)\b", qual, re.I)
                section_ctx = f"({qual})" if qual and not generic else None
            stack = []
            prev_blank = True
            if inline and not _is_trivial(inline):
                items.append(_Item(inline, kind, 0, False, section=section, context=section_ctx))
            continue
        if bm:
            indent = len(bm.group("indent"))
            mtype = _marker_type(bm.group("marker"))
            level = _level(stack, indent, mtype)
            items.append(_Item(body.strip(), kind, level, True, mtype, indent, section, section_ctx))
            prev_blank = False
            continue
        indent = len(line) - len(line.lstrip())
        last = items[-1] if items else None
        same_section = last is not None and last.section == section
        if same_section and (not prev_blank or (last.bulleted and indent > last.indent + 1)):
            last.text = f"{last.text} {line.strip()}"  # wrapped or continued text
        else:
            items.append(_Item(line.strip(), kind, 0, False, section=section, context=section_ctx))
        prev_blank = False
    items = [it for it in items if not _is_trivial(it.text)]
    return items, saw_inc, saw_exc


def _level(stack: list[tuple[int, str]], indent: int, mtype: str) -> int:
    while stack and stack[-1][0] > indent + 1:
        stack.pop()
    if mtype.startswith("roman") and any(t.startswith("lower") for _, t in stack):
        mtype = "lower" + mtype[len("roman"):]  # "i." after "h." is a letter
    for i in range(len(stack) - 1, -1, -1):
        if stack[i][1] == mtype and abs(stack[i][0] - indent) <= 1:
            del stack[i + 1 :]
            return i
    stack.append((indent, mtype))
    return len(stack) - 1


def _ends_with_colon(text: str) -> bool:
    return text.rstrip().rstrip("*_").rstrip().endswith(":")


_ALL_OF_RE = re.compile(r"\ball\s+(?:of\s+)?the\s+following\b", re.I)
# "must not have any of the following" means none of them, not "one is enough". A "not" in an
# earlier clause does not count: "... if she is not pregnant, not breastfeeding, and at least one
# of the following conditions applies:" lists alternatives.
_NEG_ANY_RE = re.compile(
    r"\b(?:not|no|none|without|free\s+of)\b(?:(?!,\s*(?:and|or)\b)[^:]){0,40}?\b(?:any|either|one)\b", re.I)
_NEG_ANY_BEFORE_DEC3_RE = re.compile(r"\b(?:not|no|none|without|free\s+of)\b[^:]{0,40}\b(?:any|either|one)\b", re.I)


def _header_type(text: str, kind: Kind, wider: bool = True) -> str:
    """"any" (alternatives), "preamble", "header" (context) or "criterion".

    `wider=False` reads alternatives as before Dec 3 (`_ANY_RE` only). A line with no options
    under it is read that way, so the wider wording never turns a lone title into a rule.
    """
    if wider:
        alternatives = _ANY_RE.search(text) or (
            (_ANY_MORE_RE.search(text) or _ANY_NOUN_RE.search(text)) and not _SEVERAL_RE.search(text))
        negated = _NEG_ANY_RE.search(text)
    else:
        alternatives, negated = _ANY_RE.search(text), _NEG_ANY_BEFORE_DEC3_RE.search(text)
    if kind == Kind.INCLUSION and alternatives and not _ALL_OF_RE.search(text) and not negated:
        return "any"
    if _PREAMBLE_RE.search(text):
        return "preamble"
    if _ends_with_colon(text):
        return "header"
    return "criterion"


def _looks_like_subitem(text: str, limit: int = 100) -> bool:
    return len(text) <= limit and not _NEW_CRITERION_RE.match(text.strip())


def _opens_list(it: _Item) -> bool:
    """A line whose items follow it: it ends with a colon, or it is an inclusion line of
    alternatives that ends with "the following" (no colon)."""
    if _ends_with_colon(it.text):
        return True
    return (bool(_ANY_END_RE.search(it.text)) and not _SEVERAL_RE.search(it.text)
            and _header_type(it.text, it.kind) == "any")


_PLAIN_TITLE_WORDS = frozenset(
    "following including defined with from that this have must should will least more participants "
    "patients subjects criteria criterion list below these those each both either".split())


def _title_words(text: str) -> set[str]:
    words = (w.rstrip("s") for w in re.findall(r"[a-z]+", text.lower()) if len(w) >= 4)
    return {w for w in words if w not in _PLAIN_TITLE_WORDS}


def _subtitle(items: list[_Item], i: int) -> bool:
    """items[i + 1] is a short title line between an alternatives line and its options, naming
    the same thing: "Age 60-80 years and at least 1 additional high-risk feature:" then
    "Cardiovascular risk factors/high-risk features:" then the features. A title that names
    something else ("Primary Arm:", a group whose rules all apply) is not taken."""
    if i + 2 >= len(items):
        return False
    head, sub, after = items[i], items[i + 1], items[i + 2]
    return (sub.section == head.section and sub.level == head.level and after.level == head.level
            and after.section == head.section and sub.bulleted == after.bulleted and len(sub.text) <= 80
            and _ends_with_colon(sub.text) and not _ends_with_colon(after.text)
            and _header_type(sub.text, sub.kind) == "header"
            and bool(_title_words(head.text) & _title_words(sub.text)))


def _capture_headers(items: list[_Item]) -> None:
    """Give a childless "...:" line the items that follow it at the same level.

    Needed for flattened text (TREC files) and for lists whose author did not
    indent the sub-items. Heuristic; see the module docstring.
    """
    n = len(items)
    i = 0
    drop: set[int] = set()
    while i < n:
        head = items[i]
        nxt = items[i + 1] if i + 1 < n else None
        if not (nxt and nxt.section == head.section and nxt.level <= head.level and _opens_list(head)):
            i += 1
            continue
        htype = _header_type(head.text, head.kind)
        preamble = htype == "preamble"
        alternatives = htype == "any"
        j, own_text = i + 1, head.text
        if alternatives and _subtitle(items, i):
            head.text = f"{head.text} {items[i + 1].text}"
            drop.add(i + 1)
            j = i + 2
        first = items[j]
        # Options can be long in a nested list (they end with the list): "Stage 3a CKD, eGFR ..."
        limit = 400 if head.level > 0 and first.bulleted else 100
        taken = 0
        while j < n:
            it = items[j]
            if it.section != head.section or it.level < head.level:
                break
            if it.level > head.level and taken:  # child of a captured item: shift it too
                it.level += 1
                j += 1
                continue
            if it.level != head.level or it.bulleted != first.bulleted or _ends_with_colon(it.text):
                break
            if it.bulleted and it.mtype != first.mtype:
                break
            if taken and not preamble:
                prev = items[j - 1].text
                if alternatives:
                    if (taken >= 2 and not _CONNECTOR_END_RE.search(prev)
                            and not _looks_like_subitem(it.text, limit)):
                        break
                elif not _looks_like_subitem(it.text):
                    break
            it.level += 1
            taken += 1
            j += 1
        if not taken:  # nothing followed after all: leave the title line as it was
            head.text = own_text
            drop.discard(i + 1)
        head.alternatives = bool(taken) and i + 1 in drop
        i = j if taken else i + 1
    items[:] = [it for k, it in enumerate(items) if k not in drop]


def _tree(items: list[_Item]) -> list[_Item]:
    roots: list[_Item] = []
    path: list[_Item] = []
    for it in items:
        it.children = []
        while path and (path[-1].level >= it.level or path[-1].section != it.section):
            path.pop()
        if path:
            path[-1].children.append(it)
        else:
            roots.append(it)
        path.append(it)
    return roots


def _flatten(node: _Item) -> str:
    parts = [node.text]
    for k, c in enumerate(node.children, 1):
        parts.append(f"({k}) {_flatten(c)}")
    return " ".join(parts)


def _join_ctx(ctx: str | None, text: str) -> str:
    joined = f"{ctx} {text}" if ctx else text
    return joined if len(joined) <= 240 else "..." + joined[-237:]


def _emit(node: _Item, ctx: str | None, out: list[tuple[Kind, str, str | None, str | None]]) -> int:
    """Append (kind, text, context, group) tuples; return merged-group count."""
    htype = "any" if node.alternatives else _header_type(node.text, node.kind, wider=bool(node.children))
    if not node.children:
        if htype in ("header", "preamble") and len(node.text) <= 80:
            return 0  # a bare heading such as "PATIENT CHARACTERISTICS:" is not a rule
        out.append((node.kind, node.text, ctx, None))
        return 0
    if htype == "any":
        out.append((node.kind, _flatten(node), ctx, "any"))
        return 1
    merged = 0
    if htype == "preamble":
        child_ctx = ctx
    elif htype == "header":
        child_ctx = _join_ctx(ctx, node.text)
    else:
        out.append((node.kind, node.text, ctx, None))
        child_ctx = _join_ctx(ctx, node.text)
    for c in node.children:
        merged += _emit(c, child_ctx, out)
    return merged


def _split(sections: list[tuple[str, Kind]]) -> SplitResult:
    rows: list[tuple[Kind, str, str | None, str | None]] = []
    merged = 0
    saw_inc = saw_exc = False
    raw_text = ""
    for text, default_kind in sections:
        if not text or not text.strip():
            continue
        raw_text += text
        items, inc, exc = _parse_items(text, default_kind)
        saw_inc |= inc
        saw_exc |= exc
        _capture_headers(items)
        for root in _tree(items):
            merged += _emit(root, root.context, rows)
    fallback = False
    if not rows and raw_text.strip() and not _is_trivial(raw_text):
        rows.append((sections[0][1], " ".join(clean_text(raw_text).split()), None, None))
        fallback = True
    rules: list[Rule] = []
    counts = {Kind.INCLUSION: 0, Kind.EXCLUSION: 0}
    for kind, text, ctx, group in rows:
        counts[kind] += 1
        prefix = "inc" if kind == Kind.INCLUSION else "exc"
        rules.append(Rule(id=f"{prefix}-{counts[kind]}", kind=kind, text=" ".join(text.split()), context=ctx, group=group))
    return SplitResult(rules, saw_inc, saw_exc, fallback, merged)


def split_criteria(text: str) -> SplitResult:
    """Split a full eligibility text (live API format, headings included)."""
    return _split([(text or "", Kind.INCLUSION)])


def split_sections(inclusion: str | None, exclusion: str | None) -> SplitResult:
    """Split pre-separated sections (the TREC files from TrialGPT)."""
    return _split([(inclusion or "", Kind.INCLUSION), (exclusion or "", Kind.EXCLUSION)])


def split_trial(trial: Trial) -> SplitResult:
    if trial.inclusion_text is not None or trial.exclusion_text is not None:
        return split_sections(trial.inclusion_text, trial.exclusion_text)
    return split_criteria(trial.criteria_text or "")
