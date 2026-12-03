"""Latency of each ranker in the live app's setting: one screen ranks up to 200 trials.

The trials are the demo patient's recorded ClinicalTrials.gov answer (app/recordings: 200
breast cancer trials near Brooklyn, live text, so long eligibility sections); the ranker gets the
ones the code rules keep for her (194), as app/pipeline.py does. Each ranker runs in a fresh
process: the import and model-load times are what the app pays once at start; the first
ranking includes warm-up, the median of the next three is a steady screen.

    python results/2026-12-03/ranking/latency.py --devices cpu,mps --out results/2026-12-03/ranking/latency.json
    python results/2026-12-03/ranking/latency.py --one minilm --device cpu     # one measurement, JSON

mps is the Apple GPU, the device the app's models use by default on a Mac.
"""
from __future__ import annotations

import argparse
import json
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

RANKERS = ["minilm", "minilm_l12", "mpnet", "multiqa_minilm", "bge_small", "bge_base", "medcpt", "medcpt_ce_all",
           "minilm_ce50", "minilm_ce100", "msmarco_ce_all", "minilm_msce50", "minilm_msce100", "minilm_mpnet50",
           "minilm_mpnet100"]
SIBLINGS = {"minilm_l12": ("sentence-transformers/all-MiniLM-L12-v2", 256),
            "mpnet": ("sentence-transformers/all-mpnet-base-v2", None),
            "multiqa_minilm": ("sentence-transformers/multi-qa-MiniLM-L6-cos-v1", None)}


def demo_candidates():
    from app import replay, search
    from app.pipeline import code_rules_rule_out
    from trialsieve.ctgov import parse_study

    rec = replay.load()
    pages = replay.load_ctgov()["pages"]
    found = [search.Candidate(parse_study(s), "", "", "", 0.0) for p in pages for s in p["answer"]["studies"]]
    return rec.note, [c for c in found if not code_rules_rule_out(rec.note, c.trial)], len(found)


def build(name: str, device: str):
    """An object with rank(note, candidates, top_k), its models loaded on `device`."""
    import importlib

    exp = importlib.import_module("compare")
    if name == "minilm":
        from sentence_transformers import SentenceTransformer

        from app.ranker import EmbeddingRanker

        return EmbeddingRanker(model=SentenceTransformer(EmbeddingRanker.MODEL_NAME, device=device))
    if name.startswith("minilm_mpnet"):  # MiniLM, then MPNet reorders its top N
        return _Rerank(build("minilm", device), build("mpnet", device), int(name[len("minilm_mpnet"):]))
    if name in SIBLINGS:  # MiniLM's siblings: the app's EmbeddingRanker with another model
        from sentence_transformers import SentenceTransformer

        from app.ranker import EmbeddingRanker

        model_name, window = SIBLINGS[name]
        model = SentenceTransformer(model_name, device=device)
        if window:
            model.max_seq_length = window
        return EmbeddingRanker(model=model)
    if name.startswith("bge_"):
        from sentence_transformers import SentenceTransformer

        model = SentenceTransformer(f"BAAI/bge-{name[4:]}-en-v1.5", device=device)
        model.max_seq_length = 512
        return _Bi(lambda notes: model.encode([exp.BGE_QUERY + n for n in notes], normalize_embeddings=True),
                   lambda ts: model.encode([exp.text_current(t) for t in ts], batch_size=32,
                                           normalize_embeddings=True))
    if name == "medcpt":
        q = _Cls("ncbi/MedCPT-Query-Encoder", device)
        art = _Cls("ncbi/MedCPT-Article-Encoder", device)
        return _Bi(lambda notes: q(notes), lambda ts: art([exp.article_pair(t) for t in ts]))
    if name in ("medcpt_ce_all", "msmarco_ce_all") or name.startswith(("minilm_ce", "minilm_msce")):
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        which = "msmarco" if "msmarco" in name or name.startswith("minilm_msce") else "medcpt"
        model_name = exp.CROSS_MODELS[which]
        tok = AutoTokenizer.from_pretrained(model_name)
        ce = AutoModelForSequenceClassification.from_pretrained(model_name).to(device).eval()
        first = build("minilm", device) if name.startswith("minilm_") else None
        depth = int(name[len(name.rstrip("0123456789")):]) if first else None  # minilm_ce50 -> 50
        return _Cross(tok, ce, first, depth, exp.cross_text)
    raise SystemExit(f"unknown ranker {name}")


class _Cls:
    def __init__(self, name, device):
        from transformers import AutoModel, AutoTokenizer

        self.tok = AutoTokenizer.from_pretrained(name)
        self.model = AutoModel.from_pretrained(name).to(device).eval()

    def __call__(self, inputs, batch_size=32):
        import numpy as np
        import torch

        out = []
        with torch.inference_mode():
            for s in range(0, len(inputs), batch_size):
                b = inputs[s:s + batch_size]
                if isinstance(b[0], tuple):
                    enc = self.tok([x for x, _ in b], [y for _, y in b], truncation=True, padding=True,
                                   max_length=512, return_tensors="pt")
                else:
                    enc = self.tok(b, truncation=True, padding=True, max_length=512, return_tensors="pt")
                enc = {k: v.to(self.model.device) for k, v in enc.items()}
                out.append(self.model(**enc).last_hidden_state[:, 0, :].float().cpu().numpy())
        return np.concatenate(out)


