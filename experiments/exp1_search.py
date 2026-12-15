"""Experiment 1 — So sánh 5 thuật toán tìm đường trên lưới Base (đặc tả §14.4, §16.2; §8).

Chạy toàn bộ 5 thuật toán (BFS, DFS, UCS, Greedy, A*) trên cùng bản đồ, cặp (start, goal)
và chi phí. Bao gồm lưới 10×10, 20×20, 50×50, chi phí đều và không đều, mật độ vật cản
0.1/0.2/0.3 (30 seed mỗi điểm dữ liệu) cùng các ca không tới được (walled_case).

Chạy dòng lệnh:
    uv run python -m experiments.exp1_search [--quick] [--seed 0]
"""

from __future__ import annotations

import time
from collections.abc import Sequence

import pandas as pd
from matplotlib.figure import Figure

from experiments.common import (
    PALETTE,
    new_figure,
    ordered,
    parse_args,
    save_fig,
    style_axes,
    write_csv,
)
from warehouse.generator import search_case, walled_case
from warehouse.grid import Grid
from warehouse.instance_io import DEFAULT_COST, DEFAULT_TERRAIN
from warehouse.search import search

NAME = "exp1_search"
EXTRA_COLUMNS: tuple[str, ...] = ("density", "weighted", "case")
CHART_NAMES: tuple[str, ...] = ("expanded", "cost_ratio", "time")

ALGO_ORDER: tuple[str, ...] = ("bfs", "dfs", "ucs", "greedy", "astar")
ALGO_LABELS: dict[str, str] = {
    "bfs": "BFS",
    "dfs": "DFS",
    "ucs": "UCS",
    "greedy": "Greedy",
    "astar": "A*",
}
ALGO_COLORS: dict[str, str] = {algo: PALETTE[idx] for idx, algo in enumerate(ALGO_ORDER)}
ALGO_STYLES: dict[str, tuple[str, str]] = {
    "bfs": ("-", "o"),
    "dfs": ("-", "s"),
    "ucs": ("--", "^"),
    "greedy": ("-", "D"),
    "astar": ("-", "v"),
}

_FULL_SIZES: tuple[int, ...] = (10, 20, 50)
_FULL_DENSITIES: tuple[float, ...] = (0.1, 0.2, 0.3)
_FULL_SEEDS = 30
_FULL_WALLED = 30

_QUICK_SIZES: tuple[int, ...] = (10, 20)
_QUICK_DENSITIES: tuple[float, ...] = (0.2,)
_QUICK_SEEDS = 3
_QUICK_WALLED = 2
_WALLED_DENSITY = 0.2


def _random_seed(base_seed: int, size: int, weighted: bool, density: float, idx: int) -> int:
    """Tính seed tất định, không va chạm cho một ca ngẫu nhiên của Exp 1."""
    return (
        base_seed * 1_000_000
        + size * 10_000
        + int(weighted) * 1_000
        + round(density * 10) * 100
        + idx
    )


def _walled_seed(base_seed: int, size: int, idx: int) -> int:
    """Tính seed tất định, không va chạm cho một ca không tới được (walled_case) của Exp 1."""
    return base_seed * 1_000_000 + size * 10_000 + 5_000 + idx


def run(quick: bool = False, seed: int = 0) -> pd.DataFrame:
    """Chạy Experiment 1 cho cả 5 thuật toán tìm đường và trả về DataFrame kết quả (§16.2, §8).

    Thời gian ``time_ms`` do ``warehouse.search.search`` đo bằng ``time.perf_counter()`` chỉ
    bao quanh bản thân thuật toán, không tính thời gian sinh lưới hay vẽ hình.
    """
    sizes = _QUICK_SIZES if quick else _FULL_SIZES
    densities = _QUICK_DENSITIES if quick else _FULL_DENSITIES
    n_seeds = _QUICK_SEEDS if quick else _FULL_SEEDS
    n_walled = _QUICK_WALLED if quick else _FULL_WALLED

    rows: list[dict[str, object]] = []

    for size in sizes:
        for weighted in (False, True):
            for density in densities:
                for idx in range(n_seeds):
                    case_seed = _random_seed(seed, size, weighted, density, idx)
                    grid_rows, start, goal = search_case(case_seed, size, density, weighted)
                    grid = Grid(grid_rows, DEFAULT_TERRAIN, DEFAULT_COST)
                    instance_id = (
                        f"exp1-rand-n{size}-w{int(weighted)}-d{round(density * 10)}-s{case_seed}"
                    )
                    for algo in ALGO_ORDER:
                        res = search(grid, start, goal, algo)
                        rows.append(
                            {
                                "exp": "exp1",
                                "instance_id": instance_id,
                                "seed": case_seed,
                                "size": size,
                                "algo_or_method": algo,
                                "status": "found" if res.found else "no_path",
                                "moves": res.moves,
                                "cost": res.cost,
                                "expanded": res.expanded,
                                "time_ms": res.time_ms,
                                "density": density,
                                "weighted": weighted,
                                "case": "random",
                            }
                        )

        for idx in range(n_walled):
            case_seed = _walled_seed(seed, size, idx)
            grid_rows, start, goal = walled_case(case_seed, size)
            grid = Grid(grid_rows, DEFAULT_TERRAIN, DEFAULT_COST)
            instance_id = f"exp1-wall-n{size}-s{case_seed}"
            for algo in ALGO_ORDER:
                res = search(grid, start, goal, algo)
                rows.append(
                    {
                        "exp": "exp1",
                        "instance_id": instance_id,
                        "seed": case_seed,
                        "size": size,
                        "algo_or_method": algo,
                        "status": "found" if res.found else "no_path",
                        "moves": res.moves,
                        "cost": res.cost,
                        "expanded": res.expanded,
                        "time_ms": res.time_ms,
                        "density": _WALLED_DENSITY,
                        "weighted": True,
                        "case": "unreachable",
                    }
                )

    return ordered(pd.DataFrame(rows), EXTRA_COLUMNS)


