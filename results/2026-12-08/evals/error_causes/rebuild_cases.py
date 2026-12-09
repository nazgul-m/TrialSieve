"""Rebuild the 47 held-out errors from the model cache, for reading (Dec 9).

    python results/2026-12-08/evals/error_causes/rebuild_cases.py

Run from the repo root with the shared data in place (data/trec_2022, data/ctgov_cache,
data/model_cache). It makes no model call and loads no label file: the expert labels come
from the held-out run's own screened_pairs.csv. Each of the 47 pairs is screened again with
the frozen code and a judge that may only read the model cache (any network call raises),
so every rule and verdict is exactly what the Dec 8 run saw. The script checks that each
pair lands in the same group as in the run, then writes cases.md next to this file: the
note, the trial text as the judge saw it, every rule with our verdict, and the cause given
in errors.csv.
"""
from __future__ import annotations

import csv
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

from trialsieve import trec  # noqa: E402
from trialsieve.costs import make_metered_judge  # noqa: E402
from trialsieve.evaluate import _load_trials  # noqa: E402
from trialsieve.judge import criteria_for_prompt  # noqa: E402
from trialsieve.schema import Effect, effect  # noqa: E402
from trialsieve.screen import Policy, ScreenRun, SplitCache, screen_trial  # noqa: E402

HERE = Path(__file__).resolve().parent
RUN = HERE.parent / "test_gemini_rules-first_top20_patients01-50"
KINDS = {("1", "likely_eligible"): "excluded_shown_likely", ("2", "excluded"): "eligible_we_exclude"}
TITLES = {"excluded_shown_likely": "Expert-excluded, shown as likely eligible",
          "eligible_we_exclude": "Expert-eligible, excluded by us"}


def main() -> None:
    rows = list(csv.DictReader(open(RUN / "screened_pairs.csv")))
    pairs = [(r["patient_id"], r["nct_id"], KINDS[(r["trec_label"], r["group"])], r["group"]) for r in rows
             if (r["trec_label"], r["group"]) in KINDS]
    pairs.sort(key=lambda p: (p[2] != "excluded_shown_likely", int(p[0].removeprefix("trec-2022")), p[1]))
    coded = {(r["patient_id"], r["nct_id"]): r for r in csv.DictReader(open(HERE / "errors.csv"))}
    notes = trec.load_queries("data/trec_2022")  # notes only; this file holds no labels
    ids = {n for _, n, _, _ in pairs}
    trials = _load_trials(ids, Path("data/trec_2022"), types.SimpleNamespace(cache="data/ctgov_cache", offline=True))
    judge, metered = make_metered_judge("judge_v3", cache_only=True)
    cache = SplitCache()
    out = ["# The 47 held-out errors, rebuilt from the model cache", "",
           "Made by `rebuild_cases.py` (no model call). Each case: the note, the trial text as the judge saw "
           "it, every rule with our verdict, and the cause in `errors.csv`. `XX` marks a verdict that "
           "excludes the patient; `first` is the label before the quote check or the second look changed it.", ""]
    for i, (pid, nct, kind, group) in enumerate(pairs, 1):
        t = trials[nct]
        s = screen_trial(notes[pid], t, judge, Policy(), cache, ScreenRun([]))
        if s.group.value != group:
            raise SystemExit(f"{pid} {nct}: rebuilt group {s.group.value}, the run had {group}")
        c = coded.get((pid, nct), {})
        out += [f"## {i}. {pid} {nct} ({TITLES[kind]})", "",
                f"**{t.title}**", "",
                f"Cause: **{c.get('cause', '?')}** ({c.get('sub_cause', '')}), confidence {c.get('confidence', '?')}. "
                f"{c.get('what_went_wrong', '')}", "",
                "Note:", "", "> " + " ".join(notes[pid].split()), "",
                "Trial text as the judge saw it:", "", "```", criteria_for_prompt(t, limit=100000), "```", "",
                "Rules and our verdicts:", ""]
        rules = {r.id: r for r in s.rules}
        for v in s.verdicts:
            r = rules[v.rule_id]
            mark = "XX " if effect(r.kind, v.label) == Effect.FAILS else ""
            first = f" (first {v.original_label.value})" if v.original_label else ""
            quote = f" Quote: \"{v.quote}\"." if v.quote else ""
            out.append(f"- {mark}`{v.rule_id}` {r.kind.value}, **{v.label.value}**{first}: {r.display()}"
                       f"{quote} Reason: {v.reason}")
        out.append("")
    summary = metered.summary()
    if summary["real_calls"] or summary["refused_calls"]:
        raise SystemExit(f"expected only cached answers, got {summary}")
    (HERE / "cases.md").write_text("\n".join(out) + "\n")
    print(f"{len(pairs)} pairs rebuilt, every group as in the run; {summary['cache_hits']} cached answers, "
          f"0 model calls; wrote {HERE / 'cases.md'}")


if __name__ == "__main__":
    main()
