"""Experiment 1 – So sánh 5 thuật toán tìm đường (Base, B5).

Cùng bản đồ cho cả 5 thuật toán; lưới 10×10, 20×20, 50×50; chi phí đều và không đều;
mật độ vật cản 10/20/30%; có ca không tới được. Đo: tìm được không, số bước, chi phí,
node mở rộng, thời gian (ms, không tính thời gian vẽ). Seed cố định → tái lập được.

Chạy: python experiments/exp1_search.py
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from common import PALETTE, RESULTS, random_grid, save, style_axes, walled_grid  # noqa: E402
from warehouse.search import ALGORITHMS, search  # noqa: E402

SIZES = [10, 20, 50]
DENSITIES = [0.1, 0.2, 0.3]
SEEDS = range(5)


def run() -> pd.DataFrame:
    rows = []
    for n in SIZES:
        for weighted in (False, True):
            for dens in DENSITIES:
                for seed in SEEDS:
                    g = random_grid(n, dens, weighted, seed=1000 * n + 100 * int(weighted) + int(dens * 10) * 10 + seed)
                    for algo in ALGORITHMS:
                        r = search(g, (0, 0), (n - 1, n - 1), algo)
                        rows.append({"size": n, "weighted": weighted, "density": dens, "seed": seed,
                                     "case": "random", **r.as_row()})
        for seed in SEEDS:  # ca không tới được
            g = walled_grid(n, seed)
            for algo in ALGORITHMS:
                r = search(g, (0, 0), (n - 1, n - 1), algo)
                rows.append({"size": n, "weighted": True, "density": 0.15, "seed": seed, "case": "unreachable",
                             **r.as_row()})
    return pd.DataFrame(rows)


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    reach = df[df.case == "random"]
    # chỉ so chi phí trên các bản đồ mà UCS tìm được đường
    ok = reach.groupby(["size", "weighted", "density", "seed"]).filter(lambda g: g.found.all())
    s = ok.groupby(["size", "weighted", "algorithm"]).agg(
        found_rate=("found", "mean"), steps=("steps", "mean"), cost=("cost", "mean"),
        expanded=("expanded", "mean"), runtime_ms=("runtime_ms", "mean")).round(3).reset_index()
    return s


def check_optimality(df: pd.DataFrame) -> int:
    """UCS và A* phải cho cùng chi phí trên mọi bản đồ (kể cả cùng báo 'no path')."""
    sub = df[df.algorithm.isin(["UCS", "A*"])]
    total = bad = 0
    for _, g in sub.groupby(["size", "weighted", "density", "seed", "case"]):
        c = dict(zip(g.algorithm, g.cost))
        total += 1
        if not (pd.isna(c["UCS"]) and pd.isna(c["A*"])) and c["UCS"] != c["A*"]:
            bad += 1
    print(f"Kiểm tra UCS = A*: {total - bad}/{total} bản đồ khớp")
    return bad


def plot(summary: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, metric, title in ((axes[0], "expanded", "Node mở rộng (TB)"), (axes[1], "cost", "Chi phí đường (TB, phút)")):
        sub = summary[summary.weighted]
        algos = list(dict.fromkeys(sub.algorithm))
        width = 0.15
        for i, a in enumerate(algos):
            d = sub[sub.algorithm == a]
            ax.bar([x + i * width for x in range(len(d))], d[metric], width, label=a, color=PALETTE[i])
        ax.set_xticks([x + 2 * width for x in range(len(SIZES))], [f"{n}×{n}" for n in SIZES])
        ax.set_title(title + " · chi phí không đều", loc="left", fontsize=11)
        if metric == "expanded":
            ax.set_yscale("log")
        style_axes(ax)
    axes[0].legend(frameon=False, fontsize=9)
    fig.tight_layout()
    out = RESULTS / "exp1_search.png"
    fig.savefig(out, dpi=150)
    print(f"→ {out.relative_to(RESULTS.parent)}")


if __name__ == "__main__":
    df = run()
    save(df, "exp1_search_raw")
    summary = summarize(df)
    save(summary, "exp1_search_summary")
    print(summary.to_string(index=False))
    unreach = df[df.case == "unreachable"].groupby("algorithm").found.sum()
    print("Ca không tới được – số lần (sai) báo tìm thấy:", unreach.to_dict())
    check_optimality(df)
    plot(summary)
