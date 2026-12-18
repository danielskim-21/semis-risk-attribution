"""Interactive view of the export-control exposure attribution.

Run locally:   streamlit run app/streamlit_app.py
Reads data/processed/risk.db (after ./run.sh) or the committed copy app/app.db.
Works without an API key; the question box appears only when GEMINI_API_KEY is set.
"""

import os
import sqlite3
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
try:  # Streamlit Cloud: key comes from the app's Secrets
    if "GEMINI_API_KEY" in st.secrets:
        os.environ["GEMINI_API_KEY"] = st.secrets["GEMINI_API_KEY"]
except Exception:
    pass

from src.attribution import contributions, summary  # noqa: E402
from src.config import GEMINI_API_KEY  # noqa: E402

FUNDS = {
    "FSELX (Fidelity Select Semiconductors, active)": "Select Semiconductors Portfolio",
    "SOXX (iShares Semiconductor ETF, passive benchmark)": "iShares Semiconductor ETF",
}
BLUE, ORANGE = "#257de0", "#f47230"
MAX_QUESTIONS = 3  # per visitor session, to protect the free API quota


def db_path():
    for p in (ROOT / "data/processed/risk.db", ROOT / "app/app.db"):
        if p.exists():
            return str(p)
    st.error("No database found. Run ./run.sh first, or make sure app/app.db is in the repository.")
    st.stop()


@st.cache_resource
def connect():
    return sqlite3.connect(db_path(), check_same_thread=False)


@st.cache_data
def run(fund, min_level, borderline_as):
    rows = contributions(connect(), borderline_as=borderline_as, fund=fund, min_level=min_level)
    df = pd.DataFrame(rows)
    df["weight_effect"] = (df.weight_eff_a + df.weight_eff_b) / 2
    df["disclosure_effect"] = (df.disc_eff_a + df.disc_eff_b) / 2
    return summary(rows), df


@st.cache_data
def labels():
    return pd.read_sql(
        "SELECT ticker, period, label, level, note FROM labels WHERE source='reference'", connect()
    )


@st.cache_data
def passages(ticker, period):
    return pd.read_sql(
        "SELECT pid, text FROM passages WHERE ticker=? AND period=? ORDER BY pid",
        connect(),
        params=(ticker, period),
    )


st.set_page_config(page_title="Export-control risk attribution", layout="wide")
st.title("Semiconductor export-control risk attribution")
st.write(
    "Fund weight in holdings with specific 10-K disclosures, split into changes in disclosure labels and portfolio weights."
)

with st.sidebar:
    st.header("Settings")
    fund_label = st.radio("Fund", list(FUNDS))
    strict = st.radio(
        "What counts as exposed?",
        [
            "Strict: impact quantified or affected products named (level 2)",
            "Broad: any specific impact described (level 1+)",
        ],
    )
    min_level = 2 if strict.startswith("Strict") else 1
    borderline_as = 0
    if min_level == 1:
        borderline_as = 1 if st.toggle("Count borderline cases as exposed", value=False) else 0
    st.caption(
        "N-PORT holdings: August 31 for FSELX, September 30 for SOXX. "
        "Both funds use August 31 as the 10-K cutoff for each year."
    )

s, df = run(FUNDS[fund_label], min_level, borderline_as)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Exposure 2022", f"{s['E1']:.1f}%")
c2.metric("Exposure 2023", f"{s['E2']:.1f}%", f"{s['dE']:+.1f}pp")
c3.metric(
    "Disclosures (pp)",
    f"{s['disc_shapley']:+.1f}",
    help="Contribution from changes in 10-K disclosure labels",
)
c4.metric(
    "Weights (pp)",
    f"{s['weight_shapley']:+.1f}",
    help="Contribution from changes in portfolio weights",
)
st.caption(
    f"Exposure = share of fund net assets in holdings flagged as exposed. "
    f"Labeled holdings cover {s['covered_w1']:.0f}% / {s['covered_w2']:.0f}% of the fund at the two dates. "
    f"The two effects are the average of both calculation orders (ordering A: disclosure "
    f"{s['disc_a']:+.1f}pp, weight {s['weight_a']:+.1f}pp; ordering B: {s['disc_b']:+.1f}pp, {s['weight_b']:+.1f}pp)."
)

st.subheader("Which companies drove the change?")
show = df[(df.weight_effect.abs() + df.disclosure_effect.abs()) > 0.01].copy()
if show.empty:
    st.info("No company changed the exposure under these settings.")
else:
    long = show.melt(
        id_vars=["ticker"],
        value_vars=["disclosure_effect", "weight_effect"],
        var_name="effect",
        value_name="pp",
    )
    long["effect"] = long.effect.map(
        {"disclosure_effect": "Disclosure change", "weight_effect": "Weight change"}
    )
    order = (
        show.assign(t=show.weight_effect + show.disclosure_effect)
        .sort_values("t", ascending=False)
        .ticker.tolist()
    )
    chart = (
        alt.Chart(long)
        .mark_bar(cornerRadiusEnd=4)
        .encode(
            y=alt.Y("ticker:N", sort=order, title=None),
            yOffset=alt.YOffset("effect:N"),
            x=alt.X("pp:Q", title="Contribution to change in exposure (pp of fund net assets)"),
            color=alt.Color(
                "effect:N",
                scale=alt.Scale(domain=["Disclosure change", "Weight change"], range=[BLUE, ORANGE]),
                legend=alt.Legend(title=None, orient="top"),
            ),
            tooltip=["ticker", "effect", alt.Tooltip("pp:Q", format="+.2f")],
        )
        .properties(height=max(180, 70 * len(order)))
    )
    st.altair_chart(chart, width="stretch")

