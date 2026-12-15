"""Experiment 4+ — Bật/tắt từng ràng buộc và cơ chế kiểm tra (ablation, đặc tả §16.2).

Trên 30 instance Base + pin 10×10 **khả thi ở bản Base** (5 task, 2 robot, 3 slot, 1–2 trạm,
``b_max_factor = 0.7``), so sánh cấu hình mặc định với 4 phép bật/tắt đơn lẻ:
- ``refill = on``: pin đầy lại ``B_max`` mỗi slot (loại bỏ ràng buộc pin theo chuỗi C5);
- ``c4_station = off``: bỏ ràng buộc độc quyền trạm C4 (``drop_station=True``);
- ``modes = charge_only``: chỉ giữ chế độ ``direct`` cho task, chỉ sạc bằng slot ``charge(k)``;
- ``partial_check = off``: tắt kiểm tra ``BATTERY_OK`` trên phép gán dở dang (chỉ kiểm ở lá).

Công thức seed và bộ lọc Base-feasible (ARCHITECTURE §8, MS11 fix round 1):
    Rút lần lượt ``idx = 0, 1, 2, …`` với ``inst_seed = base_seed * 1_000_000 + 400_000 + idx``
    và ``n_stations = 1 if idx % 2 == 0 else 2`` tính theo **chỉ số lượt rút** ``idx``; bỏ qua
    các lượt rút có CSP Base không đạt ``solved`` (kiểm bằng ``bt_mrv_fc`` ngoài phép đo) cho tới
    khi đủ 30 instance (bản nhanh: 4). Số lượt bỏ qua được lưu tại
    ``summary.attrs["skipped_base_infeasible"]``.

Chạy dòng lệnh:
    uv run python -m experiments.exp4p_ablation [--quick] [--seed 0]
"""

from __future__ import annotations

import math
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
from warehouse.csp import METHODS, solve
from warehouse.generator import energy_instance
from warehouse.models import CSP, Instance, LegTable
from warehouse.planner import with_refill
from warehouse.scheduling import build_base_csp
from warehouse.scheduling_energy import build_energy_csp
from warehouse.search import build_leg_table

NAME = "exp4p_ablation"
EXTRA_COLUMNS: tuple[str, ...] = (
    "toggle",
    "toggle_value",
    "n_stations",
    "B_max",
    "empty_domains",
)
CHART_NAMES: tuple[str, ...] = ("solved", "cost")

METHOD_ORDER: tuple[str, ...] = tuple(METHODS)
METHOD_LABELS: dict[str, str] = {
    "bt": "Backtracking",
    "bt_mrv": "BT + MRV",
    "bt_mrv_fc": "BT + MRV + FC",
    "mac": "MAC (AC-3)",
}
METHOD_COLORS: dict[str, str] = {method: PALETTE[idx] for idx, method in enumerate(METHOD_ORDER)}
_FULL_METHODS: tuple[str, ...] = METHOD_ORDER
_QUICK_METHODS: tuple[str, ...] = ("bt_mrv_fc",)

VARIANTS: tuple[tuple[str, str], ...] = (
    ("default", "default"),
    ("refill", "on"),
    ("c4_station", "off"),
    ("modes", "charge_only"),
    ("partial_check", "off"),
)
VARIANT_LABELS_VI: dict[tuple[str, str], str] = {
    ("default", "default"): "Mặc định\n(đủ ràng buộc)",
    ("refill", "on"): "Bật refill\n(bỏ chuỗi C5)",
    ("c4_station", "off"): "Tắt C4\n(bỏ tranh trạm)",
    ("modes", "charge_only"): "Chỉ sạc riêng\n(direct only)",
    ("partial_check", "off"): "Tắt kiểm tra\ndở dang",
}
VARIANT_COLORS: dict[tuple[str, str], str] = {
    ("default", "default"): PALETTE[0],
    ("refill", "on"): PALETTE[2],
    ("c4_station", "off"): PALETTE[3],
    ("modes", "charge_only"): PALETTE[1],
    ("partial_check", "off"): PALETTE[4],
}

_GRID_SIZE = 10
_N_TASKS = 5
_N_ROBOTS = 2
_N_SLOTS = 3
_B_MAX_FACTOR = 0.7

_SEED_STRIDE = 1_000_000
_SEED_OFFSET = 400_000
_MAX_DRAW_MULTIPLIER = 100

