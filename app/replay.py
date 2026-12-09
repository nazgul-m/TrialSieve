"""Demo safety: record each example patient's screen once, and replay them with no network and no key.

    python -m app --panel           # live: screens every example patient and records each one
    python -m app --replay          # serves every recorded example, clearly labeled as a replay
    python -m app --replay FILE     # serves one recording

A recording keeps what the page needs: the note, what was read from it, the inputs, and
the whole result (every trial, rule, verdict and quote, the worksheet's content, and the
screen's model calls with their cost and time). Replay shows exactly that; it does not
rerun the judge, so a later prompt or code change cannot break it. Record again after
such a change so the replay shows the current version (free when the answers are
already in data/model_cache).

Each example has two files in recordings/, both gzipped JSON: `<id>.json.gz`, the screen,
and `<id>_ctgov.json.gz`, every ClinicalTrials.gov answer its search got (trimmed to the
fields the app reads, and to sites near the patient), so the offline smoke test can run
the real pipeline on them with the mock judge. Since Dec 9 a recording keeps each site's
own status and contacts, and the study's central contacts: public details from
ClinicalTrials.gov that the page's next step shows. Recordings made before then have
neither, and their page says less (no contact, and the age and sex line is worked out
again from the note by the same code).

`demo_patient.json` and `demo_patient_ctgov.json.gz` are the Dec 2 recording of the old
five-sentence note (prompt v2, MiniLM). The replay no longer serves them by default; they
stay because results/2026-12-03/ranking/latency.py times the rankers on their 200 trials
(`load()` and `load_ctgov()` with no argument).
"""
from __future__ import annotations

import contextlib
import gzip
import json
import subprocess
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from trialsieve import calllog

from . import search
from .extract import Extracted
from .geo import miles_between
from .pipeline import Result, patient_facts

HERE = Path(__file__).resolve().parent
RECORDINGS = HERE / "recordings"
DEMO = RECORDINGS / "demo_patient.json"  # the Dec 2 recording (see above)
DEMO_CTGOV = RECORDINGS / "demo_patient_ctgov.json.gz"
FORMAT = "trialsieve-replay-1"


def recording_path(example_id: str, folder: Path = RECORDINGS) -> Path:
    return Path(folder) / f"{example_id}.json.gz"


def ctgov_path(example_id: str, folder: Path = RECORDINGS) -> Path:
    return Path(folder) / f"{example_id}_ctgov.json.gz"


@dataclass
class Recording:
    note: str
    inputs: dict  # condition, location, radius_miles, top_k
    extraction: Extracted
    result: Result
    recorded_at: str  # UTC
    code_version: str = ""
    example_id: str = ""  # the example patient (app/examples.json), when it is one
    title: str = ""

    def matches(self, note: str) -> bool:
        return " ".join((note or "").split()) == " ".join(self.note.split())

    def to_dict(self) -> dict:
        return {"format": FORMAT, "recorded_at": self.recorded_at, "code_version": self.code_version,
                "example_id": self.example_id, "title": self.title,
                "note": self.note, "inputs": self.inputs, "extraction": self.extraction.to_dict(),
                "result": self.result.to_dict()}


def _read_json(path: str | Path) -> dict:
    path = Path(path)
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf-8") as f:
            return json.load(f)
    return json.loads(path.read_text())


