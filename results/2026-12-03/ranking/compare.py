"""Ranking experiments (Dec 3): which ranker puts the most expert-eligible trials in front of the judge?

Every candidate ranks each TREC 2021 dev patient's judged trials, with the trial text from
TrialGPT 2.0's records, as `python -m trialsieve trec-rank` does. Ranking reads no labels.
`score` reads the experts' labels of the patients it is asked for, and no others.

    python results/2026-12-03/ranking/compare.py rank  [--rankers a,b,...]   # all 75 patients, no labels
    python results/2026-12-03/ranking/compare.py score --patients 1-20 [--rankers a,b,...] [--out DIR]

Patients are numbered in the TREC order (1 = trec-20211 ... 75 = trec-202175), as in the judge
work. Rankings are cached as CSVs in --cache-dir (embeddings too), outside git.

Metrics, rules-first as the app runs (age and sex rules in code drop trials before ranking;
trialsieve/evaluate.py does the same):
- NDCG@10 of the rules-first list (the ideal order from every judged candidate, as evaluate);
- recall@20 and recall@100: the share of expert-eligible pairs (label 2) inside each patient's
  top 20 or top 100 after the rules, pooled over patients, as the missed-patients funnel counts
  them (pairs the rules drop count as missed);
- NDCG@10 of the full list, for comparison with the Nov 21 numbers (0.594).
Intervals: 1,000 bootstrap resamples of patients (seed 0, as trialsieve/metrics.py); every
ranker is scored on the same resamples, so differences against the baseline are paired.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from trialsieve import evaluate as ev  # noqa: E402
from trialsieve import trec  # noqa: E402
from trialsieve.metrics import _ci, ndcg_at_k  # noqa: E402
from trialsieve.rankers import tokenize  # noqa: E402

TREC_DIR = ROOT / "data" / "trec_2021"
BASELINE = "minilm"


# ---- data ------------------------------------------------------------------------------------

def load(cache_dir: Path):
    notes = trec.load_queries(TREC_DIR)
    cands = trec.load_candidates(TREC_DIR)
    records = trec.load_trial_records(TREC_DIR)
    order = [p for p in notes if p in cands]  # TREC order, as evaluate
    return order, notes, cands, records


def hard_rule_fails(order, notes, cands, cache_dir: Path) -> dict[str, set[str]]:
    """Trials each patient's age or sex rules out, exactly as evaluate computes them (no labels)."""
    path = cache_dir / "hard_rule_fails.json"
    if path.exists():
        return {p: set(v) for p, v in json.loads(path.read_text()).items()}
    ids = {n for p in order for n in cands[p]}
    snap = trec.load_snapshot_trials(TREC_DIR)
    api = ev._api_records(ids, str(ROOT / "data" / "ctgov_cache"), offline=True)
    no_api = {n for n in ids if n not in api}
    recs = trec.load_trial_records(TREC_DIR, no_api) if no_api else {}
    trials = {n: trec.trial_for(n, snap, api, recs) for n in ids}
    fails = {p: sorted(n for n in cands[p] if ev._code_fails(notes[p], trials[n])) for p in order}
    path.write_text(json.dumps(fails))
    return {p: set(v) for p, v in fails.items()}


# ---- trial text --------------------------------------------------------------------------------

def text_current(t) -> str:
    """app/ranker.py EmbeddingRanker.trial_text: title, conditions, summary, criteria."""
    return " ".join([t.title or "", " ".join(t.conditions or []), t.summary or "", t.criteria_text or ""])


def text_title_conditions_summary(t) -> str:
    return " ".join([t.title or "", " ".join(t.conditions or []), t.summary or ""])


def article_pair(t) -> tuple[str, str]:
    """MedCPT's article encoder reads [title, abstract]; here [title, conditions, summary, criteria]."""
    body = " ".join([", ".join(t.conditions or []) + ".", t.summary or "", t.criteria_text or ""])
    return (t.title or "", body)


