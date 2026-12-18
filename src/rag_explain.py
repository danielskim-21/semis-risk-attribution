"""RAG explanation: why did the fund's exposure change?

1. Numbers come from SQL (src/attribution.py), never from the LLM.
2. Retrieval: TF-IDF search over the 10-K passages of the companies that drove the change.
3. Generation: Gemini writes a short explanation that must cite passage ids like [NVDA|t2|5].
4. Verification: every cited id must be among the retrieved passages, and every percentage /
   percentage-point figure must match the computed numbers or appear in a cited passage.
Without an API key (or if the quota is used up) a deterministic template answer is written
instead, and labeled as such.
"""
import re, sqlite3
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from src.config import DB, GEMINI_API_KEY, FUND
from src.attribution import contributions, summary

QUESTION = "Why did the fund's exposure to export-control risk change between the two dates?"
QUERY = "export control license requirement restrict shipments China products revenue impact billion"


def facts(con, min_level=2, top=3):
    rows = contributions(con, borderline_as=0, min_level=min_level); s = summary(rows)
    for r in rows:
        r["weight_eff"] = (r["weight_eff_a"] + r["weight_eff_b"]) / 2
        r["disc_eff"] = (r["disc_eff_a"] + r["disc_eff_b"]) / 2
    drivers = sorted(rows, key=lambda r: -(abs(r["weight_eff"]) + abs(r["disc_eff"])))[:top]
    return s, [r for r in drivers if abs(r["weight_eff"]) + abs(r["disc_eff"]) > 0.05]


def retrieve(con, tickers, k=2):
    rows = con.execute(f"SELECT ticker, period, pid, text FROM passages WHERE ticker IN ({','.join('?'*len(tickers))})",
                       tickers).fetchall()
    if not rows:
        return []
    vec = TfidfVectorizer(stop_words="english").fit([r[3] for r in rows] + [QUERY])
    sim = cosine_similarity(vec.transform([QUERY]), vec.transform([r[3] for r in rows]))[0]
    best = {}
    for r, sc in sorted(zip(rows, sim), key=lambda x: -x[1]):
        best.setdefault((r[0], r[1]), [])
        if len(best[(r[0], r[1])]) < k:
            best[(r[0], r[1])].append(dict(id=f"{r[0]}|{r[1]}|{r[2]}", text=r[3], score=float(sc)))
    return [p for key in sorted(best) for p in best[key]]


def number_block(s, drivers):
    lines = [f"Exposure Aug 2022: {s['E1']:.1f}%", f"Exposure Aug 2023: {s['E2']:.1f}%",
             f"Total change: {s['dE']:+.1f}pp", f"Disclosure change effect: {s['disc_shapley']:+.1f}pp",
             f"Weight change effect: {s['weight_shapley']:+.1f}pp"]
    for r in drivers:
        lines.append(f"{r['ticker']}: weight {r['w1']:.1f}% -> {r['w2']:.1f}%, disclosure effect {r['disc_eff']:+.1f}pp, weight effect {r['weight_eff']:+.1f}pp")
    return "\n".join(lines)


