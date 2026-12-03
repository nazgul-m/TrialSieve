"""The held-out test set (TREC 2022, 50 patients) runs once, on purpose, and leaves a record.

`evaluate --split test` needs `--held-out-reason "why now"`. Before any test label
loads, the run is appended to results/held_out_ledger.jsonl (commit, time, command,
reason), which is committed with the results. A second run is refused unless
`--rerun-reason "why again"` is also given; that run is recorded the same way.

Every other way to read the 2022 labels (trec.load_qrels) refuses on its own, so
trec-screen, trec-hard-rules or a notebook cannot score the test set by accident.
"""
from __future__ import annotations

import json
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
LEDGER = REPO_ROOT / "results" / "held_out_ledger.jsonl"
MIN_REASON = 15  # characters: a sentence, not "x"


class HeldOutRefused(RuntimeError):
    """The held-out run was refused; the message says what to do."""


def now_et() -> str:
    try:
        from zoneinfo import ZoneInfo

        t = datetime.now(ZoneInfo("America/New_York"))
        return f"{t:%Y-%m-%d} {int(f'{t:%I}')}:{t:%M %p} {t.tzname() or 'ET'}"
    except Exception:  # noqa: BLE001 - no time zone data: say UTC rather than fail
        return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def git_state(root: Path = REPO_ROOT) -> dict:
    """The commit the code runs from, and tracked files changed since it."""
    def run(*args):
        out = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=30)
        return out.stdout.rstrip("\n") if out.returncode == 0 else None

    try:
        commit = run("rev-parse", "HEAD")
        changed = run("status", "--porcelain", "--untracked-files=no")
    except (OSError, subprocess.SubprocessError):
        commit, changed = None, None
    return {"commit": (commit or "").strip() or "unknown",
            "uncommitted_changes": [line[3:] for line in (changed or "").splitlines() if line.strip()]}


def read_ledger(ledger: Path | None = None) -> list[dict]:
    path = Path(ledger or LEDGER)
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def _append(entry: dict, ledger: Path) -> None:
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with open(ledger, "a") as f:
        f.write(json.dumps(entry) + "\n")
        f.flush()


def check_run(reason: str | None, rerun_reason: str | None, ledger: Path | None = None) -> list[dict]:
    """The rules for a held-out run, checked without recording anything (`evaluate --batch`
    checks them before it spends anything). Raises HeldOutRefused; returns the earlier runs."""
    ledger = Path(ledger or LEDGER)
    if not reason or len(reason.strip()) < MIN_REASON:
        raise HeldOutRefused(
            "--split test is the held-out TREC 2022 set and runs once. Add --held-out-reason \"...\" "
            f"with a written reason (at least {MIN_REASON} characters), e.g. \"final frozen version, Dec 9\".")
    earlier = [e for e in read_ledger(ledger) if e.get("event") == "started"]
    if earlier:
        last = earlier[-1]
        if not rerun_reason or len(rerun_reason.strip()) < MIN_REASON:
            raise HeldOutRefused(
                f"The held-out test already ran {len(earlier)} time(s); last on {last.get('time_et')} "
                f"at commit {str(last.get('commit'))[:10]} ({last.get('reason')!r}). A second run needs "
                f"--rerun-reason \"...\" saying why (at least {MIN_REASON} characters); it is recorded in {ledger}.")
    return earlier


def start_run(command: str, reason: str | None, rerun_reason: str | None, ledger: Path | None = None,
              data: dict | None = None) -> dict:
    """Check the rules and record the run before any test label is read. Raises HeldOutRefused."""
    ledger = Path(ledger or LEDGER)
    earlier = check_run(reason, rerun_reason, ledger)
    entry = {
        "event": "started",
        "run_id": uuid.uuid4().hex[:12],
        "run_number": len(earlier) + 1,
        "time_et": now_et(),
        "time_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        **git_state(),
        "command": command,
        "reason": reason.strip(),
        "rerun_reason": rerun_reason.strip() if rerun_reason else None,
        "data": data or {},
    }
    _append(entry, ledger)
    return entry


def finish_run(entry: dict, out_dir: str, headline: dict, ledger: Path | None = None) -> None:
    """Add where the results went and the headline numbers; commit the ledger with them."""
    _append({"event": "finished", "run_id": entry["run_id"], "time_et": now_et(), "results": out_dir,
             "headline": headline}, Path(ledger or LEDGER))
