"""Exposure E_t = sum_i w_i,t * s_i,t, and its change split into weight and disclosure effects.

w is the portfolio weight (% of net assets); s is 1 if the latest 10-K at the cutoff is flagged.
The split depends on ordering, so both orderings and their average are reported.
"""

import sqlite3
import sys


def flag(label, borderline_as, min_level=1):
    """1 if the company-year counts as exposed. min_level=2 keeps only quantified / product-named disclosures."""
    return f"CASE WHEN {label}='O' AND level >= {int(min_level)} THEN 1 WHEN {label}='borderline' AND {int(min_level)} <= 1 THEN {int(borderline_as)} ELSE 0 END"


def contributions(
    con, borderline_as=0, source="reference", fund="Select Semiconductors Portfolio", min_level=1
):
    q = f"""
    WITH w AS (
      SELECT ticker,
             SUM(CASE WHEN period='t1' THEN weight_pct ELSE 0 END) AS w1,
             SUM(CASE WHEN period='t2' THEN weight_pct ELSE 0 END) AS w2
      FROM holdings WHERE ticker IS NOT NULL AND fund = :fund GROUP BY ticker),
    s AS (
      SELECT ticker,
             MAX(CASE WHEN period='t1' THEN {flag("label", borderline_as, min_level)} END) AS s1,
             MAX(CASE WHEN period='t2' THEN {flag("label", borderline_as, min_level)} END) AS s2
      FROM labels WHERE source = :src GROUP BY ticker)
    SELECT s.ticker, COALESCE(w.w1,0) w1, COALESCE(w.w2,0) w2, s.s1, s.s2,
           (COALESCE(w.w2,0)-COALESCE(w.w1,0))*s.s1 AS weight_eff_a,
           COALESCE(w.w2,0)*(s.s2-s.s1)            AS disc_eff_a,
           (COALESCE(w.w2,0)-COALESCE(w.w1,0))*s.s2 AS weight_eff_b,
           COALESCE(w.w1,0)*(s.s2-s.s1)            AS disc_eff_b
    FROM s LEFT JOIN w ON w.ticker = s.ticker
    ORDER BY COALESCE(w.w2,0)*(s.s2-s.s1) DESC"""
    cols = ["ticker", "w1", "w2", "s1", "s2", "weight_eff_a", "disc_eff_a", "weight_eff_b", "disc_eff_b"]
    return [dict(zip(cols, r)) for r in con.execute(q, {"src": source, "fund": fund})]


def summary(rows):
    E1 = sum(r["w1"] * r["s1"] for r in rows)
    E2 = sum(r["w2"] * r["s2"] for r in rows)
    wa, da = sum(r["weight_eff_a"] for r in rows), sum(r["disc_eff_a"] for r in rows)
    wb, db = sum(r["weight_eff_b"] for r in rows), sum(r["disc_eff_b"] for r in rows)
    return dict(
        E1=E1,
        E2=E2,
        dE=E2 - E1,
        weight_a=wa,
        disc_a=da,
        weight_b=wb,
        disc_b=db,
        weight_shapley=(wa + wb) / 2,
        disc_shapley=(da + db) / 2,
        covered_w1=sum(r["w1"] for r in rows),
        covered_w2=sum(r["w2"] for r in rows),
    )


if __name__ == "__main__":
    con = sqlite3.connect(sys.argv[1])
    bad = con.execute("""SELECT f.ticker, f.period, f.filed, h.as_of FROM filings f
                         JOIN (SELECT period, MIN(as_of) AS as_of FROM holdings GROUP BY period) h ON h.period=f.period
                         WHERE f.filed > h.as_of""").fetchall()
    print("10-Ks filed after holdings date (should be empty):", bad)
    for fund in ("Select Semiconductors Portfolio", "iShares Semiconductor ETF"):
        for lvl, b in ((1, 0), (1, 1), (2, 0)):
            rows = contributions(con, b, fund=fund, min_level=lvl)
            s = summary(rows)
            print(f"\n--- {fund} | min_level={lvl} | borderline counted as {b} ---")
            print({k: round(v, 2) for k, v in s.items()})
