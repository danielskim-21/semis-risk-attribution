"""Export the tables as CSV for Snowflake / Tableau (snowflake/data/*.csv)."""

import csv
import os
import sqlite3

from src.config import DB

OUT = "snowflake/data"
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    con = sqlite3.connect(DB)
    for t, q in {
        "holdings": "SELECT fund, period, as_of, name, cusip, ticker, value_usd, weight_pct FROM holdings",
        "labels": "SELECT ticker, period, label, level, source, note FROM labels WHERE source='reference'",
        "filings": "SELECT ticker, period, as_of, filed, fiscal_period, url FROM filings",
    }.items():
        cur = con.execute(q)
        with open(f"{OUT}/{t}.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow([d[0] for d in cur.description])
            w.writerows(cur)
        print("wrote", f"{OUT}/{t}.csv")
