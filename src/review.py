"""Review the borderline company-years by hand.

  python -m src.review sheet   -> docs/borderline_review.md and data/manual/author_review.csv
  python -m src.review apply   -> writes the decisions in author_review.csv into labels.csv

Fill `author_label` with O or X (and `author_level` 1 or 2 for O). Blank rows stay borderline.
"""

import csv
import os
import re
import sqlite3
import sys

from src.config import DB

LABELS = "data/manual/labels.csv"
REVIEW = "data/manual/author_review.csv"
SHEET = "docs/borderline_review.md"
STRONG = re.compile(
    r"have had|has had|ha(?:ve|s) in the past|currently|not significantly|immaterial|not materially", re.I
)
KEY = re.compile(r"restrict|license|Entity List|may limit|impact", re.I)


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def key_sentences(text, n=3):
    """Up to n sentences, preferring the ones that say whether an impact already happened."""
    sents = re.split(r"(?<=[.;])\s+", text)
    pick = [s for s in sents if STRONG.search(s)][:2]
    pick += [s for s in sents if KEY.search(s) and s not in pick][: n - len(pick)]
    return " … ".join(s for s in sents if s in pick) or text[:500]


def sheet(con):
    cases = con.execute(
        "SELECT ticker, period FROM labels WHERE source='reference' AND label='borderline' ORDER BY ticker, period"
    ).fetchall()
    raters = {(f, r["ticker"], r["period"]): r for f in "AB" for r in read_csv(f"data/manual/labels_{f}.csv")}
    llm = {
        (t, p): f"{lab} (level {lvl})"
        for t, p, lab, lvl in con.execute(
            "SELECT ticker, period, label, level FROM labels WHERE source='llm'"
        )
    }
    old = {(r["ticker"], r["period"]): r for r in read_csv(REVIEW)} if os.path.exists(REVIEW) else {}
    decided_elsewhere = [r for k, r in old.items() if r["author_label"].strip() and k not in set(cases)]

    out = [
        "# Borderline cases",
        "",
        "O = the 10-K states a realized or specifically identified export-control impact on the company; "
        "X = generic risk language. Rubric: [RUBRIC.md](RUBRIC.md). "
        f"Record decisions in `{REVIEW}`, then run `python -m src.review apply` and `./run.sh`.",
        "",
    ]
    rows = [
        [r["ticker"], r["period"], r["author_label"], r["author_level"], r["comment"]]
        for r in decided_elsewhere
    ]
    for t, p in cases:
        prev = old.get((t, p), {})
        rows.append(
            [t, p, prev.get("author_label", ""), prev.get("author_level", ""), prev.get("comment", "")]
        )
        a, b = raters[("A", t, p)], raters[("B", t, p)]
        pid = int(a["evidence_pid"] if a["evidence_pid"].strip().isdigit() else b["evidence_pid"] or 0)
        text = con.execute(
            "SELECT text FROM passages WHERE ticker=? AND period=? AND pid=?", (t, p, pid)
        ).fetchone()
        cutoff = "August 2022" if p == "t1" else "August 2023"
        out += [
            f"## {t}, 10-K for the {cutoff} cutoff",
            "",
            f"> {key_sentences(text[0]) if text else '(passage not found)'}  ",
            f"> [{t}|{p}|{pid}]",
            "",
            "| Labeler | Label | Reason |",
            "|---|---|---|",
            f"| Run A | {a['label']} | {a['reason']} |",
            f"| Run B | {b['label']} | {b['reason']} |",
            f"| Gemini | {llm.get((t, p), 'not available')} | |",
            "",
        ]
    with open(REVIEW, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["ticker", "period", "author_label", "author_level", "comment"])
        w.writerows(rows)
    with open(SHEET, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")
    print(f"wrote {SHEET} and {REVIEW} ({len(cases)} cases)")


def apply():
    decisions = {
        (r["ticker"], r["period"]): r
        for r in read_csv(REVIEW)
        if r["author_label"].strip().upper() in ("O", "X")
    }
    rows = read_csv(LABELS)
    for r in rows:
        d = decisions.get((r["ticker"], r["period"]))
        if d:
            label = d["author_label"].strip().upper()
            r["label"] = label
            r["level"] = (d["author_level"].strip() or "1") if label == "O" else "0"
            r["note"] = f"author decision (was borderline): {d['comment'] or r['note']}"
    with open(LABELS, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"applied {len(decisions)} decisions to {LABELS}; now run ./run.sh")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "sheet"
    if command == "apply":
        apply()
    else:
        with sqlite3.connect(DB) as con:
            sheet(con)
