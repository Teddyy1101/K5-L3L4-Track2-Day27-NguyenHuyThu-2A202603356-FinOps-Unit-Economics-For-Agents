"""Vẽ đường Pareto từ pareto.csv (tuỳ chọn của bài 3).

    python ex03_cascade_pareto/cascade.py        # sinh pareto.csv
    python ex03_cascade_pareto/plot_pareto.py    # sinh pareto.png

Cần matplotlib (không nằm trong requirements bắt buộc).
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from _loader import load_impl

TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
SERIES_1, SERIES_2 = "#257de0", "#f47230"  # cascade, baseline Sonnet
GATE = 0.90


def main(csv_path="pareto.csv", out_path="pareto.png"):
    with open(csv_path, encoding="utf-8") as f:
        rows = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(f)]
    rows.sort(key=lambda r: r["threshold"])

    cascade = load_impl("ex03_cascade_pareto", "cascade")
    base = cascade.large_only(cascade.generate_eval_dataset())
    chosen = cascade.choose_threshold(rows, GATE)

    x = [r["cost_per_resolved"] * 1000 for r in rows]  # USD per 1,000 resolved tickets
    y = [r["resolution_rate"] * 100 for r in rows]

    fig, ax = plt.subplots(figsize=(8, 5), dpi=150)
    ax.plot(x, y, color=SERIES_1, linewidth=2, marker="o", markersize=7,
            markeredgecolor="white", markeredgewidth=2, label="Cascade Haiku → Sonnet (quét ngưỡng)", zorder=3)
    ax.plot([base["cost_per_resolved"] * 1000], [base["resolution_rate"] * 100], linestyle="none",
            marker="D", markersize=8, color=SERIES_2, markeredgecolor="white", markeredgewidth=2,
            label="Baseline 100% Sonnet", zorder=4)
    ax.axhline(GATE * 100, color=TEXT2, linewidth=1, linestyle="--", zorder=1)
    ax.text(max(x), GATE * 100 + 0.4, "eval gate 90%", color=TEXT2,
            ha="right", va="bottom", fontsize=9)

    # Nhãn chọn lọc: ngưỡng 0.0–0.3 trùng nhau, chỉ ghi một lần.
    labelled = set()
    for r, xi, yi in zip(rows, x, y):
        key = (round(xi, 5), round(yi, 3))
        if key in labelled or r["threshold"] == chosen["threshold"]:
            continue
        labelled.add(key)
        th = "0.0–0.3" if r["threshold"] == 0.0 else f"{r['threshold']:.1f}"
        ax.annotate(f"th {th}", (xi, yi), textcoords="offset points", xytext=(8, -12),
                    fontsize=8, color=TEXT2)
    ax.annotate(f"Chọn: th {chosen['threshold']:.1f}\n${chosen['cost_per_resolved'] * 1000:.2f}/1k resolved, "
                f"{chosen['resolution_rate']:.1%}",
                (chosen["cost_per_resolved"] * 1000, chosen["resolution_rate"] * 100),
                textcoords="offset points", xytext=(30, -45), fontsize=9, color=TEXT,
                arrowprops={"arrowstyle": "-", "color": TEXT2, "linewidth": 1})

    ax.set_xlabel("Cost per resolved ticket (USD / 1,000 ticket resolved)", color=TEXT)
    ax.set_ylabel("Resolution rate (%)", color=TEXT)
    ax.set_title("Router Pareto: cost vs resolution (1,000 ticket eval, human_cost = $0)",
                 color=TEXT, fontsize=11, loc="left")
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=TEXT2)
    ax.legend(frameon=False, loc="lower right", labelcolor=TEXT)
    fig.tight_layout()
    fig.savefig(out_path)
    print(f"Đã ghi {out_path}")


if __name__ == "__main__":
    main(*sys.argv[1:])
