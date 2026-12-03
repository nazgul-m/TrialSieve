"""Read the condition and the patient's place (ZIP code, or city and state) from a pasted note.

Two ways, and the coordinator sees the result in the form and can change it before the
search:

- **The model** (Gemini Flash-Lite): one small call with a JSON schema, cached on disk
  like the judge's calls and written to the call log (step "extract").
- **Simple rules**, offline: used with the mock judge, with no key, or when the model
  call fails. A ZIP code next to a state ("NY 11215"), a city after "lives in", and the
  first disease from a list of common ones.

Either way, code checks the answer: a ZIP code or a city must appear in the note as
written (a model must not invent a place), and the state must be a real US state.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from .geo import STATES, state_code

PROMPT_VERSION = "extract_v1"
PROMPT = Path(__file__).parent / "prompts" / f"{PROMPT_VERSION}.txt"
SCHEMA = {
    "type": "object",
    "properties": {
        "condition": {"type": "string"},
        "zip": {"type": "string"},
        "city": {"type": "string"},
        "state": {"type": "string"},
    },
    "required": ["condition", "zip", "city", "state"],
}


@dataclass
class Extracted:
    condition: str = ""
    zip_code: str = ""
    city: str = ""
    state: str = ""
    source: str = "rules"  # "rules", or "model:<model id>"
    problem: str = ""  # why the rules were used instead of the model, or what was dropped

    def location(self) -> str:
        """What goes in the form's place box."""
        if self.zip_code:
            return self.zip_code
        return f"{self.city}, {self.state}" if self.city and self.state else self.city

    def to_dict(self) -> dict:
        return asdict(self)


# ---- the model ------------------------------------------------------------------------
def model_client(call_log=None, trace_id: str | None = None, **client_kwargs):
    """A Gemini client set up for this step, or None when there is no model access.

    `client_kwargs` go to GeminiClient (the panel passes its spending guard's transport)."""
    from trialsieve.gemini import GeminiClient, configured

    if not configured():
        return None
    return GeminiClient(schema=SCHEMA, max_output_tokens=256, call_log=call_log, trace_id=trace_id,
                        prompt_version=PROMPT_VERSION, step="extract", **client_kwargs)


def build_prompt(note: str) -> str:
    return PROMPT.read_text().replace("{{NOTE}}", note.strip())


def extract(note: str, client=None) -> Extracted:
    """The model's reading when a client is given and the call works, else the rules'."""
    rules = extract_by_rules(note)
    if client is None:
        return rules
    try:
        reply = client(build_prompt(note))
        data = json.loads(getattr(reply, "text", reply))
        if not isinstance(data, dict):
            raise ValueError("the answer is not a JSON object")
    except Exception as e:  # noqa: BLE001 - the form must still fill in
        rules.problem = f"The model could not read the note ({str(e)[:80]}), so simple rules did."
        return rules
    return checked(data, note, source=f"model:{getattr(reply, 'model', '') or 'unknown'}")


def checked(data: dict, note: str, source: str) -> Extracted:
    """Keep only what the note backs up: a ZIP code or city it states, a real state."""
    out = Extracted(source=source)
    dropped = []
    condition = " ".join(str(data.get("condition") or "").split()).strip(" .,;:")
    out.condition = condition[:80]
    zip_code = re.sub(r"\D", "", str(data.get("zip") or ""))[:5]
    if zip_code:
        if len(zip_code) == 5 and re.search(rf"(?<!\d){zip_code}(?!\d)", note):
            out.zip_code = zip_code
        else:
            dropped.append(f"ZIP {zip_code} (not in the note)")
    city = " ".join(str(data.get("city") or "").split()).strip(" .,")
    if city:
        if re.search(rf"(?<![A-Za-z]){re.escape(city)}(?![A-Za-z])", note, re.I):
            out.city = city
        else:
            dropped.append(f"city {city} (not in the note)")
    state = state_code(str(data.get("state") or ""))
    if out.city and state:
        out.state = state
    if dropped:
        out.problem = "Left out " + " and ".join(dropped) + "."
    return out


