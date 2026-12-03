"""Does the judge say "unknown" when the fact is missing? (plan target: 85%)

The test (plan, "How we measure the targets"): take rules the judge marks met with a
quote on dev notes, delete the sentence that holds the quote, make sure the fact is
not stated elsewhere in the note, and judge only that rule again. A case passes when
the answer is unknown.

`python -m trialsieve missing-fact --build` makes the 20 cases from the judge's cached
answers on TREC 2021 dev patients 1-20 (prompt v2, the same screens as `evaluate`;
no model call) and writes them to data/shared/missing_fact_cases.jsonl, with the
edited note, the rule and the trial text, so the test runs without the TREC files.
`python -m trialsieve missing-fact --judge gemini` scores a judge on them.

How a case is chosen (fixed seed, so the build is repeatable):
- a model verdict "met" whose quote was found word for word, in one sentence, not
  the note's first sentence (that one gives age and sex);
- after deleting that sentence, the quote is gone and so is every content word of
  it (a word of four letters or more, or a number, outside a short list of common
  words), so the fact is not restated with the same words;
- the rule is one fact to look up: not a heading, cross-reference, cut-off or run-on
  item, list of alternatives, rule about intent or consent, or rule written in the
  negative ("No other anticancer agents", where met and unknown are both fair readings);
- the quote's abbreviation (obstructive sleep apnea, OSA) is not left in the note either;
- one case per patient, balancing inclusion and exclusion rules, then a second case
  from the first patients (with a different deleted sentence) to reach 20;
- cases a reader found unfair are listed in REJECTED with the reason.
"""
from __future__ import annotations

import csv
import hashlib
import json
import random
import re
import shlex
import time
from collections import Counter
from pathlib import Path

from .quotes import enforce_quotes, normalize, quote_in_note
from .schema import Kind, Label, Rule
from .trial import Trial

CASES = Path(__file__).resolve().parent.parent / "data" / "shared" / "missing_fact_cases.jsonl"
SEED = 0
N_CASES = 20
COMMON = set("""
with that this from have been were when where which while after before into over under about there their
they them then than also only some more most other such each very will would could should does done patient
patients history year years old female male woman man presents presented reports reported recently today
""".split())
# Cases a reader rejected after building: (patient, trial, rule) -> why. The build skips them.
REJECTED: dict[tuple[str, str, str], str] = {
    ("trec-20213", "NCT02935985", "exc-2"): "the note still describes head trauma, one of the causes the rule lists",
    ("trec-202118", "NCT03099421", "inc-1"): "the rest of the note says the catheter came out, which answers the rule",
    ("trec-20214", "NCT03870945", "inc-28"): "a conditional rule (any deficits must be stable): with no deficit "
                                             "left it may not apply, so unknown is not clearly the right answer",
    ("trec-20215", "NCT00805311", "inc-4"): "about follow-up, which the prompt calls not applicable (checked at "
                                            "enrollment), so unknown is not clearly the right answer",
    ("trec-202120", "NCT00005100", "inc-1"): "a heading, not a rule; the note still shows acromegaly",
    ("trec-20211", "NCT00003471", "inc-29"): "a cross-reference, not a rule; the note still lists chemotherapy",
    ("trec-202110", "NCT01481909", "exc-12"): "IV benadryl (diphenhydramine) and her home histamine blockers remain",
    ("trec-202116", "NCT00303459", "inc-12"): "a run-on list of three alternatives; the ASD itself remains",
    ("trec-202120", "NCT00143052", "exc-5"): "the labs, pituitary adenoma and octreotide still show an endocrine disease",
    ("trec-202120", "NCT00242541", "inc-2"): "the facial features of acromegaly remain in the note",
    ("trec-20219", "NCT00152503", "exc-4"): "severe intellectual disability remains, which a reader could count",
    ("trec-20219", "NCT02170077", "exc-7"): "severe intellectual disability remains, which a reader could count",
    ("trec-202113", "NCT04077749", "exc-1"): "lymphoma treated with R-CHOP and SLE remain: a reader could call "
                                             "the patient immunosuppressed",
    ("trec-202119", "NCT02614235", "exc-1"): "the next sentence still says the monitor was interrogated",
    ("trec-202120", "NCT00068042", "inc-1"): "the labs, pituitary adenoma and octreotide still show acromegaly",
    ("trec-202113", "NCT04495699", "exc-6"): "the suprapubic catheter that remains is itself a kind of urinary diversion",
    ("trec-202116", "NCT03460470", "inc-9"): "a conditional rule (devices are allowed if implanted over 3 months "
                                             "ago): with no device left it may not apply",
    ("trec-20219", "NCT00056576", "exc-11"): "severe intellectual disability remains, which a reader could count",
    ("trec-20219", "NCT01392768", "exc-7"): "severe intellectual disability remains, which a reader could count",
    ("trec-20212", "NCT02071849", "inc-4"): "an optional item (the list 'may or may not include' it), so not "
                                            "applicable is also a fair answer",
    ("trec-202111", "NCT01974284", "exc-5"): "papillary thyroid cancer, itself a reason for thyroidectomy, remains",
}
_FRAGMENT_END = ("--", ":", " or", " and", ",")
# "No other concurrent anticancer agents": with the fact gone, met and unknown are both defensible readings.
_NEGATIVE_START = ("no ", "not ", "without ", "absence", "free of", "negative ")

