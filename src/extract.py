"""Split 10-K HTML into paragraphs and keep export-control related ones."""
import json, re
from bs4 import BeautifulSoup
KEY = re.compile(r"export (control|restriction|license|regulation)|entity list|bureau of industry and security|\bBIS\b|license requirement|Commerce Department|Department of Commerce", re.I)
def paragraphs(path):
    soup = BeautifulSoup(open(path, "rb").read(), "lxml")
    for t in soup(["script", "style"]): t.decompose()
    out = []
    for el in soup.find_all(["p", "div"]):
        if el.find(["p", "div"]): continue
        txt = re.sub(r"\s+", " ", el.get_text(" ")).strip()
        if len(txt) >= 120: out.append(txt)
    return out
if __name__ == "__main__":
    import warnings; from bs4 import XMLParsedAsHTMLWarning; warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)
    meta = json.load(open("data/raw/filings_meta.json")); rows = []
    for m in meta:
        paras = paragraphs(m["path"]); hits = [p for p in paras if KEY.search(p)]
        rows += [dict(ticker=m["ticker"], period=m["period"], pid=i, text=p) for i, p in enumerate(hits)]
        print(f'{m["ticker"]:5} {m["period"]}  paragraphs={len(paras):4}  export-related={len(hits)}')
    json.dump(rows, open("data/raw/passages.json", "w"), indent=1, ensure_ascii=False)