# ---- the rules ------------------------------------------------------------------------
_STATE_ABBR = "|".join(STATES)
_STATE_NAMES = "|".join(re.escape(n) for n in sorted(STATES.values(), key=len, reverse=True))
_CITY = r"[A-Z][A-Za-z.'-]*(?:[ -][A-Z][A-Za-z.'-]*){0,3}"
_LIVES = r"(?i:lives|living|resides|residing|resident|located|based|home|from)(?:\s+(?i:in|of|at|near))?"
_LIVES_IN = r"(?i:lives|living|resides|residing)\s+(?i:in)"
_PLACE_RES = [
    # "Brooklyn, NY 11215": a city, a state and a ZIP code together
    re.compile(rf"(?P<city>{_CITY}),?\s+(?P<state>{_STATE_ABBR})\s+(?P<zip>\d{{5}})(?:-\d{{4}})?\b"),
    # "lives in Boston, MA", "from Austin, Texas"
    re.compile(rf"\b{_LIVES}\s+(?P<city>{_CITY}),?\s+(?P<state>{_STATE_ABBR}|{_STATE_NAMES})\b"),
    # "lives in Brooklyn": no state, so the coordinator adds one before the search
    re.compile(rf"\b{_LIVES_IN}\s+(?P<city>{_CITY})"),
]
# A five-digit number that is a lab value, not a ZIP code: "WBC 11500/uL", "12000 cells"
_UNIT_AFTER = re.compile(r"\s*(?:/|per\b|cells?\b|copies\b|units?\b|iu\b|mg\b|ml\b|ng\b|pg\b|u/l\b|k\b|%)", re.I)
_ZIP_RE = re.compile(r"(?<![\d.,])(\d{5})(?:-\d{4})?(?!\d|[.,]\d)")