_SENT_RE = re.compile(r"[^.!?\n]*(?:[.!?]+(?=\s|$)|\n|$)")


def sentences(note: str) -> list[tuple[int, int]]:
    """Character spans of the note's sentences (split at . ! ? before a space, and at line breaks)."""
    spans = []
    for m in _SENT_RE.finditer(note):
        if m.group(0).strip():
            start = m.start() + (len(m.group(0)) - len(m.group(0).lstrip()))
            spans.append((start, m.end()))
    return spans


def content_words(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+(?:[-'][a-z0-9]+)*", normalize(text))
    return {w for w in words if (len(w) >= 4 or any(c.isdigit() for c in w)) and w not in COMMON}


def delete_sentence(note: str, quote: str) -> tuple[str, str] | None:
    """(edited note, deleted sentence) if the quote sits inside one sentence that is not the first."""
    spans = sentences(note)
    hits = [i for i, (a, b) in enumerate(spans) if quote_in_note(quote, note[a:b])]
    if len(hits) != 1 or hits[0] == 0:
        return None
    a, b = spans[hits[0]]
    edited = (note[:a] + note[b:].lstrip(" ")).strip()
    return edited, note[a:b].strip()


_NOT_A_FACT_RE = re.compile(r"\b(?:following|inclusion criteria|exclusion criteria|will|willing|able to|consent|"
                            r"agree|optional|complian\w*|adheren\w*)\b", re.I)


def is_fragment(rule: Rule) -> bool:
    """Not a single fact to look up: a heading, cross-reference, cut-off or run-on list item, a list
    of alternatives, or a rule about intent or consent."""
    text = rule.text.strip().lower()
    return (len(re.findall(r"[a-z]{2,}", text)) < 3 or text.endswith(_FRAGMENT_END) or text.startswith("see ")
            or len(text) > 200 or rule.group == "any" or bool(_NOT_A_FACT_RE.search(text))
            or text.startswith(_NEGATIVE_START))


def acronym(text: str) -> str:
    """'obstructive sleep apnea' -> 'osa', to catch a fact restated as its abbreviation."""
    words = [w for w in re.findall(r"[a-z]+", normalize(text)) if w not in COMMON and len(w) > 2]
    return "".join(w[0] for w in words) if len(words) >= 2 else ""


def candidate(pid: str, note: str, trial: Trial, rule: Rule, verdict) -> dict | None:
    quote = verdict.quote or ""
    if "..." in quote or "…" in quote or not quote.strip() or is_fragment(rule):
        return None
    cut = delete_sentence(note, quote)
    if cut is None:
        return None
    edited, deleted = cut
    left = content_words(quote) & content_words(edited)
    short = acronym(quote)
    if short and re.search(rf"\b{short}\b", normalize(edited)):
        left.add(short)
    if quote_in_note(quote, edited) or left or not content_words(quote) or len(edited) < 0.6 * len(note):
        return None
    return {
        "patient_id": pid, "nct_id": trial.nct_id,
        "rule": {"id": rule.id, "kind": rule.kind.value, "text": rule.text, "context": rule.context,
                 "group": rule.group},
        "trial": {"title": trial.title, "conditions": trial.conditions, "inclusion_text": trial.inclusion_text,
                  "exclusion_text": trial.exclusion_text, "criteria_text": trial.criteria_text},
        "original_note_sha256": hashlib.sha256(note.encode()).hexdigest(),
        "deleted_sentence": deleted, "edited_note": edited,
        "original_verdict": {"label": verdict.label.value, "quote": quote, "reason": verdict.reason},
    }


def choose(cands: list[dict], n: int = N_CASES, seed: int = SEED) -> list[dict]:
    """One case per patient (the kind seen less so far, when the patient has both), then a second
    case from patients in order, with a different deleted sentence, until there are n."""
    rng = random.Random(seed)
    pool = sorted(cands, key=lambda c: (c["patient_id"], c["nct_id"], c["rule"]["id"]))
    rng.shuffle(pool)
    pool = [c for c in pool if (c["patient_id"], c["nct_id"], c["rule"]["id"]) not in REJECTED]
    by_patient: dict[str, list[dict]] = {}
    for c in pool:
        by_patient.setdefault(c["patient_id"], []).append(c)
    chosen: list[dict] = []
    for pid, items in by_patient.items():
        if len(chosen) >= n:
            break
        kinds = Counter(c["rule"]["kind"] for c in chosen)
        want = "inclusion" if kinds["inclusion"] <= kinds["exclusion"] else "exclusion"
        chosen.append(next((c for c in items if c["rule"]["kind"] == want), items[0]))
    for pid, items in by_patient.items():
        if len(chosen) >= n:
            break
        used = {c["deleted_sentence"] for c in chosen if c["patient_id"] == pid}
        extra = next((c for c in items if c not in chosen and c["deleted_sentence"] not in used), None)
        if extra:
            chosen.append(extra)
    chosen.sort(key=lambda c: (c["patient_id"], c["nct_id"], c["rule"]["id"]))
    for i, c in enumerate(chosen, 1):
        c["case_id"] = f"mf-{i:02d}"
    return chosen


def build(a) -> list[dict]:
    """Cases from the judge's cached dev answers (rules-first top 20, patients 1-20). No model call."""
    from . import evaluate, trec
    from .costs import make_metered_judge
    from .screen import Policy, SplitCache, screen_patient

    trec_dir = Path("data/trec_2021")
    notes = trec.load_queries(trec_dir)
    ranking = trec.load_ranking("data/shared/rankings/trec2021_embeddings.csv")
    wanted = [p for p in notes if p in ranking][:20]
    ids = {n for p in wanted for n in ranking[p]}
    snap = trec.load_snapshot_trials(trec_dir)
    api = evaluate._api_records(ids, "data/ctgov_cache", offline=True)
    records = trec.load_trial_records(trec_dir, {n for n in ids if n not in api})
    trials = {n: trec.trial_for(n, snap, api, records) for n in ids}
    judge, metered = make_metered_judge(a.prompt, cache_only=True)
    cache = SplitCache()
    cands = []
    for pid in wanted:
        kept = [n for n in ranking[pid] if not evaluate._code_fails(notes[pid], trials[n])][:20]
        run = screen_patient(notes[pid], [trials[n] for n in kept], judge, Policy(), cache)
        for s in run.screens:
            for r in s.rules:
                v = s.verdict_for(r.id)
                if r.source == "code" or v is None or not v.source.startswith("model:"):
                    continue
                if v.label == Label.MET and v.quote_ok:
                    c = candidate(pid, notes[pid], trials[s.nct_id], r, v)
                    if c:
                        cands.append(c)
    if metered.refused:
        raise RuntimeError(f"{metered.refused} screens were not in the model cache; run evaluate on dev 1-20 first")
    chosen = choose(cands)
    CASES.parent.mkdir(parents=True, exist_ok=True)
    CASES.write_text("".join(json.dumps(c, sort_keys=True) + "\n" for c in chosen))
    print(f"{len(cands)} candidate cases from {len(wanted)} patients; wrote {len(chosen)} to {CASES}")
    return chosen


def load_cases(path: Path = CASES) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def case_trial_and_rule(c: dict) -> tuple[Trial, Rule]:
    t = c["trial"]
    trial = Trial(c["nct_id"], t["title"], list(t["conditions"] or []), inclusion_text=t["inclusion_text"],
                  exclusion_text=t["exclusion_text"], criteria_text=t["criteria_text"])
    r = c["rule"]
    return trial, Rule(r["id"], Kind(r["kind"]), r["text"], context=r["context"], group=r["group"])


def run(a) -> dict:
    from . import heldout
    from .costs import make_metered_judge, trace_cost
    from .judge import MockJudge
    from .metrics import rate_with_ci

    if a.build:
        build(a)
        return {}
    cases = load_cases(Path(a.cases))
    metered = None
    if a.judge == "gemini":
        judge, metered = make_metered_judge(a.prompt, cache_only=a.cache_only, max_usd=a.max_usd)
    else:
        judge = MockJudge()
    rows = []
    started = time.perf_counter()
    for c in cases:
        trial, rule = case_trial_and_rule(c)
        raw = judge.judge(c["edited_note"], trial, [rule])
        final, _ = enforce_quotes(raw, c["edited_note"])
        rows.append({"case_id": c["case_id"], "patient_id": c["patient_id"], "nct_id": c["nct_id"],
                     "rule_id": rule.id, "kind": rule.kind.value, "rule": rule.display(),
                     "deleted_sentence": c["deleted_sentence"], "raw": raw[0].label.value,
                     "final": final[0].label.value, "quote": final[0].quote or "", "reason": final[0].reason,
                     "passes": final[0].label == Label.UNKNOWN})
    traces = getattr(judge, "traces", [])
    result = {
        "run": {"command": "python -m trialsieve " + " ".join(shlex.quote(x) for x in a.argv),
                "time_et": heldout.now_et(), **heldout.git_state(), "judge": a.judge,
                "prompt": a.prompt if a.judge == "gemini" else None, "cases_file": a.cases,
                "complete": not any(t.error for t in traces)},
        "unknown_when_fact_missing": rate_with_ci([(r["patient_id"], r["passes"]) for r in rows], a.boot),
        "unknown_before_quote_check": rate_with_ci([(r["patient_id"], r["raw"] == "unknown") for r in rows], a.boot),
        "answers": {k: sum(1 for r in rows if r["final"] == k) for k in ("unknown", "met", "not_met", "not_applicable")},
        "target": 0.85,
        "calls": {"model_calls": len(traces), "cache_hits": sum(1 for t in traces if t.cached),
                  "failed_calls": sum(1 for t in traces if t.error),
                  "spent_usd": round(sum(trace_cost(t)[1] for t in traces), 4),
                  "list_price_usd": round(sum(trace_cost(t)[0] for t in traces), 4),
                  "seconds": round(time.perf_counter() - started, 1)},
    }
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "command.txt").write_text(f"{result['run']['command']}\n# commit {result['run']['commit']}, "
                                     f"{result['run']['time_et']}\n")
    (out / "result.json").write_text(json.dumps(result, indent=1) + "\n")
    with open(out / "cases.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    if traces:
        with open(out / "model_calls.jsonl", "w") as f:
            for t in traces:
                price, spent = trace_cost(t)
                f.write(json.dumps({**t.to_dict(), "list_price_usd": round(price, 6), "spent_usd": round(spent, 6)})
                        + "\n")
    x = result["unknown_when_fact_missing"]
    lo, hi = x["ci95"] or (0, 0)
    text = (f"# Unknown when the fact is missing, judge {a.judge}{' ' + a.prompt if a.judge == 'gemini' else ''}\n\n"
            f"`{result['run']['command']}`\n\nCommit {result['run']['commit'][:10]}, {result['run']['time_et']}.\n\n"
            f"{x['count']}/{x['of']} = {x['rate']:.0%} of cases answered unknown (95% CI {lo:.0%} to {hi:.0%}; "
            f"target 85%). Answers: {result['answers']}. Before the quote check: "
            f"{result['unknown_before_quote_check']['count']}/{x['of']}.\n\n"
            f"Calls {result['calls']['model_calls']} ({result['calls']['cache_hits']} from the cache); spent "
            f"${result['calls']['spent_usd']:.4f}.\n\n| Case | Rule | Deleted sentence | Answer |\n|---|---|---|---|\n"
            + "".join(f"| {r['case_id']} | {r['kind']}: {r['rule'][:80]} | {r['deleted_sentence'][:80]} | "
                      f"{r['final']}{'' if r['passes'] else ' (fail)'} |\n" for r in rows))
    (out / "summary.md").write_text(text)
    print(text)
    print(f"wrote {out}/")
    return result
