"""Read the TREC Clinical Trials 2021/2022 files that TrialGPT publishes.

Two public-domain sources from the National Library of Medicine, both pinned to a
commit so a clean checkout downloads the same bytes (checked by SHA-256):

- TrialGPT (github.com/ncbi-nlp/TrialGPT, folder dataset/trec_<year>):
  - queries.jsonl: one patient note per line ({"_id", "text"})
  - qrels/test.tsv: query-id, corpus-id, score (2 eligible, 1 excluded, 0 not relevant)
  - retrieved_trials.json: per patient, the trials TrialGPT retrieved, with the
    eligibility text from the April 2021 snapshot the experts judged. It holds only
    about half the judged pairs, mostly relevant ones, so it is never used as a
    candidate list.
- TrialGPT 2.0 (github.com/TrialGPT2/TrialGPT2.0, folder data/trec_<year>), saved
  under trialgpt2/:
  - cases.jsonl: every judged candidate trial per patient (no labels), sorted by ID
  - trials.jsonl: one record per candidate trial (title, conditions, summary,
    criteria, age and sex fields), the same kind of text for every candidate; the
    rankers use it. It is the ClinicalTrials.gov record as TrialGPT 2.0 saved it, not
    the April 2021 snapshot: on Dec 2, 2026 it matched today's record for 1,346 of
    1,352 trials checked.

2021 is the development set (75 patients). 2022 is the held-out test set (50
patients): its labels load only through `evaluate --split test`, once (heldout.py).
"""
from __future__ import annotations

import hashlib
import json
import os
import tarfile
import urllib.request
from pathlib import Path

from .trial import Trial

TRIALGPT_COMMIT = "1b3242cd50c153a9c324661d4a0bd94fc68a4226"  # ncbi-nlp/TrialGPT main, Jan 24, 2025
TRIALGPT2_COMMIT = "1c5f9ebc3b98d1f780ceea68043efdaa2daba880"  # TrialGPT2/TrialGPT2.0 main, Oct 3, 2026
BASE_URL = f"https://raw.githubusercontent.com/ncbi-nlp/TrialGPT/{TRIALGPT_COMMIT}/dataset"
TRIALGPT2_TARBALL = f"https://codeload.github.com/TrialGPT2/TrialGPT2.0/tar.gz/{TRIALGPT2_COMMIT}"
FILES = ["queries.jsonl", "qrels/test.tsv", "retrieved_trials.json"]
TRIALGPT2_FILES = ["trialgpt2/cases.jsonl", "trialgpt2/trials.jsonl"]
USER_AGENT = "trialsieve-class-project"

# SHA-256 of every file `download` writes; a mismatch means different data than our results used.
SHA256 = {
    2021: {
        "queries.jsonl": "292ef5c4bb3393a800320386a7415e5919c3eaa95b9ae1d1b8ac43a65e51e00c",
        "qrels/test.tsv": "7d22a83550ec02d1fe506a311b3bcb6d8d438cc491be0000d6a9711e1c05b5f4",
        "retrieved_trials.json": "86222e0ae2f0f0a99765d6b4b730dac080ea3be2c01316dec7ecce740be6bcc7",
        "trialgpt2/cases.jsonl": "9ac486855c76d62f27d51e520b52c01ee972a5a97ead728e5e6a9822e8aa12f3",
        "trialgpt2/trials.jsonl": "40b1ce30d4772e23659e005e62c4ac5e66b7e5dcb5ae83daa6be4d10164766bb",
    },
    2022: {
        "queries.jsonl": "329a8e55d56b55c81335119d3c26177a6ac9cddf10ed85ea4ab676d8d1d96964",
        "qrels/test.tsv": "ca11e9777c2a8d902da2cc5d4cf5df5436894e379a358b58532b1ee24dc13826",
        "retrieved_trials.json": "c9fd3b96cdaec0bf8fc1e972102ca47ebc8ea7a1a7f231aa8ac419c520632b76",
        "trialgpt2/cases.jsonl": "0db7282aa04ebcae5cc9d301005a1608a3e45019f4a91918c87f41564c5957d2",
        "trialgpt2/trials.jsonl": "92497f6c1f96a73f471612fda1d4bb526fa7e2a4b89176a764ada00914ef2c49",
    },
}