_FULL_SEEDS = 30
_FULL_TIME_LIMIT_S = 10.0

_QUICK_SEEDS = 4
_QUICK_TIME_LIMIT_S = 2.0


def _instance_seed(base_seed: int, idx: int) -> int:
    """Tính seed tất định cho lượt rút ``idx`` của Exp 4+."""
    return base_seed * _SEED_STRIDE + _SEED_OFFSET + idx


def _infer_skipped_draws(df: pd.DataFrame) -> int:
    """Suy ra số lượt rút Base-infeasible đã bỏ qua từ cột ``seed`` khi đọc lại từ CSV."""
    if df.empty:
        return 0
    unique_seeds = sorted({int(s) for s in df["seed"].unique()})
    base_seed = (unique_seeds[0] - _SEED_OFFSET) // _SEED_STRIDE
    base_origin = base_seed * _SEED_STRIDE + _SEED_OFFSET
    idxs = [s - base_origin for s in unique_seeds]
    return max(0, (max(idxs) + 1) - len(idxs))


def _build_variant_csp(
    instance: Instance,
    legs: LegTable,
    toggle: str,
    toggle_value: str,
) -> CSP:
    """Dựng bài toán CSP tương ứng với một cấu hình bật/tắt của Exp 4+ (MS11 §4.5)."""
    if (toggle, toggle_value) == ("default", "default"):
        return build_energy_csp(instance, legs)
    if (toggle, toggle_value) == ("refill", "on"):
        return build_energy_csp(with_refill(instance, True), legs)
    if (toggle, toggle_value) == ("c4_station", "off"):
        return build_energy_csp(instance, legs, drop_station=True)
    if (toggle, toggle_value) == ("modes", "charge_only"):
        return build_energy_csp(instance, legs, modes=("direct",))
    if (toggle, toggle_value) == ("partial_check", "off"):
        return build_energy_csp(instance, legs, partial_check=False)
    raise ValueError(f"Cấu hình toggle không hỗ trợ: ({toggle!r}, {toggle_value!r}).")


