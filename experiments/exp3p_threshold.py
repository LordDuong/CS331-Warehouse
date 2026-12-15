"""Experiment 3+ — Quét ngưỡng dung lượng pin B_max và vùng khó nhất (đặc tả §12.2, §16.2).

Sinh 30 instance Base + pin 10×10 **khả thi ở bản Base** (4 task, 2 robot, 3 slot, 1 trạm sạc),
quét 15 mức hệ số ``α ∈ {0.5, 0.75, …, 4.0}`` với ``B_max = b0 = max(1, round(α × mean_rt))``,
giải bằng cả 3 phương pháp CSP (``bt``, ``bt_mrv``, ``bt_mrv_fc``, cộng ``mac`` nếu có). Kèm
toàn bộ các mốc kiểm chứng demo (``demo.ENERGY_CHECKPOINTS`` và quét demo không trạm
``B_max = 24…30``).

Công thức seed và bộ lọc Base-feasible (ARCHITECTURE §8, MS11 fix round 1):
    Rút lần lượt ``idx = 0, 1, 2, …`` với ``inst_seed = base_seed * 1_000_000 + 300_000 + idx``;
    bỏ qua các lượt rút có CSP Base không đạt ``solved`` (kiểm bằng ``bt_mrv_fc`` ngoài phép đo)
    cho tới khi đủ 30 instance (bản nhanh: 2). Số lượt bỏ qua được lưu tại
    ``summary.attrs["skipped_base_infeasible"]``.

Chạy dòng lệnh:
    uv run python -m experiments.exp3p_threshold [--quick] [--seed 0]
"""

from __future__ import annotations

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
from warehouse.demo import ENERGY_CHECKPOINTS, energy_default
from warehouse.generator import energy_instance
from warehouse.models import Instance
from warehouse.planner import with_battery, with_station_active
from warehouse.scheduling import build_base_csp
from warehouse.scheduling_energy import build_energy_csp
from warehouse.search import build_leg_table

NAME = "exp3p_threshold"
EXTRA_COLUMNS: tuple[str, ...] = ("case", "alpha", "B_max")
CHART_NAMES: tuple[str, ...] = ("feasible", "calls")

METHOD_ORDER: tuple[str, ...] = tuple(METHODS)
METHOD_LABELS: dict[str, str] = {
    "bt": "Backtracking",
    "bt_mrv": "BT + MRV",
    "bt_mrv_fc": "BT + MRV + FC",
    "mac": "MAC (AC-3)",
}
METHOD_COLORS: dict[str, str] = {method: PALETTE[idx] for idx, method in enumerate(METHOD_ORDER)}

_GRID_SIZE = 10
_N_TASKS = 4
_N_ROBOTS = 2
_N_SLOTS = 3
_N_STATIONS = 1

_FULL_ALPHAS: tuple[float, ...] = tuple(0.5 + 0.25 * k for k in range(15))
_FULL_SEEDS = 30
_FULL_TIME_LIMIT_S = 10.0

_QUICK_ALPHAS: tuple[float, ...] = (0.5, 1.0, 1.5, 2.0, 3.0)
_QUICK_SEEDS = 2
_QUICK_TIME_LIMIT_S = 2.0


_SEED_STRIDE = 1_000_000
_SEED_OFFSET = 300_000
_MAX_DRAW_MULTIPLIER = 100


def _instance_seed(base_seed: int, idx: int) -> int:
    """Tính seed tất định cho lượt rút ``idx`` của Exp 3+."""
    return base_seed * _SEED_STRIDE + _SEED_OFFSET + idx


def _infer_skipped_draws(rand_df: pd.DataFrame) -> int:
    """Suy ra số lượt rút Base-infeasible đã bỏ qua từ cột ``seed`` khi đọc lại từ CSV."""
    if rand_df.empty:
        return 0
    unique_seeds = sorted({int(s) for s in rand_df["seed"].unique()})
    base_seed = (unique_seeds[0] - _SEED_OFFSET) // _SEED_STRIDE
    base_origin = base_seed * _SEED_STRIDE + _SEED_OFFSET
    idxs = [s - base_origin for s in unique_seeds]
    return max(0, (max(idxs) + 1) - len(idxs))


