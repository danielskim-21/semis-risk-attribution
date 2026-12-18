"""PyTorch passage classifier: specific vs generic export-control disclosure.

Training labels, in order of preference:
  1. Gemini passage labels, once they cover at least 90% of passages (after `python -m src.classify_llm`): the small model learns to
     reproduce the LLM's judgment at a fraction of the cost (distillation).
  2. Otherwise, weak labels from the reference annotation: passages in company-years labeled
     X are "generic"; the evidence passage the annotators cited for each O company-year is "specific".

Evaluation is leave-companies-out (GroupKFold by ticker), so the model is always tested on
companies it never saw. TF-IDF is fit inside each training fold to avoid leakage.
Runs on CPU in seconds; no model download needed.
"""
import csv, json, random, sqlite3
import numpy as np, torch
from torch import nn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import GroupKFold
from src.config import DB, GEMINI_MODEL
from src.baseline import KEY

SEED = 0


def weak_labels(con):
    lab = {(t, p): l for t, p, l in con.execute("SELECT ticker, period, label FROM labels WHERE source='reference'")}
    ev = set()
    for path in ("data/manual/labels_A.csv", "data/manual/labels_B.csv"):
        for r in csv.DictReader(open(path)):
            if r["label"] == "O" and r.get("evidence_pid", "").strip().isdigit():
                ev.add((r["ticker"], r["period"], int(r["evidence_pid"])))
    data = []
    for t, p, pid, text in con.execute("SELECT ticker, period, pid, text FROM passages"):
        if lab.get((t, p)) == "X": data.append((t, text, 0))
        elif (t, p, pid) in ev: data.append((t, text, 1))
    return data, "weak labels from reference annotation"


def llm_labels(con):
    try:
        rows = con.execute("""SELECT p.ticker, p.text, l.label FROM passages p JOIN llm_passage_labels l
                              ON p.ticker=l.ticker AND p.period=l.period AND p.pid=l.pid
                              WHERE l.model=? AND l.label IN ('specific','generic')""", (GEMINI_MODEL,)).fetchall()
    except sqlite3.OperationalError:
        return [], ""
    return [(t, x, int(l == "specific")) for t, x, l in rows], f"Gemini passage labels ({GEMINI_MODEL})"


class MLP(nn.Module):
    def __init__(self, d):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(d, 64), nn.ReLU(), nn.Dropout(0.3), nn.Linear(64, 1))
    def forward(self, x):
        return self.net(x).squeeze(-1)


def train(X, y, epochs=150, lr=1e-2):
    torch.manual_seed(SEED)
    model = MLP(X.shape[1]); opt = torch.optim.Adam(model.parameters(), lr=lr, weight_decay=1e-3)
    pos = y.sum().clamp(min=1); neg = (len(y) - y.sum()).clamp(min=1)
    loss_fn = nn.BCEWithLogitsLoss(pos_weight=neg / pos)          # classes are imbalanced
    model.train()
    for _ in range(epochs):
        opt.zero_grad(); loss = loss_fn(model(X), y); loss.backward(); opt.step()
    model.eval(); return model


def f1(y, p):
    tp = sum(a == 1 and b == 1 for a, b in zip(y, p)); fp = sum(a == 0 and b == 1 for a, b in zip(y, p))
    fn = sum(a == 1 and b == 0 for a, b in zip(y, p))
    return 2 * tp / (2 * tp + fp + fn) if tp else 0.0


def bootstrap_ci(y, p, metric, n=2000):
    rnd = random.Random(SEED); idx = list(range(len(y))); vals = []
    for _ in range(n):
        s = [rnd.choice(idx) for _ in idx]; vals.append(metric([y[i] for i in s], [p[i] for i in s]))
    vals.sort(); return vals[int(0.025 * n)], vals[int(0.975 * n) - 1]


def main():
    random.seed(SEED); np.random.seed(SEED); torch.manual_seed(SEED)
    con = sqlite3.connect(DB)
    data, source = llm_labels(con)
    total = con.execute("SELECT COUNT(*) FROM passages").fetchone()[0]
    try:
        labeled = con.execute("SELECT COUNT(*) FROM llm_passage_labels WHERE model=?", (GEMINI_MODEL,)).fetchone()[0]
    except sqlite3.OperationalError:
        labeled = 0
    if labeled < 0.9 * total:   # partial Gemini runs (quota stopped early) would bias the sample toward a few companies
        if labeled:
            print(f"Gemini labels cover {labeled}/{total} passages; using weak labels until the run is complete")
        data, source = weak_labels(con)
    tickers = [d[0] for d in data]; texts = [d[1] for d in data]; y_all = [d[2] for d in data]
    preds = [None] * len(data)
    for tr, te in GroupKFold(n_splits=5).split(texts, y_all, groups=tickers):
        vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=2, max_features=5000)
        Xtr = torch.tensor(vec.fit_transform([texts[i] for i in tr]).toarray(), dtype=torch.float32)
        Xte = torch.tensor(vec.transform([texts[i] for i in te]).toarray(), dtype=torch.float32)
        model = train(Xtr, torch.tensor([y_all[i] for i in tr], dtype=torch.float32))
        with torch.no_grad():
            out = (torch.sigmoid(model(Xte)) > 0.5).int().tolist()
        for i, o in zip(te, out): preds[i] = o
    kw = [int(bool(KEY.search(t))) for t in texts]
    acc = lambda y, p: sum(a == b for a, b in zip(y, p)) / len(y)
    res = dict(label_source=source, n_passages=len(data), n_specific=sum(y_all), n_companies=len(set(tickers)),
               pytorch=dict(accuracy=acc(y_all, preds), f1=f1(y_all, preds), f1_ci95=bootstrap_ci(y_all, preds, f1)),
               keyword=dict(accuracy=acc(y_all, kw), f1=f1(y_all, kw), f1_ci95=bootstrap_ci(y_all, kw, f1)))
    json.dump(res, open("data/processed/pytorch_metrics.json", "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