table = df.rename(
    columns={
        "w1": "Weight 2022 (%)",
        "w2": "Weight 2023 (%)",
        "s1": "Exposed 2022",
        "s2": "Exposed 2023",
        "disclosure_effect": "Disclosure effect (pp)",
        "weight_effect": "Weight effect (pp)",
    }
)
table = table[
    [
        "ticker",
        "Weight 2022 (%)",
        "Weight 2023 (%)",
        "Exposed 2022",
        "Exposed 2023",
        "Disclosure effect (pp)",
        "Weight effect (pp)",
    ]
].round(2)
with st.expander("All companies (table)"):
    st.dataframe(table, hide_index=True, width="stretch")
    st.download_button("Download CSV", table.to_csv(index=False), "contributions.csv", "text/csv")

st.subheader("Check the evidence")
lab = labels()
e1, e2 = st.columns([1, 1])
ticker = e1.selectbox(
    "Company",
    sorted(lab.ticker.unique()),
    index=sorted(lab.ticker.unique()).index("NVDA") if "NVDA" in set(lab.ticker) else 0,
)
period = e2.radio(
    "10-K cutoff",
    ["t2", "t1"],
    format_func={"t2": "August 2023", "t1": "August 2022"}.__getitem__,
    horizontal=True,
)
filing = (
    connect()
    .execute("SELECT filed, url FROM filings WHERE ticker=? AND period=?", (ticker, period))
    .fetchone()
)
if filing:
    filed, url = filing
    st.markdown(f"[SEC Form 10-K filed {filed}]({url})")
row = lab[(lab.ticker == ticker) & (lab.period == period)]
if not row.empty:
    r = row.iloc[0]
    level_text = {0: "generic", 1: "specific, qualitative", 2: "quantified or products named"}.get(
        int(r.level), ""
    )
    st.markdown(f"**Label:** `{r.label}` · level {int(r.level)} ({level_text})  \n**Why:** {r.note}")
ps = passages(ticker, period)
st.caption(f"{len(ps)} export-control passages found in this 10-K")
for _, p in ps.iterrows():
    with st.expander(f"[{ticker}|{period}|{p.pid}] {p.text[:110]}…"):
        st.write(p.text)

exp = ROOT / "docs/explanation.md"
is_fselx_strict = FUNDS[fund_label] == "Select Semiconductors Portfolio" and min_level == 2
if exp.exists() and is_fselx_strict:
    st.subheader("FSELX example · strict definition")
    text = exp.read_text(encoding="utf-8")
    body = text.split("## Verification", 1)[0].split("\n", 1)[1].strip()
    st.markdown(body)
    if "## Cited filings" in text:
        citations = text.split("## Cited filings", 1)[1].split("## SQL output", 1)[0].strip()
        with st.expander("SEC filings cited in this example"):
            st.markdown(citations)

if is_fselx_strict and GEMINI_API_KEY:
    st.markdown("**Ask about FSELX or a 10-K passage**")
    q = st.text_input("Question", placeholder="Which products did AMD say need an export license?")
    used = st.session_state.setdefault("asked", 0)
    if st.button("Ask", disabled=not q or used >= MAX_QUESTIONS):
        st.session_state.asked += 1
        from src.rag_explain import ask

        with st.spinner("Retrieving passages and asking Gemini…"):
            try:
                res = ask(connect(), q)
            except Exception as e:
                res = None
                st.warning(f"The model is unavailable right now ({type(e).__name__}). Please try later.")
        if res and not res["check"]["ok"]:
            c = res["check"]
            st.error(
                f"Answer withheld: unknown citations {c['unknown_ids']}, unsupported numbers {c['unsupported_numbers']}"
            )
        elif res:
            st.success("Passage ID and percentage checks passed")
            st.markdown(res["answer"])
            with st.expander("Passages the answer was allowed to use"):
                for p in res["passages"]:
                    st.markdown(f"**[{p['id']}]** {p['text'][:600]}…")
    st.caption(f"{MAX_QUESTIONS - st.session_state.asked} questions left in this session (free API quota).")

with st.expander("Method and limitations"):
    st.markdown(
        "- **Data:** SEC N-PORT holdings and 10-K filings for the 28 holdings that file 10-Ks (~85% of the fund), downloaded from EDGAR.\n"
        "- **Labels:** each company-year is judged specific (O), generic (X) or borderline, with a level 0/1/2. "
        "Reference labels come from two blinded Claude runs (Cohen's κ = 0.82).\n"
        "- **Attribution:** change = weight effect + disclosure effect, averaged over both orders.\n"
        "- **Limits:** annual 10-Ks lag events; disclosures are not revenue; SOXX dates are one month later; "
        "not investment advice."
    )