def _mean_round_trip(instance: Instance, legs: dict) -> float:
    """Tính năng lượng đi-về trung bình (UCS/A*) của các task trong ``instance``."""
    rts: list[int] = []
    for task in instance.tasks:
        out_leg = legs[("depot", task.id)]
        back_leg = legs[(task.id, "depot")]
        if out_leg.energy is None or back_leg.energy is None:
            raise ValueError(f"Task '{task.id}' không liên thông với depot trong Exp 3+.")
        rts.append(out_leg.energy + back_leg.energy)
    return sum(rts) / len(rts)


def _demo_cases() -> list[tuple[str, str, Instance]]:
    """Dựng danh sách ``(instance_id, case, Instance)`` cho các mốc demo và quét B_max 24…30."""
    demo_base = energy_default()
    cp_by_id = {step.id: step for step in ENERGY_CHECKPOINTS}
    cases: list[tuple[str, str, Instance]] = []
    emitted_ids: set[str] = set()

    # Quét demo không trạm cho B_max = 24…30 (dùng trực tiếp checkpoint cho 27 và 28).
    for b_max in range(24, 31):
        cp_id = f"no-station-{b_max}"
        if cp_id in cp_by_id:
            inst = cp_by_id[cp_id].apply(demo_base)
            case_kind = "demo_checkpoint"
            emitted_ids.add(cp_id)
        else:
            inst = with_battery(with_station_active(demo_base, "K", False), B_max=b_max)
            case_kind = "demo_sweep"
        cases.append((f"demo-{cp_id}", case_kind, inst))

    # Các mốc khoảng cách trạm còn lại từ demo.ENERGY_CHECKPOINTS (station-x1, x2, x3).
    for step in ENERGY_CHECKPOINTS:
        if step.id in emitted_ids:
            continue
        cases.append((f"demo-{step.id}", "demo_checkpoint", step.apply(demo_base)))
        emitted_ids.add(step.id)

    return cases