def run(
    quick: bool = False,
    seed: int = 0,
    *,
    methods: Sequence[str] | None = None,
) -> pd.DataFrame:
    """Chạy Experiment 4+ trên các instance Base-feasible với 4 phép bật/tắt (MS11 §4.5).

    Rút lần lượt ``idx = 0, 1, 2, …`` với ``n_stations = 1 if idx % 2 == 0 else 2`` theo chỉ số
    lượt rút và ``b_max_factor = 0.7``; bỏ qua các lượt rút có CSP Base không đạt ``solved``
    (kiểm bằng ``bt_mrv_fc`` ngoài phép đo) cho tới khi đủ 30 instance (bản nhanh: 4).
    Bảng chặng được tính một lần mỗi instance ngoài phép đo thời gian giải CSP.
    """
    target_instances = _QUICK_SEEDS if quick else _FULL_SEEDS
    time_limit_s = _QUICK_TIME_LIMIT_S if quick else _FULL_TIME_LIMIT_S
    run_methods = (
        tuple(methods) if methods is not None else (_QUICK_METHODS if quick else _FULL_METHODS)
    )

    rows: list[dict[str, object]] = []
    kept = 0
    skipped = 0
    idx = 0
    max_draws = target_instances * _MAX_DRAW_MULTIPLIER

    while kept < target_instances:
        if idx >= max_draws:
            raise RuntimeError(
                f"Không tìm đủ {target_instances} instance Base-feasible cho Exp 4+ "
                f"sau {max_draws} lượt rút (seed={seed})."
            )
        inst_seed = _instance_seed(seed, idx)
        n_stations = 1 if idx % 2 == 0 else 2
        idx += 1

        inst = energy_instance(
            inst_seed,
            size=_GRID_SIZE,
            n_tasks=_N_TASKS,
            n_robots=_N_ROBOTS,
            n_slots=_N_SLOTS,
            n_stations=n_stations,
            b_max_factor=_B_MAX_FACTOR,
        )
        legs = build_leg_table(inst, "astar")
        base_res = solve(build_base_csp(inst, legs), "bt_mrv_fc", time_limit_s=time_limit_s)
        if base_res.status != "solved":
            skipped += 1
            continue

        kept += 1
        b_max = inst.robots[0].B_max
        instance_id = f"exp4p-k{n_stations}-s{inst_seed}"

        for toggle, toggle_value in VARIANTS:
            csp = _build_variant_csp(inst, legs, toggle, toggle_value)
            empty_domains = sum(1 for dom in csp.domains.values() if not dom)
            for method in run_methods:
                res = solve(csp, method, time_limit_s=time_limit_s)
                rows.append(
                    {
                        "exp": "exp4p",
                        "instance_id": instance_id,
                        "seed": inst_seed,
                        "size": _GRID_SIZE,
                        "algo_or_method": method,
                        "status": res.status,
                        "calls": res.calls,
                        "backtracks": res.backtracks,
                        "time_ms": res.time_ms,
                        "toggle": toggle,
                        "toggle_value": toggle_value,
                        "n_stations": n_stations,
                        "B_max": b_max,
                        "empty_domains": empty_domains,
                    }
                )

    out = ordered(pd.DataFrame(rows), EXTRA_COLUMNS)
    out.attrs["skipped_base_infeasible"] = skipped
    return out


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    """Tổng hợp Exp 4+ theo ``(algo_or_method, toggle, toggle_value)`` kèm chênh lệch vs mặc định.

    Gắn ``hardest_constraint`` (ràng buộc làm bài toán khó nhất kèm số liệu) vào ``summary.attrs``.
    """
    work = df.copy()
    work["calls"] = work["calls"].astype(float)
    work["backtracks"] = work["backtracks"].astype(float)
    work["time_ms"] = work["time_ms"].astype(float)
    work["_trivial"] = work["empty_domains"].astype(int) > 0

    summary = (
        work.groupby(["algo_or_method", "toggle", "toggle_value"], sort=False)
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
            mean_backtracks=("backtracks", "mean"),
            median_time_ms=("time_ms", "median"),
            mean_time_ms=("time_ms", "mean"),
        )
        .reset_index()
    )
    summary["pct_solved"] = (summary["share_solved"] * 100.0).round(2)

    method_rank = {m: idx for idx, m in enumerate(METHOD_ORDER)}
    variant_rank = {v: idx for idx, v in enumerate(VARIANTS)}
    summary["_m_rank"] = summary["algo_or_method"].map(method_rank).fillna(99)
    summary["_v_rank"] = [
        variant_rank.get((str(r["toggle"]), str(r["toggle_value"])), 99)
        for _, r in summary.iterrows()
    ]
    summary = (
        summary.sort_values(["_m_rank", "_v_rank"], kind="mergesort")
        .drop(columns=["_m_rank", "_v_rank"])
        .reset_index(drop=True)
    )

    # Tính chênh lệch và tỷ số so với cấu hình mặc định của cùng phương pháp.
    defaults: dict[str, pd.Series] = {}
    for _, row in summary[summary["toggle"] == "default"].iterrows():
        defaults[str(row["algo_or_method"])] = row

    delta_pct: list[float] = []
    delta_med_bt: list[float] = []
    delta_mean_bt: list[float] = []
    delta_med_ms: list[float] = []
    time_ratio: list[float] = []
    for _, row in summary.iterrows():
        base_row = defaults.get(str(row["algo_or_method"]))
        if base_row is None:
            delta_pct.append(math.nan)
            delta_med_bt.append(math.nan)
            delta_mean_bt.append(math.nan)
            delta_med_ms.append(math.nan)
            time_ratio.append(math.nan)
            continue
        delta_pct.append(float(row["pct_solved"]) - float(base_row["pct_solved"]))
        delta_med_bt.append(float(row["median_backtracks"]) - float(base_row["median_backtracks"]))
        delta_mean_bt.append(float(row["mean_backtracks"]) - float(base_row["mean_backtracks"]))
        delta_med_ms.append(float(row["median_time_ms"]) - float(base_row["median_time_ms"]))
        base_ms = float(base_row["median_time_ms"])
        time_ratio.append(float(row["median_time_ms"]) / base_ms if base_ms > 0 else math.nan)

    summary["delta_pct_solved"] = [round(v, 2) if not math.isnan(v) else v for v in delta_pct]
    summary["delta_median_backtracks"] = [
        round(v, 2) if not math.isnan(v) else v for v in delta_med_bt
    ]
    summary["delta_mean_backtracks"] = [
        round(v, 2) if not math.isnan(v) else v for v in delta_mean_bt
    ]
    summary["delta_median_time_ms"] = [
        round(v, 4) if not math.isnan(v) else v for v in delta_med_ms
    ]
    summary["time_ratio_vs_default"] = [round(v, 3) if not math.isnan(v) else v for v in time_ratio]

    col_order = [
        "algo_or_method",
        "toggle",
        "toggle_value",
        "n_instances",
        "pct_solved",
        "delta_pct_solved",
        "share_infeasible",
        "share_timeout",
        "share_trivial",
        "median_calls",
        "mean_calls",
        "max_calls",
        "median_backtracks",
        "delta_median_backtracks",
        "mean_backtracks",
        "delta_mean_backtracks",
        "median_time_ms",
        "delta_median_time_ms",
        "time_ratio_vs_default",
        "mean_time_ms",
    ]
    summary = summary[col_order]
    for col in ("share_infeasible", "share_timeout", "share_trivial"):
        summary[col] = summary[col].round(4)
    for col in ("median_calls", "mean_calls", "median_backtracks", "mean_backtracks"):
        summary[col] = summary[col].round(2)
    summary["max_calls"] = summary["max_calls"].astype(int)
    for col in ("median_time_ms", "mean_time_ms"):
        summary[col] = summary[col].round(4)

    # Xác định ràng buộc làm bài toán khó nhất trên phương pháp tham chiếu bt_mrv_fc (MS11 fix 1):
    # Chỉ xét các phép bỏ ràng buộc (refill=on, c4_station=off) và chọn phép làm tăng % khả thi
    # nhiều nhất; các phép mô hình/bộ giải (modes=charge_only, partial_check=off) lưu riêng tại
    # summary.attrs["effort_toggles"].
    ref_method = "bt_mrv_fc" if "bt_mrv_fc" in defaults else str(summary["algo_or_method"].iloc[0])
    ref_sub = summary[summary["algo_or_method"] == ref_method]

    def _toggle_metrics(row: pd.Series) -> dict[str, object]:
        return {
            "method": ref_method,
            "toggle": str(row["toggle"]),
            "toggle_value": str(row["toggle_value"]),
            "delta_pct_solved": float(row["delta_pct_solved"]),
            "delta_median_backtracks": float(row["delta_median_backtracks"]),
            "delta_mean_backtracks": float(row["delta_mean_backtracks"]),
            "delta_median_time_ms": float(row["delta_median_time_ms"]),
            "time_ratio_vs_default": float(row["time_ratio_vs_default"]),
        }

    removal_rows = ref_sub[ref_sub["toggle"].isin(["refill", "c4_station"])]
    hardest_info: dict[str, object] = {}
    if not removal_rows.empty:
        top_row = removal_rows.sort_values(
            ["delta_pct_solved", "delta_mean_backtracks", "time_ratio_vs_default"],
            ascending=[False, True, True],
            kind="mergesort",
        ).iloc[0]
        hardest_info = _toggle_metrics(top_row)

    effort_toggles: dict[str, dict[str, object]] = {}
    for _, row in ref_sub[ref_sub["toggle"].isin(["modes", "partial_check"])].iterrows():
        effort_toggles[str(row["toggle"])] = _toggle_metrics(row)

    summary.attrs["hardest_constraint"] = hardest_info
    summary.attrs["effort_toggles"] = effort_toggles
    summary.attrs["skipped_base_infeasible"] = (
        int(df.attrs["skipped_base_infeasible"])
        if "skipped_base_infeasible" in df.attrs
        else _infer_skipped_draws(df)
    )
    return summary