def chunks(t, words: int = 150, most: int = 8) -> list[str]:
    """Title and conditions, then the summary and criteria in windows of `words` words."""
    head = " ".join([t.title or "", " ".join(t.conditions or [])])
    body = " ".join([t.summary or "", t.criteria_text or ""]).split()
    if not body:
        return [head]
    return [head + " " + " ".join(body[i:i + words]) for i in range(0, min(len(body), words * most), words)]


# ---- encoders (cached) ---------------------------------------------------------------------

def device() -> str:
    import torch

    return "mps" if torch.backends.mps.is_available() else "cpu"


def st_encode(model_name: str, texts: list[str], cache: Path, max_seq_length: int | None = None,
              batch_size: int = 32):
    import numpy as np

    if cache.exists():
        return np.load(cache)
    from sentence_transformers import SentenceTransformer

    m = SentenceTransformer(model_name, device=device())
    if max_seq_length:
        m.max_seq_length = max_seq_length
    v = m.encode(texts, batch_size=batch_size, normalize_embeddings=True, show_progress_bar=False,
                 convert_to_numpy=True)
    np.save(cache, v)
    return v


def cls_encode(model_name: str, inputs: list, cache: Path, max_length: int, batch_size: int = 32):
    """[CLS] vectors from a BERT encoder (MedCPT). Inputs are strings or (a, b) pairs."""
    import numpy as np
    import torch
    from transformers import AutoModel, AutoTokenizer

    if cache.exists():
        return np.load(cache)
    tok = AutoTokenizer.from_pretrained(model_name)
    model = AutoModel.from_pretrained(model_name).to(device()).eval()
    out = [None] * len(inputs)
    by_len = sorted(range(len(inputs)), key=lambda i: -len(" ".join(inputs[i]) if isinstance(inputs[i], tuple)
                                                             else inputs[i]))
    with torch.inference_mode():
        for s in range(0, len(by_len), batch_size):
            idx = by_len[s:s + batch_size]
            batch = [inputs[i] for i in idx]
            if isinstance(batch[0], tuple):
                enc = tok([a for a, _ in batch], [b for _, b in batch], truncation=True, padding=True,
                          max_length=max_length, return_tensors="pt")
            else:
                enc = tok(batch, truncation=True, padding=True, max_length=max_length, return_tensors="pt")
            enc = {k: v.to(model.device) for k, v in enc.items()}
            vec = model(**enc).last_hidden_state[:, 0, :].float().cpu().numpy()
            for j, i in enumerate(idx):
                out[i] = vec[j]
    v = np.stack(out)
    np.save(cache, v)
    return v


def cross_scores(model_name: str, pairs: list[tuple[str, str]], max_length: int = 512, batch_size: int = 32):
    """A cross-encoder (MedCPT's or MS MARCO's): one relevance logit per (note, trial text) pair."""
    import numpy as np
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForSequenceClassification.from_pretrained(model_name).to(device()).eval()
    out = np.zeros(len(pairs), dtype=np.float32)
    by_len = sorted(range(len(pairs)), key=lambda i: -len(pairs[i][1]))
    with torch.inference_mode():
        for s in range(0, len(by_len), batch_size):
            idx = by_len[s:s + batch_size]
            enc = tok([pairs[i][0] for i in idx], [pairs[i][1] for i in idx], truncation="longest_first",
                      padding=True, max_length=max_length, return_tensors="pt")
            enc = {k: v.to(model.device) for k, v in enc.items()}
            logits = model(**enc).logits.squeeze(-1).float().cpu().numpy()
            out[idx] = logits
    return out


# ---- candidate rankers: each returns {patient: [(nct, score), ...] best first} ------------------

def _sort(pairs):
    return sorted(pairs, key=lambda x: (-x[1], x[0]))