def run(quick: bool = False, seed: int = 0) -> pd.DataFrame:
    """Chạy Experiment 3+ trên các instance ngẫu nhiên Base-feasible và mốc demo (MS11 §4.4).

    Rút lần lượt ``idx = 0, 1, 2, …``, bỏ qua các instance mà CSP Base không đạt ``solved``
    (kiểm bằng ``bt_mrv_fc`` ngoài phép đo) cho tới khi đủ số lượng mục tiêu (30 / quick 2).
    Bảng chặng được tính một lần cho mỗi instance cơ sở ngoài phép đo thời gian giải CSP.
    Các mốc demo (``no-station-24..30`` và ``station-x1..x3``) luôn có mặt ở cả hai chế độ.
    """
    alphas = _QUICK_ALPHAS if quick else _FULL_ALPHAS
    target_instances = _QUICK_SEEDS if quick else _FULL_SEEDS
    time_limit_s = _QUICK_TIME_LIMIT_S if quick else _FULL_TIME_LIMIT_S

    rows: list[dict[str, object]] = []

    # 1. Quét α trên các instance ngẫu nhiên khả thi ở bản Base
    kept = 0
    skipped = 0
    idx = 0
    max_draws = target_instances * _MAX_DRAW_MULTIPLIER
    while kept < target_instances:
        if idx >= max_draws:
            raise RuntimeError(
                f"Không tìm đủ {target_instances} instance Base-feasible cho Exp 3+ "
                f"sau {max_draws} lượt rút (seed={seed})."
            )
        inst_seed = _instance_seed(seed, idx)
        idx += 1

        base = energy_instance(
            inst_seed,
            size=_GRID_SIZE,
            n_tasks=_N_TASKS,
            n_robots=_N_ROBOTS,
            n_slots=_N_SLOTS,
            n_stations=_N_STATIONS,
        )
        legs = build_leg_table(base, "astar")
        base_res = solve(build_base_csp(base, legs), "bt_mrv_fc", time_limit_s=time_limit_s)
        if base_res.status != "solved":
            skipped += 1
            continue

        kept += 1
        mean_rt = _mean_round_trip(base, legs)

        for alpha in alphas:
            b_max = max(1, round(alpha * mean_rt))
            inst = with_battery(base, B_max=b_max)
            csp = build_energy_csp(inst, legs)
            instance_id = f"exp3p-a{round(alpha * 100):03d}-s{inst_seed}"

            for method in METHOD_ORDER:
                res = solve(csp, method, time_limit_s=time_limit_s)
                rows.append(
                    {
                        "exp": "exp3p",
                        "instance_id": instance_id,
                        "seed": inst_seed,
                        "size": _GRID_SIZE,
                        "algo_or_method": method,
                        "status": res.status,
                        "calls": res.calls,
                        "backtracks": res.backtracks,
                        "time_ms": res.time_ms,
                        "case": "random",
                        "alpha": alpha,
                        "B_max": b_max,
                    }
                )

    # 2. Các mốc kiểm chứng demo (ENERGY_CHECKPOINTS + quét không trạm B_max = 24…30)
    demo_base = energy_default()
    demo_base_legs = build_leg_table(demo_base, "astar")
    demo_mean_rt = _mean_round_trip(demo_base, demo_base_legs)

    for instance_id, case_kind, inst in _demo_cases():
        legs = (
            demo_base_legs
            if inst.grid == demo_base.grid
            and inst.energy is not None
            and tuple(s.cell for s in inst.energy.stations)
            == tuple(s.cell for s in (demo_base.energy.stations if demo_base.energy else ()))
            else build_leg_table(inst, "astar")
        )
        b_max = inst.robots[0].B_max
        assert b_max is not None
        alpha_val = round(b_max / demo_mean_rt, 4)
        csp = build_energy_csp(inst, legs)

        for method in METHOD_ORDER:
            res = solve(csp, method, time_limit_s=time_limit_s)
            rows.append(
                {
                    "exp": "exp3p",
                    "instance_id": instance_id,
                    "seed": "",
                    "size": len(inst.grid),
                    "algo_or_method": method,
                    "status": res.status,
                    "calls": res.calls,
                    "backtracks": res.backtracks,
                    "time_ms": res.time_ms,
                    "case": case_kind,
                    "alpha": alpha_val,
                    "B_max": b_max,
                }
            )

    out = ordered(pd.DataFrame(rows), EXTRA_COLUMNS)
    out.attrs["skipped_base_infeasible"] = skipped
    return out


