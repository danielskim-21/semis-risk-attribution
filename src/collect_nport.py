"""Collect fund holdings from SEC Form N-PORT (public quarter-end reports)."""

import json
import os
import time
import xml.etree.ElementTree as ET

import requests

from src.config import BENCHMARK, FUND, RAW
from src.config import SEC_USER_AGENT as UA

H = {"User-Agent": UA, "Accept-Encoding": "gzip, deflate"}


def get(url):
    time.sleep(0.15)
    r = requests.get(url, headers=H, timeout=60)
    r.raise_for_status()
    return r


def child_text(el, tag, ns):
    node = el.find(f"n:{tag}", ns)
    return node.text if node is not None else None


def holdings(index_url):
    base = index_url.rsplit("/", 1)[0]
    xml = get(base + "/primary_doc.xml").content
    root = ET.fromstring(xml)
    ns = {"n": root.tag.split("}")[0].strip("{")}
    period = root.find(".//n:repPdDate", ns).text
    series = root.find(".//n:seriesName", ns).text if root.find(".//n:seriesName", ns) is not None else ""
    rows = []
    for s in root.findall(".//n:invstOrSec", ns):
        rows.append(
            dict(
                name=child_text(s, "name", ns),
                title=child_text(s, "title", ns),
                cusip=child_text(s, "cusip", ns),
                value_usd=float(child_text(s, "valUSD", ns) or 0),
                pct=float(child_text(s, "pctVal", ns) or 0),
            )
        )
    return dict(series=series, period=period, holdings=rows)


if __name__ == "__main__":
    for spec, fname in ((FUND, "fund_holdings.json"), (BENCHMARK, "benchmark_holdings.json")):
        out = {}
        for period, url in spec["nport_index"].items():
            h = holdings(url)
            h["filing_index"] = url
            out[period] = h
            print(period, h["series"], h["period"], len(h["holdings"]), "positions")
        with open(os.path.join(RAW, fname), "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1)