def by_dot(order, cands, ids, trial_vecs, note_vecs):
    index = {n: i for i, n in enumerate(ids)}
    out = {}
    for k, p in enumerate(order):
        sims = trial_vecs[[index[n] for n in cands[p]]] @ note_vecs[k]
        out[p] = _sort([(n, float(s)) for n, s in zip(cands[p], sims)])
    return out


class Ctx:
    def __init__(self, cache_dir: Path):
        self.cache = cache_dir
        self.order, self.notes, self.cands, self.records = load(cache_dir)
        self.ids = sorted({n for p in self.order for n in self.cands[p]})
        self._fails = None

    @property
    def fails(self):
        if self._fails is None:
            self._fails = hard_rule_fails(self.order, self.notes, self.cands, self.cache)
        return self._fails

    def note_list(self):
        return [self.notes[p] for p in self.order]


def r_minilm(ctx: Ctx, text=text_current, tag="current", max_seq_length=None):
    name = "sentence-transformers/all-MiniLM-L6-v2"
    tv = st_encode(name, [text(ctx.records[n]) for n in ctx.ids], ctx.cache / f"minilm_{tag}_trials.npy",
                   max_seq_length=max_seq_length)
    nv = st_encode(name, ctx.note_list(), ctx.cache / f"minilm_{tag}_notes.npy", max_seq_length=max_seq_length)
    return by_dot(ctx.order, ctx.cands, ctx.ids, tv, nv)


def r_minilm_tcs(ctx):
    return r_minilm(ctx, text_title_conditions_summary, "tcs")


def r_st(ctx, model_name: str, tag: str, max_seq_length: int | None = None):
    """Another sentence-transformers model on the current text (its own window unless given)."""
    tv = st_encode(model_name, [text_current(ctx.records[n]) for n in ctx.ids], ctx.cache / f"{tag}_trials.npy",
                   max_seq_length=max_seq_length)
    nv = st_encode(model_name, ctx.note_list(), ctx.cache / f"{tag}_notes.npy", max_seq_length=max_seq_length)
    return by_dot(ctx.order, ctx.cands, ctx.ids, tv, nv)


def r_minilm_512(ctx):
    return r_minilm(ctx, text_current, "len512", max_seq_length=512)


def r_minilm_chunkmax(ctx):
    import numpy as np

    name = "sentence-transformers/all-MiniLM-L6-v2"
    owner, texts = [], []
    for i, n in enumerate(ctx.ids):
        for c in chunks(ctx.records[n]):
            owner.append(i)
            texts.append(c)
    cv = st_encode(name, texts, ctx.cache / "minilm_chunks150_trials.npy")
    nv = st_encode(name, ctx.note_list(), ctx.cache / "minilm_current_notes.npy")
    owner = np.array(owner)
    out = {}
    index = {n: i for i, n in enumerate(ctx.ids)}
    starts = np.searchsorted(owner, np.arange(len(ctx.ids)))
    ends = np.searchsorted(owner, np.arange(len(ctx.ids)), side="right")
    for k, p in enumerate(ctx.order):
        sims = cv @ nv[k]
        best = {n: float(sims[starts[index[n]]:ends[index[n]]].max()) for n in ctx.cands[p]}
        out[p] = _sort(best.items())
    return out


BGE_QUERY = "Represent this sentence for searching relevant passages: "


def r_bge(ctx, size):
    name = f"BAAI/bge-{size}-en-v1.5"
    tv = st_encode(name, [text_current(ctx.records[n]) for n in ctx.ids], ctx.cache / f"bge_{size}_trials.npy",
                   max_seq_length=512)
    nv = st_encode(name, [BGE_QUERY + x for x in ctx.note_list()], ctx.cache / f"bge_{size}_notes.npy",
                   max_seq_length=512)
    return by_dot(ctx.order, ctx.cands, ctx.ids, tv, nv)


