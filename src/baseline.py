"""Keyword baseline: a company-year is 'O' if any passage mentions export controls."""

import re
import sqlite3
import sys

KEY = re.compile(r"export (control|restriction|license|regulation)|entity list|license requirement", re.I)


def predict(con):
    out = {}
    for t, p, text in con.execute("SELECT ticker, period, text FROM passages"):
        out[(t, p)] = out.get((t, p), "X")
        if KEY.search(text):
            out[(t, p)] = "O"
    return out


def agreement(con, pred):
    gold = {
        (t, p): label
        for t, p, label in con.execute("SELECT ticker, period, label FROM labels WHERE source='reference'")
        if label in ("O", "X")
    }
    hits = sum(pred.get(k, "X") == v for k, v in gold.items())
    return hits, len(gold)


if __name__ == "__main__":
    con = sqlite3.connect(sys.argv[1])
    pred = predict(con)
    print("keyword baseline marks 'O':", sum(v == "O" for v in pred.values()), "of", len(pred))
    print("agreement with reference labels (excluding borderline): %d/%d" % agreement(con, pred))
