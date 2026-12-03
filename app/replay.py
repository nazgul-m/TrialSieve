"""Demo safety: record the demo patient's screen once, and replay it with no network and no key.

    python -m app --record-demo     # live: reads the note, searches, ranks, judges; saves both files
    python -m app --replay          # serves the saved screen, clearly labeled as a replay

The recording keeps what the page needs: the note, what was read from it, the inputs, and
the whole result (every trial, rule, verdict and quote, the worksheet's content, and the
screen's model calls with their cost and time). Replay shows exactly that; it does not
rerun the judge, so a later prompt or code change cannot break it. Record again after
such a change so the replay shows the current version (about 5 cents with Gemini, or
nothing when the answers are already in data/model_cache).

The same session also keeps every ClinicalTrials.gov answer the search got (trimmed to
the fields the app reads, and to sites near the patient), so the offline smoke test can
run the real pipeline on them with the mock judge.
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
from .pipeline import Result

HERE = Path(__file__).resolve().parent
DEMO = HERE / "recordings" / "demo_patient.json"
DEMO_CTGOV = HERE / "recordings" / "demo_patient_ctgov.json.gz"
FORMAT = "trialsieve-replay-1"


@dataclass
class Recording:
    note: str
    inputs: dict  # condition, location, radius_miles, top_k
    extraction: Extracted
    result: Result
    recorded_at: str  # UTC
    code_version: str = ""

    def matches(self, note: str) -> bool:
        return " ".join((note or "").split()) == " ".join(self.note.split())

    def to_dict(self) -> dict:
        return {"format": FORMAT, "recorded_at": self.recorded_at, "code_version": self.code_version,
                "note": self.note, "inputs": self.inputs, "extraction": self.extraction.to_dict(),
                "result": self.result.to_dict()}


def load(path: str | Path = DEMO) -> Recording:
    d = json.loads(Path(path).read_text())
    if d.get("format") != FORMAT:
        raise ValueError(f"{path} is not a TrialSieve replay recording ({FORMAT})")
    return Recording(note=d["note"], inputs=d["inputs"], extraction=Extracted(**d["extraction"]),
                     result=Result.from_dict(d["result"]), recorded_at=d["recorded_at"],
                     code_version=d.get("code_version", ""))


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
def _trim_study(study: dict, lat: float, lon: float, keep_miles: float) -> dict:
    """Only what the app reads; sites near the patient only, without contact details."""
    p = study.get("protocolSection", {})
    keep = {k: p[k] for k in ("identificationModule", "statusModule", "conditionsModule", "eligibilityModule",
                               "descriptionModule") if k in p}
    sites = []
    for loc in p.get("contactsLocationsModule", {}).get("locations") or []:
        point = loc.get("geoPoint") or {}
        if "lat" in point and "lon" in point and miles_between(lat, lon, point["lat"], point["lon"]) <= keep_miles:
            sites.append({k: loc[k] for k in ("facility", "city", "state", "geoPoint") if k in loc})
    keep["contactsLocationsModule"] = {"locations": sites}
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
        dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=HERE,
                               capture_output=True, text=True, timeout=10)
        return out.stdout.strip() + ("+changes" if dirty.stdout.strip() else "")
    except (OSError, subprocess.SubprocessError):
        return ""


def record(note: str, inputs: dict, extraction: Extracted, judge, ranker, call_log: calllog.CallLog,
           trace_id: str, out: Path = DEMO, ctgov_out: Path = DEMO_CTGOV) -> Recording:
    """Run one live screen and save it for replay, plus the ClinicalTrials.gov answers."""
    from .pipeline import screen

    with keep_ctgov_answers() as answers:
        result = screen(note, inputs["condition"], inputs["location"], radius_miles=inputs["radius_miles"],
                        top_k=inputs["top_k"], judge=judge, ranker=ranker, call_log=call_log, trace_id=trace_id)
    rec = Recording(note=note, inputs=inputs, extraction=extraction, result=result,
                    recorded_at=result.started_at, code_version=_code_version())
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec.to_dict(), indent=1) + "\n")
    keep_miles = inputs["radius_miles"] + 25
    pages = [{"url": url, "answer": {**{k: v for k, v in answer.items() if k != "studies"},
                                      "studies": [_trim_study(s, result.place.lat, result.place.lon, keep_miles)
                                                  for s in answer.get("studies", [])]}}
             for url, answer in answers]
    saved = {"recorded_at": result.started_at, "place": rec.to_dict()["result"]["place"],
             "inputs": inputs, "note": f"Sites kept within {keep_miles:.0f} miles; contact details removed.",
             "pages": pages}
    with open(ctgov_out, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as f:
        f.write(json.dumps(saved).encode())
    return rec


def load_ctgov(path: str | Path = DEMO_CTGOV) -> dict:
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)