def r_medcpt(ctx):
    tv = cls_encode("ncbi/MedCPT-Article-Encoder", [article_pair(ctx.records[n]) for n in ctx.ids],
                    ctx.cache / "medcpt_article_trials.npy", max_length=512)
    nv = cls_encode("ncbi/MedCPT-Query-Encoder", ctx.note_list(), ctx.cache / "medcpt_query_notes.npy",
                    max_length=512)
    return by_dot(ctx.order, ctx.cands, ctx.ids, tv, nv)


def cross_text(t) -> str:
    return " ".join([t.title or "", " ".join(t.conditions or []), t.summary or "", t.criteria_text or ""])


CROSS_MODELS = {"medcpt": "ncbi/MedCPT-Cross-Encoder", "msmarco": "cross-encoder/ms-marco-MiniLM-L6-v2"}


def cross_cache(ctx, which: str = "medcpt") -> dict[tuple[str, str], float]:
    """A cross-encoder's score of every judged (patient, trial) pair, cached."""
    path = ctx.cache / ("medcpt_cross_all.csv" if which == "medcpt" else f"{which}_cross_all.csv")
    if path.exists():
        with open(path, newline="") as f:
            return {(r["patient_id"], r["trial_id"]): float(r["score"]) for r in csv.DictReader(f)}
    keys = [(p, n) for p in ctx.order for n in ctx.cands[p]]
    scores = cross_scores(CROSS_MODELS[which], [(ctx.notes[p], cross_text(ctx.records[n])) for p, n in keys])
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["patient_id", "trial_id", "score"])
        for (p, n), s in zip(keys, scores):
            w.writerow([p, n, f"{float(s):.6f}"])
    return {k: float(s) for k, s in zip(keys, scores)}


def r_ce_all(ctx, which="medcpt"):
    ce = cross_cache(ctx, which)
    return {p: _sort([(n, ce[(p, n)]) for n in ctx.cands[p]]) for p in ctx.order}


def r_medcpt_ce_all(ctx):
    return r_ce_all(ctx, "medcpt")


def rerank_top(first: dict, ce: dict, fails: dict, depth: int, rules_first: bool = True):
    """The first stage's order, its top `depth` reordered by the cross-encoder.

    rules_first: rerank the top `depth` of the trials the code rules keep, as the app would
    (the ranker only ever sees those); trials the rules drop follow in first-stage order.
    """
    out = {}
    for p, ranked in first.items():
        names = [n for n, _ in ranked]
        keep = [n for n in names if not (rules_first and n in fails[p])]
        dropped = [n for n in names if rules_first and n in fails[p]]
        top = sorted(keep[:depth], key=lambda n: (-ce[(p, n)], n))
        rest = keep[depth:] + dropped
        total = len(names)
        out[p] = [(n, float(total - i)) for i, n in enumerate(top + rest)]
    return out


def r_minilm_ce(ctx, depth, which="medcpt"):
    return rerank_top(r_minilm(ctx), cross_cache(ctx, which), ctx.fails, depth)


def r_minilm_mpnet(ctx, depth):
    """MiniLM's top `depth` (rules-first) reordered by MPNet's similarity: MPNet reads only `depth` trials."""
    second = {(p, n): s for p, ranked in r_st(ctx, "sentence-transformers/all-mpnet-base-v2", "mpnet").items()
              for n, s in ranked}
    return rerank_top(r_minilm(ctx), second, ctx.fails, depth)


