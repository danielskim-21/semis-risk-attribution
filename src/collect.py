"""Collect 10-K filings from SEC EDGAR (fair-access compliant)."""

import json
import os
import sys
import time

import requests

from src.config import PERIODS, RAW, TICKERS
from src.config import SEC_USER_AGENT as UA

HDR = {"User-Agent": UA, "Accept-Encoding": "gzip, deflate"}
_last = [0.0]


def get(url):
    wait = 0.15 - (time.time() - _last[0])  # <= ~7 req/s, under SEC's 10/s limit
    if wait > 0:
        time.sleep(wait)
    _last[0] = time.time()
    r = requests.get(url, headers=HDR, timeout=30)
    r.raise_for_status()
    return r


def cik_map():
    return {
        v["ticker"]: str(v["cik_str"]).zfill(10)
        for v in get("https://www.sec.gov/files/company_tickers.json").json().values()
    }


def latest_10k(cik, as_of):
    sub = get(f"https://data.sec.gov/submissions/CIK{cik}.json").json()
    rec = sub["filings"]["recent"]
    rows = [
        dict(form=f, date=d, acc=a, doc=p, period=rp)
        for f, d, a, p, rp in zip(
            rec["form"], rec["filingDate"], rec["accessionNumber"], rec["primaryDocument"], rec["reportDate"]
        )
        if f == "10-K" and d <= as_of
    ]
    return max(rows, key=lambda r: r["date"]) if rows else None


if __name__ == "__main__":
    if not UA:
        sys.exit("Set SEC_USER_AGENT in .env (e.g. 'Your Name you@school.edu')")
    os.makedirs(RAW, exist_ok=True)
    cm = cik_map()
    meta = []
    for t in TICKERS:
        for period, d in PERIODS.items():
            f = latest_10k(cm[t], d) if t in cm else None
            if f is None:
                print(t, period, "no 10-K on or before", d, "- skipped")
                continue
            url = (
                f"https://www.sec.gov/Archives/edgar/data/{int(cm[t])}/{f['acc'].replace('-', '')}/{f['doc']}"
            )
            path = os.path.join(RAW, f"{t}_{period}.htm")
            if not os.path.exists(path) or os.path.getsize(path) == 0:
                content = get(url).content  # download before opening, so a failed request leaves no file
                with open(path, "wb") as fh:
                    fh.write(content)
            meta.append(
                dict(
                    ticker=t,
                    period=period,
                    as_of=d,
                    filed=f["date"],
                    fiscal_period=f["period"],
                    url=url,
                    path=path,
                )
            )
            print(t, period, "as of", d, "-> 10-K filed", f["date"])
    with open(os.path.join(RAW, "filings_meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=1)
