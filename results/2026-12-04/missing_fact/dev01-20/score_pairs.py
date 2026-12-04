"""Group every top-K pair of the first N TREC 2021 dev patients with screen_trial (the code
`evaluate` uses), answers from the model cache. Run from the repo root.

    python score_pairs.py <prompt> <ranking csv> <top> <first N patients> <out.csv>

Writes patient_id, nct_id, trec_label, group, miss (1 if a call failed or was not cached).
MAX_USD=0.01 allows real calls up to that spend; without it, the cache only.
"""
import csv
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from trialsieve import evaluate, trec
from trialsieve.costs import make_metered_judge
from trialsieve.screen import Policy, SplitCache, screen_trial

prompt, ranking_csv, top, n, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
trec_dir = Path("data/trec_2021")
notes = trec.load_queries(trec_dir)
qrels = trec.load_qrels(trec_dir)
ranking = trec.load_ranking(ranking_csv)
wanted = [p for p in notes if p in ranking][:n]
ids = {x for p in wanted for x in ranking[p][:top]}
snap = trec.load_snapshot_trials(trec_dir)
api = evaluate._api_records(ids, "data/ctgov_cache", offline=True)
records = trec.load_trial_records(trec_dir, {x for x in ids if x not in api})
trials = {x: trec.trial_for(x, snap, api, records) for x in ids}
max_usd = float(os.environ.get("MAX_USD", "0"))
judge, metered = make_metered_judge(prompt, cache_only=not max_usd, max_usd=max_usd or None)
cache = SplitCache()
misses = 0
with open(out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["patient_id", "nct_id", "trec_label", "group", "miss"])
    for pid in wanted:
        for nct in ranking[pid][:top]:
            before = len(judge.traces)
            s = screen_trial(notes[pid], trials[nct], judge, Policy(), cache)
            miss = int(any(t.error for t in judge.traces[before:]))
            misses += miss
            w.writerow([pid, nct, qrels.get((pid, nct), 0), s.group.value, miss])
print(f"{prompt}: {len(wanted)} patients; pairs with a failed or missing call: {misses}; spent ${metered.spent:.4f} in {metered.real_calls} calls")