class GlobalBM25:
    """BM25 (k1 1.5, b 0.75, as trialsieve.rankers) with one index over every candidate trial:
    document frequencies and the average length come from all 26,162 trials, not one patient's."""

    def __init__(self, docs: dict[str, list[str]], k1=1.5, b=0.75, epsilon=0.25):
        self.k1, self.b = k1, b
        self.tf = {n: Counter(toks) for n, toks in docs.items()}
        self.len = {n: len(toks) for n, toks in docs.items()}
        self.avgdl = sum(self.len.values()) / len(docs)
        df = Counter()
        for c in self.tf.values():
            df.update(c.keys())
        N = len(docs)
        idf = {w: math.log(N - d + 0.5) - math.log(d + 0.5) for w, d in df.items()}
        avg = sum(idf.values()) / len(idf)
        self.idf = {w: (v if v >= 0 else epsilon * avg) for w, v in idf.items()}

    def score(self, query: list[str], n: str) -> float:
        tf, dl = self.tf[n], self.len[n]
        s = 0.0
        for q in query:
            f = tf.get(q)
            if f:
                s += self.idf[q] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * dl / self.avgdl))
        return s


def r_bm25_global(ctx):
    from trialsieve.rankers import keyword_text

    bm = GlobalBM25({n: tokenize(keyword_text(ctx.records[n])) for n in ctx.ids})
    return {p: _sort([(n, bm.score(tokenize(ctx.notes[p]), n)) for n in ctx.cands[p]]) for p in ctx.order}


def r_bm25_patient(ctx):
    rk = trec.load_ranking(ROOT / "data" / "shared" / "rankings" / "trec2021_bm25.csv")
    return {p: [(n, float(len(rk[p]) - i)) for i, n in enumerate(rk[p])] for p in ctx.order}


def rrf(*rankings, k: int = 60):
    out = {}
    for p in rankings[0]:
        score = Counter()
        for r in rankings:
            for i, (n, _) in enumerate(r[p]):
                score[n] += 1.0 / (k + i + 1)
        out[p] = _sort(score.items())
    return out


RANKERS = {
    "minilm": (r_minilm, "Current: MiniLM, title + conditions + summary + criteria, first 256 word pieces"),
    "bm25_patient": (r_bm25_patient, "Keyword search, one index per patient (the committed baseline file)"),
    "bm25_global": (r_bm25_global, "Keyword search, one index over all 26,162 trials"),
    "rrf_bm25g_minilm": (lambda c: rrf(r_bm25_global(c), r_minilm(c)), "Reciprocal rank fusion (k 60) of "
                                                                         "bm25_global and minilm"),
    "minilm_tcs": (r_minilm_tcs, "MiniLM, title + conditions + summary only (no criteria)"),
    "minilm_512": (r_minilm_512, "MiniLM, current text, 512 word pieces instead of 256"),
    "minilm_chunkmax": (r_minilm_chunkmax, "MiniLM, best of title + conditions + each 150-word window"),
    "rrf_minilm_tcs": (lambda c: rrf(r_minilm(c), r_minilm_tcs(c)), "Reciprocal rank fusion (k 60) of minilm and "
                                                                      "minilm_tcs (two views of the trial)"),
    "minilm_l12": (lambda c: r_st(c, "sentence-transformers/all-MiniLM-L12-v2", "minilm_l12", 256),
                   "all-MiniLM-L12-v2 (33M, 12 layers, same training as the current model), current text, 256"),
    "mpnet": (lambda c: r_st(c, "sentence-transformers/all-mpnet-base-v2", "mpnet"),
              "all-mpnet-base-v2 (110M, same training data), current text, 384 word pieces"),
    "minilm_mpnet50": (lambda c: r_minilm_mpnet(c, 50), "minilm, then its top 50 reordered by mpnet"),
    "minilm_mpnet100": (lambda c: r_minilm_mpnet(c, 100), "minilm, then its top 100 reordered by mpnet"),
    "multiqa_minilm": (lambda c: r_st(c, "sentence-transformers/multi-qa-MiniLM-L6-cos-v1", "multiqa_minilm"),
                       "multi-qa-MiniLM-L6-cos-v1 (22M, trained for question to passage search), current text, 512"),
    "bge_small": (lambda c: r_bge(c, "small"), "BGE small v1.5 (33M), current text, 512 word pieces"),
    "bge_base": (lambda c: r_bge(c, "base"), "BGE base v1.5 (110M), current text, 512 word pieces"),
    "medcpt": (r_medcpt, "MedCPT query encoder (note) and article encoder (title; conditions, summary, "
                         "criteria), 512 word pieces"),
    "rrf_minilm_medcpt": (lambda c: rrf(r_minilm(c), r_medcpt(c)), "Reciprocal rank fusion (k 60) of minilm and "
                                                                    "medcpt"),
    "medcpt_ce_all": (r_medcpt_ce_all, "MedCPT cross-encoder on every candidate (note, trial text), 512"),
    "minilm_ce50": (lambda c: r_minilm_ce(c, 50), "minilm, then its top 50 reranked by MedCPT's cross-encoder"),
    "minilm_ce100": (lambda c: r_minilm_ce(c, 100), "minilm, then its top 100 reranked by MedCPT's "
                                                    "cross-encoder"),
    "msmarco_ce_all": (lambda c: r_ce_all(c, "msmarco"), "MS MARCO MiniLM-L6 cross-encoder (22M, web search) on "
                                                         "every candidate, 512"),
    "minilm_msce50": (lambda c: r_minilm_ce(c, 50, "msmarco"), "minilm, then its top 50 reranked by the MS MARCO "
                                                               "cross-encoder"),
    "minilm_msce100": (lambda c: r_minilm_ce(c, 100, "msmarco"), "minilm, then its top 100 reranked by the MS "
                                                                 "MARCO cross-encoder"),
}


