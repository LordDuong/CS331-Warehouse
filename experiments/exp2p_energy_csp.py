"""Experiment 3 — So sánh các phương pháp giải CSP Base + pin (đặc tả §8.7, §14.4, §16.2).

Chạy ``bt``, ``bt_mrv`` và ``bt_mrv_fc`` (cộng ``mac`` nếu MS13 đã bật trong ``warehouse.csp``)
trên cùng các instance Base + pin 10×10 (``b_max_factor = 1.0``) theo 4 họ:
- ``tasks``: 3, 4, 5, 6, 8 task (2 robot, 1 trạm, ``n_slots = ceil(n_tasks / 2) + 1``);
- ``robots``: 2, 3 robot (5 task, 1 trạm, ``n_slots = ceil(5 / n_robots) + 1``);
- ``slots``: 3, 4, 5 slot (5 task, 2 robot, 1 trạm);
- ``stations``: 1, 2 trạm (5 task, 2 robot, 4 slot).

Công thức seed cho từng instance (ghép cặp giữa 1 và 2 trạm ở họ ``stations``):
    ``inst_seed = base_seed * 10_000_000 + fam_code * 1_000_000 + n_tasks * 10_000
                  + n_robots * 1_000 + n_slots * 100 + idx``

Chạy dòng lệnh:
    uv run python -m experiments.exp2p_energy_csp [--quick] [--seed 0]
"""

from __future__ import annotations

import math
import time
from collections.abc import Sequence

import pandas as pd
from matplotlib.figure import Figure

from experiments.common import (
    PALETTE,
    STATUS_COLORS,
    new_figure,
    ordered,
    parse_args,
    save_fig,
    style_axes,
    write_csv,
)
from warehouse.csp import METHODS, solve
from warehouse.generator import energy_instance
from warehouse.planner import diagnose_detail
from warehouse.scheduling_energy import build_energy_csp
from warehouse.search import build_leg_table

NAME = "exp2p_energy_csp"
EXTRA_COLUMNS: tuple[str, ...] = (
    "family",
    "n_tasks",
    "n_robots",
    "n_slots",
    "n_stations",
    "B_max",
    "empty_domains",
    "diagnosis",
)
CHART_NAMES: tuple[str, ...] = ("calls", "time", "status", "diagnosis")

METHOD_ORDER: tuple[str, ...] = tuple(METHODS)
METHOD_LABELS: dict[str, str] = {
    "bt": "Backtracking",
    "bt_mrv": "BT + MRV",
    "bt_mrv_fc": "BT + MRV + FC",
    "mac": "MAC (AC-3)",
}
METHOD_SHORT: dict[str, str] = {
    "bt": "BT",
    "bt_mrv": "MRV",
    "bt_mrv_fc": "FC",
    "mac": "MAC",
}
METHOD_COLORS: dict[str, str] = {method: PALETTE[idx] for idx, method in enumerate(METHOD_ORDER)}

FAMILY_ORDER: tuple[str, ...] = ("tasks", "robots", "slots", "stations")
_FAMILY_CODES: dict[str, int] = {"tasks": 1, "robots": 2, "slots": 3, "stations": 4}
_FAMILY_TITLES: dict[str, str] = {
    "tasks": "Number of tasks (2 robots, 1 station)",
    "robots": "Number of robots (5 tasks, 1 station)",
    "slots": "Number of slots (5 tasks, 2 robots, 1 station)",
    "stations": "Number of stations (5 tasks, 2 robots, 4 slots)",
}
_FAMILY_PREFIX: dict[str, str] = {
    "tasks": "T",
    "robots": "R",
    "slots": "S",
    "stations": "K",
}

ENERGY_DIAG_CODES: tuple[str, ...] = (
    "task_time_or_base",
    "task_battery",
    "base_infeasible",
    "station_shortage",
    "chain_battery",
    "inconclusive",
)
DIAG_LABELS: dict[str, str] = {
    "task_time_or_base": "S1: Time / Standard (task)",
    "task_battery": "S2: Battery too small (task)",
    "base_infeasible": "S3: Standard infeasible",
    "station_shortage": "S4: Station shortage",
    "chain_battery": "S5: Battery short across slots",
    "inconclusive": "Inconclusive (timeout)",
}
DIAG_COLORS: dict[str, str] = {
    "task_time_or_base": "#94A3B8",
    "task_battery": "#EA580C",
    "base_infeasible": "#64748B",
    "station_shortage": "#9333EA",
    "chain_battery": "#DC2626",
    "inconclusive": "#D97706",
}