def ucs_astar_mismatches(df: pd.DataFrame) -> int:
    """Đếm số bản đồ mà UCS và A* khác kết luận hoặc khác chi phí tối ưu (phải bằng 0, §16.2)."""
    sub = df[df["algo_or_method"].isin(["ucs", "astar"])]
    mismatches = 0
    for _, grp in sub.groupby("instance_id", sort=True):
        by_algo = grp.set_index("algo_or_method")
        if "ucs" not in by_algo.index or "astar" not in by_algo.index:
            mismatches += 1
            continue
        ucs_row = by_algo.loc["ucs"]
        astar_row = by_algo.loc["astar"]
        if ucs_row["status"] != astar_row["status"]:
            mismatches += 1
            continue
        if ucs_row["status"] == "found" and ucs_row["cost"] != astar_row["cost"]:
            mismatches += 1
    return mismatches


def unreachable_detection_rate(df: pd.DataFrame) -> float:
    """Tính tỷ lệ nhận diện đúng 'no_path' trên các ca không tới được (walled_case, §16.2)."""
    unreach = df[df["case"] == "unreachable"]
    if unreach.empty:
        return 1.0
    return float((unreach["status"] == "no_path").mean())


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    """Tổng hợp Exp 1 theo ``(size, weighted, algo_or_method)`` trên bản đồ 5 thuật toán tìm thấy.

    Gắn thêm hai đại lượng vô hướng ``ucs_astar_mismatches`` và ``unreachable_detection_rate``
    vào ``summary.attrs`` (đặc tả §16.2, ARCHITECTURE §8).
    """
    random_df = df[df["case"] == "random"].copy()

    # Tỷ lệ tìm thấy trên toàn bộ các ca ngẫu nhiên.
    found_rates = (
        random_df.assign(_found=random_df["status"] == "found")
        .groupby(["size", "weighted", "algo_or_method"], sort=False)["_found"]
        .mean()
        .rename("found_rate")
        .reset_index()
    )

    # Chỉ so sánh số bước, chi phí, tỷ số chi phí vs UCS, số node mở rộng và thời gian trên
    # các bản đồ mà cả 5 thuật toán đều tìm thấy đường.
    all_found_ids = random_df.groupby("instance_id")["status"].transform(
        lambda s: (s == "found").all()
    )
    solved_df = random_df[all_found_ids].copy()

    ucs_costs = (
        solved_df[solved_df["algo_or_method"] == "ucs"]
        .set_index("instance_id")["cost"]
        .astype(float)
    )
    solved_df["moves"] = solved_df["moves"].astype(float)
    solved_df["cost"] = solved_df["cost"].astype(float)
    solved_df["expanded"] = solved_df["expanded"].astype(float)
    solved_df["time_ms"] = solved_df["time_ms"].astype(float)
    ucs_mapped = solved_df["instance_id"].map(ucs_costs)
    solved_df["cost_ratio_vs_ucs"] = solved_df["cost"] / ucs_mapped.where(ucs_mapped > 0, 1.0)

    agg = (
        solved_df.groupby(["size", "weighted", "algo_or_method"], sort=False)
        .agg(
            n_maps=("instance_id", "nunique"),
            mean_moves=("moves", "mean"),
            mean_cost=("cost", "mean"),
            mean_cost_ratio_vs_ucs=("cost_ratio_vs_ucs", "mean"),
            mean_expanded=("expanded", "mean"),
            mean_time_ms=("time_ms", "mean"),
        )
        .reset_index()
    )

    summary = found_rates.merge(agg, on=["size", "weighted", "algo_or_method"], how="left")
    algo_rank = {algo: idx for idx, algo in enumerate(ALGO_ORDER)}
    summary["_algo_rank"] = summary["algo_or_method"].map(algo_rank).fillna(len(ALGO_ORDER))
    summary = (
        summary.sort_values(["size", "weighted", "_algo_rank"], kind="mergesort")
        .drop(columns=["_algo_rank"])
        .reset_index(drop=True)
    )

    # Đưa n_maps ra ngay trước found_rate cho dễ đọc
    col_order = [
        "size",
        "weighted",
        "algo_or_method",
        "n_maps",
        "found_rate",
        "mean_moves",
        "mean_cost",
        "mean_cost_ratio_vs_ucs",
        "mean_expanded",
        "mean_time_ms",
    ]
    summary = summary[col_order]
    summary["found_rate"] = summary["found_rate"].round(4)
    summary["mean_moves"] = summary["mean_moves"].round(3)
    summary["mean_cost"] = summary["mean_cost"].round(3)
    summary["mean_cost_ratio_vs_ucs"] = summary["mean_cost_ratio_vs_ucs"].round(4)
    summary["mean_expanded"] = summary["mean_expanded"].round(2)
    summary["mean_time_ms"] = summary["mean_time_ms"].round(4)

    summary.attrs["ucs_astar_mismatches"] = ucs_astar_mismatches(df)
    summary.attrs["unreachable_detection_rate"] = unreachable_detection_rate(df)
    return summary