def build_prompt(numbers, passages, question=QUESTION):
    ctx = "\n\n".join(f"[{p['id']}] {p['text'][:1500]}" for p in passages)
    return f"""You are writing for a wealth advisor who reviews an outside fund ({FUND['name']}).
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


def verify(answer, passages, numbers):
    ids = {p["id"] for p in passages}
    cited = re.findall(r"\[([A-Z]+\|t[12]\|\d+)\]", answer)
    bad_ids = sorted({c for c in cited if c not in ids})
    allowed = set(re.findall(r"[+-]?\d+(?:\.\d+)?", numbers))
    texts = " ".join(p["text"] for p in passages if p["id"] in cited)
    bad_nums = []
    for m in re.finditer(r"([+-]?\d+(?:\.\d+)?)\s?(%|pp|percentage points)", answer):
        n = m.group(1)
        if n not in allowed and n.lstrip("+-") not in allowed and n.lstrip("+-") not in texts:
            bad_nums.append(m.group(0))
    return dict(cited=len(cited), unknown_ids=bad_ids, unsupported_numbers=bad_nums,
                ok=bool(cited) and not bad_ids and not bad_nums)


def template_answer(s, drivers, passages):
    lead = (f"Exposure rose from {s['E1']:.1f}% to {s['E2']:.1f}% ({s['dE']:+.1f}pp); "
            f"{s['disc_shapley']:+.1f}pp is computed from changes in what companies disclosed and "
            f"{s['weight_shapley']:+.1f}pp from changes in portfolio weights.")
    parts = [lead]
    for r in drivers:
        cite = next((p["id"] for p in passages if p["id"].startswith(f"{r['ticker']}|t2|")), None)
        parts.append(f"{r['ticker']}: disclosure effect {r['disc_eff']:+.1f}pp, weight effect {r['weight_eff']:+.1f}pp"
                     + (f" [{cite}]." if cite else "."))
    return " ".join(parts)


def explain(con, client=None):
    s, drivers = facts(con); passages = retrieve(con, [r["ticker"] for r in drivers])
    numbers = number_block(s, drivers); mode = "template (no LLM)"
    answer = template_answer(s, drivers, passages)
    if GEMINI_API_KEY or client is not None:
        try:
            import src.classify_llm as cl
            if client is None:
                from google import genai
                client = genai.Client(api_key=GEMINI_API_KEY)
            resp = client.models.generate_content(model=cl.GEMINI_MODEL, contents=build_prompt(numbers, passages),
                                                  config={"temperature": 0})
            answer, mode = resp.text.strip(), f"LLM ({cl.GEMINI_MODEL})"
        except Exception as e:
            print(f"LLM unavailable ({type(e).__name__}); writing the template answer instead")
    check = verify(answer, passages, numbers)
    return dict(answer=answer, mode=mode, check=check, numbers=numbers, passages=passages)


def ask(con, question, client=None, k=6):
    """Free-form question: retrieve the k most similar passages (only from companies named in the
    question, if any), answer with the same rules and the same verification."""
    from src.config import TICKERS
    s, drivers = facts(con, top=5); numbers = number_block(s, drivers)
    q = question.upper()
    named = [t for t, pat in TICKERS.items()
             if re.search(rf"\b{t}\b", question) or re.search(rf"\b{pat.lstrip('^')}", q)]   # tickers must be typed in capitals
    sql = "SELECT ticker, period, pid, text FROM passages"
    rows = con.execute(sql + (f" WHERE ticker IN ({','.join('?'*len(named))})" if named else ""), named).fetchall()
    if not rows:
        return dict(answer="No disclosure passages found for that question.", mode="none", passages=[],
                    numbers=numbers, check=dict(cited=0, unknown_ids=[], unsupported_numbers=[], ok=False))
    vec = TfidfVectorizer(stop_words="english").fit([r[3] for r in rows] + [question])
    sim = cosine_similarity(vec.transform([question]), vec.transform([r[3] for r in rows]))[0]
    passages = [dict(id=f"{r[0]}|{r[1]}|{r[2]}", text=r[3], score=float(sc))
                for r, sc in sorted(zip(rows, sim), key=lambda x: -x[1])[:k]]
    import src.classify_llm as cl
    if client is None:
        from google import genai
        client = genai.Client(api_key=GEMINI_API_KEY)
    resp = client.models.generate_content(model=cl.GEMINI_MODEL, contents=build_prompt(numbers, passages, question),
                                          config={"temperature": 0})
    answer = resp.text.strip()
    return dict(answer=answer, mode=f"LLM ({cl.GEMINI_MODEL})", check=verify(answer, passages, numbers),
                numbers=numbers, passages=passages)


def write_markdown(res, path="docs/explanation.md"):
    c = res["check"]
    out = ["# Why did the exposure change?\n", f"_Generated by: {res['mode']}_\n", res["answer"], "\n## Verification\n",
           f"- citations: {c['cited']}", f"- citations not among retrieved passages: {c['unknown_ids'] or 'none'}",
           f"- numbers not supported by the computed figures or cited text: {c['unsupported_numbers'] or 'none'}",
           f"- **passed: {c['ok']}**", "\n## Numbers (from SQL)\n", "```", res["numbers"], "```", "\n## Retrieved passages\n"]
    for p in res["passages"]:
        out.append(f"- **[{p['id']}]** (score {p['score']:.2f}) {p['text'][:400]}{'…' if len(p['text']) > 400 else ''}")
    open(path, "w").write("\n".join(out) + "\n")


if __name__ == "__main__":
    res = explain(sqlite3.connect(DB)); write_markdown(res)
    print(res["mode"]); print(res["answer"]); print("verification:", res["check"])
