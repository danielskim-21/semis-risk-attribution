"""Write the contribution table (CSV) and the README chart (PNG)."""

import csv
import sqlite3

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.attribution import contributions, summary
from src.config import DB


def main():
    con = sqlite3.connect(DB)
    rows = contributions(con, borderline_as=0, min_level=2)
    s = summary(rows)
    for r in rows:
        r["weight_eff"] = (r["weight_eff_a"] + r["weight_eff_b"]) / 2
        r["disc_eff"] = (r["disc_eff_a"] + r["disc_eff_b"]) / 2
    with open("data/processed/contributions.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            ["ticker", "w1_pct", "w2_pct", "label_t1", "label_t2", "weight_effect_pp", "disclosure_effect_pp"]
        )
        for r in rows:
            w.writerow(
                [
                    r["ticker"],
                    r["w1"],
                    r["w2"],
                    r["s1"],
                    r["s2"],
                    round(r["weight_eff"], 2),
                    round(r["disc_eff"], 2),
                ]
            )
    show = [r for r in rows if abs(r["weight_eff"]) + abs(r["disc_eff"]) > 0.01]
    show.sort(key=lambda r: r["weight_eff"] + r["disc_eff"])
    BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
    fig, ax = plt.subplots(figsize=(8, 3.8), dpi=150)
    y = range(len(show))
    h = 0.36
    b1 = ax.barh(
        [i + h / 2 + 0.02 for i in y],
        [r["disc_eff"] for r in show],
        height=h,
        color=BLUE,
        label="Disclosure change effect",
    )
    b2 = ax.barh(
        [i - h / 2 - 0.02 for i in y],
        [r["weight_eff"] for r in show],
        height=h,
        color=ORANGE,
        label="Weight change effect",
    )
    for bars in (b1, b2):
        for b in bars:
            v = b.get_width()
            if abs(v) >= 0.05:
                ax.text(
                    v + (0.3 if v >= 0 else -0.3),
                    b.get_y() + b.get_height() / 2,
                    f"{v:+.1f}",
                    va="center",
                    ha="left" if v >= 0 else "right",
                    fontsize=8,
                    color=INK,
                )
    ax.set_yticks(list(y), [r["ticker"] for r in show], color=INK)
    ax.axvline(0, color=MUTED, lw=0.8)
    ax.grid(axis="x", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.tick_params(colors=MUTED, length=0)
    ax.set_xlabel(
        "Contribution to change in exposure (percentage points of fund net assets)", color=MUTED, fontsize=8
    )
    ax.set_title(
        f"FSELX attribution by holding, Aug 2022 to Aug 2023 (strict definition: {s['E1']:.1f}% to {s['E2']:.1f}%)",
        fontsize=9,
        color=INK,
        loc="left",
    )
    ax.legend(frameon=False, fontsize=8, loc="lower right", labelcolor=INK)
    xmax = max(abs(r["disc_eff"]) for r in show) + 4
    ax.set_xlim(-4, xmax)
    fig.tight_layout()
    fig.savefig("docs/images/attribution.png")
    print(s)


if __name__ == "__main__":
    main()
