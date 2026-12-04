"""B minus A on the pairs complete in both runs (score_pairs.py CSVs); 95% intervals by
bootstrap over patients. Usage: python paired_csv.py A.csv B.csv"""
import csv, random, sys
from collections import defaultdict
def load(p):
    return {(r["patient_id"], r["nct_id"]): (int(r["trec_label"]), r["group"], r["miss"] == "1") for r in csv.DictReader(open(p))}
a, b = load(sys.argv[1]), load(sys.argv[2])
keys = sorted(k for k in set(a) & set(b) if not a[k][2] and not b[k][2])
byp = defaultdict(list)
for k in keys: byp[k[0]].append(k)
pats = sorted(byp)
RATES = [("eligible we exclude", "excluded", 2), ("excluded we catch", "excluded", 1),
         ("excluded shown as likely eligible", "likely_eligible", 1), ("eligible shown as likely eligible", "likely_eligible", 2),
         ("eligible shown as needs information", "needs_info", 2)]
def rate(m, ks, g, lab):
    den = [k for k in ks if m[k][0] == lab]
    return sum(1 for k in den if m[k][1] == g), len(den)
print(f"{len(keys)} pairs complete in both ({len(set(a)) - len(keys)} left out), {len(pats)} patients")
rng = random.Random(0)
for name, g, lab in RATES:
    ca, n = rate(a, keys, g, lab); cb, _ = rate(b, keys, g, lab)
    d = []
    for _ in range(2000):
        ks = [k for p in (rng.choice(pats) for _ in pats) for k in byp[p]]
        x, nx = rate(a, ks, g, lab); y, _ = rate(b, ks, g, lab)
        if nx: d.append((y - x) / nx)
    d.sort()
    print(f"{name}: A {ca}/{n} = {ca/n:.1%} | B {cb}/{n} = {cb/n:.1%} | B-A {100*(cb-ca)/n:+.1f} pts (95% CI {100*d[50]:+.1f} to {100*d[1949]:+.1f})")
ch = [(k, a[k], b[k]) for k in keys if a[k][1] != b[k][1]]
print(f"group changed on {len(ch)} pairs:")
for k, x, y in ch:
    print("  ", k[0], k[1], "trec", x[0], ":", x[1], "->", y[1])