def plot(df: pd.DataFrame) -> list[Figure]:
    """Vẽ 3 biểu đồ Exp 1: node mở rộng (log), tỷ số chi phí vs UCS, thời gian chạy (§16.2, §8)."""
    summary = summarize(df)
    sizes = sorted(int(s) for s in summary["size"].unique())
    x_positions = list(range(len(sizes)))
    x_labels = [f"{s}×{s}" for s in sizes]

    # 1. Số node mở rộng trung bình theo kích thước lưới (thang log)
    fig_exp, axes_exp = new_figure(1, 2, figsize=(11.2, 4.4))
    for ax, is_weighted, subtitle in zip(
        axes_exp,
        (False, True),
        ("Chi phí đều (uniform)", "Chi phí không đều (weighted)"),
        strict=True,
    ):
        sub = summary[summary["weighted"] == is_weighted]
        for algo in ALGO_ORDER:
            d = sub[sub["algo_or_method"] == algo].set_index("size")
            ys = [float(d.loc[s, "mean_expanded"]) for s in sizes if s in d.index]
            xs = [i for i, s in enumerate(sizes) if s in d.index]
            if xs:
                linestyle, marker = ALGO_STYLES[algo]
                ax.plot(
                    xs,
                    ys,
                    linestyle=linestyle,
                    marker=marker,
                    linewidth=2.0,
                    markersize=6,
                    color=ALGO_COLORS[algo],
                    label=ALGO_LABELS[algo],
                )
        ax.set_yscale("log")
        ax.set_xticks(x_positions, x_labels)
        ax.set_xlabel("Kích thước lưới")
        ax.set_ylabel("Số node mở rộng trung bình (thang log)")
        ax.set_title(subtitle, fontsize=11, fontweight="bold")
        style_axes(ax)
    axes_exp[0].legend(frameon=False, fontsize=9, loc="upper left")
    fig_exp.suptitle("Exp 1 — Số node mở rộng trung bình theo thuật toán", fontsize=12, y=1.02)
    fig_exp.tight_layout()

    # 2. Tỷ số chi phí trung bình so với UCS trên bản đồ có trọng số
    fig_ratio, ax_ratio = new_figure(1, 1, figsize=(8.8, 4.4))
    weighted_sub = summary[summary["weighted"] == True]  # noqa: E712
    bar_width = 0.15
    n_algos = len(ALGO_ORDER)
    max_ratio = (
        float(weighted_sub["mean_cost_ratio_vs_ucs"].max()) if not weighted_sub.empty else 1.0
    )
    max_ratio = max(max_ratio, 1.0)
    for idx, algo in enumerate(ALGO_ORDER):
        d = weighted_sub[weighted_sub["algo_or_method"] == algo].set_index("size")
        offsets = [x + (idx - (n_algos - 1) / 2) * bar_width for x in x_positions]
        ys = [float(d.loc[s, "mean_cost_ratio_vs_ucs"]) if s in d.index else 0.0 for s in sizes]
        bars = ax_ratio.bar(
            offsets,
            ys,
            width=bar_width,
            color=ALGO_COLORS[algo],
            label=ALGO_LABELS[algo],
        )
        for bar, val in zip(bars, ys, strict=True):
            if val > 0:
                ax_ratio.text(
                    bar.get_x() + bar.get_width() / 2,
                    val + max_ratio * 0.015,
                    f"{val:.2f}",
                    ha="center",
                    va="bottom",
                    fontsize=8.0,
                )
    ax_ratio.set_ylim(0.0, max_ratio * 1.2)
    ax_ratio.axhline(1.0, color="#334155", linestyle=":", linewidth=1.2, label="Tối ưu (UCS = 1.0)")
    ax_ratio.set_xticks(x_positions, x_labels)
    ax_ratio.set_xlabel("Kích thước lưới")
    ax_ratio.set_ylabel("Tỷ số chi phí trung bình / chi phí UCS")
    ax_ratio.set_title(
        "Exp 1 — Tỷ số chi phí so với UCS (bản đồ có ô chậm)",
        fontsize=11.5,
        fontweight="bold",
    )
    ax_ratio.legend(frameon=False, fontsize=9, ncol=3, loc="upper left")
    style_axes(ax_ratio)
    fig_ratio.tight_layout()

    # 3. Thời gian chạy trung bình (ms) theo kích thước lưới
    fig_time, axes_time = new_figure(1, 2, figsize=(11.2, 4.4))
    for ax, is_weighted, subtitle in zip(
        axes_time,
        (False, True),
        ("Chi phí đều (uniform)", "Chi phí không đều (weighted)"),
        strict=True,
    ):
        sub = summary[summary["weighted"] == is_weighted]
        for algo in ALGO_ORDER:
            d = sub[sub["algo_or_method"] == algo].set_index("size")
            ys = [float(d.loc[s, "mean_time_ms"]) for s in sizes if s in d.index]
            xs = [i for i, s in enumerate(sizes) if s in d.index]
            if xs:
                ax.plot(
                    xs,
                    ys,
                    marker="s",
                    linewidth=2.0,
                    markersize=6,
                    color=ALGO_COLORS[algo],
                    label=ALGO_LABELS[algo],
                )
        ax.set_yscale("log")
        ax.set_xticks(x_positions, x_labels)
        ax.set_xlabel("Kích thước lưới")
        ax.set_ylabel("Thời gian chạy trung bình (ms, thang log)")
        ax.set_title(subtitle, fontsize=11, fontweight="bold")
        style_axes(ax)
    axes_time[0].legend(frameon=False, fontsize=9, loc="upper left")
    fig_time.suptitle("Exp 1 — Thời gian chạy trung bình theo thuật toán", fontsize=12, y=1.02)
    fig_time.tight_layout()

    return [fig_exp, fig_ratio, fig_time]