def status_disagreements(df: pd.DataFrame) -> int:
    """Đếm số instance (gồm cả demo) có hai phương pháp không timeout cho kết luận trái ngược."""
    disagreements = 0
    for _, grp in df.groupby("instance_id", sort=True):
        conclusive = set(grp["status"]) - {"timeout"}
        if len(conclusive) > 1:
            disagreements += 1
    return disagreements


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    """Tổng hợp Exp 3+ theo ``(alpha, algo_or_method)`` trên các instance ngẫu nhiên (MS11 §4.4).

    Gắn ``hardest_alpha``, ``hardest_alpha_by_method``, ``status_disagreements`` và bảng kết quả
    ``demo_checkpoints`` vào ``summary.attrs``.
    """
    rand = df[df["case"] == "random"].copy()
    rand["alpha"] = rand["alpha"].astype(float)
    rand["B_max"] = rand["B_max"].astype(float)
    rand["calls"] = rand["calls"].astype(float)
    rand["backtracks"] = rand["backtracks"].astype(float)
    rand["time_ms"] = rand["time_ms"].astype(float)

    summary = (
        rand.groupby(["alpha", "algo_or_method"], sort=False)
        .agg(
            n_instances=("status", "size"),
            mean_B_max=("B_max", "mean"),
            share_solved=("status", lambda s: float((s == "solved").mean())),
            share_infeasible=("status", lambda s: float((s == "infeasible").mean())),
            share_timeout=("status", lambda s: float((s == "timeout").mean())),
            median_calls=("calls", "median"),
            mean_calls=("calls", "mean"),
            max_calls=("calls", "max"),
            median_backtracks=("backtracks", "median"),
            median_time_ms=("time_ms", "median"),
        )
        .reset_index()
    )

    summary["pct_solved"] = (summary["share_solved"] * 100.0).round(2)
    method_rank = {m: idx for idx, m in enumerate(METHOD_ORDER)}
    summary["_m_rank"] = summary["algo_or_method"].map(method_rank).fillna(99)
    summary = (
        summary.sort_values(["alpha", "_m_rank"], kind="mergesort")
        .drop(columns=["_m_rank"])
        .reset_index(drop=True)
    )

    col_order = [
        "alpha",
        "algo_or_method",
        "n_instances",
        "mean_B_max",
        "pct_solved",
        "share_solved",
        "share_infeasible",
        "share_timeout",
        "median_calls",
        "mean_calls",
        "max_calls",
        "median_backtracks",
        "median_time_ms",
    ]
    summary = summary[col_order]
    summary["mean_B_max"] = summary["mean_B_max"].round(2)
    summary["share_solved"] = summary["share_solved"].round(4)
    summary["share_infeasible"] = summary["share_infeasible"].round(4)
    summary["share_timeout"] = summary["share_timeout"].round(4)
    summary["median_calls"] = summary["median_calls"].round(2)
    summary["mean_calls"] = summary["mean_calls"].round(2)
    summary["max_calls"] = summary["max_calls"].astype(int)
    summary["median_backtracks"] = summary["median_backtracks"].round(2)
    summary["median_time_ms"] = summary["median_time_ms"].round(4)

    # Xác định vùng khó nhất (α có median_time_ms lớn nhất cho từng phương pháp).
    hardest_by_method: dict[str, float] = {}
    for method in METHOD_ORDER:
        sub = summary[summary["algo_or_method"] == method]
        if sub.empty:
            continue
        best_row = sub.sort_values(
            ["median_time_ms", "median_calls", "alpha"],
            ascending=[False, False, True],
            kind="mergesort",
        ).iloc[0]
        hardest_by_method[method] = float(best_row["alpha"])

    ref_method = "bt_mrv_fc" if "bt_mrv_fc" in hardest_by_method else METHOD_ORDER[-1]
    hardest_alpha = hardest_by_method.get(ref_method)

    # Thu kết quả các mốc demo từ phương pháp tham chiếu (bt_mrv_fc).
    demo_df = df[df["case"] != "random"]
    demo_ref = demo_df[demo_df["algo_or_method"] == ref_method]
    demo_status = {str(row["instance_id"]): str(row["status"]) for _, row in demo_ref.iterrows()}

    summary.attrs["status_disagreements"] = status_disagreements(df)
    summary.attrs["hardest_alpha_by_method"] = hardest_by_method
    summary.attrs["hardest_alpha"] = hardest_alpha
    summary.attrs["demo_checkpoints"] = demo_status
    summary.attrs["skipped_base_infeasible"] = (
        int(df.attrs["skipped_base_infeasible"])
        if "skipped_base_infeasible" in df.attrs
        else _infer_skipped_draws(rand)
    )
    return summary


