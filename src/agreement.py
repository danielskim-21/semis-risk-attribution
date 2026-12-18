"""Compare labelers, measure agreement, and propagate label uncertainty.

Labelers are CSVs with columns ticker,period,label (O / X / borderline).
"""

import csv
import itertools
import random
import sqlite3
import sys
from collections import Counter


def load(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return {(r["ticker"], r["period"]): r["label"].strip() for r in csv.DictReader(fh)}


def cohen_kappa(a, b):
    keys = sorted(set(a) & set(b))
    n = len(keys)
    po = sum(a[k] == b[k] for k in keys) / n
    ca, cb = Counter(a[k] for k in keys), Counter(b[k] for k in keys)
    pe = sum(ca[c] * cb[c] for c in set(ca) | set(cb)) / n**2
    return po, (po - pe) / (1 - pe) if pe < 1 else 1.0, n


def p_specific(raters, key):
    votes = [1.0 if r[key] == "O" else 0.5 if r[key] == "borderline" else 0.0 for r in raters if key in r]
    return sum(votes) / len(votes)


def simulate(con, raters, fund="Select Semiconductors Portfolio", n=5000, seed=0):
    """Draw each company-year label from the raters' vote share; return distribution of E1, E2, disclosure effect."""
    w = {
        (t, p): x
        for t, p, x in con.execute(
            "SELECT ticker, period, SUM(weight_pct) FROM holdings WHERE fund=? AND ticker IS NOT NULL GROUP BY ticker, period",
            (fund,),
        )
    }
    keys = sorted(set().union(*raters))
    tick = sorted({t for t, _ in keys})
    rnd = random.Random(seed)
    out = []
    for _ in range(n):
        s = {k: 1 if rnd.random() < p_specific(raters, k) else 0 for k in keys}
        E1 = sum(w.get((t, "t1"), 0) * s.get((t, "t1"), 0) for t in tick)
        E2 = sum(w.get((t, "t2"), 0) * s.get((t, "t2"), 0) for t in tick)
        da = sum(w.get((t, "t2"), 0) * (s.get((t, "t2"), 0) - s.get((t, "t1"), 0)) for t in tick)
        db = sum(w.get((t, "t1"), 0) * (s.get((t, "t2"), 0) - s.get((t, "t1"), 0)) for t in tick)
        out.append((E1, E2, (da + db) / 2))
    return out


def interval(xs, lo=0.05, hi=0.95):
    xs = sorted(xs)
    return xs[int(lo * len(xs))], xs[int(hi * len(xs)) - 1]


if __name__ == "__main__":
    names = sys.argv[1:]
    raters = [load(p) for p in names]
    for (i, a), (j, b) in itertools.combinations(enumerate(raters), 2):
        po, k, n = cohen_kappa(a, b)
        print(f"{names[i]} vs {names[j]}: agreement {po:.0%}, kappa {k:.2f}, n={n}")
    keys = sorted(set().union(*raters))
    dis = [k for k in keys if len({r.get(k) for r in raters if k in r}) > 1]
    print("disagreements:", len(dis))
    for k in dis:
        print(" ", k, [r.get(k) for r in raters])
    con = sqlite3.connect("data/processed/risk.db")
    sims = simulate(con, raters)
    for i, name in enumerate(["E1", "E2", "disclosure effect (avg of orderings)"]):
        lo, hi = interval([s[i] for s in sims])
        print(f"{name}: 90% interval {lo:.1f} to {hi:.1f}")
