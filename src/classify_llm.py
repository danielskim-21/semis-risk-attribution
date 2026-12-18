"""Batch Gemini passage labels and cache completed requests in SQLite."""

import hashlib
import json
import sqlite3
import sys
import time

from src.config import DB, GEMINI_API_KEY, GEMINI_MODEL

RUBRIC = """You label paragraphs from companies' 10-K filings about U.S. export controls.
For each paragraph return one label:
- "specific": states an impact on THIS company that has already happened, or names a specific rule, date, product, customer or dollar amount affecting this company.
- "generic": only says export controls could or may affect the business, with no realized or specifically identified impact. Saying the rules have NOT significantly affected the company is generic.
- "none": not about export controls.
Also return "level": 0 for generic/none, 1 for specific but qualitative, 2 for specific with a dollar amount, percentage, or named affected products.
Return JSON only: {"passages": [{"id": "<id>", "label": "specific"|"generic"|"none", "level": 0|1|2}]}"""

MAX_CHARS = 30000  # per request
PASSAGE_CHARS = 2500  # longer paragraphs are truncated


def batches(con):
    """Yield lists of (id, text), packing whole company-years until MAX_CHARS."""
    cur, size = [], 0
    groups = con.execute("SELECT DISTINCT ticker, period FROM passages ORDER BY ticker, period").fetchall()
    for ticker, period in groups:
        rows = [
            (f"{ticker}|{period}|{pid}", text[:PASSAGE_CHARS])
            for pid, text in con.execute(
                "SELECT pid, text FROM passages WHERE ticker=? AND period=? ORDER BY pid", (ticker, period)
            )
        ]
        n = sum(len(t) for _, t in rows)
        if cur and size + n > MAX_CHARS:
            yield cur
            cur, size = [], 0
        cur += rows
        size += n
    if cur:
        yield cur


def build_prompt(batch):
    return RUBRIC + "\n\nParagraphs:\n\n" + "\n\n".join(f"[id={i}] {t}" for i, t in batch)


def call_gemini(prompt, client=None):
    if client is None:
        from google import genai

        client = genai.Client(api_key=GEMINI_API_KEY)
    resp = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config={"response_mime_type": "application/json", "temperature": 0},
    )
    return resp.text


def parse_batch(text, batch):
    """Require one valid label for every requested passage before caching."""
    remaining = {passage_id for passage_id, _ in batch}
    labels = []
    for item in json.loads(text)["passages"]:
        passage_id, label, level = item["id"], item["label"], item["level"]
        if label not in {"specific", "generic", "none"}:
            raise ValueError("unknown passage label")
        valid_levels = (1, 2) if label == "specific" else (0,)
        if type(level) is not int or level not in valid_levels:
            raise ValueError("invalid passage level")
        remaining.remove(passage_id)
        ticker, period, pid = passage_id.split("|")
        labels.append((ticker, period, int(pid), label, level, GEMINI_MODEL))
    if remaining:
        raise ValueError("missing passage labels")
    return labels


def classify(con, client=None, sleep_s=13):
    """Returns (batches done, batches total). Stops early, without raising, if a request fails."""
    con.execute(
        "CREATE TABLE IF NOT EXISTS llm_cache (prompt_hash TEXT PRIMARY KEY, model TEXT, response TEXT, created_at TEXT)"
    )
    con.execute(
        "CREATE TABLE IF NOT EXISTS llm_passage_labels (ticker TEXT, period TEXT, pid INTEGER, label TEXT, level INTEGER, model TEXT)"
    )
    con.execute("DELETE FROM llm_passage_labels WHERE model=?", (GEMINI_MODEL,))
    all_batches = list(batches(con))
    done = 0
    for i, batch in enumerate(all_batches, 1):
        prompt = build_prompt(batch)
        h = hashlib.sha256((GEMINI_MODEL + prompt).encode()).hexdigest()
        row = con.execute("SELECT response FROM llm_cache WHERE prompt_hash=?", (h,)).fetchone()
        labels = None
        if row is not None:
            try:
                labels = parse_batch(row[0], batch)
            except (ValueError, TypeError, KeyError):
                print(f"batch {i}/{len(all_batches)}: ignoring invalid cached response")
        if labels is None:
            try:
                text = call_gemini(prompt, client)
                labels = parse_batch(text, batch)
            except Exception as exc:
                print(f"batch {i}/{len(all_batches)}: stopped ({type(exc).__name__})")
                print("Completed batches remain cached. Rerun to resume.")
                break
            con.execute(
                "INSERT OR REPLACE INTO llm_cache VALUES (?,?,?,datetime('now'))",
                (h, GEMINI_MODEL, text),
            )
            print(f"batch {i}/{len(all_batches)}: {len(labels)} paragraphs labeled by {GEMINI_MODEL}")
            if i < len(all_batches):
                time.sleep(sleep_s)
        else:
            print(f"batch {i}/{len(all_batches)}: cached")
        con.executemany("INSERT INTO llm_passage_labels VALUES (?,?,?,?,?,?)", labels)
        con.commit()
        done += 1
    # company-year label only where every passage of that company-year was labeled
    con.execute("DELETE FROM labels WHERE source='llm'")
    con.execute(
        """INSERT INTO labels
        SELECT l.ticker, l.period, CASE WHEN SUM(l.label='specific')>0 THEN 'O' ELSE 'X' END,
               MAX(CASE WHEN l.label='specific' THEN l.level ELSE 0 END), 'llm', ''
        FROM llm_passage_labels l
        JOIN (SELECT ticker, period, COUNT(*) n FROM passages GROUP BY ticker, period) p
          ON p.ticker=l.ticker AND p.period=l.period
        WHERE l.model=? GROUP BY l.ticker, l.period HAVING COUNT(*) = MAX(p.n)""",
        (GEMINI_MODEL,),
    )
    con.commit()
    return done, len(all_batches)


def agreement(con):
    rows = con.execute("""SELECT r.ticker, r.period, r.label, l.label, r.level, l.level FROM labels r JOIN labels l
           ON r.ticker=l.ticker AND r.period=l.period AND r.source='reference' AND l.source='llm'
           WHERE r.label IN ('O','X')""").fetchall()
    same = sum(a == b for _, _, a, b, _, _ in rows)
    lvl2 = sum((ra == "O" and rl == 2) == (la == "O" and ll == 2) for _, _, ra, la, rl, ll in rows)
    return same, lvl2, len(rows), [r[:4] for r in rows if r[2] != r[3]]


if __name__ == "__main__":
    if not GEMINI_API_KEY:
        print("GEMINI_API_KEY not set in .env - skipping the LLM step")
        sys.exit(0)
    con = sqlite3.connect(DB)
    done, total = classify(con)
    same, lvl2, n, diff = agreement(con)
    print(f"batches finished: {done}/{total}")
    if n:
        print(
            f"LLM vs reference labels (borderline excluded, finished company-years only): O/X {same}/{n}, level-2 {lvl2}/{n}"
        )
        print("disagreements:", diff)