def plot(df: pd.DataFrame) -> list[Figure]:
    """Vẽ 2 biểu đồ Exp 3+: % khả thi + mốc demo; trung vị lời gọi & thời gian theo α (§4.4)."""
    summary = summarize(df)
    methods = [m for m in METHOD_ORDER if m in set(summary["algo_or_method"])]
    ref_method = "bt_mrv_fc" if "bt_mrv_fc" in methods else methods[-1]
    hardest_alpha = summary.attrs.get("hardest_alpha")

    # 1. % khả thi theo α (trái) và mốc kiểm chứng demo (phải)
    fig_feas, axes_feas = new_figure(1, 2, figsize=(11.8, 4.5))

    ax_l = axes_feas[0]
    ref_sub = summary[summary["algo_or_method"] == ref_method]
    alphas = [float(a) for a in ref_sub["alpha"]]
    pcts = [float(p) for p in ref_sub["pct_solved"]]
    ax_l.plot(
        alphas,
        pcts,
        marker="o",
        linewidth=2.3,
        markersize=6,
        color=PALETTE[0],
        label=f"% khả thi ({METHOD_LABELS.get(ref_method, ref_method)})",
    )
    ax_l.fill_between(alphas, pcts, alpha=0.12, color=PALETTE[0])
    if hardest_alpha is not None:
        ax_l.axvline(
            hardest_alpha,
            color="#DC2626",
            linestyle="--",
            linewidth=1.4,
            label=f"Vùng khó nhất (α = {hardest_alpha:g})",
        )
    ax_l.set_ylim(-3.0, 105.0)
    ax_l.set_xlabel("Hệ số dung lượng pin α (B_max ≈ α × round trip TB)")
    ax_l.set_ylabel("Tỷ lệ instance khả thi (%)")
    ax_l.set_title("Chuyển pha khả thi trên instance ngẫu nhiên", fontsize=11, fontweight="bold")
    ax_l.legend(frameon=False, fontsize=8.5, loc="lower right")
    style_axes(ax_l)

    ax_r = axes_feas[1]
    demo_df = df[(df["case"] != "random") & (df["algo_or_method"] == ref_method)]
    demo_labels: list[str] = []
    demo_heights: list[float] = []
    demo_colors: list[str] = []
    for _, row in demo_df.iterrows():
        iid = str(row["instance_id"]).removeprefix("demo-")
        st_val = str(row["status"])
        short_lbl = iid.replace("no-station-", "0K:").replace("station-", "K:")
        demo_labels.append(short_lbl)
        demo_heights.append(1.0 if st_val == "solved" else 0.15)
        demo_colors.append(STATUS_COLORS.get(st_val, "#64748B"))

    x_demo = list(range(len(demo_labels)))
    bars = ax_r.bar(x_demo, demo_heights, width=0.65, color=demo_colors)
    for bar, (_, row) in zip(bars, demo_df.iterrows(), strict=True):
        st_val = str(row["status"])
        tag = "✓" if st_val == "solved" else "✗"
        ax_r.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.04,
            tag,
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
            color=STATUS_COLORS.get(st_val, "#334155"),
        )
    ax_r.set_ylim(0.0, 1.22)
    ax_r.set_yticks([0.15, 1.0], ["Vô nghiệm", "Khả thi"])
    ax_r.set_xticks(x_demo, demo_labels, rotation=32, ha="right", fontsize=8.5)
    ax_r.set_xlabel("Mốc demo (0K: không trạm theo B_max; K: khoảng cách trạm x)")
    ax_r.set_title("Mốc ngưỡng trên instance demo (§12.2)", fontsize=11, fontweight="bold")
    style_axes(ax_r)

    fig_feas.suptitle(
        "Exp 3+ — Ngưỡng dung lượng pin: tỷ lệ khả thi và mốc demo",
        fontsize=12,
        y=1.02,
    )
    fig_feas.tight_layout()

    # 2. Trung vị số lời gọi đệ quy (trái) và trung vị thời gian giải (phải) theo α
    fig_calls, axes_calls = new_figure(1, 2, figsize=(11.8, 4.5))

    ax_c = axes_calls[0]
    has_zero = bool((summary["median_calls"] <= 0).any()) if not summary.empty else False
    for method in methods:
        sub = summary[summary["algo_or_method"] == method]
        ax_c.plot(
            sub["alpha"],
            sub["median_calls"],
            marker="o",
            linewidth=2.0,
            markersize=5.5,
            color=METHOD_COLORS[method],
            label=METHOD_LABELS.get(method, method),
        )
    if hardest_alpha is not None:
        ax_c.axvline(hardest_alpha, color="#DC2626", linestyle="--", linewidth=1.2, alpha=0.8)
    if has_zero:
        ax_c.set_yscale("symlog", linthresh=1.0)
        ax_c.set_ylim(bottom=-0.1)
    else:
        ax_c.set_yscale("log")
    ax_c.set_xlabel("Hệ số dung lượng pin α")
    ax_c.set_ylabel("Trung vị số lời gọi đệ quy (thang log)")
    ax_c.set_title("Số lời gọi đệ quy theo α", fontsize=11, fontweight="bold")
    style_axes(ax_c)

    ax_t = axes_calls[1]
    for method in methods:
        sub = summary[summary["algo_or_method"] == method]
        ys = [max(float(v), 1e-4) for v in sub["median_time_ms"]]
        ax_t.plot(
            sub["alpha"],
            ys,
            marker="s",
            linewidth=2.0,
            markersize=5.5,
            color=METHOD_COLORS[method],
            label=METHOD_LABELS.get(method, method),
        )
    if hardest_alpha is not None:
        ax_t.axvline(
            hardest_alpha,
            color="#DC2626",
            linestyle="--",
            linewidth=1.2,
            alpha=0.8,
            label=f"Khó nhất (α = {hardest_alpha:g})",
        )
    ax_t.set_yscale("log")
    ax_t.set_xlabel("Hệ số dung lượng pin α")
    ax_t.set_ylabel("Trung vị thời gian giải (ms, thang log)")
    ax_t.set_title("Thời gian giải trung vị theo α", fontsize=11, fontweight="bold")
    style_axes(ax_t)

    handles_t, labels_t = ax_t.get_legend_handles_labels()
    fig_calls.suptitle(
        "Exp 3+ — Độ khó tìm kiếm (dễ – khó – dễ) quanh ngưỡng dung lượng pin",
        fontsize=12,
        y=0.99,
    )
    fig_calls.legend(
        handles_t,
        labels_t,
        frameon=False,
        fontsize=9,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.92),
        ncol=len(labels_t),
    )
    fig_calls.tight_layout(rect=(0.0, 0.0, 1.0, 0.86))

    return [fig_feas, fig_calls]