# Rerankers reorder the top of the rules-first list, as the app would; their full-list order is not meaningful.
RULES_FIRST_ONLY = {"minilm_ce50", "minilm_ce100", "minilm_msce50", "minilm_msce100", "minilm_mpnet50",
                    "minilm_mpnet100"}


def ranking_path(cache: Path, name: str) -> Path:
    return cache / "rankings" / f"{name}.csv"


def write_ranking(path: Path, ranking: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["patient_id", "trial_id", "rank", "score"])
        for p, ranked in ranking.items():
            for i, (n, s) in enumerate(ranked, 1):
                w.writerow([p, n, i, f"{s:.6f}"])


def cmd_rank(a):
    cache = Path(a.cache_dir)
    cache.mkdir(parents=True, exist_ok=True)
    ctx = Ctx(cache)
    names = list(RANKERS) if a.rankers == "all" else a.rankers.split(",")
    for name in names:
        path = ranking_path(cache, name)
        if path.exists() and not a.force:
            print(f"{name}: cached {path}")
            continue
        started = time.perf_counter()
        ranking = RANKERS[name][0](ctx)
        for p in ctx.order:
            assert sorted(n for n, _ in ranking[p]) == ctx.cands[p], f"{name} {p}: not the judged candidates"
        write_ranking(path, ranking)
        print(f"{name}: {time.perf_counter() - started:.0f}s -> {path}", flush=True)
    ctx.fails  # noqa: B018 - computed and cached for scoring


# ---- scoring --------------------------------------------------------------------------------

def patient_numbers(ranked: list[str], labels: dict[str, int], fails: set[str]) -> dict:
    ideal = list(labels.values())
    open_list = [n for n in ranked if n not in fails]
    return {
        "ndcg10": ndcg_at_k([labels[n] for n in open_list], 10, ideal),
        "ndcg10_full": ndcg_at_k([labels[n] for n in ranked], 10, ideal),
        "eligible": sum(1 for v in labels.values() if v == 2),
        "top20": sum(1 for n in open_list[:20] if labels[n] == 2),
        "top100": sum(1 for n in open_list[:100] if labels[n] == 2),
        "relevant20": sum(1 for n in open_list[:20] if labels[n] > 0),  # label 1 or 2: the right disease
    }