def main(argv: Sequence[str] | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Điểm vào dòng lệnh: chạy Exp 1, lưu CSV/PNG và in bảng tóm tắt (ARCHITECTURE §8)."""
    args = parse_args(
        argv,
        description="Experiment 1 — So sánh 5 thuật toán tìm đường trên lưới Base.",
    )
    t0 = time.perf_counter()
    raw_df = run(quick=args.quick, seed=args.seed)
    summary_df = summarize(raw_df)
    figs = plot(raw_df)

    raw_path = write_csv(raw_df, f"{NAME}_raw", quick=args.quick)
    sum_path = write_csv(summary_df, f"{NAME}_summary", quick=args.quick)
    fig_paths = [
        save_fig(fig, f"{NAME}_{chart}", quick=args.quick)
        for chart, fig in zip(CHART_NAMES, figs, strict=True)
    ]
    elapsed_s = time.perf_counter() - t0

    mismatches = summary_df.attrs["ucs_astar_mismatches"]
    unreach_rate = summary_df.attrs["unreachable_detection_rate"]

    mode_label = "nhanh (quick)" if args.quick else "đầy đủ (full)"
    print(f"[Exp 1 — {mode_label}] Hoàn thành sau {elapsed_s:.2f}s ({len(raw_df)} lượt chạy).")
    print(f"  CSV: {raw_path.name}, {sum_path.name}")
    print(f"  PNG: {', '.join(p.name for p in fig_paths)}")
    print(
        f"  Kiểm tra UCS = A*: {mismatches} sai lệch  |  "
        f"Nhận diện ca không tới được: {unreach_rate * 100:.1f}%"
    )
    print(summary_df.to_string(index=False))
    return raw_df, summary_df


if __name__ == "__main__":
    main()