_GRID_SIZE = 10
_B_MAX_FACTOR = 1.0
_FULL_SEEDS = 30
_FULL_TIME_LIMIT_S = 10.0

_QUICK_TASKS: tuple[int, ...] = (3, 4)
_QUICK_SEEDS = 2
_QUICK_TIME_LIMIT_S = 2.0


def _instance_seed(
    base_seed: int,
    family: str,
    n_tasks: int,
    n_robots: int,
    n_slots: int,
    idx: int,
) -> int:
    """Tính seed tất định cho một instance Exp 3 (không phụ thuộc ``n_stations`` để ghép cặp)."""
    fam_code = _FAMILY_CODES[family]
    return (
        base_seed * 10_000_000
        + fam_code * 1_000_000
        + n_tasks * 10_000
        + n_robots * 1_000
        + n_slots * 100
        + idx
    )


def _configs(quick: bool) -> list[tuple[str, int, int, int, int]]:
    """Liệt kê cấu hình ``(family, n_tasks, n_robots, n_slots, n_stations)`` (MS11 §4.3)."""
    if quick:
        return [("tasks", n_t, 2, math.ceil(n_t / 2) + 1, 1) for n_t in _QUICK_TASKS]

    configs: list[tuple[str, int, int, int, int]] = []
    # Họ tasks: 3, 4, 5, 6, 8 với 2 robot, 1 trạm, n_slots = ceil(n_tasks / 2) + 1
    for n_t in (3, 4, 5, 6, 8):
        configs.append(("tasks", n_t, 2, math.ceil(n_t / 2) + 1, 1))
    # Họ robots: 2, 3 với 5 task, 1 trạm, n_slots = ceil(5 / n_robots) + 1
    for n_r in (2, 3):
        configs.append(("robots", 5, n_r, math.ceil(5 / n_r) + 1, 1))
    # Họ slots: 3, 4, 5 với 5 task, 2 robot, 1 trạm
    for n_s in (3, 4, 5):
        configs.append(("slots", 5, 2, n_s, 1))
    # Họ stations: 1, 2 với 5 task, 2 robot, 4 slot
    for n_k in (1, 2):
        configs.append(("stations", 5, 2, 4, n_k))
    return configs


def run(quick: bool = False, seed: int = 0) -> pd.DataFrame:
    """Chạy Experiment 3 cho các phương pháp CSP Base + pin (đặc tả §16.2, MS11 §4.3).

    Bảng chặng (``build_leg_table`` bằng A*), CSP (``build_energy_csp``) và chẩn đoán nguyên nhân
    vô nghiệm (``diagnose_detail`` bằng ``bt_mrv_fc``) đều được chạy một lần mỗi instance ngoài
    phép đo ``time_ms`` của ``warehouse.csp.solve``.
    """
    n_seeds = _QUICK_SEEDS if quick else _FULL_SEEDS
    time_limit_s = _QUICK_TIME_LIMIT_S if quick else _FULL_TIME_LIMIT_S

    rows: list[dict[str, object]] = []

    for family, n_tasks, n_robots, n_slots, n_stations in _configs(quick):
        for idx in range(n_seeds):
            inst_seed = _instance_seed(seed, family, n_tasks, n_robots, n_slots, idx)
            inst = energy_instance(
                inst_seed,
                size=_GRID_SIZE,
                n_tasks=n_tasks,
                n_robots=n_robots,
                n_slots=n_slots,
                n_stations=n_stations,
                b_max_factor=_B_MAX_FACTOR,
            )
            legs = build_leg_table(inst, "astar")
            csp = build_energy_csp(inst, legs)
            empty_domains = sum(1 for dom in csp.domains.values() if not dom)
            b_max = inst.robots[0].B_max
            instance_id = (
                f"exp2p-{family}-t{n_tasks}-r{n_robots}-m{n_slots}-k{n_stations}-s{inst_seed}"
            )

            results = {
                method: solve(csp, method, time_limit_s=time_limit_s) for method in METHOD_ORDER
            }
            diag_code = ""
            if any(res.status == "infeasible" for res in results.values()):
                diag_code = diagnose_detail(
                    inst, legs, method="bt_mrv_fc", time_limit_s=time_limit_s
                ).code

            for method in METHOD_ORDER:
                res = results[method]
                rows.append(
                    {
                        "exp": "exp2p",
                        "instance_id": instance_id,
                        "seed": inst_seed,
                        "size": _GRID_SIZE,
                        "algo_or_method": method,
                        "status": res.status,
                        "calls": res.calls,
                        "backtracks": res.backtracks,
                        "time_ms": res.time_ms,
                        "family": family,
                        "n_tasks": n_tasks,
                        "n_robots": n_robots,
                        "n_slots": n_slots,
                        "n_stations": n_stations,
                        "B_max": b_max,
                        "empty_domains": empty_domains,
                        "diagnosis": diag_code if res.status == "infeasible" else "",
                    }
                )

    return ordered(pd.DataFrame(rows), EXTRA_COLUMNS)


