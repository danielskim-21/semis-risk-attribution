"""Explain the attribution with cited 10-K passages.

Numbers come from SQL; Gemini only writes the prose, and answers whose citations or
percentages cannot be matched are replaced by a template.
"""

import csv
import re
import sqlite3
from decimal import Decimal
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.attribution import contributions, summary
from src.config import DB, FUND, GEMINI_API_KEY, GEMINI_MODEL, TICKERS

QUESTION = "Why did FSELX’s 10-K disclosure measure change between the two dates?"
QUERY = "export control license requirement restrict shipments China products revenue impact billion"
PERCENTAGE = re.compile(
    r"(?<![\w.,+−-])([+−-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)"
    r"\s*(%|percentage\s+points?\b|pp\b|percent\b)",
    re.IGNORECASE,
)


def facts(con, min_level=2, top=3):
    rows = contributions(con, borderline_as=0, min_level=min_level)
    s = summary(rows)
    for r in rows:
        r["weight_eff"] = (r["weight_eff_a"] + r["weight_eff_b"]) / 2
        r["disc_eff"] = (r["disc_eff_a"] + r["disc_eff_b"]) / 2
    drivers = sorted(rows, key=lambda r: -(abs(r["weight_eff"]) + abs(r["disc_eff"])))[:top]
    return s, [r for r in drivers if abs(r["weight_eff"]) + abs(r["disc_eff"]) > 0.05]


def evidence_ids():
    """Read the first cited evidence ID for each company-year."""
    directory = Path(__file__).resolve().parents[1] / "data" / "manual"
    evidence = {}
    for path in (directory / "labels_A.csv", directory / "labels_B.csv"):
        if path.is_file():
            with path.open(encoding="utf-8", newline="") as file:
                for row in csv.DictReader(file):
                    if row["evidence_pid"].strip().isdigit():
                        evidence.setdefault((row["ticker"], row["period"]), int(row["evidence_pid"]))
    return evidence


def retrieve(con, tickers, k=2):
    """Per company-year: the annotators' evidence passage first, then the best TF-IDF matches, up to k."""
    ev = evidence_ids()
    rows = con.execute(
        f"SELECT ticker, period, pid, text FROM passages WHERE ticker IN ({','.join('?' * len(tickers))})",
        tickers,
    ).fetchall()
    if not rows:
        return []
    vec = TfidfVectorizer(stop_words="english").fit([r[3] for r in rows] + [QUERY])
    sim = cosine_similarity(vec.transform([QUERY]), vec.transform([r[3] for r in rows]))[0]
    best = {}
    for r, sc in sorted(zip(rows, sim), key=lambda x: (ev.get((x[0][0], x[0][1])) != x[0][2], -x[1])):
        best.setdefault((r[0], r[1]), [])
        if len(best[(r[0], r[1])]) < k:
            best[(r[0], r[1])].append(dict(id=f"{r[0]}|{r[1]}|{r[2]}", text=r[3], score=float(sc)))
    return [p for key in sorted(best) for p in best[key]]


def number_block(s, drivers):
    lines = [
        f"Exposure Aug 2022: {s['E1']:.1f}%",
        f"Exposure Aug 2023: {s['E2']:.1f}%",
        f"Total change: {s['dE']:+.1f}pp",
        f"Disclosure change effect: {s['disc_shapley']:+.1f}pp",
        f"Weight change effect: {s['weight_shapley']:+.1f}pp",
    ]
    for r in drivers:
        lines.append(
            f"{r['ticker']}: weight {r['w1']:.1f}% -> {r['w2']:.1f}%, disclosure effect {r['disc_eff']:+.1f}pp, weight effect {r['weight_eff']:+.1f}pp"
        )
    return "\n".join(lines)


def build_prompt(numbers, passages, question=QUESTION):
    ctx = "\n\n".join(f"[{p['id']}] {p['text'][:1500]}" for p in passages)
    return f"""You are writing for a wealth advisor who reviews an outside fund ({FUND["name"]}).
Question: {question}
Exposure = combined weight of holdings whose latest 10-K quantifies export-control impact or names affected products.

Rules:
- Use ONLY the NUMBERS and PASSAGES below. Do not add outside facts.
- Copy numbers exactly as written in NUMBERS; do not compute new ones.
- After every sentence that uses a passage, cite its id in square brackets exactly as shown, e.g. [TICKER|t2|PID] with the real values.
- Do not say the manager bought or sold anything: weights also move with prices.
- If the passages and numbers do not answer the question, say so in one sentence.
- At most 120 words, plain English.

NUMBERS:
{numbers}

PASSAGES:
{ctx}"""


def percentage_value(match):
    number, unit = match.groups()
    value = Decimal(number.replace(",", "").replace("−", "-"))
    return value, "%" if unit.lower() in {"%", "percent"} else "pp"


