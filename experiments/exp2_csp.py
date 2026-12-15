"""Experiment 2 — So sánh 3 phương pháp giải CSP Base (đặc tả §14.4, §16.2; ARCHITECTURE §8).

Chạy ``bt``, ``bt_mrv`` và ``bt_mrv_fc`` trên cùng các instance Base 10×10 theo hai họ:
- ``tasks``: số task 4, 6, 8, 10, 12 với 2 robot, ``n_slots = ceil(n_tasks / 2) + 1``;
- ``robots``: số robot 2, 3, 4 với 8 task, ``n_slots = ceil(8 / n_robots) + 1``;
mỗi cấu hình ở hai mức ràng buộc ``low`` (0.1/0.2/0.1) và ``high`` (0.25/0.4/0.3), 30 seed.
Bảng chặng và CSP được dựng một lần cho mỗi instance ngoài phép đo thời gian giải.

Chạy dòng lệnh:
    uv run python -m experiments.exp2_csp [--quick] [--seed 0]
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
from warehouse.csp import solve
from warehouse.generator import base_instance
from warehouse.models import Instance
from warehouse.scheduling import build_base_csp
from warehouse.search import build_leg_table

NAME = "exp2_csp"
EXTRA_COLUMNS: tuple[str, ...] = (
    "family",
    "n_tasks",
    "n_robots",
    "n_slots",
    "level",
    "n_constraints",
    "empty_domains",
)
CHART_NAMES: tuple[str, ...] = ("calls", "time", "status")

METHOD_ORDER: tuple[str, ...] = ("bt", "bt_mrv", "bt_mrv_fc")
METHOD_LABELS: dict[str, str] = {
    "bt": "Backtracking",
    "bt_mrv": "BT + MRV",
    "bt_mrv_fc": "BT + MRV + FC",
}
METHOD_SHORT: dict[str, str] = {
    "bt": "BT",
    "bt_mrv": "MRV",
    "bt_mrv_fc": "FC",
}
METHOD_COLORS: dict[str, str] = {method: PALETTE[idx] for idx, method in enumerate(METHOD_ORDER)}

LEVEL_ORDER: tuple[str, ...] = ("low", "high")
LEVEL_PARAMS: dict[str, tuple[float, float, float]] = {
    # (precedence_p, window_p, eligibility_p)
    "low": (0.1, 0.2, 0.1),
    "high": (0.25, 0.4, 0.3),
}
LEVEL_LABELS_VI: dict[str, str] = {
    "low": "Mức ràng buộc thấp (low)",
    "high": "Mức ràng buộc cao (high)",
}

_GRID_SIZE = 10
_FULL_TASKS: tuple[int, ...] = (4, 6, 8, 10, 12)
_FULL_ROBOTS: tuple[int, ...] = (2, 3, 4)
_FULL_SEEDS = 30
_FULL_TIME_LIMIT_S = 10.0

_QUICK_TASKS: tuple[int, ...] = (4, 6)
_QUICK_SEEDS = 3
_QUICK_TIME_LIMIT_S = 2.0


def _instance_seed(
    base_seed: int,
    family: str,
    n_tasks: int,
    n_robots: int,
    level: str,
    idx: int,
) -> int:
    """Tính seed tất định, không va chạm cho một instance của Exp 2."""
    fam_code = 1 if family == "tasks" else 2
    lvl_code = 0 if level == "low" else 1
    return (
        base_seed * 1_000_000
        + fam_code * 100_000
        + n_tasks * 1_000
        + n_robots * 100
        + lvl_code * 50
        + idx
    )


def _count_constraints(instance: Instance) -> int:
    """Đếm tổng số ràng buộc đang kích hoạt trên instance (thứ tự, cửa sổ, robot, nghỉ slot)."""
    n_precedence = sum(len(task.after) for task in instance.tasks)
    n_windows = sum(1 for task in instance.tasks if task.window != (1, instance.m))
    n_eligibility = sum(1 for task in instance.tasks if len(task.eligible) < len(instance.robots))
    n_unavailable = sum(instance.m - len(robot.available) for robot in instance.robots)
    return n_precedence + n_windows + n_eligibility + n_unavailable


def _configs(quick: bool) -> list[tuple[str, int, int, int]]:
    """Liệt kê danh sách cấu hình ``(family, n_tasks, n_robots, n_slots)`` cho chế độ chạy."""
    if quick:
        return [("tasks", n_tasks, 2, math.ceil(n_tasks / 2) + 1) for n_tasks in _QUICK_TASKS]

    configs = [("tasks", n_tasks, 2, math.ceil(n_tasks / 2) + 1) for n_tasks in _FULL_TASKS]
    configs.extend(
        ("robots", 8, n_robots, math.ceil(8 / n_robots) + 1) for n_robots in _FULL_ROBOTS
    )
    return configs


def run(quick: bool = False, seed: int = 0) -> pd.DataFrame:
    """Chạy Experiment 2 cho cả 3 phương pháp CSP và trả về DataFrame kết quả (§16.2, §8).

    Bảng chặng (``build_leg_table`` bằng A*) và bài toán CSP (``build_base_csp``) được dựng
    một lần cho mỗi instance ngoài phép đo ``time_ms`` của ``warehouse.csp.solve``.
    """
    n_seeds = _QUICK_SEEDS if quick else _FULL_SEEDS
    time_limit_s = _QUICK_TIME_LIMIT_S if quick else _FULL_TIME_LIMIT_S

    rows: list[dict[str, object]] = []

    for family, n_tasks, n_robots, n_slots in _configs(quick):
        for level in LEVEL_ORDER:
            prec_p, win_p, elig_p = LEVEL_PARAMS[level]
            for idx in range(n_seeds):
                inst_seed = _instance_seed(seed, family, n_tasks, n_robots, level, idx)
                inst = base_instance(
                    inst_seed,
                    size=_GRID_SIZE,
                    n_tasks=n_tasks,
                    n_robots=n_robots,
                    n_slots=n_slots,
                    precedence_p=prec_p,
                    window_p=win_p,
                    eligibility_p=elig_p,
                )
                legs = build_leg_table(inst, "astar")
                csp = build_base_csp(inst, legs)
                n_constraints = _count_constraints(inst)
                empty_domains = sum(1 for dom in csp.domains.values() if not dom)
                instance_id = f"exp2-{family}-t{n_tasks}-r{n_robots}-{level}-s{inst_seed}"

                for method in METHOD_ORDER:
                    res = solve(csp, method, time_limit_s=time_limit_s)
                    rows.append(
                        {
                            "exp": "exp2",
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
                            "level": level,
                            "n_constraints": n_constraints,
                            "empty_domains": empty_domains,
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


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    """Tổng hợp Exp 2 theo ``(family, family_value, level, algo_or_method)`` (§16.2, §8).

    Gắn thêm đại lượng vô hướng ``status_disagreements`` vào ``summary.attrs``.
    """
    work = df.copy()
    work["family_value"] = work["n_tasks"].where(work["family"] == "tasks", work["n_robots"])
    work["calls"] = work["calls"].astype(float)
    work["backtracks"] = work["backtracks"].astype(float)
    work["time_ms"] = work["time_ms"].astype(float)
    work["_trivial"] = work["empty_domains"].astype(int) > 0

    summary = (
        work.groupby(
            ["family", "family_value", "n_tasks", "n_robots", "n_slots", "level", "algo_or_method"],
            sort=False,
        )
        .agg(
            n_instances=("status", "size"),
            share_solved=("status", lambda s: float((s == "solved").mean())),
            share_infeasible=("status", lambda s: float((s == "infeasible").mean())),
            share_timeout=("status", lambda s: float((s == "timeout").mean())),
            share_trivial=("_trivial", "mean"),
            median_calls=("calls", "median"),
            mean_calls=("calls", "mean"),
            max_calls=("calls", "max"),
            median_backtracks=("backtracks", "median"),
            median_time_ms=("time_ms", "median"),
        )
        .reset_index()
    )

    fam_rank = {"tasks": 0, "robots": 1}
    lvl_rank = {lvl: idx for idx, lvl in enumerate(LEVEL_ORDER)}
    method_rank = {m: idx for idx, m in enumerate(METHOD_ORDER)}
    summary["_fam_rank"] = summary["family"].map(fam_rank).fillna(99)
    summary["_lvl_rank"] = summary["level"].map(lvl_rank).fillna(99)
    summary["_m_rank"] = summary["algo_or_method"].map(method_rank).fillna(99)
    summary = (
        summary.sort_values(
            ["_fam_rank", "family_value", "_lvl_rank", "_m_rank"],
            kind="mergesort",
        )
        .drop(columns=["_fam_rank", "_lvl_rank", "_m_rank"])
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

    summary.attrs["status_disagreements"] = status_disagreements(df)
    return summary


def plot(df: pd.DataFrame) -> list[Figure]:
    """Vẽ 3 biểu đồ Exp 2: lời gọi trung vị (log), thời gian trung vị, tỷ lệ trạng thái (§16.2)."""
    summary = summarize(df)
    tasks_sub = summary[summary["family"] == "tasks"]
    task_vals = sorted(int(v) for v in tasks_sub["n_tasks"].unique())

    # 1. Trung vị số lời gọi đệ quy theo số task (thang log / symlog để hiển thị đúng giá trị 0)
    fig_calls, axes_calls = new_figure(1, 2, figsize=(11.2, 4.4))
    for ax, level in zip(axes_calls, LEVEL_ORDER, strict=True):
        sub = tasks_sub[tasks_sub["level"] == level]
        has_zero = bool((sub["median_calls"] <= 0).any()) if not sub.empty else False
        for method in METHOD_ORDER:
            d = sub[sub["algo_or_method"] == method].set_index("n_tasks")
            xs = [v for v in task_vals if v in d.index]
            ys = [float(d.loc[v, "median_calls"]) for v in xs]
            if xs:
                ax.plot(
                    xs,
                    ys,
                    marker="o",
                    linewidth=2.0,
                    markersize=6,
                    color=METHOD_COLORS[method],
                    label=METHOD_LABELS[method],
                )
        if has_zero:
            ax.set_yscale("symlog", linthresh=1.0)
            ax.set_ylim(bottom=-0.1)
        else:
            ax.set_yscale("log")
        ax.set_xticks(task_vals, [str(v) for v in task_vals])
        ax.set_xlabel("Số task (2 robot)")
        ax.set_ylabel("Trung vị số lời gọi đệ quy (thang log)")
        ax.set_title(LEVEL_LABELS_VI[level], fontsize=11, fontweight="bold")
        style_axes(ax)
    axes_calls[0].legend(frameon=False, fontsize=9, loc="upper left")
    fig_calls.suptitle(
        "Exp 2 — Trung vị số lời gọi đệ quy theo số task và phương pháp CSP",
        fontsize=12,
        y=1.02,
    )
    fig_calls.tight_layout()

    # 2. Trung vị thời gian giải (ms) theo số task
    fig_time, axes_time = new_figure(1, 2, figsize=(11.2, 4.4))
    for ax, level in zip(axes_time, LEVEL_ORDER, strict=True):
        sub = tasks_sub[tasks_sub["level"] == level]
        for method in METHOD_ORDER:
            d = sub[sub["algo_or_method"] == method].set_index("n_tasks")
            xs = [v for v in task_vals if v in d.index]
            ys = [max(float(d.loc[v, "median_time_ms"]), 1e-4) for v in xs]
            if xs:
                ax.plot(
                    xs,
                    ys,
                    marker="s",
                    linewidth=2.0,
                    markersize=6,
                    color=METHOD_COLORS[method],
                    label=METHOD_LABELS[method],
                )
        ax.set_yscale("log")
        ax.set_xticks(task_vals, [str(v) for v in task_vals])
        ax.set_xlabel("Số task (2 robot)")
        ax.set_ylabel("Trung vị thời gian giải (ms, thang log)")
        ax.set_title(LEVEL_LABELS_VI[level], fontsize=11, fontweight="bold")
        style_axes(ax)
    axes_time[0].legend(frameon=False, fontsize=9, loc="upper left")
    fig_time.suptitle(
        "Exp 2 — Trung vị thời gian giải CSP theo số task",
        fontsize=12,
        y=1.02,
    )
    fig_time.tight_layout()

    # 3. Biểu đồ cột chồng tỷ lệ trạng thái (solved / infeasible / timeout)
    families = [f for f in ("tasks", "robots") if f in set(summary["family"])]
    n_rows = len(families)
    fig_status, axes_raw = new_figure(
        n_rows,
        2,
        figsize=(12.2, 4.2 * n_rows),
        squeeze=False,
    )
    for row_idx, family in enumerate(families):
        fam_df = summary[summary["family"] == family]
        fam_vals = sorted(int(v) for v in fam_df["family_value"].unique())
        prefix = "T" if family == "tasks" else "R"
        fam_title = (
            "Họ thay đổi số task (2 robot)"
            if family == "tasks"
            else "Họ thay đổi số robot (8 task)"
        )

        for col_idx, level in enumerate(LEVEL_ORDER):
            ax = axes_raw[row_idx][col_idx]
            sub = fam_df[fam_df["level"] == level]

            positions: list[float] = []
            tick_labels: list[str] = []
            solved_vals: list[float] = []
            infeas_vals: list[float] = []
            timeout_vals: list[float] = []

            cursor = 0.0
            for val in fam_vals:
                for method in METHOD_ORDER:
                    row_match = sub[
                        (sub["family_value"] == val) & (sub["algo_or_method"] == method)
                    ]
                    if row_match.empty:
                        continue
                    r0 = row_match.iloc[0]
                    positions.append(cursor)
                    tick_labels.append(f"{prefix}{val}\n{METHOD_SHORT[method]}")
                    solved_vals.append(float(r0["share_solved"]))
                    infeas_vals.append(float(r0["share_infeasible"]))
                    timeout_vals.append(float(r0["share_timeout"]))
                    cursor += 1.0
                cursor += 0.65

            bar_w = 0.78
            bottoms_inf = solved_vals
            bottoms_to = [a + b for a, b in zip(solved_vals, infeas_vals, strict=True)]

            ax.bar(
                positions,
                solved_vals,
                width=bar_w,
                color=STATUS_COLORS["solved"],
                label="Khả thi (solved)",
            )
            ax.bar(
                positions,
                infeas_vals,
                width=bar_w,
                bottom=bottoms_inf,
                color=STATUS_COLORS["infeasible"],
                label="Vô nghiệm (infeasible)",
            )
            ax.bar(
                positions,
                timeout_vals,
                width=bar_w,
                bottom=bottoms_to,
                color=STATUS_COLORS["timeout"],
                label="Hết thời gian (timeout)",
            )
            ax.set_ylim(0.0, 1.05)
            ax.set_xticks(positions, tick_labels, fontsize=7.5)
            ax.set_ylabel("Tỷ lệ trạng thái")
            ax.set_title(
                f"{fam_title} — {LEVEL_LABELS_VI[level]}", fontsize=10.5, fontweight="bold"
            )
            style_axes(ax)

    handles, labels = axes_raw[0][0].get_legend_handles_labels()
    fig_status.suptitle("Exp 2 — Phân bố trạng thái giải CSP (cột chồng)", fontsize=12, y=0.99)
    fig_status.legend(
        handles,
        labels,
        frameon=False,
        fontsize=9.5,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.945 if n_rows > 1 else 0.92),
        ncol=3,
    )
    fig_status.tight_layout(rect=(0.0, 0.0, 1.0, 0.91 if n_rows > 1 else 0.86))

    return [fig_calls, fig_time, fig_status]


def main(argv: Sequence[str] | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Điểm vào dòng lệnh: chạy Exp 2, lưu CSV/PNG và in bảng tóm tắt (ARCHITECTURE §8)."""
    args = parse_args(
        argv,
        description="Experiment 2 — So sánh 3 phương pháp giải CSP Base.",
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
    min_share_solved = float(summary_df["share_solved"].min()) if not summary_df.empty else 0.0

    mode_label = "nhanh (quick)" if args.quick else "đầy đủ (full)"
    print(f"[Exp 2 — {mode_label}] Hoàn thành sau {elapsed_s:.2f}s ({len(raw_df)} lượt giải).")
    print(f"  CSV: {raw_path.name}, {sum_path.name}")
    print(f"  PNG: {', '.join(p.name for p in fig_paths)}")
    print(
        f"  Kiểm tra nhất quán kết luận (status_disagreements): {disagreements}  |  "
        f"Tỷ lệ khả thi nhỏ nhất (min share_solved): {min_share_solved:.4f}"
    )
    print(summary_df.to_string(index=False))
    return raw_df, summary_df


if __name__ == "__main__":
    main()
