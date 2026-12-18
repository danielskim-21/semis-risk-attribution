"""TF-IDF + PyTorch MLP classifier for specific vs generic passages.

Labels: Gemini passage labels when they cover >= 90% of passages, otherwise weak labels
from the reference annotation. Evaluated with GroupKFold by ticker.
"""

import csv
import json
import random
import sqlite3

import numpy as np
import torch
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import GroupKFold
from torch import nn

from src.baseline import KEY
from src.config import DB, GEMINI_MODEL

SEED = 0
N_SEEDS = 10


def weak_labels(con):
    lab = {
        (t, p): label
        for t, p, label in con.execute("SELECT ticker, period, label FROM labels WHERE source='reference'")
    }
    ev = set()
    for path in ("data/manual/labels_A.csv", "data/manual/labels_B.csv"):
        with open(path, encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        for r in rows:
            if r["label"] == "O" and r.get("evidence_pid", "").strip().isdigit():
                ev.add((r["ticker"], r["period"], int(r["evidence_pid"])))
    data = []
    for t, p, pid, text in con.execute("SELECT ticker, period, pid, text FROM passages"):
        if lab.get((t, p)) == "X":
            data.append((t, text, 0))
        elif (t, p, pid) in ev:
            data.append((t, text, 1))
    return data, "weak labels from reference annotation"


def llm_labels(con):
    try:
        rows = con.execute(
            """SELECT p.ticker, p.text, l.label FROM passages p JOIN llm_passage_labels l
                              ON p.ticker=l.ticker AND p.period=l.period AND p.pid=l.pid
                              WHERE l.model=? AND l.label IN ('specific','generic')""",
            (GEMINI_MODEL,),
        ).fetchall()
    except sqlite3.OperationalError:
        return [], ""
    return [
        (t, x, int(label == "specific")) for t, x, label in rows
    ], f"Gemini passage labels ({GEMINI_MODEL})"


class MLP(nn.Module):
    def __init__(self, d):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(d, 64), nn.ReLU(), nn.Dropout(0.3), nn.Linear(64, 1))

    def forward(self, x):
        return self.net(x).squeeze(-1)


def train(X, y, seed=SEED, epochs=150, lr=1e-2):
    torch.manual_seed(seed)
    model = MLP(X.shape[1])
    opt = torch.optim.Adam(model.parameters(), lr=lr, weight_decay=1e-3)
    pos = y.sum().clamp(min=1)
    neg = (len(y) - y.sum()).clamp(min=1)
    loss_fn = nn.BCEWithLogitsLoss(pos_weight=neg / pos)  # classes are imbalanced
    model.train()
    for _ in range(epochs):
        opt.zero_grad()
        loss = loss_fn(model(X), y)
        loss.backward()
        opt.step()
    model.eval()
    return model


def f1(y, p):
    tp = sum(a == 1 and b == 1 for a, b in zip(y, p))
    fp = sum(a == 0 and b == 1 for a, b in zip(y, p))
    fn = sum(a == 1 and b == 0 for a, b in zip(y, p))
    return 2 * tp / (2 * tp + fp + fn) if tp else 0.0


def accuracy(y, p):
    return sum(a == b for a, b in zip(y, p)) / len(y)


def bootstrap_ci(y, p, metric, groups, n=2000):
    """Cluster bootstrap: resample companies, not passages, because passages of one company are correlated."""
    rnd = random.Random(SEED)
    by = {}
    for i, g in enumerate(groups):
        by.setdefault(g, []).append(i)
    keys = list(by)
    vals = []
    for _ in range(n):
        s = [i for g in (rnd.choice(keys) for _ in keys) for i in by[g]]
        vals.append(metric([y[i] for i in s], [p[i] for i in s]))
    vals.sort()
    return vals[int(0.025 * n)], vals[int(0.975 * n) - 1]


def cross_val_predict(texts, y, groups, seed):
    preds = [None] * len(y)
    for tr, te in GroupKFold(n_splits=5).split(texts, y, groups=groups):
        vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=2, max_features=5000)
        Xtr = torch.tensor(vec.fit_transform([texts[i] for i in tr]).toarray(), dtype=torch.float32)
        Xte = torch.tensor(vec.transform([texts[i] for i in te]).toarray(), dtype=torch.float32)
        model = train(Xtr, torch.tensor([y[i] for i in tr], dtype=torch.float32), seed)
        with torch.no_grad():
            out = (torch.sigmoid(model(Xte)) > 0.5).int().tolist()
        for i, o in zip(te, out):
            preds[i] = o
    return preds


def main():
    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    con = sqlite3.connect(DB)
    data, source = llm_labels(con)
    total = con.execute("SELECT COUNT(*) FROM passages").fetchone()[0]
    try:
        labeled = con.execute(
            "SELECT COUNT(*) FROM llm_passage_labels WHERE model=?", (GEMINI_MODEL,)
        ).fetchone()[0]
    except sqlite3.OperationalError:
        labeled = 0
    # a partial Gemini run covers only a few companies, so fall back to weak labels
    if labeled < 0.9 * total:
        if labeled:
            print(
                f"Gemini labels cover {labeled}/{total} passages; using weak labels until the run is complete"
            )
        data, source = weak_labels(con)
    tickers = [d[0] for d in data]
    texts = [d[1] for d in data]
    y_all = [d[2] for d in data]
    # the sample is small, so report the spread over seeds rather than one run
    runs = [cross_val_predict(texts, y_all, tickers, seed) for seed in range(N_SEEDS)]
    f1s = [f1(y_all, p) for p in runs]
    preds = runs[0]
    kw = [int(bool(KEY.search(t))) for t in texts]
    res = dict(
        label_source=source,
        n_passages=len(data),
        n_specific=sum(y_all),
        n_companies=len(set(tickers)),
        pytorch=dict(
            accuracy=sum(accuracy(y_all, p) for p in runs) / N_SEEDS,
            f1=sum(f1s) / N_SEEDS,
            f1_seed_range=[min(f1s), max(f1s)],
            f1_ci95=bootstrap_ci(y_all, preds, f1, tickers),
            n_seeds=N_SEEDS,
        ),
        keyword=dict(
            accuracy=accuracy(y_all, kw), f1=f1(y_all, kw), f1_ci95=bootstrap_ci(y_all, kw, f1, tickers)
        ),
    )
    with open("data/processed/pytorch_metrics.json", "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