def plot(df: pd.DataFrame) -> list[Figure]:
    """Vẽ 2 biểu đồ Exp 4+: % khả thi và chi phí tìm kiếm (backtrack & thời gian) (§4.5)."""
    summary = summarize(df)
    methods = [m for m in METHOD_ORDER if m in set(summary["algo_or_method"])]
    ref_method = "bt_mrv_fc" if "bt_mrv_fc" in methods else methods[0]
    sub = summary[summary["algo_or_method"] == ref_method].reset_index(drop=True)

    keys = [(str(r["toggle"]), str(r["toggle_value"])) for _, r in sub.iterrows()]
    x_pos = list(range(len(keys)))
    x_labels = [VARIANT_LABELS_VI.get(k, f"{k[0]}={k[1]}") for k in keys]
    colors = [VARIANT_COLORS.get(k, PALETTE[0]) for k in keys]

    # 1. Tỷ lệ khả thi (% solved) và chênh lệch so với mặc định
    fig_solved, ax_s = new_figure(1, 1, figsize=(9.2, 4.5))
    pcts = [float(v) for v in sub["pct_solved"]]
    deltas = [float(v) for v in sub["delta_pct_solved"]]
    bars = ax_s.bar(x_pos, pcts, width=0.58, color=colors)
    for bar, pct, delta, key in zip(bars, pcts, deltas, keys, strict=True):
        if key == ("default", "default"):
            label_txt = f"{pct:.1f}%"
        else:
            sign = "+" if delta >= 0 else ""
            label_txt = f"{pct:.1f}%\n({sign}{delta:.1f} điểm %)"
        ax_s.text(
            bar.get_x() + bar.get_width() / 2,
            pct + 2.0,
            label_txt,
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
        )
    ax_s.set_ylim(0.0, 118.0)
    ax_s.set_xticks(x_pos, x_labels, fontsize=8.5)
    ax_s.set_ylabel("Tỷ lệ instance khả thi (%)")
    ax_s.set_title(
        f"Exp 4+ — Ảnh hưởng của từng ràng buộc tới tỷ lệ khả thi ({ref_method})",
        fontsize=11.5,
        fontweight="bold",
    )
    style_axes(ax_s)
    fig_solved.tight_layout()

    # 2. Backtrack và thời gian giải (theo tất cả phương pháp có mặt hoặc đơn phương pháp)
    fig_cost, axes_cost = new_figure(1, 2, figsize=(12.2, 4.7))
    ax_bt, ax_ms = axes_cost[0], axes_cost[1]

    if len(methods) > 1:
        n_m = len(methods)
        bar_w = 0.72 / n_m
        for m_idx, method in enumerate(methods):
            m_sub = summary[summary["algo_or_method"] == method].set_index(
                ["toggle", "toggle_value"]
            )
            offsets = [x + (m_idx - (n_m - 1) / 2) * bar_w for x in x_pos]
            mean_bts = [float(m_sub.loc[k, "mean_backtracks"]) for k in keys]
            med_ms_vals = [max(float(m_sub.loc[k, "median_time_ms"]), 1e-4) for k in keys]
            ax_bt.bar(
                offsets,
                mean_bts,
                width=bar_w,
                color=METHOD_COLORS[method],
                label=METHOD_LABELS.get(method, method),
            )
            ax_ms.bar(
                offsets,
                med_ms_vals,
                width=bar_w,
                color=METHOD_COLORS[method],
                label=METHOD_LABELS.get(method, method),
            )
        ax_bt.set_yscale("symlog", linthresh=1.0)
        ax_bt.set_ylim(bottom=0.0)
        ax_bt.set_xticks(x_pos, x_labels, fontsize=8.0)
        ax_bt.set_ylabel("Số backtrack trung bình (thang symlog)")
        ax_bt.set_title(
            "Backtrack trung bình theo biến thể và phương pháp", fontsize=10.5, fontweight="bold"
        )
        style_axes(ax_bt)

        ax_ms.set_yscale("log")
        ax_ms.set_xticks(x_pos, x_labels, fontsize=8.0)
        ax_ms.set_ylabel("Trung vị thời gian giải (ms, thang log)")
        ax_ms.set_title(
            "Thời gian giải trung vị theo biến thể và phương pháp", fontsize=10.5, fontweight="bold"
        )
        style_axes(ax_ms)
        handles_c, labels_c = ax_bt.get_legend_handles_labels()
        fig_cost.suptitle(
            "Exp 4+ — So sánh độ khó tìm kiếm khi bật/tắt ràng buộc (cả 3 phương pháp CSP)",
            fontsize=12,
            y=0.99,
        )
        fig_cost.legend(
            handles_c,
            labels_c,
            frameon=False,
            fontsize=9,
            loc="upper center",
            bbox_to_anchor=(0.5, 0.92),
            ncol=len(labels_c),
        )
        fig_cost.tight_layout(rect=(0.0, 0.0, 1.0, 0.86))
        return [fig_solved, fig_cost]
    else:
        med_bt = [float(v) for v in sub["median_backtracks"]]
        mean_bt = [float(v) for v in sub["mean_backtracks"]]
        bar_w = 0.36
        ax_bt.bar(
            [x - bar_w / 2 for x in x_pos],
            med_bt,
            width=bar_w,
            color=colors,
            alpha=0.92,
            label="Trung vị backtrack",
        )
        ax_bt.bar(
            [x + bar_w / 2 for x in x_pos],
            mean_bt,
            width=bar_w,
            color=colors,
            alpha=0.42,
            hatch="//",
            edgecolor="#334155",
            linewidth=0.6,
            label="Trung bình backtrack",
        )
        ax_bt.set_yscale("symlog", linthresh=1.0)
        ax_bt.set_ylim(bottom=0.0)
        ax_bt.set_xticks(x_pos, x_labels, fontsize=8.0)
        ax_bt.set_ylabel("Số backtrack (thang symlog)")
        ax_bt.set_title("Backtrack trung vị và trung bình", fontsize=10.5, fontweight="bold")
        ax_bt.legend(frameon=False, fontsize=8.5, loc="upper left")
        style_axes(ax_bt)

        med_ms = [max(float(v), 1e-4) for v in sub["median_time_ms"]]
        ratios = [float(v) for v in sub["time_ratio_vs_default"]]
        bars_ms = ax_ms.bar(x_pos, med_ms, width=0.56, color=colors)
        for bar, val, ratio, key in zip(bars_ms, med_ms, ratios, keys, strict=True):
            lbl = (
                f"{val:.2f} ms"
                if key == ("default", "default")
                else f"{val:.2f} ms\n({ratio:.2f}×)"
            )
            ax_ms.text(
                bar.get_x() + bar.get_width() / 2,
                val * 1.15,
                lbl,
                ha="center",
                va="bottom",
                fontsize=8.0,
            )
        ax_ms.set_yscale("log")
        ax_ms.set_ylim(top=max(med_ms) * 4.5 if med_ms else 10.0)
        ax_ms.set_xticks(x_pos, x_labels, fontsize=8.0)
        ax_ms.set_ylabel("Trung vị thời gian giải (ms, thang log)")
        ax_ms.set_title("Thời gian giải trung vị so với mặc định", fontsize=10.5, fontweight="bold")
        style_axes(ax_ms)
        fig_cost.suptitle(
            f"Exp 4+ — So sánh độ khó tìm kiếm khi bật/tắt ràng buộc ({ref_method})",
            fontsize=12,
            y=1.02,
        )

    fig_cost.tight_layout()
    return [fig_solved, fig_cost]


