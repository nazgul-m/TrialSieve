"""Split a trial's eligibility text into separate rules, once, with no model.

Handles the two formats we meet:
- the live ClinicalTrials.gov API: "Inclusion Criteria:" headings, "*" bullets,
  indented sub-bullets, numbered and lettered lists, stray paragraphs;
- the TREC 2021/2022 files from TrialGPT: sections already separated, one
  criterion per paragraph, bullets and indentation stripped.

Choices that matter for missed patients:
- an inclusion line that lists alternatives ("one of the following:",
  "either:") stays ONE rule with its sub-items. Splitting it would make the
  patient fail every alternative they do not have.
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


_DASH_ITEM_RE = re.compile(r"^([ \t]*)(-{2,3})(?=[A-Za-z(<>])", re.M)


def clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _UNESCAPE_RE.sub(r"\1", text)
    # NIH-style "--sub item" / "---sub sub item" lines become indented bullets
    return _DASH_ITEM_RE.sub(lambda m: m.group(1) + "  " * (len(m.group(2)) - 1) + "* ", text)


def _heading(line: str) -> tuple[Kind, str | None, str | None] | None:
    """(kind, inline content, qualifier) if the line is a section heading."""
    t = line.strip().strip("*_#").strip()
    m = _SECTION_RE.match(t)
    if not m:
        return None
    word = m.group("kind").lower()
    kind = Kind.EXCLUSION if word == "exclusion" else Kind.INCLUSION
    rest = m.group("rest").strip()
    if rest in ("", ":", "-", "–", ".", "*:"):
        return kind, None, None
    if rest.startswith(":"):
        after = rest[1:].strip().strip("*_").strip()
        if not after or after.lower().strip(" .") in _TRIVIAL:
            return kind, None, None
        return kind, after, None
    qual = rest.rstrip(":").strip(" -–()")
    if len(t) <= 120 and rest.endswith(":") and rest.lower().startswith(("for ", "(", "- ", "– ", "in ", "-", "–")):
        return kind, None, qual
    if len(t) <= 80 and rest.endswith(":") and not re.search(r"\b(?:is|are|was|were|must|will|should|may)\b", rest, re.I):
        return kind, None, qual  # "inclusion criteria HEALTHY VOLUNTEERS:" (a cohort heading)
    if len(t) <= 60 and rest.startswith(("-", "–", "(")) and not rest.endswith((".", ";")):
        return kind, None, qual
    return None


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
    stack: list[tuple[int, str]] = []
    prev_blank = True
    for raw in clean_text(text).split("\n"):
        line = raw.expandtabs(4).rstrip()
        if not line.strip():
            prev_blank = True
            continue
        bm = _BULLET_RE.match(line)
        body = bm.group("text") if bm else line.strip()
        head = _heading(body)
        if head:
            kind, inline, qual = head
            if kind == Kind.EXCLUSION:
                saw_exc = True
            else:
                saw_inc = True
            section += 1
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
# "must not have any of the following" means none of them, not "one is enough"
_NEG_ANY_RE = re.compile(r"\b(?:not|no|none|without|free\s+of)\b[^:]{0,40}\b(?:any|either|one)\b", re.I)


def _header_type(text: str, kind: Kind) -> str:
    """"any" (alternatives), "preamble", "header" (context) or "criterion"."""
    if (kind == Kind.INCLUSION and _ANY_RE.search(text) and not _ALL_OF_RE.search(text)
            and not _NEG_ANY_RE.search(text)):
        return "any"
    if _PREAMBLE_RE.search(text):
        return "preamble"
    if _ends_with_colon(text):
        return "header"
    return "criterion"


def _looks_like_subitem(text: str) -> bool:
    return len(text) <= 100 and not _NEW_CRITERION_RE.match(text.strip())


def _capture_headers(items: list[_Item]) -> None:
    """Give a childless "...:" line the items that follow it at the same level.

    Needed for flattened text (TREC files) and for lists whose author did not
    indent the sub-items. Heuristic; see the module docstring.
    """
    n = len(items)
    i = 0
    while i < n:
        head = items[i]
        nxt = items[i + 1] if i + 1 < n else None
        if not (_ends_with_colon(head.text) and nxt and nxt.section == head.section and nxt.level <= head.level):
            i += 1
            continue
        htype = _header_type(head.text, head.kind)
        preamble = htype == "preamble"
        alternatives = htype == "any"
        first = items[i + 1]
        taken = 0
        j = i + 1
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
                    if taken >= 2 and not _CONNECTOR_END_RE.search(prev) and not _looks_like_subitem(it.text):
                        break
                elif not _looks_like_subitem(it.text):
                    break
            it.level += 1
            taken += 1
            j += 1
        i = j if taken else i + 1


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
    htype = _header_type(node.text, node.kind)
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