def verify(answer, passages, numbers):
    ids = {p["id"] for p in passages}
    cited = set(re.findall(r"\[([A-Z]+\|t[12]\|\d+)\]", answer))
    bad_ids = sorted(cited - ids)
    allowed = {percentage_value(m) for m in PERCENTAGE.finditer(numbers)}
    for passage in passages:
        if passage["id"] in cited:
            allowed.update(percentage_value(m) for m in PERCENTAGE.finditer(passage["text"]))
    bad_nums = [m.group(0) for m in PERCENTAGE.finditer(answer) if percentage_value(m) not in allowed]
    return dict(
        cited=len(cited),
        unknown_ids=bad_ids,
        unsupported_numbers=bad_nums,
        ok=bool(cited) and not bad_ids and not bad_nums,
    )


def template_answer(s, drivers, passages):
    lead = (
        f"FSELX’s flagged share went from {s['E1']:.1f}% to {s['E2']:.1f}% ({s['dE']:+.1f} pp). "
        f"Disclosure labels contributed {s['disc_shapley']:+.1f} pp and "
        f"portfolio weights contributed {s['weight_shapley']:+.1f} pp."
    )
    parts = [lead]
    for r in drivers:
        period = "t2" if r["disc_eff"] >= 0 else "t1"  # cite the filing whose label explains the effect
        cite = next((p["id"] for p in passages if p["id"].startswith(f"{r['ticker']}|{period}|")), None)
        parts.append(
            f"{r['ticker']}: disclosure effect {r['disc_eff']:+.1f}pp, weight effect {r['weight_eff']:+.1f}pp"
            + (f" [{cite}]." if cite else ".")
        )
    return " ".join(parts)


def explain(con, client=None):
    s, drivers = facts(con)
    passages = retrieve(con, [r["ticker"] for r in drivers])
    numbers = number_block(s, drivers)
    mode = "template (no LLM)"
    answer = template_answer(s, drivers, passages)
    if GEMINI_API_KEY or client is not None:
        try:
            if client is None:
                from google import genai

                client = genai.Client(api_key=GEMINI_API_KEY)
            resp = client.models.generate_content(
                model=GEMINI_MODEL, contents=build_prompt(numbers, passages), config={"temperature": 0}
            )
            candidate = resp.text.strip()
            if verify(candidate, passages, numbers)["ok"]:
                answer, mode = candidate, f"LLM ({GEMINI_MODEL})"
        except Exception as e:
            print(f"LLM unavailable ({type(e).__name__}); writing the template answer instead")
    check = verify(answer, passages, numbers)
    return dict(answer=answer, mode=mode, check=check, numbers=numbers, passages=passages)


def ask(con, question, client=None, k=6):
    """Answer a free-form question from the k closest passages, with the same checks."""
    s, drivers = facts(con, top=5)
    numbers = number_block(s, drivers)
    q = question.upper()
    named = [
        t
        for t, pat in TICKERS.items()
        if re.search(rf"\b{t}\b", question) or re.search(rf"\b{pat.lstrip('^')}", q)
    ]  # tickers must be typed in capitals
    sql = "SELECT ticker, period, pid, text FROM passages"
    rows = con.execute(
        sql + (f" WHERE ticker IN ({','.join('?' * len(named))})" if named else ""), named
    ).fetchall()
    if not rows:
        return dict(
            answer="No disclosure passages found for that question.",
            mode="none",
            passages=[],
            numbers=numbers,
            check=dict(cited=0, unknown_ids=[], unsupported_numbers=[], ok=False),
        )
    vec = TfidfVectorizer(stop_words="english").fit([r[3] for r in rows] + [question])
    sim = cosine_similarity(vec.transform([question]), vec.transform([r[3] for r in rows]))[0]
    passages = [
        dict(id=f"{r[0]}|{r[1]}|{r[2]}", text=r[3], score=float(sc))
        for r, sc in sorted(zip(rows, sim), key=lambda x: -x[1])[:k]
    ]
    if client is None:
        from google import genai

        client = genai.Client(api_key=GEMINI_API_KEY)
    resp = client.models.generate_content(
        model=GEMINI_MODEL, contents=build_prompt(numbers, passages, question), config={"temperature": 0}
    )
    answer = resp.text.strip()
    return dict(
        answer=answer,
        mode=f"LLM ({GEMINI_MODEL})",
        check=verify(answer, passages, numbers),
        numbers=numbers,
        passages=passages,
    )


def write_markdown(res, con, path="docs/explanation.md"):
    check = res["check"]
    cited = set(re.findall(r"\[([A-Z]+\|t[12]\|\d+)\]", res["answer"]))
    out = [
        "# FSELX attribution example",
        f"_Source: {res['mode']}_",
        res["answer"],
        "## Verification",
        f"Passage IDs and percentage figures: {'passed' if check['ok'] else 'failed'}.",
        "## Cited filings",
    ]
    for passage in res["passages"]:
        if passage["id"] not in cited:
            continue
        ticker, period, _ = passage["id"].split("|")
        filing = con.execute(
            "SELECT filed, url FROM filings WHERE ticker=? AND period=?", (ticker, period)
        ).fetchone()
        if filing:
            filed, url = filing
            out.append(f"- `{passage['id']}` · [Form 10-K filed {filed}]({url})")
    out += ["## SQL output", "```text\n" + res["numbers"] + "\n```"]
    Path(path).write_text("\n\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    with sqlite3.connect(DB) as con:
        res = explain(con)
        write_markdown(res, con)
    print(res["mode"])
    print(res["answer"])
    print("verification:", res["check"])