def summarize(per: dict[str, dict], samples: list[list[str]]) -> dict:
    """Point values and bootstrap draws of each measure for one ranker."""
    def stats(pids):
        n = [per[p]["ndcg10"] for p in pids if per[p]["ndcg10"] is not None]
        nf = [per[p]["ndcg10_full"] for p in pids if per[p]["ndcg10_full"] is not None]
        e = sum(per[p]["eligible"] for p in pids)
        return {"ndcg10": sum(n) / len(n), "ndcg10_full": sum(nf) / len(nf),
                "recall20": sum(per[p]["top20"] for p in pids) / e, "recall100": sum(per[p]["top100"] for p in pids) / e,
                "relevant_in_top20": sum(per[p]["relevant20"] for p in pids) / len(pids),
                "eligible_in_top20": sum(per[p]["top20"] for p in pids) / len(pids)}

    pids = sorted(per)
    return {"point": stats(pids), "draws": [stats(s) for s in samples]}


MEASURES = ["ndcg10", "recall20", "recall100", "ndcg10_full", "relevant_in_top20", "eligible_in_top20"]


def parse_patients(spec: str, order: list[str]) -> list[str]:
    if spec == "all":
        return list(order)
    out = []
    for part in spec.split(","):
        lo, _, hi = part.partition("-")
        out += order[int(lo) - 1:int(hi or lo)]
    return out


def cmd_score(a):
    cache = Path(a.cache_dir)
    order, notes, cands, records = load(cache)
    pids = parse_patients(a.patients, order)
    fails = hard_rule_fails(order, notes, cands, cache)
    qrels = trec.load_qrels(TREC_DIR)
    names = [n for n in (list(RANKERS) if a.rankers == "all" else a.rankers.split(","))]
    if BASELINE not in names:
        names = [BASELINE] + names
    extra = {}
    for spec in a.ranking or []:
        name, _, path = spec.partition("=")
        extra[name] = Path(path)
        names.append(name)
    rng = random.Random(0)  # resample sorted IDs, as trialsieve.metrics.bootstrap_patients does
    by_id = sorted(pids)
    samples = [[rng.choice(by_id) for _ in by_id] for _ in range(a.boot)]
    results, per_patient = {}, {}
    for name in names:
        path = extra.get(name) or ranking_path(cache, name)
        if not path.exists():
            print(f"skip {name}: no ranking ({path}); run `rank` first")
            continue
        ranking = trec.load_ranking(path)
        per = {}
        for p in pids:
            labels = {n: qrels.get((p, n), 0) for n in cands[p]}
            assert sorted(ranking[p]) == sorted(labels), f"{name} {p}: not the judged candidates"
            per[p] = patient_numbers(ranking[p], labels, fails[p])
        per_patient[name] = per
        results[name] = summarize(per, samples)
    base = results[BASELINE]
    table = {}
    for name, r in results.items():
        row = {}
        for m in MEASURES:
            draws = [d[m] for d in r["draws"]]
            row[m] = {"value": r["point"][m], "ci95": _ci(draws)}
            if name != BASELINE:
                diff = [d[m] - b[m] for d, b in zip(r["draws"], base["draws"])]
                row[m]["minus_baseline"] = {"value": r["point"][m] - base["point"][m], "ci95": _ci(diff)}
                pp = per_patient[name]
                bp = per_patient[BASELINE]
                k = {"recall20": "top20", "recall100": "top100", "relevant_in_top20": "relevant20",
                     "eligible_in_top20": "top20"}.get(m, m)
                row[m]["patients_better"] = sum(1 for p in pids if pp[p][k] > bp[p][k])
                row[m]["patients_worse"] = sum(1 for p in pids if pp[p][k] < bp[p][k])
        table[name] = row
    out = Path(a.out) if a.out else None
    text = render(table, a.patients, len(pids), sum(per_patient[BASELINE][p]["eligible"] for p in pids), a.boot)
    print(text)
    if out:
        out.mkdir(parents=True, exist_ok=True)
        (out / "summary.md").write_text(text)
        (out / "metrics.json").write_text(json.dumps({"patients": a.patients, "patient_ids": pids, "baseline": BASELINE,
                                                      "bootstrap_resamples": a.boot, "rankers": table,
                                                      "descriptions": {n: RANKERS[n][1] if n in RANKERS else str(extra[n])
                                                                       for n in table}}, indent=1) + "\n")
        with open(out / "per_patient.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["ranker", "patient_id", "eligible", "eligible_in_top20", "eligible_in_top100",
                        "relevant_in_top20", "ndcg10", "ndcg10_full"])
            for name, per in per_patient.items():
                for p in pids:
                    x = per[p]
                    w.writerow([name, p, x["eligible"], x["top20"], x["top100"], x["relevant20"], round(x["ndcg10"], 4),
                                round(x["ndcg10_full"], 4)])


