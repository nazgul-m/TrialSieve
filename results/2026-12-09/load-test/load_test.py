"""Send N screens to a running TrialSieve server at once and report what each one took.

Usage (the server must already run, ideally with TRIALSIEVE_NO_CACHE=1 and its own call log):

    python3 load_test.py --port 8765 --log /tmp/calls.jsonl --out summary.json \
        --cases cases.json [--top-k 15]

cases.json: [{"id": ..., "note": ..., "condition": ..., "location": ..., "age": "", "sex": ""}, ...]
Every case is POSTed at the same moment (one thread each), the way the TA ran 12 screens at once.
Each POST carries its own trace, follows nothing, and the script then polls /api/screen/<trace>
until the screen is done. The call log (one JSON line per model call, with the trace) gives each
screen's model calls, failures and retries.
"""
from __future__ import annotations

import argparse
import json
import secrets
import threading
import time
import urllib.parse
import urllib.request


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def post(base: str, fields: dict) -> int:
    opener = urllib.request.build_opener(NoRedirect)
    data = urllib.parse.urlencode(fields).encode()
    try:
        with opener.open(urllib.request.Request(base + "/", data=data, method="POST"), timeout=60) as r:
            return r.status
    except urllib.error.HTTPError as e:  # the 303 lands here because redirects are not followed
        return e.code


def status(base: str, trace: str) -> dict:
    with urllib.request.urlopen(f"{base}/api/screen/{trace}", timeout=30) as r:
        return json.loads(r.read())


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, required=True)
    p.add_argument("--cases", required=True)
    p.add_argument("--log", required=True, help="the server's call log (TRIALSIEVE_CALL_LOG)")
    p.add_argument("--out", required=True)
    p.add_argument("--top-k", default="15")
    p.add_argument("--radius", default="50")
    p.add_argument("--wait", type=float, default=0, help="seconds to wait for the server to answer first")
    a = p.parse_args()
    base = f"http://127.0.0.1:{a.port}"
    deadline = time.time() + a.wait
    while True:
        try:
            urllib.request.urlopen(base + "/", timeout=5).read()
            break
        except OSError:
            if time.time() > deadline:
                raise SystemExit("the server did not answer")
            time.sleep(1)
    cases = json.load(open(a.cases))
    traces = {c["id"]: secrets.token_hex(8) for c in cases}
    codes: dict[str, int] = {}
    barrier = threading.Barrier(len(cases))

    def send(c: dict) -> None:
        fields = {"note": c["note"], "condition": c["condition"], "location": c["location"],
                  "radius": a.radius, "top_k": a.top_k, "trace": traces[c["id"]]}
        for k in ("age", "sex"):
            if c.get(k):
                fields[k] = c[k]
        barrier.wait()
        codes[c["id"]] = post(base, fields)

    sent_at = time.time()
    threads = [threading.Thread(target=send, args=(c,)) for c in cases]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    final: dict[str, dict] = {}
    while len(final) < len(cases):
        for c in cases:
            if c["id"] in final:
                continue
            s = status(base, traces[c["id"]])
            if s["state"] != "running":
                final[c["id"]] = s
        time.sleep(0.5)
    wall = time.time() - sent_at

    calls = [json.loads(line) for line in open(a.log) if line.strip()]
    rows = []
    for c in cases:
        mine = [r for r in calls if r.get("trace_id") == traces[c["id"]]]
        s = final[c["id"]]
        rows.append({
            "id": c["id"], "trace": traces[c["id"]], "post_status": codes.get(c["id"]), "state": s["state"],
            "seconds": s["seconds"], "error": s["error"], "model_calls": len(mine),
            "failed_calls": sum(1 for r in mine if r.get("outcome") == "error"),
            "retried_calls": sum(1 for r in mine if (r.get("attempts") or 1) > 1),
            "cache_hits": sum(1 for r in mine if r.get("cache_hit")),
            "cost_usd": round(sum(r.get("cost_usd") or 0 for r in mine), 4),
        })
    summary = {
        "screens_at_once": len(cases), "wall_seconds": round(wall, 1), "top_k": int(a.top_k),
        "done": sum(1 for r in rows if r["state"] == "done"),
        "model_calls": sum(r["model_calls"] for r in rows),
        "failed_calls": sum(r["failed_calls"] for r in rows),
        "retried_calls": sum(r["retried_calls"] for r in rows),
        "cache_hits": sum(r["cache_hits"] for r in rows),
        "cost_usd": round(sum(r["cost_usd"] for r in rows), 4),
        "slowest_seconds": max(r["seconds"] for r in rows),
        "screens": rows,
    }
    json.dump(summary, open(a.out, "w"), indent=1)
    print(json.dumps({k: v for k, v in summary.items() if k != "screens"}))
    for r in rows:
        print(f"{r['id']:40s} {r['state']:6s} {r['seconds']:6.1f}s calls {r['model_calls']:3d} "
              f"failed {r['failed_calls']} retried {r['retried_calls']} ${r['cost_usd']:.3f}")


if __name__ == "__main__":
    main()
