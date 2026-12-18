"""Collect fund holdings from SEC Form N-PORT (public quarter-end reports)."""
import os, time, json, requests
import xml.etree.ElementTree as ET
from src.config import SEC_USER_AGENT as UA, FUND, BENCHMARK, RAW
H = {"User-Agent": UA, "Accept-Encoding": "gzip, deflate"}
def get(url):
    time.sleep(0.15); r = requests.get(url, headers=H, timeout=60); r.raise_for_status(); return r
def holdings(index_url):
    base = index_url.rsplit("/", 1)[0]
    xml = get(base + "/primary_doc.xml").content
    root = ET.fromstring(xml); ns = {"n": root.tag.split("}")[0].strip("{")}
    period = root.find(".//n:repPdDate", ns).text
    series = root.find(".//n:seriesName", ns).text if root.find(".//n:seriesName", ns) is not None else ""
    rows = []
    for s in root.findall(".//n:invstOrSec", ns):
        g = lambda tag: (s.find(f"n:{tag}", ns).text if s.find(f"n:{tag}", ns) is not None else None)
        rows.append(dict(name=g("name"), title=g("title"), cusip=g("cusip"), value_usd=float(g("valUSD") or 0), pct=float(g("pctVal") or 0)))
    return dict(series=series, period=period, holdings=rows)
if __name__ == "__main__":
    for spec, fname in ((FUND, "fund_holdings.json"), (BENCHMARK, "benchmark_holdings.json")):
        out = {}
        for period, url in spec["nport_index"].items():
            h = holdings(url); h["filing_index"] = url; out[period] = h
            print(period, h["series"], h["period"], len(h["holdings"]), "positions")
        json.dump(out, open(os.path.join(RAW, fname), "w"), indent=1)