# Patient IDs of the held-out test set. Their labels never load by accident.
HELD_OUT_PREFIX = "trec-2022"


class HeldOutError(RuntimeError):
    """Someone tried to read the held-out (TREC 2022) labels outside `evaluate --split test`."""


def sha256(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _atomic_write(dest: Path, data: bytes) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(f".{dest.name}.{os.getpid()}.part")
    tmp.write_bytes(data)
    tmp.replace(dest)  # a broken download never leaves a half file that later runs would trust


def _get(url: str, timeout: float = 300) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def check_files(year: int, trec_dir: str | Path) -> dict[str, str]:
    """{file: "ok" | "missing" | "changed" | "unpinned"} for every file of one year."""
    out = {}
    for name in FILES + TRIALGPT2_FILES:
        path = Path(trec_dir) / name
        want = SHA256.get(year, {}).get(name)
        if not path.exists():
            out[name] = "missing"
        elif want is None:
            out[name] = "unpinned"
        else:
            out[name] = "ok" if sha256(path) == want else "changed"
    return out


def download(year: int, data_dir: str | Path) -> Path:
    """Fetch one TREC year: TrialGPT's three files (47 MB for 2021) and TrialGPT 2.0's
    candidate lists and trial records (one 57 MB archive, about 80 MB kept).

    Files already present are kept if their SHA-256 matches; a mismatch stops the
    download so nobody scores a different dataset by accident.
    """
    out = Path(data_dir) / f"trec_{year}"
    for name in FILES:
        dest = out / name
        want = SHA256.get(year, {}).get(name)
        if not dest.exists():
            print(f"downloading {name} ...", flush=True)
            _atomic_write(dest, _get(f"{BASE_URL}/trec_{year}/{name}"))
        if want and sha256(dest) != want:
            raise RuntimeError(f"{dest} is not the pinned TrialGPT file (SHA-256 differs). "
                               "Move it away and download again.")
    if not all((out / name).exists() for name in TRIALGPT2_FILES):
        print("downloading TrialGPT 2.0 candidate lists and trial records ...", flush=True)
        _download_trialgpt2(year, out)
    for name in TRIALGPT2_FILES:
        want = SHA256.get(year, {}).get(name)
        if want and sha256(out / name) != want:
            raise RuntimeError(f"{out / name} is not the pinned TrialGPT 2.0 data (SHA-256 differs).")
    return out


def _download_trialgpt2(year: int, out: Path) -> None:
    """Stream the pinned archive and keep only data/trec_<year>: cases plus one JSON line per trial.

    Member names are only compared, never used as paths, so the archive cannot write
    outside `out`.
    """
    prefix = f"data/trec_{year}/"
    cases: bytes | None = None
    trials: dict[str, dict] = {}
    req = urllib.request.Request(TRIALGPT2_TARBALL, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=300) as resp, tarfile.open(fileobj=resp, mode="r|gz") as tf:
        for m in tf:
            if not m.isfile():
                continue
            rel = m.name.split("/", 1)[-1]
            if not rel.startswith(prefix):
                continue
            rest = rel[len(prefix):]
            f = tf.extractfile(m)
            if f is None:
                continue
            if rest == "benchmark_cases.jsonl":
                cases = f.read()
            elif rest.startswith("trials/") and rest.endswith(".json"):
                rec = json.loads(f.read())
                trials[rec.get("nctid") or Path(rest).stem] = rec
    if cases is None or not trials:
        raise RuntimeError(f"TrialGPT 2.0 archive has no data for {year}")
    rows = []
    for line in cases.decode().splitlines():
        if line.strip():
            d = json.loads(line)
            rows.append({"patient_id": d["patient_id"], "candidate_trial_ids": sorted(d["candidate_trial_ids"])})
    _atomic_write(out / "trialgpt2" / "cases.jsonl", "".join(json.dumps(r) + "\n" for r in rows).encode())
    _atomic_write(out / "trialgpt2" / "trials.jsonl",
                  "".join(json.dumps(trials[k], sort_keys=True) + "\n" for k in sorted(trials)).encode())


def load_queries(trec_dir: str | Path) -> dict[str, str]:
    notes = {}
    for line in (Path(trec_dir) / "queries.jsonl").read_text().splitlines():
        if line.strip():
            d = json.loads(line)
            notes[d["_id"]] = d["text"]
    return notes


def load_qrels(trec_dir: str | Path, allow_held_out: bool = False) -> dict[tuple[str, str], int]:
    """Expert labels. The held-out 2022 labels need `allow_held_out`, which only the
    guarded `evaluate --split test` passes."""
    qrels = {}
    lines = (Path(trec_dir) / "qrels" / "test.tsv").read_text().splitlines()
    for line in lines[1:]:
        if line.strip():
            q, t, s = line.split("\t")
            if q.startswith(HELD_OUT_PREFIX) and not allow_held_out:
                raise HeldOutError(
                    f"{trec_dir} holds the held-out TREC 2022 labels. They load only through "
                    "`python -m trialsieve evaluate --split test --held-out-reason \"...\"`, once.")
            qrels[(q, t)] = int(s)
    return qrels


def load_candidates(trec_dir: str | Path) -> dict[str, list[str]]:
    """Every judged trial per patient, sorted by NCT ID (TrialGPT 2.0 cases; no labels)."""
    out = {}
    for line in (Path(trec_dir) / "trialgpt2" / "cases.jsonl").read_text().splitlines():
        if line.strip():
            d = json.loads(line)
            out[d["patient_id"]] = sorted(d["candidate_trial_ids"])
    return out


def record_to_trial(rec: dict) -> Trial:
    return Trial(
        nct_id=rec.get("nctid", ""),
        title=rec.get("title") or "",
        conditions=list(rec.get("condition") or []),
        status=rec.get("overall_status") or None,
        min_age=rec.get("minimum_age") or None,
        max_age=rec.get("maximum_age") or None,
        sex=rec.get("sex") or None,
        criteria_text=rec.get("raw_criteria") or "",
        summary=rec.get("brief_summary") or "",
        source="trialgpt2",
    )


def load_trial_records(trec_dir: str | Path, ids: set[str] | None = None) -> dict[str, Trial]:
    """TrialGPT 2.0's record for each candidate trial (all of them, or only `ids`)."""
    out = {}
    path = Path(trec_dir) / "trialgpt2" / "trials.jsonl"
    with open(path) as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            if ids is None or rec.get("nctid") in ids:
                out[rec["nctid"]] = record_to_trial(rec)
    return out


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


def trial_for(nct: str, snap: dict, api: dict, records: dict | None = None) -> Trial:
    """The trial as the judge sees it in every TREC eval (the trec-screen path).

    The 2021 text the TREC experts judged, with today's age, sex and status fields from
    ClinicalTrials.gov. About half the judged trials are missing from TrialGPT's file;
    for those the live record is the text we have (it may have changed). A trial gone
    from ClinicalTrials.gov falls back to its TrialGPT 2.0 record. KeyError if none.
    """
    if nct in snap:
        if nct in api:
            return snap[nct].with_structured_fields(api[nct])
        if records and nct in records:
            return snap[nct].with_structured_fields(records[nct])
        return snap[nct]
    if nct in api:
        return api[nct]
    if records and nct in records:
        return records[nct]
    raise KeyError(f"{nct}: not in the TREC files, on ClinicalTrials.gov or in TrialGPT 2.0")


def load_ranking(path: str | Path) -> dict[str, list[str]]:
    """A ranking CSV (patient_id, trial_id, rank[, score]) as each patient's trial IDs, best first."""
    import csv

    rows: dict[str, list[tuple[int, str]]] = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            rows.setdefault(row["patient_id"], []).append((int(row["rank"]), row["trial_id"]))
    return {pid: [n for _, n in sorted(r)] for pid, r in rows.items()}
