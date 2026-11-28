"""Read the TREC Clinical Trials 2021/2022 files that TrialGPT publishes.

Minimal reader so the judging code can run end to end today. When the team's
data loader (workstream 1) lands, swap these calls for it.

Files (https://github.com/ncbi-nlp/TrialGPT, folder dataset/trec_2021):
- queries.jsonl: one patient note per line ({"_id", "text"})
- qrels/test.tsv: query-id, corpus-id, score (2 eligible, 1 excluded, 0 not relevant)
- retrieved_trials.json: per patient, the trials TrialGPT retrieved, with the
  eligibility text from the April 2021 snapshot the experts judged
"""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

from .trial import Trial

BASE_URL = "https://raw.githubusercontent.com/ncbi-nlp/TrialGPT/main/dataset"
FILES = ["queries.jsonl", "qrels/test.tsv", "retrieved_trials.json"]


def download(year: int, data_dir: str | Path) -> Path:
    """Fetch the three TrialGPT files for one TREC year (about 47 MB for 2021)."""
    out = Path(data_dir) / f"trec_{year}"
    for name in FILES:
        dest = out / name
        if dest.exists():
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(f"{BASE_URL}/trec_{year}/{name}", headers={"User-Agent": "trialsieve-class-project"})
        with urllib.request.urlopen(req, timeout=120) as r:
            dest.write_bytes(r.read())
    return out


def load_queries(trec_dir: str | Path) -> dict[str, str]:
    notes = {}
    for line in (Path(trec_dir) / "queries.jsonl").read_text().splitlines():
        if line.strip():
            d = json.loads(line)
            notes[d["_id"]] = d["text"]
    return notes


def load_qrels(trec_dir: str | Path) -> dict[tuple[str, str], int]:
    qrels = {}
    lines = (Path(trec_dir) / "qrels" / "test.tsv").read_text().splitlines()
    for line in lines[1:]:
        if line.strip():
            q, t, s = line.split("\t")
            qrels[(q, t)] = int(s)
    return qrels


def load_snapshot_trials(trec_dir: str | Path) -> dict[str, Trial]:
    """Trials with the eligibility text the TREC experts judged (2021 snapshot)."""
    data = json.loads((Path(trec_dir) / "retrieved_trials.json").read_text())
    trials: dict[str, Trial] = {}
    for inst in data:
        for label in ("2", "1", "0"):
            for t in inst.get(label, []):
                if t["NCTID"] in trials:
                    continue
                trials[t["NCTID"]] = Trial(
                    nct_id=t["NCTID"],
                    title=t.get("brief_title", ""),
                    conditions=list(t.get("diseases_list") or []),
                    inclusion_text=t.get("inclusion_criteria") or "",
                    exclusion_text=t.get("exclusion_criteria") or "",
                    summary=t.get("brief_summary", ""),
                    source="trialgpt-trec",
                )
    return trials
