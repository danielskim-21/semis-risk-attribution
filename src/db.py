"""Build the SQLite database from collected files."""

import csv
import json
import os
import re
import sqlite3

from src.config import DB, RAW, TICKERS

SCHEMA = """
CREATE TABLE holdings (fund TEXT, period TEXT, as_of TEXT, name TEXT, cusip TEXT, ticker TEXT, value_usd REAL, weight_pct REAL);
CREATE TABLE filings  (ticker TEXT, period TEXT, as_of TEXT, filed TEXT, fiscal_period TEXT, url TEXT);
CREATE TABLE passages (ticker TEXT, period TEXT, pid INTEGER, text TEXT);
CREATE TABLE labels   (ticker TEXT, period TEXT, label TEXT, level INTEGER, source TEXT, note TEXT);
"""


def read_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def build(db, nport, meta, passages, labels):
    con = sqlite3.connect(db)
    con.executescript(
        "".join(f"DROP TABLE IF EXISTS {t};" for t in ["holdings", "filings", "passages", "labels"]) + SCHEMA
    )
    for path in (nport, nport.replace("fund_holdings", "benchmark_holdings")):
        for period, block in read_json(path).items():
            for h in block["holdings"]:
                tk = next((t for t, p in TICKERS.items() if re.search(p, h["name"] or "", re.I)), None)
                con.execute(
                    "INSERT INTO holdings VALUES (?,?,?,?,?,?,?,?)",
                    (
                        block["series"],
                        period,
                        block["period"],
                        h["name"],
                        h["cusip"],
                        tk,
                        h["value_usd"],
                        h["pct"],
                    ),
                )
    for m in read_json(meta):
        con.execute(
            "INSERT INTO filings VALUES (?,?,?,?,?,?)",
            (m["ticker"], m["period"], m["as_of"], m["filed"], m["fiscal_period"], m["url"]),
        )
    for r in read_json(passages):
        con.execute("INSERT INTO passages VALUES (?,?,?,?)", (r["ticker"], r["period"], r["pid"], r["text"]))
    with open(labels, encoding="utf-8", newline="") as fh:
        label_rows = list(csv.DictReader(fh))
    for r in label_rows:
        con.execute(
            "INSERT INTO labels VALUES (?,?,?,?,?,?)",
            (r["ticker"], r["period"], r["label"], int(r["level"]), "reference", r["note"]),
        )
    con.commit()
    return con


if __name__ == "__main__":
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    build(
        DB,
        f"{RAW}/fund_holdings.json",
        f"{RAW}/filings_meta.json",
        f"{RAW}/passages.json",
        "data/manual/labels.csv",
    )
    print("built", DB)