def main(argv: Sequence[str] | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Điểm vào dòng lệnh: chạy Exp 3+, lưu CSV/PNG và in bảng tóm tắt (ARCHITECTURE §8)."""
    args = parse_args(
        argv,
        description="Experiment 3+ — Quét ngưỡng dung lượng pin B_max và vùng khó nhất.",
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
    hardest_alpha = summary_df.attrs["hardest_alpha"]
    demo_cp = summary_df.attrs["demo_checkpoints"]
    skipped = summary_df.attrs["skipped_base_infeasible"]

    mode_label = "nhanh (quick)" if args.quick else "đầy đủ (full)"
    print(f"[Exp 3+ — {mode_label}] Hoàn thành sau {elapsed_s:.2f}s ({len(raw_df)} lượt giải).")
    print(f"  CSV: {raw_path.name}, {sum_path.name}")
    print(f"  PNG: {', '.join(p.name for p in fig_paths)}")
    print(
        f"  Nhất quán (status_disagreements): {disagreements}  |  "
        f"Bỏ qua Base-infeasible: {skipped}  |  "
        f"Vùng khó nhất (bt_mrv_fc): α = {hardest_alpha}"
    )
    print(f"  Mốc demo: {demo_cp}")
    print(summary_df.to_string(index=False))
    return raw_df, summary_df


if __name__ == "__main__":
    main()
