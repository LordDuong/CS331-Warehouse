"""Experiment 1+ — Tìm đường trên trạng thái (ô, pin) và cắt tỉa (đặc tả §7, §14.4, §16.2).

Chạy cả 5 thuật toán (BFS, DFS, UCS, Greedy, A*) trên lưới có trọng số kích thước 10×10,
20×20 và 50×50 (30 seed mỗi cấu hình), 1/2/4 trạm sạc, 4 mức dung lượng pin ``B_max ∈ {0.5, 0.75,
1.0, 1.5} × E*`` (với ``E*`` là năng lượng UCS thường từ ``start`` tới ``goal``), và 4 tổ hợp cắt
tỉa (``none``, ``energy_map``, ``dominance``, ``both``). Đo số node mở rộng, số trạng thái sinh,
tỷ số mở rộng so với tìm đường M1 thường, số phút sạc, loại kết luận và thời gian chạy.

Công thức seed cho từng bản đồ (ghép cặp giữa 1, 2 và 4 trạm):
    ``case_seed = base_seed * 1_000_000 + size * 10_000 + idx``

Chạy dòng lệnh:
    uv run python -m experiments.exp1p_energy_search [--quick] [--seed 0]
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
from warehouse.generator import energy_search_case
from warehouse.grid import Grid
from warehouse.search import search
from warehouse.search_energy import energy_search

NAME = "exp1p_energy_search"
EXTRA_COLUMNS: tuple[str, ...] = (
    "stations",
    "level",
    "e_star",
    "B_max",
    "pruning",
    "outcome",
    "charge_minutes",
    "states_generated",
    "expanded_plain",
    "state_ratio",
)
CHART_NAMES: tuple[str, ...] = ("expanded", "state_ratio", "outcomes")

ALGO_ORDER: tuple[str, ...] = ("bfs", "dfs", "ucs", "greedy", "astar")
ALGO_LABELS: dict[str, str] = {
    "bfs": "BFS",
    "dfs": "DFS",
    "ucs": "UCS",
    "greedy": "Greedy",
    "astar": "A*",
}
ALGO_COLORS: dict[str, str] = {algo: PALETTE[idx] for idx, algo in enumerate(ALGO_ORDER)}

PRUNING_ORDER: tuple[str, ...] = ("none", "energy_map", "dominance", "both")
PRUNING_FLAGS: dict[str, tuple[bool, bool]] = {
    # (prune_energy_map, prune_dominance)
    "none": (False, False),
    "energy_map": (True, False),
    "dominance": (False, True),
    "both": (True, True),
}
PRUNING_LABELS: dict[str, str] = {
    "none": "Không cắt tỉa",
    "energy_map": "Energy map",
    "dominance": "Trội (dom)",
    "both": "Cả hai",
}
PRUNING_COLORS: dict[str, str] = {
    "none": "#DC2626",
    "energy_map": "#EA580C",
    "dominance": "#2563EB",
    "both": "#059669",
}

OUTCOME_ORDER: tuple[str, ...] = (
    "no_charge",
    "with_charge",
    "insufficient_battery",
    "no_path",
)
OUTCOME_LABELS_VI: dict[str, str] = {
    "no_charge": "Không cần sạc",
    "with_charge": "Nhờ sạc",
    "insufficient_battery": "Thiếu pin",
    "no_path": "Không có đường",
}
OUTCOME_COLORS: dict[str, str] = {
    "no_charge": "#16A34A",
    "with_charge": "#2563EB",
    "insufficient_battery": "#DC2626",
    "no_path": "#64748B",
}

_FULL_SIZES: tuple[int, ...] = (10, 20, 50)
_FULL_STATIONS: tuple[int, ...] = (1, 2, 4)
_FULL_LEVELS: tuple[float, ...] = (0.5, 0.75, 1.0, 1.5)
_FULL_SEEDS = 30

_QUICK_SIZES: tuple[int, ...] = (10,)
_QUICK_STATIONS: tuple[int, ...] = (1,)
_QUICK_LEVELS: tuple[float, ...] = (0.75, 1.0)
_QUICK_SEEDS = 2


def _case_seed(base_seed: int, size: int, idx: int) -> int:
    """Tính seed tất định, không va chạm cho một bản đồ Exp 1+ (dùng chung cho 1/2/4 trạm)."""
    return base_seed * 1_000_000 + size * 10_000 + idx


def run(
    quick: bool = False,
    seed: int = 0,
    *,
    sizes: Sequence[int] | None = None,
) -> pd.DataFrame:
    """Chạy Experiment 1+ cho 5 thuật toán trên trạng thái ``(ô, pin)`` (đặc tả §7, §16.2).

    Tìm đường thường M1 (``warehouse.search.search``) để lấy ``E*`` và ``expanded_plain`` được
    chạy một lần cho mỗi ``(size, seed)`` ngoài phép đo ``time_ms`` của ``energy_search``.
    """
    run_sizes = tuple(sizes) if sizes is not None else (_QUICK_SIZES if quick else _FULL_SIZES)
    stations_list = _QUICK_STATIONS if quick else _FULL_STATIONS
    levels = _QUICK_LEVELS if quick else _FULL_LEVELS
    n_seeds = _QUICK_SEEDS if quick else _FULL_SEEDS

    rows: list[dict[str, object]] = []

    for size in run_sizes:
        for idx in range(n_seeds):
            case_seed = _case_seed(seed, size, idx)

            # Dựng trước bản đồ cho từng mức số trạm (lưới, start, goal trùng khớp hoàn toàn).
            cases_by_k = {k: energy_search_case(case_seed, size, k) for k in stations_list}
            first_inst, start, goal = cases_by_k[stations_list[0]]
            grid = Grid.from_instance(first_inst)

            # Chạy M1 thường một lần ngoài phép đo để tính E* (UCS) và expanded_plain.
            plain_results = {algo: search(grid, start, goal, algo) for algo in ALGO_ORDER}
            ucs_plain = plain_results["ucs"]
            if not ucs_plain.found:
                raise ValueError(
                    f"Ca tìm đường Exp 1+ không liên thông (size={size}, seed={case_seed})."
                )
            e_star = sum(grid.energy(cell) for cell in ucs_plain.path[1:])

            for n_stations in stations_list:
                inst, inst_start, inst_goal = cases_by_k[n_stations]
                for level in levels:
                    b_max = max(1, round(level * e_star))
                    b_start = b_max
                    instance_id = (
                        f"exp1p-n{size}-k{n_stations}-l{round(level * 100):03d}-s{case_seed}"
                    )
                    for pruning in PRUNING_ORDER:
                        prune_map, prune_dom = PRUNING_FLAGS[pruning]
                        for algo in ALGO_ORDER:
                            res = energy_search(
                                inst,
                                inst_start,
                                b_start,
                                inst_goal,
                                algo,
                                prune_energy_map=prune_map,
                                prune_dominance=prune_dom,
                                b_max=b_max,
                            )
                            exp_plain = plain_results[algo].expanded
                            state_ratio = (
                                res.expanded / exp_plain if exp_plain > 0 else float(res.expanded)
                            )
                            rows.append(
                                {
                                    "exp": "exp1p",
                                    "instance_id": instance_id,
                                    "seed": case_seed,
                                    "size": size,
                                    "algo_or_method": algo,
                                    "status": res.outcome,
                                    "moves": res.moves,
                                    "cost": res.cost,
                                    "expanded": res.expanded,
                                    "time_ms": res.time_ms,
                                    "stations": n_stations,
                                    "level": level,
                                    "e_star": e_star,
                                    "B_max": b_max,
                                    "pruning": pruning,
                                    "outcome": res.outcome,
                                    "charge_minutes": res.charge_minutes,
                                    "states_generated": res.states_generated,
                                    "expanded_plain": exp_plain,
                                    "state_ratio": round(state_ratio, 6),
                                }
                            )

    return ordered(pd.DataFrame(rows), EXTRA_COLUMNS)


def ucs_astar_mismatches(df: pd.DataFrame) -> int:
    """Đếm số cặp ``(instance_id, pruning)`` mà UCS và A* khác kết luận hoặc chi phí (§16.2)."""
    sub = df[df["algo_or_method"].isin(["ucs", "astar"])]
    mismatches = 0
    for _, grp in sub.groupby(["instance_id", "pruning"], sort=True):
        by_algo = grp.set_index("algo_or_method")
        if "ucs" not in by_algo.index or "astar" not in by_algo.index:
            mismatches += 1
            continue
        ucs_row = by_algo.loc["ucs"]
        astar_row = by_algo.loc["astar"]
        if ucs_row["outcome"] != astar_row["outcome"]:
            mismatches += 1
            continue
        if ucs_row["outcome"] in ("no_charge", "with_charge") and (
            ucs_row["cost"] != astar_row["cost"]
        ):
            mismatches += 1
    return mismatches


def outcome_shares_by_level(df: pd.DataFrame) -> dict[float, dict[str, float]]:
    """Tính phân bố tỷ lệ 4 loại kết luận theo mức ``level`` (dùng kết quả tối ưu A*/both)."""
    sub = df[(df["algo_or_method"] == "astar") & (df["pruning"] == "both")]
    if sub.empty:
        sub = df[df["algo_or_method"].isin(["ucs", "astar"])]
    if sub.empty:
        sub = df

    result: dict[float, dict[str, float]] = {}
    for level, grp in sub.groupby("level", sort=True):
        lvl_key = float(level)
        result[lvl_key] = {
            outcome: round(float((grp["outcome"] == outcome).mean()), 4)
            for outcome in OUTCOME_ORDER
        }
    return result


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    """Tổng hợp Exp 1+ theo ``(size, algo_or_method, pruning, level)`` (MS11 §4.2, §8).

    Gắn thêm ``ucs_astar_mismatches`` và ``outcome_shares_by_level`` vào ``summary.attrs``.
    """
    work = df.copy()
    work["expanded"] = work["expanded"].astype(float)
    work["states_generated"] = work["states_generated"].astype(float)
    work["state_ratio"] = work["state_ratio"].astype(float)
    work["time_ms"] = work["time_ms"].astype(float)
    work["charge_minutes"] = work["charge_minutes"].astype(float)

    summary = (
        work.groupby(["size", "algo_or_method", "pruning", "level"], sort=False)
        .agg(
            n_runs=("outcome", "size"),
            mean_expanded=("expanded", "mean"),
            mean_states_generated=("states_generated", "mean"),
            mean_state_ratio=("state_ratio", "mean"),
            mean_time_ms=("time_ms", "mean"),
            mean_charge_minutes=("charge_minutes", "mean"),
            share_no_charge=("outcome", lambda s: float((s == "no_charge").mean())),
            share_with_charge=("outcome", lambda s: float((s == "with_charge").mean())),
            share_insufficient_battery=(
                "outcome",
                lambda s: float((s == "insufficient_battery").mean()),
            ),
            share_no_path=("outcome", lambda s: float((s == "no_path").mean())),
        )
        .reset_index()
    )

    algo_rank = {algo: idx for idx, algo in enumerate(ALGO_ORDER)}
    prune_rank = {p: idx for idx, p in enumerate(PRUNING_ORDER)}
    summary["_a_rank"] = summary["algo_or_method"].map(algo_rank).fillna(99)
    summary["_p_rank"] = summary["pruning"].map(prune_rank).fillna(99)
    summary = (
        summary.sort_values(["size", "_a_rank", "_p_rank", "level"], kind="mergesort")
        .drop(columns=["_a_rank", "_p_rank"])
        .reset_index(drop=True)
    )

    summary["mean_expanded"] = summary["mean_expanded"].round(2)
    summary["mean_states_generated"] = summary["mean_states_generated"].round(2)
    summary["mean_state_ratio"] = summary["mean_state_ratio"].round(3)
    summary["mean_time_ms"] = summary["mean_time_ms"].round(4)
    summary["mean_charge_minutes"] = summary["mean_charge_minutes"].round(3)
    for col in (
        "share_no_charge",
        "share_with_charge",
        "share_insufficient_battery",
        "share_no_path",
    ):
        summary[col] = summary[col].round(4)

    summary.attrs["ucs_astar_mismatches"] = ucs_astar_mismatches(df)
    summary.attrs["outcome_shares_by_level"] = outcome_shares_by_level(df)
    return summary


def plot(df: pd.DataFrame) -> list[Figure]:
    """Vẽ 3 biểu đồ Exp 1+: node mở rộng theo cắt tỉa, tỷ số trạng thái, tỷ lệ kết luận (§4.2)."""
    work = df.copy()
    work["expanded"] = work["expanded"].astype(float)
    work["state_ratio"] = work["state_ratio"].astype(float)

    sizes = sorted(int(s) for s in work["size"].unique())
    algos = [a for a in ALGO_ORDER if a in set(work["algo_or_method"])]
    prunings = [p for p in PRUNING_ORDER if p in set(work["pruning"])]
    levels = sorted(float(lv) for lv in work["level"].unique())
    stations = sorted(int(k) for k in work["stations"].unique())

    # 1. Số node mở rộng trung bình theo quy tắc cắt tỉa và thuật toán (mỗi kích thước 1 khung)
    n_sizes = max(len(sizes), 1)
    fig_exp, axes_exp_raw = new_figure(1, n_sizes, figsize=(5.8 * n_sizes, 4.6), squeeze=False)
    axes_exp = axes_exp_raw[0]
    bar_w = 0.19
    x_algos = list(range(len(algos)))

    for ax, size in zip(axes_exp, sizes, strict=True):
        sub = work[work["size"] == size]
        agg = sub.groupby(["algo_or_method", "pruning"], sort=False)["expanded"].mean()
        for p_idx, pruning in enumerate(prunings):
            offsets = [x + (p_idx - (len(prunings) - 1) / 2) * bar_w for x in x_algos]
            ys = [max(float(agg.get((algo, pruning), 0.0)), 1e-2) for algo in algos]
            ax.bar(
                offsets,
                ys,
                width=bar_w,
                color=PRUNING_COLORS[pruning],
                label=PRUNING_LABELS[pruning],
            )
        ax.set_yscale("log")
        ax.set_xticks(x_algos, [ALGO_LABELS[a] for a in algos])
        ax.set_xlabel("Thuật toán tìm đường")
        ax.set_ylabel("Số node mở rộng trung bình (thang log)")
        ax.set_title(f"Lưới {size}×{size}", fontsize=11, fontweight="bold")
        style_axes(ax)
    handles_exp, labels_exp = axes_exp[0].get_legend_handles_labels()
    fig_exp.suptitle(
        "Exp 1+ — Hiệu quả cắt tỉa trên không gian trạng thái (ô, pin)",
        fontsize=12,
        y=0.99,
    )
    fig_exp.legend(
        handles_exp,
        labels_exp,
        frameon=False,
        fontsize=9,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.92),
        ncol=len(prunings),
    )
    fig_exp.tight_layout(rect=(0.0, 0.0, 1.0, 0.86))

    # 2. Tỷ số mở rộng so với tìm đường M1 thường (state_ratio = expanded / expanded_plain)
    fig_ratio, axes_ratio = new_figure(1, 2, figsize=(11.6, 4.6))

    # Khung trái: theo mức B_max / E* với pruning = both
    ax_left = axes_ratio[0]
    both_sub = work[work["pruning"] == "both"] if "both" in prunings else work
    agg_lvl = both_sub.groupby(["algo_or_method", "level"], sort=False)["state_ratio"].mean()
    for algo in algos:
        ys = [float(agg_lvl.get((algo, lv), 0.0)) for lv in levels]
        ax_left.plot(
            levels,
            ys,
            marker="o",
            linewidth=2.0,
            markersize=6,
            color=ALGO_COLORS[algo],
            label=ALGO_LABELS[algo],
        )
    ax_left.axhline(1.0, color="#334155", linestyle=":", linewidth=1.2, label="M1 thường (= 1.0)")
    ax_left.set_xticks(levels, [f"{lv:g}×E*" for lv in levels])
    ax_left.set_xlabel("Mức dung lượng pin B_max / E*")
    ax_left.set_ylabel("Tỷ số mở rộng trung bình (state_ratio)")
    ax_left.set_title("Theo mức pin (cắt tỉa: cả hai)", fontsize=11, fontweight="bold")
    ax_left.legend(frameon=False, fontsize=8.5, loc="upper left")
    style_axes(ax_left)

    # Khung phải: theo chế độ cắt tỉa cho từng thuật toán (thang log)
    ax_right = axes_ratio[1]
    agg_pr = work.groupby(["algo_or_method", "pruning"], sort=False)["state_ratio"].mean()
    for p_idx, pruning in enumerate(prunings):
        offsets = [x + (p_idx - (len(prunings) - 1) / 2) * bar_w for x in x_algos]
        ys = [max(float(agg_pr.get((algo, pruning), 0.0)), 1e-2) for algo in algos]
        ax_right.bar(
            offsets,
            ys,
            width=bar_w,
            color=PRUNING_COLORS[pruning],
            label=PRUNING_LABELS[pruning],
        )
    ax_right.axhline(1.0, color="#334155", linestyle=":", linewidth=1.2, label="M1 thường (= 1.0)")
    ax_right.set_yscale("log")
    ax_right.set_xticks(x_algos, [ALGO_LABELS[a] for a in algos])
    ax_right.set_xlabel("Thuật toán tìm đường")
    ax_right.set_ylabel("Tỷ số mở rộng trung bình (thang log)")
    ax_right.set_title("Theo chế độ cắt tỉa (mọi mức pin)", fontsize=11, fontweight="bold")
    ax_right.legend(frameon=False, fontsize=8.5, ncol=2, loc="upper left")
    style_axes(ax_right)

    fig_ratio.suptitle(
        "Exp 1+ — Cái giá của trạng thái (ô, pin) so với tìm đường Base (M1)",
        fontsize=12,
        y=1.02,
    )
    fig_ratio.tight_layout()

    # 3. Phân bố tỷ lệ 4 loại kết luận theo mức pin B_max / E* và số trạm (kết quả tối ưu A*/both)
    opt_sub = work[(work["algo_or_method"] == "astar") & (work["pruning"] == "both")]
    if opt_sub.empty:
        opt_sub = work
    n_k = max(len(stations), 1)
    fig_out, axes_out_raw = new_figure(1, n_k, figsize=(4.5 * n_k + 1.4, 4.4), squeeze=False)
    axes_out = axes_out_raw[0]
    x_lvls = list(range(len(levels)))
    lvl_labels = [f"{lv:g}×E*" for lv in levels]

    for ax, k_val in zip(axes_out, stations, strict=True):
        sub_k = opt_sub[opt_sub["stations"] == k_val]
        bottoms = [0.0] * len(levels)
        for outcome in OUTCOME_ORDER:
            heights: list[float] = []
            for lv in levels:
                grp = sub_k[sub_k["level"] == lv]
                heights.append(float((grp["outcome"] == outcome).mean()) if not grp.empty else 0.0)
            ax.bar(
                x_lvls,
                heights,
                width=0.58,
                bottom=bottoms,
                color=OUTCOME_COLORS[outcome],
                label=OUTCOME_LABELS_VI[outcome],
            )
            bottoms = [b + h for b, h in zip(bottoms, heights, strict=True)]
        ax.set_ylim(0.0, 1.05)
        ax.set_xticks(x_lvls, lvl_labels)
        ax.set_xlabel("Mức pin B_max / E*")
        ax.set_ylabel("Tỷ lệ kết luận")
        ax.set_title(f"{k_val} trạm sạc", fontsize=11, fontweight="bold")
        style_axes(ax)

    handles, labels = axes_out[0].get_legend_handles_labels()
    fig_out.suptitle(
        "Exp 1+ — Phân bố kết luận tìm đường có pin theo mức pin và số trạm (A*)",
        fontsize=12,
        y=0.99,
    )
    fig_out.legend(
        handles,
        labels,
        frameon=False,
        fontsize=9,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.92),
        ncol=4,
    )
    fig_out.tight_layout(rect=(0.0, 0.0, 1.0, 0.86))

    return [fig_exp, fig_ratio, fig_out]


def main(argv: Sequence[str] | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Điểm vào dòng lệnh: chạy Exp 1+, lưu CSV/PNG và in bảng tóm tắt (ARCHITECTURE §8)."""
    args = parse_args(
        argv,
        description="Experiment 1+ — So sánh 5 thuật toán tìm đường trên trạng thái (ô, pin).",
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
    mode_label = "nhanh (quick)" if args.quick else "đầy đủ (full)"
    print(f"[Exp 1+ — {mode_label}] Hoàn thành sau {elapsed_s:.2f}s ({len(raw_df)} lượt chạy).")
    print(f"  CSV: {raw_path.name}, {sum_path.name}")
    print(f"  PNG: {', '.join(p.name for p in fig_paths)}")
    print(f"  Kiểm tra UCS = A*: {mismatches} sai lệch")
    print(summary_df.to_string(index=False))
    return raw_df, summary_df


if __name__ == "__main__":
    main()