def _fmt(x: dict, pct: bool) -> str:
    f = (lambda v: f"{100 * v:.1f}%") if pct else (lambda v: f"{v:.3f}")
    return f"{f(x['value'])} ({f(x['ci95'][0])} to {f(x['ci95'][1])})"


def _fmt_diff(x: dict, pct: bool) -> str:
    f = (lambda v: f"{100 * v:+.1f}") if pct else (lambda v: f"{v:+.3f}")
    return f"{f(x['value'])} ({f(x['ci95'][0])} to {f(x['ci95'][1])})"


def render(table: dict, spec: str, n: int, eligible: int, boot: int) -> str:
    lines = [f"# Rankers on TREC 2021 dev patients {spec} ({n} patients, {eligible} expert-eligible pairs)", "",
             f"Rules-first, as the app. 95% intervals from {boot} bootstrap resamples of patients; differences "
             f"are paired against `{BASELINE}` (points for recall).", "",
             "| Ranker | NDCG@10 | minus current | Recall@20 | minus current (points) | Recall@100 | "
             "minus current (points) | Top 20 per patient: right disease, eligible | NDCG@10, full list |",
             "|---|---|---|---|---|---|---|---|---|"]
    for name, row in table.items():
        cells = [f"`{name}`"]
        for m, pct in (("ndcg10", False), ("recall20", True), ("recall100", True)):
            cells.append(_fmt(row[m], pct))
            cells.append(_fmt_diff(row[m]["minus_baseline"], pct) if "minus_baseline" in row[m] else "")
        cells.append(f"{row['relevant_in_top20']['value']:.1f}, {row['eligible_in_top20']['value']:.1f}")
        cells.append("n/a" if name in RULES_FIRST_ONLY else _fmt(row["ndcg10_full"], False))
        lines.append("| " + " | ".join(cells) + " |")
    lines += ["", "Right disease: TREC label 1 or 2. NDCG@10 of the full list (before the code rules) is the "
              "Nov 21 measure; it is n/a for the rerankers, which reorder the top of the rules-first list "
              "as the app would.", "", "| Ranker | What |", "|---|---|"]
    for name in table:
        lines.append(f"| `{name}` | {RANKERS[name][1] if name in RANKERS else 'file'} |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--cache-dir", default=str(ROOT.parent / "ranking-scratch"),
                   help="embeddings and rankings (default: ../ranking-scratch, outside git)")
    sub = p.add_subparsers(required=True)
    s = sub.add_parser("rank")
    s.add_argument("--rankers", default="all")
    s.add_argument("--force", action="store_true")
    s.set_defaults(fn=cmd_rank)
    s = sub.add_parser("score")
    s.add_argument("--patients", required=True, help='"1-20", "21-75", "all" (TREC order)')
    s.add_argument("--rankers", default="all")
    s.add_argument("--ranking", action="append", help="NAME=path.csv: also score a ranking file")
    s.add_argument("--boot", type=int, default=1000)
    s.add_argument("--out")
    s.set_defaults(fn=cmd_score)
    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