# Common conditions: (words in any case, abbreviations in capitals, what to search
# ClinicalTrials.gov for). The first cancer the note names wins; with no cancer, the
# first other condition.
_CANCERS = [
    (r"non[- ]?small[- ]cell lung (?:cancer|carcinoma)", "NSCLC", "non-small cell lung cancer"),
    (r"small[- ]cell lung (?:cancer|carcinoma)", "SCLC", "small cell lung cancer"),
    (r"lung (?:cancer|carcinoma|adenocarcinoma)", "", "lung cancer"),
    (r"breast (?:cancer|carcinoma|adenocarcinoma)|(?:ductal|lobular) carcinoma", "TNBC", "breast cancer"),
    (r"(?:colorectal|colon|rectal) (?:cancer|carcinoma|adenocarcinoma)", "CRC", "colorectal cancer"),
    (r"prostate (?:cancer|carcinoma|adenocarcinoma)", "m?CRPC", "prostate cancer"),
    (r"pancreatic (?:ductal )?(?:cancer|carcinoma|adenocarcinoma)", "PDAC", "pancreatic cancer"),
    (r"ovarian (?:cancer|carcinoma)", "", "ovarian cancer"),
    (r"(?:endometrial|uterine) (?:cancer|carcinoma)", "", "endometrial cancer"),
    (r"cervical (?:cancer|carcinoma)", "", "cervical cancer"),
    (r"(?:gastric|stomach) (?:cancer|carcinoma|adenocarcinoma)", "", "gastric cancer"),
    (r"o?esophageal (?:cancer|carcinoma|adenocarcinoma)", "", "esophageal cancer"),
    (r"hepatocellular carcinoma|liver cancer", "HCC", "hepatocellular carcinoma"),
    (r"renal cell (?:cancer|carcinoma)|kidney cancer", "RCC", "renal cell carcinoma"),
    (r"(?:bladder|urothelial) (?:cancer|carcinoma)", "", "bladder cancer"),
    (r"head and neck (?:cancer|squamous cell carcinoma)", "HNSCC", "head and neck cancer"),
    (r"thyroid (?:cancer|carcinoma)", "", "thyroid cancer"),
    (r"melanoma", "", "melanoma"),
    (r"glioblastoma", "GBM", "glioblastoma"),
    (r"glioma", "", "glioma"),
    (r"(?:multiple )?myeloma", "", "multiple myeloma"),
    (r"acute myeloid leuka?emia", "AML", "acute myeloid leukemia"),
    (r"acute lymphoblastic leuka?emia", "", "acute lymphoblastic leukemia"),
    (r"chronic lymphocytic leuka?emia", "CLL", "chronic lymphocytic leukemia"),
    (r"chronic myeloid leuka?emia", "CML", "chronic myeloid leukemia"),
    (r"diffuse large b[- ]cell lymphoma", "DLBCL", "diffuse large B-cell lymphoma"),
    (r"follicular lymphoma", "", "follicular lymphoma"),
    (r"non[- ]hodgkin'?s? lymphoma", "NHL", "non-Hodgkin lymphoma"),
    (r"hodgkin'?s? (?:lymphoma|disease)", "", "Hodgkin lymphoma"),
    (r"lymphoma", "", "lymphoma"),
    (r"leuka?emia", "", "leukemia"),
    (r"mesothelioma", "", "mesothelioma"),
    (r"sarcoma", "", "sarcoma"),
]
_OTHERS = [
    (r"type (?:2|ii) diabetes", "T2DM?", "type 2 diabetes"),
    (r"type (?:1|i) diabetes", "T1DM?", "type 1 diabetes"),
    (r"diabetes", "", "diabetes"),
    (r"heart failure", "CHF|HF[rp]EF", "heart failure"),
    (r"atrial fibrillation", "", "atrial fibrillation"),
    (r"coronary artery disease", "", "coronary artery disease"),
    (r"chronic obstructive pulmonary disease", "COPD", "COPD"),
    (r"asthma", "", "asthma"),
    (r"alzheimer'?s?(?: disease)?", "", "Alzheimer disease"),
    (r"parkinson'?s?(?: disease)?", "", "Parkinson disease"),
    (r"multiple sclerosis", "", "multiple sclerosis"),
    (r"rheumatoid arthritis", "", "rheumatoid arthritis"),
    (r"osteoarthritis", "", "osteoarthritis"),
    (r"systemic lupus erythematosus|lupus", "SLE", "lupus"),
    (r"crohn'?s? disease", "", "Crohn disease"),
    (r"ulcerative colitis", "", "ulcerative colitis"),
    (r"psoriasis", "", "psoriasis"),
    (r"chronic kidney disease", "CKD", "chronic kidney disease"),
    (r"human immunodeficiency virus", "HIV", "HIV"),
    (r"hepatitis c\b", "HCV", "hepatitis C"),
    (r"hepatitis b\b", "HBV", "hepatitis B"),
    (r"covid-19|sars-cov-2", "", "COVID-19"),
    (r"stroke", "", "stroke"),
    (r"major depressive disorder|depression", "", "depression"),
    (r"schizophrenia", "", "schizophrenia"),
    (r"bipolar disorder", "", "bipolar disorder"),
    (r"sickle cell", "", "sickle cell disease"),
    (r"cystic fibrosis", "", "cystic fibrosis"),
    (r"epilepsy", "", "epilepsy"),
    (r"migraine", "", "migraine"),
    (r"obesity", "", "obesity"),
    (r"hypertension", "", "hypertension"),
]
_COMPILED = [
    [(re.compile(rf"\b(?i:{words})" + (rf"|\b(?:{abbr})\b" if abbr else "")), term) for words, abbr, term in group]
    for group in (_CANCERS, _OTHERS)
]


def condition_by_rules(note: str) -> str:
    for group in _COMPILED:
        found = []
        for pattern, term in group:
            m = pattern.search(note)
            if m:
                found.append((m.start(), -(m.end() - m.start()), term))
        if found:
            return min(found)[2]
    return ""


def zip_by_rules(note: str) -> str:
    """A ZIP code: one written after a state ("NY 11215") first, else the first 5-digit number
    that is not a lab value."""
    m = re.search(rf"\b(?:{_STATE_ABBR})\s+(\d{{5}})(?:-\d{{4}})?\b", note)
    if m:
        return m.group(1)
    m = re.search(r"\bzip(?:\s*code)?\s*:?\s*(\d{5})\b", note, re.I)
    if m:
        return m.group(1)
    for m in _ZIP_RE.finditer(note):
        if not _UNIT_AFTER.match(note, m.end()):
            return m.group(1)
    return ""


def extract_by_rules(note: str) -> Extracted:
    out = Extracted(condition=condition_by_rules(note), zip_code=zip_by_rules(note), source="rules")
    for pattern in _PLACE_RES:
        m = pattern.search(note)
        if m:
            out.city = m.group("city").strip().rstrip(".")
            out.state = state_code(m.groupdict().get("state") or "")
            break
    return out
