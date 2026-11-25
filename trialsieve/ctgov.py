"""Fetch trials by NCT ID from the public ClinicalTrials.gov API (v2).

Free, no key. Fetches in batches and keeps one JSON file per trial in a cache
folder, so later runs work offline. Searching trials near a ZIP code is the
demo app's job (workstream 3); this module only looks trials up by ID.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Iterable

from .trial import Trial

API = "https://clinicaltrials.gov/api/v2/studies"
FIELDS = [
    "NCTId", "BriefTitle", "OverallStatus", "Condition", "EligibilityCriteria",
    "MinimumAge", "MaximumAge", "Sex", "BriefSummary", "LastUpdatePostDate",
]
USER_AGENT = "trialsieve-class-project/0.1"


def parse_study(study: dict) -> Trial:
    p = study.get("protocolSection", {})
    ident = p.get("identificationModule", {})
    status = p.get("statusModule", {})
    elig = p.get("eligibilityModule", {})
    return Trial(
        nct_id=ident.get("nctId", ""),
        title=ident.get("briefTitle", ""),
        conditions=list(p.get("conditionsModule", {}).get("conditions", []) or []),
        status=status.get("overallStatus"),
        min_age=elig.get("minimumAge"),
        max_age=elig.get("maximumAge"),
        sex=elig.get("sex"),
        criteria_text=elig.get("eligibilityCriteria"),
        summary=p.get("descriptionModule", {}).get("briefSummary", ""),
        last_update=(status.get("lastUpdatePostDateStruct") or {}).get("date"),
        source="ctgov-api-v2",
    )


def _get(url: str, tries: int = 4) -> dict:
    delay = 2.0
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == tries - 1:
                raise
        except urllib.error.URLError:
            if attempt == tries - 1:
                raise
        time.sleep(delay)
        delay *= 2
    raise RuntimeError("unreachable")


def fetch_trials(nct_ids: Iterable[str], cache_dir: str | Path | None = None,
                 batch_size: int = 200, pause: float = 1.2) -> dict[str, Trial]:
    """Look trials up by ID. Missing IDs (withdrawn or renamed) are left out."""
    ids = sorted({i.strip().upper() for i in nct_ids if i and i.strip()})
    cache = Path(cache_dir) if cache_dir else None
    raw: dict[str, dict] = {}
    todo = []
    for i in ids:
        f = cache / f"{i}.json" if cache else None
        if f and f.exists():
            raw[i] = json.loads(f.read_text())
        else:
            todo.append(i)
    if cache:
        cache.mkdir(parents=True, exist_ok=True)
    for start in range(0, len(todo), batch_size):
        batch = todo[start : start + batch_size]
        page_token = None
        while True:
            params = {
                "filter.ids": ",".join(batch),
                "fields": ",".join(FIELDS),
                "pageSize": str(len(batch)),
                "format": "json",
            }
            if page_token:
                params["pageToken"] = page_token
            data = _get(f"{API}?{urllib.parse.urlencode(params)}")
            for study in data.get("studies", []):
                nct = study.get("protocolSection", {}).get("identificationModule", {}).get("nctId")
                if not nct:
                    continue
                raw[nct] = study
                if cache:
                    (cache / f"{nct}.json").write_text(json.dumps(study))
            page_token = data.get("nextPageToken")
            if not page_token:
                break
        if start + batch_size < len(todo):
            time.sleep(pause)
    return {i: parse_study(s) for i, s in raw.items()}