def _write_json_gz(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as f:
        f.write(json.dumps(data, separators=(",", ":")).encode())


def load(path: str | Path = DEMO) -> Recording:
    d = _read_json(path)
    if d.get("format") != FORMAT:
        raise ValueError(f"{path} is not a TrialSieve replay recording ({FORMAT})")
    result = Result.from_dict(d["result"])
    if not result.patient:  # recorded before Dec 9: the same code reads the age and sex again
        from trialsieve.patient import read_patient

        result.patient = patient_facts(d["note"], read_patient(d["note"]))
    return Recording(note=d["note"], inputs=d["inputs"], extraction=Extracted(**d["extraction"]),
                     result=result, recorded_at=d["recorded_at"],
                     code_version=d.get("code_version", ""), example_id=d.get("example_id", ""),
                     title=d.get("title", ""))


def load_all(folder: str | Path = RECORDINGS) -> list[Recording]:
    """Every example patient's recording in the folder, in the examples' order (app/examples.json).

    The Dec 2 recording, which belongs to no example, is left out; replay it by name.
    """
    from .examples import load as load_examples
    from .examples import load_outside

    order = {e.id: i for i, e in enumerate(load_examples() + load_outside())}
    found = []
    for path in sorted(Path(folder).glob("*.json.gz")):
        if path.name.endswith("_ctgov.json.gz"):
            continue
        rec = load(path)
        if rec.example_id:
            found.append(rec)
    return sorted(found, key=lambda r: (order.get(r.example_id, len(order)), r.example_id))


def eastern(ts: str) -> str:
    """A UTC timestamp as "Dec 3, 2026 at 1:05 AM ET" (UTC if this machine has no time zone data)."""
    try:
        when = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return ts
    try:
        from zoneinfo import ZoneInfo

        when, zone = when.astimezone(ZoneInfo("America/New_York")), "ET"
    except Exception:  # noqa: BLE001 - e.g. Windows without the tzdata package
        zone = "UTC"
    hour = when.strftime("%I").lstrip("0")
    return f"{when.strftime('%b')} {when.day}, {when.year} at {hour}:{when.strftime('%M %p')} {zone}"


# ---- recording ---------------------------------------------------------------------------
SITE_FIELDS = ("facility", "status", "city", "state", "zip", "country", "contacts", "geoPoint")


def _trim_study(study: dict, lat: float, lon: float, keep_miles: float) -> dict:
    """Only what the app reads: sites near the patient, each with its own status and contacts,
    and the study's central contacts (public details from ClinicalTrials.gov)."""
    p = study.get("protocolSection", {})
    keep = {k: p[k] for k in ("identificationModule", "statusModule", "conditionsModule", "eligibilityModule",
                               "descriptionModule") if k in p}
    module = p.get("contactsLocationsModule", {}) or {}
    sites = []
    for loc in module.get("locations") or []:
        point = loc.get("geoPoint") or {}
        if "lat" in point and "lon" in point and miles_between(lat, lon, point["lat"], point["lon"]) <= keep_miles:
            sites.append({k: loc[k] for k in SITE_FIELDS if k in loc})
    keep["contactsLocationsModule"] = {"locations": sites}
    if module.get("centralContacts"):
        keep["contactsLocationsModule"]["centralContacts"] = module["centralContacts"]
    return {"protocolSection": keep}


@contextlib.contextmanager
def keep_ctgov_answers():
    """While active, every ClinicalTrials.gov answer the search gets is kept: [(url, answer)]."""
    kept: list[tuple[str, dict]] = []
    real = search._get

    def fetch(url: str, *args, **kwargs) -> dict:
        answer = real(url, *args, **kwargs)
        kept.append((url, answer))
        return answer

    search._get = fetch
    try:
        yield kept
    finally:
        search._get = real


def _code_version() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=HERE, capture_output=True,
                             text=True, timeout=10)
        # What a run writes (the recordings, the results) is not a code change: without this, a panel
        # run stamped "+changes" on every screen after its first (Dec 9).
        dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no", "--", ".",
                                ":(exclude)app/recordings", ":(exclude)results"], cwd=HERE.parent,
                               capture_output=True, text=True, timeout=10)
        return out.stdout.strip() + ("+changes" if dirty.stdout.strip() else "")
    except (OSError, subprocess.SubprocessError):
        return ""


def record(note: str, inputs: dict, extraction: Extracted, judge, ranker, call_log: calllog.CallLog,
           trace_id: str, out: Path | None = None, ctgov_out: Path | None = None, example_id: str = "",
           title: str = "", save_if=None) -> Recording:
    """Run one live screen; save it for replay (`out`) and its ClinicalTrials.gov answers
    (`ctgov_out`), each when given and when `save_if(result)` allows. Both are gzipped JSON.
    `inputs` may carry the age and sex the coordinator entered ("age", "sex")."""
    from .pipeline import screen

    entered = {k: inputs[k] for k in ("age", "sex") if inputs.get(k) is not None}
    with keep_ctgov_answers() as answers:
        result = screen(note, inputs["condition"], inputs["location"], radius_miles=inputs["radius_miles"],
                        top_k=inputs["top_k"], judge=judge, ranker=ranker, call_log=call_log, trace_id=trace_id,
                        **entered)
    rec = Recording(note=note, inputs=inputs, extraction=extraction, result=result,
                    recorded_at=result.started_at, code_version=_code_version(), example_id=example_id,
                    title=title)
    if save_if is not None and not save_if(result):
        return rec
    if out is not None:
        _write_json_gz(Path(out), rec.to_dict())
    if ctgov_out is not None:
        keep_miles = inputs["radius_miles"] + 25
        pages = [{"url": url, "answer": {**{k: v for k, v in answer.items() if k != "studies"},
                                          "studies": [_trim_study(s, result.place.lat, result.place.lon,
                                                                  keep_miles)
                                                      for s in answer.get("studies", [])]}}
                 for url, answer in answers]
        _write_json_gz(Path(ctgov_out), {
            "recorded_at": result.started_at, "place": rec.to_dict()["result"]["place"], "inputs": inputs,
            "note": (f"Sites kept within {keep_miles:.0f} miles, with their status and contacts, and the "
                     f"study's central contacts (public on ClinicalTrials.gov)."), "pages": pages})
    return rec


def load_ctgov(path: str | Path = DEMO_CTGOV) -> dict:
    return _read_json(path)