def status_disagreements(df: pd.DataFrame) -> int:
    """Đếm số instance có hai phương pháp không timeout cho kết luận trái ngược (phải bằng 0)."""
    disagreements = 0
    for _, grp in df.groupby("instance_id", sort=True):
        conclusive = set(grp["status"]) - {"timeout"}
        if len(conclusive) > 1:
            disagreements += 1
    return disagreements


def _family_value_series(df: pd.DataFrame) -> pd.Series:
    """Trích xuất giá trị biến thiên tương ứng với từng họ (``tasks/robots/slots/stations``)."""
    col_map = {
        "tasks": "n_tasks",
        "robots": "n_robots",
        "slots": "n_slots",
        "stations": "n_stations",
    }
    return pd.Series(
        [int(row[col_map[str(row["family"])]]) for _, row in df.iterrows()],
        index=df.index,
        dtype=int,
    )


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    """Tổng hợp Exp 3 theo ``(family, family_value, algo_or_method)`` (MS11 §4.3, §8).

    Gắn thêm ``status_disagreements``, ``diagnosis_distribution`` và
    ``non_mixed_family_values`` vào ``summary.attrs``.
    """
    work = df.copy()
    work["family_value"] = _family_value_series(work)
    work["calls"] = work["calls"].astype(float)
    work["backtracks"] = work["backtracks"].astype(float)
    work["time_ms"] = work["time_ms"].astype(float)
    work["_trivial"] = work["empty_domains"].astype(int) > 0
    work["diagnosis"] = work["diagnosis"].fillna("").astype(str)

    agg_spec: dict[str, tuple[str, object]] = {
        "n_instances": ("status", "size"),
        "share_solved": ("status", lambda s: float((s == "solved").mean())),
        "share_infeasible": ("status", lambda s: float((s == "infeasible").mean())),
        "share_timeout": ("status", lambda s: float((s == "timeout").mean())),
        "share_trivial": ("_trivial", "mean"),
        "median_calls": ("calls", "median"),
        "mean_calls": ("calls", "mean"),
        "max_calls": ("calls", "max"),
        "median_backtracks": ("backtracks", "median"),
        "median_time_ms": ("time_ms", "median"),
    }
    for code in ENERGY_DIAG_CODES:
        agg_spec[f"diag_{code}"] = ("diagnosis", lambda s, c=code: int((s == c).sum()))

    summary = (
        work.groupby(
            [
                "family",
                "family_value",
                "n_tasks",
                "n_robots",
                "n_slots",
                "n_stations",
                "algo_or_method",
            ],
            sort=False,
        )
        .agg(**agg_spec)
        .reset_index()
    )

    fam_rank = {fam: idx for idx, fam in enumerate(FAMILY_ORDER)}
    method_rank = {m: idx for idx, m in enumerate(METHOD_ORDER)}
    summary["_fam_rank"] = summary["family"].map(fam_rank).fillna(99)
    summary["_m_rank"] = summary["algo_or_method"].map(method_rank).fillna(99)
    summary = (
        summary.sort_values(["_fam_rank", "family_value", "_m_rank"], kind="mergesort")
        .drop(columns=["_fam_rank", "_m_rank"])
        .reset_index(drop=True)
    )

    summary["share_solved"] = summary["share_solved"].round(4)
    summary["share_infeasible"] = summary["share_infeasible"].round(4)
    summary["share_timeout"] = summary["share_timeout"].round(4)
    summary["share_trivial"] = summary["share_trivial"].round(4)
    summary["median_calls"] = summary["median_calls"].round(2)
    summary["mean_calls"] = summary["mean_calls"].round(2)
    summary["max_calls"] = summary["max_calls"].astype(int)
    summary["median_backtracks"] = summary["median_backtracks"].round(2)
    summary["median_time_ms"] = summary["median_time_ms"].round(4)

    # Phân bố mã chẩn đoán tổng thể và kiểm tra từng giá trị họ có đủ cả solved & infeasible.
    ref_method = "bt_mrv_fc" if "bt_mrv_fc" in set(work["algo_or_method"]) else METHOD_ORDER[-1]
    ref_rows = work[work["algo_or_method"] == ref_method]
    diag_dist = {
        code: int((ref_rows["diagnosis"] == code).sum())
        for code in ENERGY_DIAG_CODES
        if int((ref_rows["diagnosis"] == code).sum()) > 0
    }

    non_mixed: list[tuple[str, int]] = []
    ref_summary = summary[summary["algo_or_method"] == ref_method]
    for _, row in ref_summary.iterrows():
        if float(row["share_solved"]) <= 0.0 or float(row["share_infeasible"]) <= 0.0:
            non_mixed.append((str(row["family"]), int(row["family_value"])))

    summary.attrs["status_disagreements"] = status_disagreements(df)
    summary.attrs["diagnosis_distribution"] = diag_dist
    summary.attrs["non_mixed_family_values"] = non_mixed
    return summary