def main(argv: Sequence[str] | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Điểm vào dòng lệnh: chạy Exp 4+, lưu CSV/PNG và in bảng tóm tắt (ARCHITECTURE §8)."""
    args = parse_args(
        argv,
        description="Experiment 4+ — Bật/tắt ràng buộc (ablation) trên CSP Base + pin.",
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

    hardest = summary_df.attrs["hardest_constraint"]
    effort = summary_df.attrs["effort_toggles"]
    skipped = summary_df.attrs["skipped_base_infeasible"]
    mode_label = "nhanh (quick)" if args.quick else "đầy đủ (full)"
    print(f"[Exp 4+ — {mode_label}] Hoàn thành sau {elapsed_s:.2f}s ({len(raw_df)} lượt giải).")
    print(f"  CSV: {raw_path.name}, {sum_path.name}")
    print(f"  PNG: {', '.join(p.name for p in fig_paths)}")
    print(f"  Lượt rút bỏ qua (Base-infeasible): {skipped}")
    if hardest:
        print(
            f"  Ràng buộc khó nhất (bỏ ràng buộc): {hardest['toggle']}={hardest['toggle_value']} "
            f"(Δ% solved = {hardest['delta_pct_solved']:+.1f} điểm %, "
            f"Δmean bt = {hardest['delta_mean_backtracks']:+.2f}, "
            f"tỷ số thời gian = {hardest['time_ratio_vs_default']:.3f}×)"
        )
    if effort:
        eff_parts = [
            f"{v['toggle']}={v['toggle_value']} "
            f"(Δ% solved = {v['delta_pct_solved']:+.1f} điểm %, "
            f"Δmean bt = {v['delta_mean_backtracks']:+.2f}, "
            f"tỷ số thời gian = {v['time_ratio_vs_default']:.3f}×)"
            for v in effort.values()
        ]
        print(f"  Biến thể mô hình / bộ giải: {'; '.join(eff_parts)}")
    print(summary_df.to_string(index=False))
    return raw_df, summary_df


if __name__ == "__main__":
    main()
