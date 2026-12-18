"""Author review of the borderline company-years.

  python -m src.review sheet   -> docs/borderline_review.md (passages, both raters, Gemini if available)
  python -m src.review apply   -> copies your decisions from data/manual/author_review.csv into labels.csv

In author_review.csv fill the `author_label` column with O or X (and `author_level` 0/1/2 for O).
Rows left blank stay borderline.
"""
import csv, re, sqlite3, sys
from src.config import DB

LABELS, REVIEW = "data/manual/labels.csv", "data/manual/author_review.csv"
SUGGEST = {  # the assistant's suggestion under the rubric; the author decides
    ("ADI", "t1"): ("X", "The realized 'have had' effect covers tariffs and taxes together; the export-specific sentence only says 'may limit'."),
    ("KLAC", "t1"): ("X", "Names Entity-List customers, but says the rules 'have not significantly impacted our operations', which the rubric counts as generic."),
    ("MCHP", "t2"): ("X", "Lists the Oct 2022 rule and Huawei/ZTE only as examples; no effect on Microchip is stated."),
    ("MPWR", "t1"): ("X", "Says export compliance 'has not materially limited' sales."),
    ("MPWR", "t2"): ("X", "Says new trade restrictions had an 'immaterial impact' on revenue and operations."),
    ("MTSI", "t1"): ("X", "Huawei listing is described but not tied to MACOM."),
    ("MU", "t2"): ("O", "Says the U.S. 'has in the past restricted' sales to certain of its customers: a realized, company-specific restriction."),
    ("PI", "t2"): ("X", "New rules only require extra diligence; harm is 'may'."),
    ("QCOM", "t2"): ("O", "'have in the past, currently are ... limit' is realized and present tense, though the sentence is cut off."),
    ("TXN", "t1"): ("X", "Present-tense impact is from 'trade tensions' in general, not export controls specifically."),
}
KEY = re.compile(r"have had|has had|have in the past|currently|not significantly|immaterial|not materially|"
                 r"restrict|license|Entity List|may limit|impact", re.I)


def key_sentences(text, n=3):
    sents = re.split(r"(?<=[.;])\s+", text)
    strong = re.compile(r"have had|has had|have in the past|currently|not significantly|immaterial|not materially|has in the past", re.I)
    pick = [s for s in sents if strong.search(s)][:2]
    pick += [s for s in sents if KEY.search(s) and s not in pick][:n - len(pick)]
    return " … ".join(s for s in sents if s in pick) or text[:500]


def sheet(con):
    rows = con.execute("SELECT ticker, period, note FROM labels WHERE source='reference' AND label='borderline' ORDER BY ticker, period").fetchall()
    raters = {}
    for f in ("A", "B"):
        for r in csv.DictReader(open(f"data/manual/labels_{f}.csv")):
            raters[(f, r["ticker"], r["period"])] = r
    llm = {(t, p): (lab, lvl) for t, p, lab, lvl in con.execute("SELECT ticker, period, label, level FROM labels WHERE source='llm'")}
    out = ["# Borderline review", "",
           "Decide **O** (the 10-K describes a realized or specifically identified export-control impact on this company) "
           "or **X** (generic risk language only). Full rubric: docs/RUBRIC.md.", "",
           f"Write your answers in `{REVIEW}` (column `author_label`, and `author_level` 0/1/2 if O), "
           "then run `python -m src.review apply` and `./run.sh`.", "",
           "Note: the headline result (strict level 2) does not depend on these rows; they change only the broad (level 1+) numbers.", ""]
    import os
    old = {(r["ticker"], r["period"]): r for r in csv.DictReader(open(REVIEW))} if os.path.exists(REVIEW) else {}
    with open(REVIEW, "w", newline="") as f:   # keeps answers already written
        w = csv.writer(f); w.writerow(["ticker", "period", "author_label", "author_level", "comment"])
        keep = [r for k, r in old.items() if r["author_label"].strip() and k not in {(t, p) for t, p, _ in rows}]
        for r in keep:
            w.writerow([r["ticker"], r["period"], r["author_label"], r["author_level"], r["comment"]])
        for i, (t, p, note) in enumerate(rows, 1):
            o = old.get((t, p), {})
            w.writerow([t, p, o.get("author_label", ""), o.get("author_level", ""), o.get("comment", "")])
            a, b = raters[("A", t, p)], raters[("B", t, p)]
            pid = a["evidence_pid"] if a["evidence_pid"].strip().isdigit() else b["evidence_pid"]
            txt = con.execute("SELECT text FROM passages WHERE ticker=? AND period=? AND pid=?", (t, p, int(pid or 0))).fetchone()
            g = llm.get((t, p)); s = SUGGEST.get((t, p), ("?", ""))
            year = "10-K used for Aug 2022" if p == "t1" else "10-K used for Aug 2023"
            out += [f"## {i}. {t} {p} ({year})", "",
                    f"> {key_sentences(txt[0]) if txt else '(passage not found)'}  ",
                    f"> — passage [{t}|{p}|{pid}]", "",
                    "| Opinion | Label | Reason |", "|---|---|---|",
                    f"| Rater A | {a['label']} | {a['reason']} |",
                    f"| Rater B | {b['label']} | {b['reason']} |",
                    f"| Gemini | {('%s (level %s)' % g) if g else 'not run yet'} | |",
                    f"| Suggestion | {s[0]} | {s[1]} |",
                    "| **You** | ☐ O ☐ X | |", ""]
    open("docs/borderline_review.md", "w").write("\n".join(out) + "\n")
    print(f"wrote docs/borderline_review.md and {REVIEW} ({len(rows)} rows)")


def apply():
    dec = {(r["ticker"], r["period"]): r for r in csv.DictReader(open(REVIEW)) if r["author_label"].strip().upper() in ("O", "X")}
    rows = list(csv.DictReader(open(LABELS))); n = 0
    for r in rows:
        d = dec.get((r["ticker"], r["period"]))
        if d:
            lab = d["author_label"].strip().upper()
            r["label"], r["level"] = lab, (d["author_level"].strip() or "1") if lab == "O" else "0"
            r["note"] = f"author decision (was borderline): {d['comment'] or r['note']}"; n += 1
    with open(LABELS, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
    print(f"applied {n} author decisions to {LABELS}; now run ./run.sh")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "sheet"
    sheet(sqlite3.connect(DB)) if cmd == "sheet" else apply()