class _Bi:
    def __init__(self, enc_notes, enc_trials):
        self.enc_notes, self.enc_trials = enc_notes, enc_trials

    def rank(self, note, candidates, top_k=20):
        sims = self.enc_trials([c.trial for c in candidates]) @ self.enc_notes([note])[0]
        order = sorted(range(len(candidates)), key=lambda i: (-float(sims[i]), candidates[i].trial.nct_id))
        return [candidates[i] for i in order[:top_k]]


class _Rerank:
    def __init__(self, first, second, depth):
        self.first, self.second, self.depth = first, second, depth

    def rank(self, note, candidates, top_k=20):
        return self.second.rank(note, self.first.rank(note, candidates, top_k=self.depth), top_k=top_k)


class _Cross:
    def __init__(self, tok, model, first, depth, text):
        self.tok, self.model, self.first, self.depth, self.text = tok, model, first, depth, text

    def rank(self, note, candidates, top_k=20):
        import torch

        pool = self.first.rank(note, candidates, top_k=self.depth) if self.first else list(candidates)
        scores = []
        with torch.inference_mode():
            for s in range(0, len(pool), 32):
                b = pool[s:s + 32]
                enc = self.tok([note] * len(b), [self.text(c.trial) for c in b], truncation="longest_first",
                               padding=True, max_length=512, return_tensors="pt")
                enc = {k: v.to(self.model.device) for k, v in enc.items()}
                scores += self.model(**enc).logits.squeeze(-1).float().cpu().tolist()
        order = sorted(range(len(pool)), key=lambda i: (-scores[i], pool[i].trial.nct_id))
        return [pool[i] for i in order[:top_k]]


def one(name: str, device: str, repeats: int = 4) -> dict:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    t0 = time.perf_counter()
    import torch  # noqa: F401
    import sentence_transformers  # noqa: F401
    import transformers  # noqa: F401
    t1 = time.perf_counter()
    note, candidates, found = demo_candidates()
    t2 = time.perf_counter()
    ranker = build(name, device)
    t3 = time.perf_counter()
    times, kept = [], None
    for _ in range(repeats):
        s = time.perf_counter()
        kept = ranker.rank(note, candidates, top_k=15)
        times.append(time.perf_counter() - s)
    import torch as _t

    return {"ranker": name, "device": device, "trials_found": found, "trials_ranked": len(candidates),
            "import_seconds": round(t1 - t0, 2), "model_load_seconds": round(t3 - t2, 2),
            "first_rank_seconds": round(times[0], 2), "steady_rank_seconds": round(statistics.median(times[1:]), 2),
            "all_rank_seconds": [round(x, 2) for x in times], "torch_threads": _t.get_num_threads(),
            "top15": [c.trial.nct_id for c in kept]}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--one", help="measure one ranker in this process and print JSON")
    p.add_argument("--device", default="cpu")
    p.add_argument("--rankers", default=",".join(RANKERS))
    p.add_argument("--devices", default="cpu,mps")
    p.add_argument("--out", help="JSON file; rows already in it for other rankers or devices are kept")
    a = p.parse_args(argv)
    if a.one:
        print(json.dumps(one(a.one, a.device)))
        return
    out = Path(a.out) if a.out else None
    rows = json.loads(out.read_text())["rows"] if out and out.exists() else []
    for device in a.devices.split(","):
        for name in a.rankers.split(","):
            r = subprocess.run([sys.executable, __file__, "--one", name, "--device", device], cwd=ROOT,
                               capture_output=True, text=True)
            if r.returncode != 0:
                print(f"{name} on {device} failed:\n{r.stderr[-2000:]}", file=sys.stderr)
                continue
            row = json.loads(r.stdout.strip().splitlines()[-1])
            row["measured_et"] = _now_et()
            rows = [x for x in rows if (x["ranker"], x["device"]) != (name, device)] + [row]
            print(f"{name:14} {device:4} import {row['import_seconds']:5.1f}s  load {row['model_load_seconds']:5.1f}s  "
                  f"rank {row['trials_ranked']} trials: first {row['first_rank_seconds']:5.1f}s, "
                  f"steady {row['steady_rank_seconds']:5.1f}s", flush=True)
            if out:  # after every measurement, so a long run keeps what it has
                meta = {"machine": platform.machine(), "processor": _cpu(), "python": platform.python_version()}
                out.write_text(json.dumps({"meta": meta, "rows": rows}, indent=1) + "\n")


def _now_et() -> str:
    from datetime import datetime

    try:
        from zoneinfo import ZoneInfo

        return datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %I:%M %p ET")
    except Exception:  # noqa: BLE001 - no time zone data on this machine
        return datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")


def _cpu() -> str:
    try:
        return subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True).stdout.strip()
    except OSError:
        return platform.processor()


if __name__ == "__main__":
    main()