def plot(df: pd.DataFrame) -> list[Figure]:
    """Vẽ 4 biểu đồ Exp 3: lời gọi trung vị, thời gian trung vị, trạng thái và chẩn đoán (§4.3)."""
    summary = summarize(df)
    families = [f for f in FAMILY_ORDER if f in set(summary["family"])]
    methods = [m for m in METHOD_ORDER if m in set(summary["algo_or_method"])]
    n_fams = max(len(families), 1)
    ncols = 2 if n_fams > 1 else 1
    nrows = math.ceil(n_fams / ncols)

    # 1. Trung vị số lời gọi đệ quy theo từng họ (thang log / symlog)
    fig_calls, axes_calls_raw = new_figure(
        nrows, ncols, figsize=(5.8 * ncols, 4.1 * nrows), squeeze=False
    )
    for idx, family in enumerate(families):
        ax = axes_calls_raw[idx // ncols][idx % ncols]
        sub = summary[summary["family"] == family]
        vals = sorted(int(v) for v in sub["family_value"].unique())
        has_zero = bool((sub["median_calls"] <= 0).any()) if not sub.empty else False
        for method in methods:
            d = sub[sub["algo_or_method"] == method].set_index("family_value")
            xs = [v for v in vals if v in d.index]
            ys = [float(d.loc[v, "median_calls"]) for v in xs]
            if xs:
                ax.plot(
                    xs,
                    ys,
                    marker="o",
                    linewidth=2.0,
                    markersize=6,
                    color=METHOD_COLORS[method],
                    label=METHOD_LABELS.get(method, method),
                )
        if has_zero:
            ax.set_yscale("symlog", linthresh=1.0)
            ax.set_ylim(bottom=-0.1)
        else:
            ax.set_yscale("log")
        ax.set_xticks(vals, [str(v) for v in vals])
        ax.set_xlabel(_FAMILY_TITLES[family])
        ax.set_ylabel("Median recursive calls (log scale)")
        ax.set_title(f"Family: {family}", fontsize=10.5, fontweight="bold")
        style_axes(ax)
    for extra_idx in range(n_fams, nrows * ncols):
        axes_calls_raw[extra_idx // ncols][extra_idx % ncols].set_visible(False)
    axes_calls_raw[0][0].legend(frameon=False, fontsize=8.5, loc="upper left")
    fig_calls.suptitle(
        "Exp 3 — Median recursive calls of the battery-aware CSP by parameter family",
        fontsize=12,
        y=0.99,
    )
    fig_calls.tight_layout(rect=(0.0, 0.0, 1.0, 0.95))

    # 2. Trung vị thời gian giải (ms) theo từng họ
    fig_time, axes_time_raw = new_figure(
        nrows, ncols, figsize=(5.8 * ncols, 4.1 * nrows), squeeze=False
    )
    for idx, family in enumerate(families):
        ax = axes_time_raw[idx // ncols][idx % ncols]
        sub = summary[summary["family"] == family]
        vals = sorted(int(v) for v in sub["family_value"].unique())
        for method in methods:
            d = sub[sub["algo_or_method"] == method].set_index("family_value")
            xs = [v for v in vals if v in d.index]
            ys = [max(float(d.loc[v, "median_time_ms"]), 1e-4) for v in xs]
            if xs:
                ax.plot(
                    xs,
                    ys,
                    marker="s",
                    linewidth=2.0,
                    markersize=6,
                    color=METHOD_COLORS[method],
                    label=METHOD_LABELS.get(method, method),
                )
        ax.set_yscale("log")
        ax.set_xticks(vals, [str(v) for v in vals])
        ax.set_xlabel(_FAMILY_TITLES[family])
        ax.set_ylabel("Median solving time (ms, log scale)")
        ax.set_title(f"Family: {family}", fontsize=10.5, fontweight="bold")
        style_axes(ax)
    for extra_idx in range(n_fams, nrows * ncols):
        axes_time_raw[extra_idx // ncols][extra_idx % ncols].set_visible(False)
    axes_time_raw[0][0].legend(frameon=False, fontsize=8.5, loc="upper left")
    fig_time.suptitle(
        "Exp 3 — Median solving time of the battery-aware CSP by parameter family",
        fontsize=12,
        y=0.99,
    )
    fig_time.tight_layout(rect=(0.0, 0.0, 1.0, 0.95))

    # 3. Cột chồng tỷ lệ trạng thái (solved / infeasible / timeout) theo họ và phương pháp
    fig_status, axes_st_raw = new_figure(
        nrows, ncols, figsize=(6.3 * ncols, 4.1 * nrows), squeeze=False
    )
    for idx, family in enumerate(families):
        ax = axes_st_raw[idx // ncols][idx % ncols]
        sub = summary[summary["family"] == family]
        vals = sorted(int(v) for v in sub["family_value"].unique())
        prefix = _FAMILY_PREFIX[family]

        positions: list[float] = []
        tick_labels: list[str] = []
        solved_vals: list[float] = []
        infeas_vals: list[float] = []
        timeout_vals: list[float] = []
        cursor = 0.0
        for val in vals:
            for method in methods:
                row_match = sub[(sub["family_value"] == val) & (sub["algo_or_method"] == method)]
                if row_match.empty:
                    continue
                r0 = row_match.iloc[0]
                positions.append(cursor)
                tick_labels.append(f"{prefix}{val}\n{METHOD_SHORT.get(method, method)}")
                solved_vals.append(float(r0["share_solved"]))
                infeas_vals.append(float(r0["share_infeasible"]))
                timeout_vals.append(float(r0["share_timeout"]))
                cursor += 1.0
            cursor += 0.65

        bottoms_to = [a + b for a, b in zip(solved_vals, infeas_vals, strict=True)]
        ax.bar(
            positions,
            solved_vals,
            width=0.78,
            color=STATUS_COLORS["solved"],
            label="Feasible",
        )
        ax.bar(
            positions,
            infeas_vals,
            width=0.78,
            bottom=solved_vals,
            color=STATUS_COLORS["infeasible"],
            label="Infeasible",
        )
        ax.bar(
            positions,
            timeout_vals,
            width=0.78,
            bottom=bottoms_to,
            color=STATUS_COLORS["timeout"],
            label="Timeout",
        )
        ax.set_ylim(0.0, 1.05)
        ax.set_xticks(positions, tick_labels, fontsize=7.5)
        ax.set_ylabel("Share of statuses")
        ax.set_title(_FAMILY_TITLES[family], fontsize=10.5, fontweight="bold")
        style_axes(ax)
    for extra_idx in range(n_fams, nrows * ncols):
        axes_st_raw[extra_idx // ncols][extra_idx % ncols].set_visible(False)
    handles, labels = axes_st_raw[0][0].get_legend_handles_labels()
    fig_status.suptitle("Exp 3 — Solving status of the battery-aware CSP", fontsize=12, y=0.99)
    fig_status.legend(
        handles,
        labels,
        frameon=False,
        fontsize=9,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.955 if nrows > 1 else 0.92),
        ncol=3,
    )
    fig_status.tight_layout(rect=(0.0, 0.0, 1.0, 0.91 if nrows > 1 else 0.86))

    # 4. Phân bố nguyên nhân vô nghiệm (chẩn đoán 5 bước trên bt_mrv_fc)
    ref_method = "bt_mrv_fc" if "bt_mrv_fc" in methods else methods[-1]
    ref_sum = summary[summary["algo_or_method"] == ref_method]
    fig_diag, ax_diag = new_figure(1, 1, figsize=(max(8.5, 0.85 * len(ref_sum) + 2.0), 4.6))
    x_pos = list(range(len(ref_sum)))
    x_labels = [
        f"{_FAMILY_PREFIX[str(r['family'])]}{int(r['family_value'])}\n({r['family']})"
        for _, r in ref_sum.iterrows()
    ]
    bottoms = [0] * len(ref_sum)
    for code in ENERGY_DIAG_CODES:
        col_name = f"diag_{code}"
        counts = [int(r[col_name]) for _, r in ref_sum.iterrows()]
        if sum(counts) == 0:
            continue
        ax_diag.bar(
            x_pos,
            counts,
            width=0.62,
            bottom=bottoms,
            color=DIAG_COLORS[code],
            label=DIAG_LABELS[code],
        )
        bottoms = [b + c for b, c in zip(bottoms, counts, strict=True)]
    ax_diag.set_xticks(x_pos, x_labels, fontsize=8.5)
    ax_diag.set_ylabel("Infeasible instances (bt_mrv_fc)")
    ax_diag.set_title(
        "Exp 3 — Causes of infeasibility by the 5-step diagnosis",
        fontsize=11.5,
        fontweight="bold",
    )
    if sum(bottoms) > 0:
        ax_diag.legend(frameon=False, fontsize=8.5, ncol=2, loc="upper left")
    style_axes(ax_diag)
    fig_diag.tight_layout()

    return [fig_calls, fig_time, fig_status, fig_diag]


def main(argv: Sequence[str] | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Điểm vào dòng lệnh: chạy Exp 3, lưu CSV/PNG và in bảng tóm tắt (ARCHITECTURE §8)."""
    args = parse_args(
        argv,
        description="Experiment 3 — So sánh các phương pháp giải CSP Extended.",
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

    disagreements = summary_df.attrs["status_disagreements"]
    diag_dist = summary_df.attrs["diagnosis_distribution"]
    non_mixed = summary_df.attrs["non_mixed_family_values"]

    mode_label = "nhanh (quick)" if args.quick else "đầy đủ (full)"
    print(f"[Exp 3 — {mode_label}] Hoàn thành sau {elapsed_s:.2f}s ({len(raw_df)} lượt giải).")
    print(f"  CSV: {raw_path.name}, {sum_path.name}")
    print(f"  PNG: {', '.join(p.name for p in fig_paths)}")
    print(
        f"  Kiểm tra nhất quán (status_disagreements): {disagreements}  |  "
        f"Phân bố chẩn đoán: {diag_dist}"
    )
    if non_mixed:
        print(f"  CẢNH BÁO: Các điểm chưa đủ cả solved & infeasible: {non_mixed}")
    print(summary_df.to_string(index=False))
    return raw_df, summary_df


if __name__ == "__main__":
    main()
