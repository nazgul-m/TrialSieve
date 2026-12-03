"""Cost and time per patient screen, from model-call logs: `python -m trialsieve cost-report`.

Reads the app's `logs/model_calls.jsonl` and the evals' `*model_calls.jsonl` files (the
format is in `calllog.py`). A screen is one trace with at least one judge call. For each
log it prints p50 and p95 of cost and time per screen, totals, the cache-hit rate and the
errors by code.

- Cost is what the calls cost (a cache hit is free). When some answers came from the
  cache, the report also gives the cost at list price as if none had: what a first run
  of the same screens costs.
- Standard calls and Gemini Batch Mode answers (`evaluate --batch`, half price; their
  log is `batch_calls.jsonl` in the run's folder) are priced at their own tier, and a
  log with Batch Mode answers shows the spend of each tier.
- Time is the span from the first judge call's start to the last one's end. It leaves out
  the live search and the ranker (a second or two in the app; the page shows the whole
  time), and the note-reading call, which happens before the coordinator presses Screen.
- Logs written before Dec 3, 2026 have one line per call and no screen IDs or timestamps.
  For those, the report splits the calls by patient using the run's metrics file
  (`X_metrics.json` next to `X_model_calls.jsonl`, or `screen_metrics.json`), which
  counts each patient's calls in run order; their time per screen is unknown.
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from . import calllog

DEFAULT_LOG = Path(__file__).resolve().parent.parent / "logs" / "model_calls.jsonl"


# ---- reading ---------------------------------------------------------------------------
def _legacy_code(error: str | None) -> str | None:
    if not error:
        return None
    m = re.search(r"HTTP (\d{3})", error)
    if m:
        return f"http_{m.group(1)}"
    if "network error" in error:
        return "network"
    if "no answer from the model" in error:
        return "blocked"
    return "error"


def _from_legacy(row: dict) -> dict:
    """An old `judge.Trace` line (one per call, Nov 2026) in the current record format."""
    error = row.get("error")
    seconds = row.get("seconds")
    return calllog.record(
        trace_id=None, call_id=row.get("trace_id"), ts=None, step="judge",
        model=row.get("model") or "", prompt_version=row.get("prompt_version") or "",
        latency_ms=round(seconds * 1000) if seconds is not None else None,
        cache_hit=bool(row.get("cached")), input_tokens=row.get("input_tokens"),
        output_tokens=row.get("output_tokens"), thinking_tokens=row.get("thinking_tokens"),
        outcome="error" if error else "ok", error_code=_legacy_code(error), error=error)


def _legacy_patients(path: Path, n_calls: int) -> tuple[list[str] | None, str]:
    """Patient IDs for an old log's lines, from the run's metrics file, if the counts add up."""
    names = []
    if path.name.endswith("_model_calls.jsonl"):
        names.append(path.name[: -len("_model_calls.jsonl")] + "_metrics.json")
    names.append("screen_metrics.json")
    for name in names:
        metrics = path.with_name(name)
        if not metrics.exists():
            continue
        try:
            per = json.loads(metrics.read_text()).get("per_patient") or {}
        except (OSError, ValueError):
            continue
        counts = [(pid, int((v or {}).get("model_calls") or 0)) for pid, v in per.items()]
        if counts and sum(c for _, c in counts) == n_calls:
            return [pid for pid, c in counts for _ in range(c)], name
    return None, ""


def read_log(path: str | Path) -> tuple[list[dict], str]:
    """The records in one log file, and a note on how an old-format file was read."""
    path = Path(path)
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    if all("call_id" in r for r in rows):
        return rows, ""
    records = [r if "call_id" in r else _from_legacy(r) for r in rows]
    if any("call_id" in r for r in rows):
        return records, "mixed old and new lines; old lines have no screen ID"
    patients, source = _legacy_patients(path, len(records))
    if patients is None:
        return records, "old log format with no screen IDs, and no metrics file to split it by patient"
    for rec, pid in zip(records, patients):
        rec["trace_id"], rec["patient_id"] = f"patient:{pid}", pid
    return records, f"old log format: calls split by patient using {source} (call counts in run order)"


def find_logs(paths: list[str]) -> list[Path]:
    """Files as given; folders give every *model_calls.jsonl and batch_calls.jsonl inside them."""
    found: list[Path] = []
    for p in map(Path, paths or [str(DEFAULT_LOG)]):
        if p.is_dir():
            found.extend(sorted(p.glob("*model_calls.jsonl")) + sorted(p.glob("batch_calls.jsonl")))
        elif p.exists():
            found.append(p)
        else:
            hint = " (the app writes it at its first model call)" if p == DEFAULT_LOG else ""
            raise FileNotFoundError(f"{p}: no such log{hint}")
    return found


# ---- numbers ---------------------------------------------------------------------------
def percentile(values: list[float], q: float) -> float | None:
    """Linear interpolation between the closest ranks (numpy's default); None when empty."""
    xs = sorted(values)
    if not xs:
        return None
    pos = (len(xs) - 1) * q
    lo, hi = math.floor(pos), math.ceil(pos)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def _when(ts: str) -> float:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()


def screens(records: list[dict]) -> list[dict]:
    """One row per patient screen: a trace with at least one judge call."""
    by_trace: dict[str, list[dict]] = defaultdict(list)
    for r in records:
        if r.get("trace_id") and r.get("trace_id") != "untraced":
            by_trace[r["trace_id"]].append(r)
    rows = []
    for trace, recs in by_trace.items():
        judge = [r for r in recs if r.get("step", "judge") == "judge"]
        if not judge:
            continue
        timed = [r for r in judge if r.get("ts") and r.get("latency_ms") is not None]
        wall = None
        if timed and len(timed) == len(judge):
            start = min(_when(r["ts"]) for r in timed)
            end = max(_when(r["ts"]) + r["latency_ms"] / 1000 for r in timed)
            wall = end - start
        list_costs = [calllog.list_cost(r) for r in recs]
        t = calllog.totals(recs)
        rows.append({
            "trace_id": trace, "patient_id": next((r.get("patient_id") for r in recs if r.get("patient_id")), None),
            "started": min((r["ts"] for r in recs if r.get("ts")), default=None),
            "calls": t["calls"], "cache_hits": t["cache_hits"], "errors": t["errors"],
            "input_tokens": t["input_tokens"], "output_tokens": t["output_tokens"] + t["thinking_tokens"],
            "cost_usd": t["cost_usd"],
            "list_cost_usd": None if any(c is None for c in list_costs) else round(sum(list_costs), 6),
            "seconds": None if wall is None else round(wall, 3),
            "call_seconds": round(sum((r.get("latency_ms") or 0) for r in judge) / 1000, 3),
        })
    return rows


def summarize(records: list[dict]) -> dict:
    rows = screens(records)
    t = calllog.totals(records)
    fresh = [r for r in records if not r.get("cache_hit") and r.get("outcome") != "error"]
    latencies = [r["latency_ms"] / 1000 for r in fresh if r.get("latency_ms") is not None]
    list_costs = [calllog.list_cost(r) for r in records]

    def spread(key: str) -> dict:
        vals = [r[key] for r in rows if r[key] is not None]
        if len(vals) < len(rows) or not vals:
            return {"p50": None, "p95": None, "max": None, "n": len(vals)}
        return {"p50": percentile(vals, 0.5), "p95": percentile(vals, 0.95), "max": max(vals), "n": len(vals)}

    return {
        "screens": len(rows),
        "calls": t["calls"],
        "cache_hits": t["cache_hits"],
        "cache_hit_rate": t["cache_hits"] / t["calls"] if t["calls"] else None,
        "errors": t["errors"],
        "errors_by_code": dict(Counter(r.get("error_code") or "unknown" for r in records
                                       if r.get("outcome") == "error")),
        "incomplete": sum(1 for r in records if r.get("outcome") == "incomplete"),
        "unpriced_calls": t["unpriced"],
        "models": dict(Counter(r.get("model") or "?" for r in records)),
        "prompts": dict(Counter(r.get("prompt_version") or "?" for r in records)),
        "input_tokens": t["input_tokens"], "output_tokens": t["output_tokens"],
        "thinking_tokens": t["thinking_tokens"],
        "cost_usd": t["cost_usd"],
        "list_cost_usd": None if any(c is None for c in list_costs) else round(sum(list_costs), 6),
        "by_tier": t["by_tier"],
        "per_screen": {"cost_usd": spread("cost_usd"), "list_cost_usd": spread("list_cost_usd"),
                       "seconds": spread("seconds"), "call_seconds": spread("call_seconds"),
                       "calls": spread("calls")},
        "call_latency_s": {"p50": percentile(latencies, 0.5), "p95": percentile(latencies, 0.95),
                           "n": len(latencies)},
        "screen_rows": rows,
    }


# ---- printing --------------------------------------------------------------------------
def _usd(x: float | None) -> str:
    return "n/a" if x is None else f"${x:.4f}"


def _sec(x: float | None) -> str:
    return "n/a" if x is None else f"{x:.1f} s"


def _block(title: str, s: dict, note: str = "", show_screens: bool = False) -> list[str]:
    out = [title]
    if note:
        out.append(f"  {note}")
    rate = "n/a" if s["cache_hit_rate"] is None else f"{s['cache_hit_rate']:.0%}"
    errors = ", ".join(f"{k} {v}" for k, v in sorted(s["errors_by_code"].items())) or "none"
    prompts = ", ".join(f"{k} {v}" for k, v in sorted(s["prompts"].items()))
    out.append(f"  {s['screens']} screens, {s['calls']} calls ({prompts}); from cache {s['cache_hits']} ({rate}); "
               f"errors {s['errors']} ({errors})" + (f"; cut off {s['incomplete']}" if s["incomplete"] else ""))
    ps = s["per_screen"]
    if s["screens"]:
        out.append(f"  {'per screen':16}{'p50':>10}{'p95':>10}{'max':>10}")
        c = ps["cost_usd"]
        out.append(f"  {'cost':16}{_usd(c['p50']):>10}{_usd(c['p95']):>10}{_usd(c['max']):>10}")
        if s["cache_hits"]:
            c = ps["list_cost_usd"]
            out.append(f"  {'  without cache':16}{_usd(c['p50']):>10}{_usd(c['p95']):>10}{_usd(c['max']):>10}")
        w = ps["seconds"]
        if w["p50"] is not None:
            out.append(f"  {'time':16}{_sec(w['p50']):>10}{_sec(w['p95']):>10}{_sec(w['max']):>10}")
        else:
            cs = ps["call_seconds"]
            out.append(f"  {'time':16}{'n/a':>10}  (no timestamps; summed call time p50 {_sec(cs['p50'])}, "
                       f"p95 {_sec(cs['p95'])})")
        n = ps["calls"]
        out.append(f"  {'model calls':16}{n['p50']:>10.1f}{n['p95']:>10.1f}{n['max']:>10.0f}")
    total = f"  total cost {_usd(s['cost_usd'])}"
    if s["cache_hits"] and s["list_cost_usd"] is not None:
        total += f" ({_usd(s['list_cost_usd'])} at list price without the cache)"
    total += (f"; tokens in {s['input_tokens']:,}, out {s['output_tokens']:,}"
              + (f", thinking {s['thinking_tokens']:,}" if s["thinking_tokens"] else ""))
    out.append(total)
    tiers = s["by_tier"]
    if "batch" in tiers:
        parts = []
        for name in ("standard", "batch"):
            t = tiers.get(name)
            if t:
                parts.append(f"{name} {_usd(t['cost_usd'])} ({t['calls']} call{'s' if t['calls'] != 1 else ''}"
                             + (f", {_usd(t['list_cost_usd'])} at the standard price" if name == "batch" else "")
                             + ")")
        out.append("  by tier: " + ", ".join(parts))
    if s["unpriced_calls"]:
        out.append(f"  {s['unpriced_calls']} calls used a model with no price in calllog.PRICES: "
                   f"{', '.join(s['models'])}")
    lat = s["call_latency_s"]
    if lat["n"]:
        out.append(f"  per call (not from cache): latency p50 {_sec(lat['p50'])}, p95 {_sec(lat['p95'])}")
    if show_screens and s["screen_rows"]:
        out.append(f"  {'screen':22}{'started (UTC)':>22}{'calls':>6}{'cache':>6}{'err':>4}{'cost':>10}{'time':>9}")
        for r in sorted(s["screen_rows"], key=lambda r: r["started"] or ""):
            name = r["patient_id"] or r["trace_id"]
            out.append(f"  {name[:22]:22}{(r['started'] or '-')[:19]:>22}{r['calls']:>6}{r['cache_hits']:>6}"
                       f"{r['errors']:>4}{_usd(r['cost_usd']):>10}{_sec(r['seconds']):>9}")
    return out


def report(paths: list[str], show_screens: bool = False) -> tuple[str, dict]:
    files = find_logs(paths)
    if not files:
        raise FileNotFoundError("no *model_calls.jsonl files found in " + ", ".join(paths))
    lines: list[str] = []
    data: dict = {"logs": {}}
    everything: list[dict] = []
    for i, f in enumerate(files):
        records, note = read_log(f)
        # Copies with the file's number in the trace ID, so traces stay apart in the total
        everything.extend({**r, "trace_id": f"{i}:{r['trace_id']}" if r.get("trace_id") else None}
                          for r in records)
        s = summarize(records)
        data["logs"][str(f)] = {**s, "note": note}
        lines += _block(str(f), s, note, show_screens) + [""]
    if len(files) > 1:
        s = summarize(everything)
        data["all"] = s
        lines += _block(f"All {len(files)} logs", s)
    return "\n".join(lines).rstrip() + "\n", data
