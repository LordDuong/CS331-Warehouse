"""Experiment 3+ — Pin, đội robot và trạm sạc: 5 phần trên cùng mã nguồn Base + pin (đặc tả §16.2).

Gộp Exp 3+ (ngưỡng pin) và Exp 5+ (quy mô đội robot) cũ thành một thí nghiệm năm phần:
- Phần A (battery threshold): 30 instance 10×10 khả thi ở bản Base (4 task, 2 robot, 3 slot,
  1 trạm), quét 15 mức ``α ∈ {0.5, 0.75, …, 4.0}`` với ``B_max = max(1, round(α × mean_rt))``,
  giải bằng cả 3 phương pháp CSP (cộng ``mac`` nếu có), tìm vùng khó nhất; kèm các mốc kiểm
  chứng demo (``demo.ENERGY_CHECKPOINTS`` và quét demo không trạm ``B_max = 24…30``).
- Phần B (fleet sizing): với 6 task / 4 slot, quét hệ số pin ``α ∈ [1.0, 4.0]`` tăng dần
  (dừng ở lần ``solved`` đầu tiên nhờ Tính chất 1 §8.2) theo cặp ``(số robot k, số trạm s)``.
- Phần C (station sharing): 2 robot, 3 slot, tăng khối lượng ``N ∈ {2..6}`` trên cùng bản đồ
  và cùng ``B_max`` (tính từ round trip TB của đủ 6 task), so sánh 4 cấu hình trạm
  ``(0,1), (1,1), (2,1), (1,2)`` ở ``α ∈ {1.5, 2.5}`` kèm phân bố chẩn đoán 5 bước.
- Phần D (station placement): thử đặt 1 trạm sạc trên mọi ô thường khả dụng (khác depot và
  mọi pickup), ghi trạng thái, chẩn đoán và đặc trưng hình học (``t_depot_station``,
  ``mean_t_station_pickup``, ``mean_detour``) cùng dòng cơ sở không trạm.
- Phần E (leg algorithm): lập lịch trên cùng bộ kho bằng cả 5 thuật toán tìm đường
  (``bfs, dfs, ucs, greedy, astar``) ở ``α ∈ {1.5, 2.0, 2.5, 3.0}``, đo tỷ lệ khả thi,
  phút di chuyển, phút dư và số vi phạm bất đẳng thức tam giác (``ui.leg_quality``).

Seed của lượt rút ``idx`` trong phần ``P``: ``base_seed * 1_000_000 + PART_OFFSETS[P] + idx``;
lượt rút có CSP Base không ``solved`` (``bt_mrv_fc``, ngoài phép đo) bị bỏ qua và đếm vào
``attrs["skipped_base_infeasible"]``. Các offset giữ nguyên như Exp 3+/5+ cũ nên số liệu tái lập.

Quy ước cột chuẩn:
- Cột ``cost`` trong Phần C lưu tổng ``charge_minutes`` của phương án ``solved`` (để ``summarize``
  tính ``mean_charge_minutes`` trực tiếp từ CSV thô mà không thêm cột ngoài ``EXTRA_COLUMNS``).
- Cột ``case`` chỉ dùng ở Phần A: ``random``, ``demo_checkpoint`` hoặc ``demo_sweep``.

Chạy dòng lệnh:
    uv run python -m experiments.exp3p_battery [--quick] [--seed 0]
"""

from __future__ import annotations

import time
from collections import Counter
from collections.abc import Sequence
from typing import Any

import pandas as pd
from matplotlib.colors import ListedColormap
from matplotlib.figure import Figure
from matplotlib.patches import Patch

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
from experiments.exp1_search import ALGO_COLORS, ALGO_LABELS, ALGO_STYLES
from ui.leg_quality import ALGO_ORDER, leg_quality, plan_summary_row
from warehouse import instance_io
from warehouse.csp import METHODS, solve
from warehouse.demo import ENERGY_CHECKPOINTS, energy_default
from warehouse.generator import energy_instance
from warehouse.models import DIAGNOSIS_CODES, Instance, LegTable
from warehouse.planner import plan_energy, with_battery, with_station_active
from warehouse.scheduling import build_base_csp
from warehouse.scheduling_energy import build_energy_csp
from warehouse.search import build_leg_table

NAME = "exp3p_battery"
EXTRA_COLUMNS: tuple[str, ...] = (
    "part",
    "case",
    "robots",
    "stations",
    "rho",
    "n_tasks",
    "n_slots",
    "alpha",
    "B_max",
    "utilisation",
    "station_cell",
    "t_depot_station",
    "mean_t_station_pickup",
    "mean_detour",
    "travel_minutes",
    "extra_minutes",
    "n_triangle_violations",
    "diagnosis",
    "scan_upper_bound",
)
CHART_NAMES: tuple[str, ...] = (
    "threshold",
    "hardness",
    "fleet",
    "sharing",
    "placement",
    "algorithms",
)
PARTS: tuple[str, ...] = ("A", "B", "C", "D", "E")

PART_OFFSETS: dict[str, int] = {
    "A": 300_000,
    "B": 500_000,
    "C": 510_000,
    "D": 520_000,
    "E": 530_000,
}

METHOD_ORDER: tuple[str, ...] = tuple(METHODS)
METHOD_LABELS: dict[str, str] = {
    "bt": "Backtracking",
    "bt_mrv": "BT + MRV",
    "bt_mrv_fc": "BT + MRV + FC",
    "mac": "MAC (AC-3)",
}
METHOD_COLORS: dict[str, str] = {method: PALETTE[idx] for idx, method in enumerate(METHOD_ORDER)}

_SEED_STRIDE = 1_000_000
_MAX_DRAW_MULTIPLIER = 100
_GRID_SIZE = 10
_CSP_METHOD = "bt_mrv_fc"

# Cấu hình Phần A (ngưỡng pin; bộ sinh giữ xác suất ràng buộc phụ mặc định như Exp 3+ cũ)
_A_N_TASKS = 4
_A_N_ROBOTS = 2
_A_N_SLOTS = 3
_A_N_STATIONS = 1
_A_FULL_ALPHAS: tuple[float, ...] = tuple(0.5 + 0.25 * k for k in range(15))
_A_QUICK_ALPHAS: tuple[float, ...] = (0.5, 1.0, 1.5, 2.0, 3.0)
_A_FULL_N_INST = 30
_A_FULL_TIME_LIMIT_S = 10.0
_A_QUICK_TIME_LIMIT_S = 2.0

# Cấu hình Phần B
_B_N_TASKS = 6
_B_N_SLOTS = 4
_B_DRAW_ROBOTS = 4
_B_DRAW_STATIONS = 2
_B_FULL_K: tuple[int, ...] = (1, 2, 3, 4)
_B_FULL_S: tuple[int, ...] = (0, 1, 2)
_B_FULL_ALPHAS: tuple[float, ...] = tuple(1.0 + 0.25 * i for i in range(13))
_B_QUICK_K: tuple[int, ...] = (2, 3)
_B_QUICK_S: tuple[int, ...] = (0, 1)
_B_QUICK_ALPHAS: tuple[float, ...] = (1.0, 1.25, 3.0, 4.0)

# Cấu hình Phần C
_C_DRAW_TASKS = 6
_C_N_SLOTS = 3
_C_N_ROBOTS = 2
_C_DRAW_STATIONS = 2
_C_FULL_N: tuple[int, ...] = (2, 3, 4, 5, 6)
_C_QUICK_N: tuple[int, ...] = (2, 4)
_C_SETUPS: tuple[tuple[int, int], ...] = ((0, 1), (1, 1), (2, 1), (1, 2))
_C_ALPHAS: tuple[float, ...] = (1.5, 2.5)

# Cấu hình Phần D
_D_N_TASKS = 4
_D_N_SLOTS = 3
_D_N_ROBOTS = 2
_D_N_STATIONS = 1
_D_ALPHA = 1.5

# Cấu hình Phần E
_E_N_TASKS = 4
_E_N_SLOTS = 3
_E_N_ROBOTS = 2
_E_N_STATIONS = 1
_E_FULL_ALPHAS: tuple[float, ...] = (1.5, 2.0, 2.5, 3.0)
_E_QUICK_ALPHAS: tuple[float, ...] = (1.5, 3.0)

# Số lượng instance & giới hạn thời gian cho Phần B–E (Phần A có cấu hình riêng ở trên)
_FULL_N_INST = 20
_FULL_N_INST_D = 10
_FULL_TIME_LIMIT_S = 3.0
_QUICK_N_INST = 2
_QUICK_N_INST_D = 1
_QUICK_TIME_LIMIT_S = 1.0


def _part_seed(base_seed: int, part: str, idx: int) -> int:
    """Tính seed tất định cho lượt rút ``idx`` của phần ``part`` (đặc tả §16.2)."""
    return base_seed * _SEED_STRIDE + PART_OFFSETS[part] + idx


def _infer_skipped_draws(df: pd.DataFrame) -> dict[str, int]:
    """Suy ra số lượt rút Base-infeasible đã bỏ qua cho từng phần từ cột ``seed``.

    Dòng mốc demo của Phần A không có seed nên bị loại trước khi suy luận.
    """
    skipped: dict[str, int] = {}
    for part, offset in PART_OFFSETS.items():
        sub = df[df["part"] == part]
        seeds = pd.to_numeric(sub["seed"], errors="coerce").dropna()
        if seeds.empty:
            skipped[part] = 0
            continue
        unique_seeds = sorted({int(s) for s in seeds.unique()})
        base_seed = (unique_seeds[0] - offset) // _SEED_STRIDE
        origin = base_seed * _SEED_STRIDE + offset
        idxs = [s - origin for s in unique_seeds]
        skipped[part] = max(0, (max(idxs) + 1) - len(idxs))
    return skipped


def _mean_round_trip(instance: Instance, legs: LegTable) -> float:
    """Tính năng lượng đi-về trung bình (A*) của các task hiện có trong ``instance`` (§4.1)."""
    rts: list[int] = []
    for task in instance.tasks:
        out_leg = legs[("depot", task.id)]
        back_leg = legs[(task.id, "depot")]
        if out_leg.energy is None or back_leg.energy is None:
            raise ValueError(f"Task '{task.id}' không liên thông với depot trong Exp 3+.")
        rts.append(out_leg.energy + back_leg.energy)
    return sum(rts) / len(rts)


def _b_max_from_alpha(alpha: float, mean_rt: float) -> int:
    """Quy đổi hệ số ``alpha`` sang dung lượng pin nguyên ``max(1, round(alpha * mean_rt))``."""
    return max(1, round(alpha * mean_rt))


def _make_variant(
    base: Instance,
    *,
    n_robots: int | None = None,
    n_stations: int | None = None,
    n_tasks: int | None = None,
    rho: int | None = None,
    station_cell: tuple[int, int] | None = None,
) -> Instance:
    """Tạo biến thể từ ``base`` qua ``instance_io.to_dict`` → sửa → ``from_dict`` (§4.1).

    Giữ ``n_robots`` robot đầu, ``n_stations`` trạm đầu, ``n_tasks`` task đầu, cập nhật
    ``eligible``/``after`` tương ứng và (tùy chọn) đổi ``rho`` hoặc vị trí trạm đầu tiên.
    """
    data = instance_io.to_dict(base)

    if n_robots is not None:
        data["robots"] = data["robots"][:n_robots]
    kept_robot_ids = {r["id"] for r in data["robots"]}

    if n_tasks is not None:
        data["tasks"] = data["tasks"][:n_tasks]
    kept_task_ids = {t["id"] for t in data["tasks"]}

    for task_dict in data["tasks"]:
        if "eligible" in task_dict and task_dict["eligible"] is not None:
            task_dict["eligible"] = [rid for rid in task_dict["eligible"] if rid in kept_robot_ids]
        if "after" in task_dict and task_dict["after"] is not None:
            task_dict["after"] = [tid for tid in task_dict["after"] if tid in kept_task_ids]

    energy = data.get("energy")
    if energy is not None:
        if n_stations is not None:
            energy["stations"] = energy["stations"][:n_stations]
        if rho is not None:
            energy["rho"] = rho
        if station_cell is not None:
            if not energy["stations"]:
                raise ValueError("Không có trạm sạc nào để di chuyển trong biến thể.")
            energy["stations"][0]["cell"] = [station_cell[0], station_cell[1]]

    return instance_io.from_dict(data)


def _draw_base_feasible(
    *,
    base_seed: int,
    part: str,
    target: int,
    n_tasks: int,
    n_robots: int,
    n_slots: int,
    n_stations: int,
    time_limit_s: float,
) -> tuple[list[tuple[int, Instance, LegTable]], int]:
    """Rút ``target`` instance Base-feasible (không ràng buộc phụ) cho phần ``part`` (§4.1)."""
    kept: list[tuple[int, Instance, LegTable]] = []
    skipped = 0
    idx = 0
    max_draws = target * _MAX_DRAW_MULTIPLIER
    while len(kept) < target:
        if idx >= max_draws:
            raise RuntimeError(
                f"Không tìm đủ {target} instance Base-feasible cho Exp 3+ Phần {part} "
                f"sau {max_draws} lượt rút (seed={base_seed})."
            )
        inst_seed = _part_seed(base_seed, part, idx)
        idx += 1
        inst = energy_instance(
            inst_seed,
            size=_GRID_SIZE,
            n_tasks=n_tasks,
            n_robots=n_robots,
            n_slots=n_slots,
            n_stations=n_stations,
            eligibility_p=0.0,
            window_p=0.0,
            precedence_p=0.0,
            unavailable_p=0.0,
        )
        legs = build_leg_table(inst, "astar")
        base_res = solve(build_base_csp(inst, legs), _CSP_METHOD, time_limit_s=time_limit_s)
        if base_res.status != "solved":
            skipped += 1
            continue
        kept.append((inst_seed, inst, legs))
    return kept, skipped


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


def _part_a_row(
    *,
    instance_id: str,
    seed: int | str,
    size: int,
    method: str,
    res: Any,
    case: str,
    alpha: float,
    b_max: int,
) -> dict[str, Any]:
    """Tạo một dòng CSV thô của Phần A từ kết quả ``solve`` (đặc tả §14.4)."""
    return {
        "exp": "exp3p",
        "instance_id": instance_id,
        "seed": seed,
        "size": size,
        "algo_or_method": method,
        "status": res.status,
        "calls": res.calls,
        "backtracks": res.backtracks,
        "time_ms": res.time_ms,
        "part": "A",
        "case": case,
        "robots": _A_N_ROBOTS if case == "random" else "",
        "stations": _A_N_STATIONS if case == "random" else "",
        "rho": 1 if case == "random" else "",
        "n_tasks": _A_N_TASKS if case == "random" else "",
        "n_slots": _A_N_SLOTS if case == "random" else "",
        "alpha": alpha,
        "B_max": b_max,
    }


def _run_part_a(
    base_seed: int,
    *,
    quick: bool,
) -> tuple[list[dict[str, Any]], int]:
    """Chạy Phần A — Quét ngưỡng dung lượng pin B_max và vùng khó nhất (đặc tả §12.2, §16.2).

    Rút lần lượt ``idx = 0, 1, 2, …``, bỏ qua instance mà CSP Base không đạt ``solved``
    cho tới khi đủ số lượng mục tiêu (30 / quick 2). Mỗi mức ``α`` được giải bằng mọi phương
    pháp trong ``METHOD_ORDER``. Các mốc demo (``no-station-24..30`` và ``station-x1..x3``)
    luôn có mặt ở cả hai chế độ.
    """
    alphas = _A_QUICK_ALPHAS if quick else _A_FULL_ALPHAS
    target = _QUICK_N_INST if quick else _A_FULL_N_INST
    time_limit_s = _A_QUICK_TIME_LIMIT_S if quick else _A_FULL_TIME_LIMIT_S

    rows: list[dict[str, Any]] = []
    kept = 0
    skipped = 0
    idx = 0
    max_draws = target * _MAX_DRAW_MULTIPLIER
    while kept < target:
        if idx >= max_draws:
            raise RuntimeError(
                f"Không tìm đủ {target} instance Base-feasible cho Exp 3+ Phần A "
                f"sau {max_draws} lượt rút (seed={base_seed})."
            )
        inst_seed = _part_seed(base_seed, "A", idx)
        idx += 1
        base = energy_instance(
            inst_seed,
            size=_GRID_SIZE,
            n_tasks=_A_N_TASKS,
            n_robots=_A_N_ROBOTS,
            n_slots=_A_N_SLOTS,
            n_stations=_A_N_STATIONS,
        )
        legs = build_leg_table(base, "astar")
        base_res = solve(build_base_csp(base, legs), _CSP_METHOD, time_limit_s=time_limit_s)
        if base_res.status != "solved":
            skipped += 1
            continue

        kept += 1
        mean_rt = _mean_round_trip(base, legs)
        for alpha in alphas:
            b_max = _b_max_from_alpha(alpha, mean_rt)
            csp = build_energy_csp(with_battery(base, B_max=b_max), legs)
            instance_id = f"exp3p-A-a{round(alpha * 100):03d}-s{inst_seed}"
            for method in METHOD_ORDER:
                res = solve(csp, method, time_limit_s=time_limit_s)
                rows.append(
                    _part_a_row(
                        instance_id=instance_id,
                        seed=inst_seed,
                        size=_GRID_SIZE,
                        method=method,
                        res=res,
                        case="random",
                        alpha=alpha,
                        b_max=b_max,
                    )
                )

    # Các mốc kiểm chứng demo (ENERGY_CHECKPOINTS + quét không trạm B_max = 24…30)
    demo_base = energy_default()
    demo_legs = build_leg_table(demo_base, "astar")
    demo_mean_rt = _mean_round_trip(demo_base, demo_legs)
    demo_station_cells = tuple(
        s.cell for s in (demo_base.energy.stations if demo_base.energy else ())
    )

    for instance_id, case_kind, inst in _demo_cases():
        same_map = (
            inst.grid == demo_base.grid
            and inst.energy is not None
            and tuple(s.cell for s in inst.energy.stations) == demo_station_cells
        )
        legs = demo_legs if same_map else build_leg_table(inst, "astar")
        b_max = inst.robots[0].B_max
        assert b_max is not None
        csp = build_energy_csp(inst, legs)
        for method in METHOD_ORDER:
            res = solve(csp, method, time_limit_s=time_limit_s)
            rows.append(
                _part_a_row(
                    instance_id=instance_id,
                    seed="",
                    size=len(inst.grid),
                    method=method,
                    res=res,
                    case=case_kind,
                    alpha=round(b_max / demo_mean_rt, 4),
                    b_max=b_max,
                )
            )

    return rows, skipped


def _run_part_b(
    base_seed: int,
    *,
    quick: bool,
    time_limit_s: float,
) -> tuple[list[dict[str, Any]], int]:
    """Chạy Phần B — Quy mô đội robot × số trạm × quét α tăng dần (đặc tả §16.2)."""
    target = _QUICK_N_INST if quick else _FULL_N_INST
    k_values = _B_QUICK_K if quick else _B_FULL_K
    s_values = _B_QUICK_S if quick else _B_FULL_S
    alphas = _B_QUICK_ALPHAS if quick else _B_FULL_ALPHAS

    draws, skipped = _draw_base_feasible(
        base_seed=base_seed,
        part="B",
        target=target,
        n_tasks=_B_N_TASKS,
        n_robots=_B_DRAW_ROBOTS,
        n_slots=_B_N_SLOTS,
        n_stations=_B_DRAW_STATIONS,
        time_limit_s=time_limit_s,
    )

    rows: list[dict[str, Any]] = []
    for inst_seed, base_inst, _base_legs in draws:
        # Dựng bảng chặng A* một lần theo số trạm s (bảng chặng không phụ thuộc k hay B_max).
        legs_by_s: dict[int, LegTable] = {}
        for s in s_values:
            ref_var = _make_variant(base_inst, n_robots=k_values[0], n_stations=s)
            legs_by_s[s] = build_leg_table(ref_var, "astar")

        for k in k_values:
            for s in s_values:
                variant = _make_variant(base_inst, n_robots=k, n_stations=s)
                legs = legs_by_s[s]
                base_res = solve(
                    build_base_csp(variant, legs),
                    _CSP_METHOD,
                    time_limit_s=time_limit_s,
                )
                if base_res.status != "solved":
                    rows.append(
                        {
                            "exp": "exp3p",
                            "instance_id": f"exp3p-B-k{k}-s{s}-base-seed{inst_seed}",
                            "seed": inst_seed,
                            "size": _GRID_SIZE,
                            "algo_or_method": _CSP_METHOD,
                            "status": "base_infeasible",
                            "calls": base_res.calls,
                            "backtracks": base_res.backtracks,
                            "time_ms": base_res.time_ms,
                            "part": "B",
                            "robots": k,
                            "stations": s,
                            "rho": 1,
                            "n_tasks": _B_N_TASKS,
                            "n_slots": _B_N_SLOTS,
                            "alpha": "",
                            "B_max": "",
                            "diagnosis": "base_infeasible",
                            "scan_upper_bound": False,
                        }
                    )
                    continue

                mean_rt = _mean_round_trip(variant, legs)
                saw_timeout = False
                solved_any = False

                for alpha in alphas:
                    b_max = _b_max_from_alpha(alpha, mean_rt)
                    inst_b = with_battery(variant, B_max=b_max)
                    res = solve(
                        build_energy_csp(inst_b, legs),
                        _CSP_METHOD,
                        time_limit_s=time_limit_s,
                    )
                    if res.status == "timeout":
                        saw_timeout = True
                    is_ub = res.status == "solved" and saw_timeout
                    rows.append(
                        {
                            "exp": "exp3p",
                            "instance_id": (
                                f"exp3p-B-k{k}-s{s}-a{round(alpha * 100):03d}-seed{inst_seed}"
                            ),
                            "seed": inst_seed,
                            "size": _GRID_SIZE,
                            "algo_or_method": _CSP_METHOD,
                            "status": res.status,
                            "calls": res.calls,
                            "backtracks": res.backtracks,
                            "time_ms": res.time_ms,
                            "part": "B",
                            "robots": k,
                            "stations": s,
                            "rho": 1,
                            "n_tasks": _B_N_TASKS,
                            "n_slots": _B_N_SLOTS,
                            "alpha": alpha,
                            "B_max": b_max,
                            "diagnosis": "",
                            "scan_upper_bound": is_ub,
                        }
                    )
                    if res.status == "solved":
                        solved_any = True
                        break

                if not solved_any:
                    # Chưa giải được tới α = 4.0: chạy plan_energy 1 lần ở α lớn nhất để chẩn đoán.
                    last_alpha = alphas[-1]
                    last_b_max = _b_max_from_alpha(last_alpha, mean_rt)
                    last_inst = with_battery(variant, B_max=last_b_max)
                    plan = plan_energy(
                        last_inst,
                        algo="astar",
                        method=_CSP_METHOD,
                        time_limit_s=time_limit_s,
                    )
                    diag_code = (
                        plan.diagnosis.code
                        if plan.diagnosis is not None
                        else ("inconclusive" if plan.status == "timeout" else "")
                    )
                    rows[-1]["diagnosis"] = diag_code

    return rows, skipped


def _run_part_c(
    base_seed: int,
    *,
    quick: bool,
    time_limit_s: float,
) -> tuple[list[dict[str, Any]], int]:
    """Chạy Phần C — Dùng chung 1 trạm sạc cho 2 robot khi khối lượng N tăng (đặc tả §16.2)."""
    target = _QUICK_N_INST if quick else _FULL_N_INST
    n_values = _C_QUICK_N if quick else _C_FULL_N

    draws, skipped = _draw_base_feasible(
        base_seed=base_seed,
        part="C",
        target=target,
        n_tasks=_C_DRAW_TASKS,
        n_robots=_C_N_ROBOTS,
        n_slots=_C_N_SLOTS,
        n_stations=_C_DRAW_STATIONS,
        time_limit_s=time_limit_s,
    )

    rows: list[dict[str, Any]] = []
    for inst_seed, base_inst, base_legs in draws:
        # Ngoại lệ §4.3: B_max tính từ round trip TB của đủ 6 task, giữ cố định khi đổi N.
        mean_rt_all6 = _mean_round_trip(base_inst, base_legs)

        for n_tasks in n_values:
            util = round(n_tasks / (_C_N_ROBOTS * _C_N_SLOTS), 4)
            for stations, rho in _C_SETUPS:
                variant = _make_variant(
                    base_inst,
                    n_tasks=n_tasks,
                    n_stations=stations,
                    rho=rho,
                )
                for alpha in _C_ALPHAS:
                    b_max = _b_max_from_alpha(alpha, mean_rt_all6)
                    inst_b = with_battery(variant, B_max=b_max)
                    plan = plan_energy(
                        inst_b,
                        algo="astar",
                        method=_CSP_METHOD,
                        time_limit_s=time_limit_s,
                    )
                    charge_min: int | str = (
                        sum(r.charge_minutes for r in plan.timetable)
                        if plan.status == "solved"
                        else ""
                    )
                    diag_code = (
                        plan.diagnosis.code
                        if plan.diagnosis is not None
                        else ("inconclusive" if plan.status == "timeout" else "")
                    )
                    rows.append(
                        {
                            "exp": "exp3p",
                            "instance_id": (
                                f"exp3p-C-N{n_tasks}-s{stations}-r{rho}"
                                f"-a{round(alpha * 100):03d}-seed{inst_seed}"
                            ),
                            "seed": inst_seed,
                            "size": _GRID_SIZE,
                            "algo_or_method": _CSP_METHOD,
                            "status": plan.status,
                            "cost": charge_min,
                            "calls": int(plan.stats.get("calls", 0)),
                            "backtracks": int(plan.stats.get("backtracks", 0)),
                            "time_ms": float(plan.stats.get("time_ms", 0.0)),
                            "part": "C",
                            "robots": _C_N_ROBOTS,
                            "stations": stations,
                            "rho": rho,
                            "n_tasks": n_tasks,
                            "n_slots": _C_N_SLOTS,
                            "alpha": alpha,
                            "B_max": b_max,
                            "utilisation": util,
                            "diagnosis": diag_code,
                        }
                    )

    return rows, skipped


def _run_part_d(
    base_seed: int,
    *,
    quick: bool,
    time_limit_s: float,
) -> tuple[list[dict[str, Any]], int]:
    """Chạy Phần D — Quét vị trí đặt 1 trạm sạc trên mọi ô thường khả dụng (đặc tả §16.2)."""
    target = _QUICK_N_INST_D if quick else _FULL_N_INST_D

    draws, skipped = _draw_base_feasible(
        base_seed=base_seed,
        part="D",
        target=target,
        n_tasks=_D_N_TASKS,
        n_robots=_D_N_ROBOTS,
        n_slots=_D_N_SLOTS,
        n_stations=_D_N_STATIONS,
        time_limit_s=time_limit_s,
    )

    rows: list[dict[str, Any]] = []
    for inst_seed, base_inst, base_legs in draws:
        mean_rt = _mean_round_trip(base_inst, base_legs)
        b_max = _b_max_from_alpha(_D_ALPHA, mean_rt)

        # Dòng cơ sở không có trạm sạc (stations = 0)
        no_st_inst = with_battery(_make_variant(base_inst, n_stations=0), B_max=b_max)
        base_plan = plan_energy(
            no_st_inst,
            algo="astar",
            method=_CSP_METHOD,
            time_limit_s=time_limit_s,
        )
        base_diag = (
            base_plan.diagnosis.code
            if base_plan.diagnosis is not None
            else ("inconclusive" if base_plan.status == "timeout" else "")
        )
        rows.append(
            {
                "exp": "exp3p",
                "instance_id": f"exp3p-D-baseline-seed{inst_seed}",
                "seed": inst_seed,
                "size": _GRID_SIZE,
                "algo_or_method": _CSP_METHOD,
                "status": base_plan.status,
                "calls": int(base_plan.stats.get("calls", 0)),
                "backtracks": int(base_plan.stats.get("backtracks", 0)),
                "time_ms": float(base_plan.stats.get("time_ms", 0.0)),
                "part": "D",
                "robots": _D_N_ROBOTS,
                "stations": 0,
                "rho": 1,
                "n_tasks": _D_N_TASKS,
                "n_slots": _D_N_SLOTS,
                "alpha": _D_ALPHA,
                "B_max": b_max,
                "station_cell": "",
                "diagnosis": base_diag,
            }
        )

        # Mọi ô thường '.' khác depot và mọi pickup
        occupied = {base_inst.depot, *(t.pickup for t in base_inst.tasks)}
        station_id = base_inst.energy.stations[0].id if base_inst.energy else "K1"
        n_rows = len(base_inst.grid)
        n_cols = len(base_inst.grid[0])

        for r in range(n_rows):
            for c in range(n_cols):
                if base_inst.grid[r][c] != "." or (r, c) in occupied:
                    continue
                variant = with_battery(
                    _make_variant(base_inst, station_cell=(r, c)),
                    B_max=b_max,
                )
                legs = build_leg_table(variant, "astar")
                dep_leg = legs[("depot", station_id)]
                t_dep_st: int | str = dep_leg.time if dep_leg.time is not None else ""

                st_pickup_times: list[int] = []
                detours: list[int] = []
                all_reachable = dep_leg.time is not None
                for task in variant.tasks:
                    sp_leg = legs[(station_id, task.id)]
                    dp_leg = legs[("depot", task.id)]
                    if sp_leg.time is None or dp_leg.time is None or dep_leg.time is None:
                        all_reachable = False
                        break
                    st_pickup_times.append(sp_leg.time)
                    detours.append(dep_leg.time + sp_leg.time - dp_leg.time)

                mean_sp: float | str = (
                    round(sum(st_pickup_times) / len(st_pickup_times), 4) if all_reachable else ""
                )
                mean_det: float | str = (
                    round(sum(detours) / len(detours), 4) if all_reachable else ""
                )

                plan = plan_energy(
                    variant,
                    algo="astar",
                    method=_CSP_METHOD,
                    time_limit_s=time_limit_s,
                )
                diag_code = (
                    plan.diagnosis.code
                    if plan.diagnosis is not None
                    else ("inconclusive" if plan.status == "timeout" else "")
                )
                rows.append(
                    {
                        "exp": "exp3p",
                        "instance_id": f"exp3p-D-r{r}c{c}-seed{inst_seed}",
                        "seed": inst_seed,
                        "size": _GRID_SIZE,
                        "algo_or_method": _CSP_METHOD,
                        "status": plan.status,
                        "calls": int(plan.stats.get("calls", 0)),
                        "backtracks": int(plan.stats.get("backtracks", 0)),
                        "time_ms": float(plan.stats.get("time_ms", 0.0)),
                        "part": "D",
                        "robots": _D_N_ROBOTS,
                        "stations": 1,
                        "rho": 1,
                        "n_tasks": _D_N_TASKS,
                        "n_slots": _D_N_SLOTS,
                        "alpha": _D_ALPHA,
                        "B_max": b_max,
                        "station_cell": f"{r},{c}",
                        "t_depot_station": t_dep_st,
                        "mean_t_station_pickup": mean_sp,
                        "mean_detour": mean_det,
                        "diagnosis": diag_code,
                    }
                )

    return rows, skipped


def _run_part_e(
    base_seed: int,
    *,
    quick: bool,
    time_limit_s: float,
) -> tuple[list[dict[str, Any]], int]:
    """Chạy Phần E — Ảnh hưởng của 5 thuật toán tìm chặng tới pin và khả thi (đặc tả §16.2)."""
    target = _QUICK_N_INST if quick else _FULL_N_INST
    alphas = _E_QUICK_ALPHAS if quick else _E_FULL_ALPHAS

    draws, skipped = _draw_base_feasible(
        base_seed=base_seed,
        part="E",
        target=target,
        n_tasks=_E_N_TASKS,
        n_robots=_E_N_ROBOTS,
        n_slots=_E_N_SLOTS,
        n_stations=_E_N_STATIONS,
        time_limit_s=time_limit_s,
    )

    rows: list[dict[str, Any]] = []
    for inst_seed, base_inst, opt_legs in draws:
        mean_rt = _mean_round_trip(base_inst, opt_legs)
        # Bảng chặng và leg_quality không phụ thuộc B_max nên tính 1 lần mỗi (instance, algo).
        quality_by_algo: dict[str, dict[str, Any]] = {}
        for algo in ALGO_ORDER:
            algo_legs = opt_legs if algo == "astar" else build_leg_table(base_inst, algo)
            quality_by_algo[algo] = leg_quality(
                base_inst,
                algo_legs,
                algo,
                optimal_legs=opt_legs,
            )

        for alpha in alphas:
            b_max = _b_max_from_alpha(alpha, mean_rt)
            inst_b = with_battery(base_inst, B_max=b_max)
            for algo in ALGO_ORDER:
                plan = plan_energy(
                    inst_b,
                    algo=algo,
                    method=_CSP_METHOD,
                    time_limit_s=time_limit_s,
                )
                row_info = plan_summary_row(inst_b, "energy", algo, plan, quality_by_algo[algo])
                diag_code = row_info["diagnosis_code"] or (
                    "inconclusive" if plan.status == "timeout" else ""
                )
                travel_min: int | str = (
                    row_info["travel_minutes"] if row_info["travel_minutes"] is not None else ""
                )
                rows.append(
                    {
                        "exp": "exp3p",
                        "instance_id": (
                            f"exp3p-E-{algo}-a{round(alpha * 100):03d}-seed{inst_seed}"
                        ),
                        "seed": inst_seed,
                        "size": _GRID_SIZE,
                        "algo_or_method": algo,
                        "status": plan.status,
                        "calls": row_info["calls"],
                        "backtracks": row_info["backtracks"],
                        "time_ms": row_info["time_ms"],
                        "part": "E",
                        "robots": _E_N_ROBOTS,
                        "stations": _E_N_STATIONS,
                        "rho": 1,
                        "n_tasks": _E_N_TASKS,
                        "n_slots": _E_N_SLOTS,
                        "alpha": alpha,
                        "B_max": b_max,
                        "travel_minutes": travel_min,
                        "extra_minutes": row_info["extra_minutes"],
                        "n_triangle_violations": row_info["n_triangle_violations"],
                        "diagnosis": diag_code,
                    }
                )

    return rows, skipped


def run(quick: bool = False, seed: int = 0) -> pd.DataFrame:
    """Chạy toàn bộ 5 phần (A–E) của Experiment 3+ (đặc tả §16.2).

    Bảng chặng được tính ngoài phép đo thời gian giải CSP; ``attrs`` giữ số lượt rút bị bỏ
    qua (``skipped_base_infeasible``) và thời gian chạy (``part_elapsed_s``) theo từng phần.
    """
    time_limit_s = _QUICK_TIME_LIMIT_S if quick else _FULL_TIME_LIMIT_S
    runners = {
        "A": lambda: _run_part_a(seed, quick=quick),
        "B": lambda: _run_part_b(seed, quick=quick, time_limit_s=time_limit_s),
        "C": lambda: _run_part_c(seed, quick=quick, time_limit_s=time_limit_s),
        "D": lambda: _run_part_d(seed, quick=quick, time_limit_s=time_limit_s),
        "E": lambda: _run_part_e(seed, quick=quick, time_limit_s=time_limit_s),
    }
    rows: list[dict[str, Any]] = []
    skipped: dict[str, int] = {}
    elapsed: dict[str, float] = {}
    for part in PARTS:
        t0 = time.perf_counter()
        part_rows, part_skipped = runners[part]()
        elapsed[part] = round(time.perf_counter() - t0, 3)
        rows.extend(part_rows)
        skipped[part] = part_skipped

    out = ordered(pd.DataFrame(rows), EXTRA_COLUMNS)
    out.attrs["skipped_base_infeasible"] = skipped
    out.attrs["part_elapsed_s"] = elapsed
    return out


def status_disagreements(df: pd.DataFrame) -> int:
    """Đếm số instance Phần A (gồm demo) có hai phương pháp không timeout kết luận trái ngược."""
    disagreements = 0
    for _, grp in df[df["part"] == "A"].groupby("instance_id", sort=True):
        conclusive = set(grp["status"]) - {"timeout"}
        if len(conclusive) > 1:
            disagreements += 1
    return disagreements


def _top_diagnosis(values: Sequence[object]) -> str:
    """Trả về mã chẩn đoán phổ biến nhất (rỗng nếu không có); phá hòa theo thứ tự từ điển."""
    counts = Counter(str(v) for v in values if pd.notna(v) and str(v).strip() != "")
    if not counts:
        return ""
    return min(counts.items(), key=lambda item: (-item[1], item[0]))[0]


def _summarize_part_a(df_a: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Tổng hợp Phần A theo ``(alpha, algo_or_method)`` trên instance ngẫu nhiên.

    Trả về bảng tổng hợp và dict ``hardest_alpha``, ``hardest_alpha_by_method``,
    ``demo_checkpoints`` (trạng thái ``bt_mrv_fc`` của từng mốc demo).
    """
    info: dict[str, Any] = {
        "hardest_alpha": None,
        "hardest_alpha_by_method": {},
        "demo_checkpoints": {},
    }
    if df_a.empty:
        return pd.DataFrame(), info

    rand = df_a[df_a["case"] == "random"].copy()
    for col in ("alpha", "B_max", "calls", "backtracks", "time_ms"):
        rand[col] = pd.to_numeric(rand[col]).astype(float)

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
    summary.insert(0, "part", "A")
    summary = summary[
        [
            "part",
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
    ]
    for col, digits in (
        ("mean_B_max", 2),
        ("share_solved", 4),
        ("share_infeasible", 4),
        ("share_timeout", 4),
        ("median_calls", 2),
        ("mean_calls", 2),
        ("median_backtracks", 2),
        ("median_time_ms", 4),
    ):
        summary[col] = summary[col].round(digits)
    summary["max_calls"] = summary["max_calls"].astype(int)

    # Vùng khó nhất: α có median_time_ms lớn nhất cho từng phương pháp.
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

    ref_method = _CSP_METHOD if _CSP_METHOD in hardest_by_method else METHOD_ORDER[-1]
    demo_ref = df_a[(df_a["case"] != "random") & (df_a["algo_or_method"] == ref_method)]
    info["hardest_alpha_by_method"] = hardest_by_method
    info["hardest_alpha"] = hardest_by_method.get(ref_method)
    info["demo_checkpoints"] = {
        str(row["instance_id"]): str(row["status"]) for _, row in demo_ref.iterrows()
    }
    return summary, info


def _summarize_part_b(df_b: pd.DataFrame) -> pd.DataFrame:
    """Tổng hợp Phần B theo từng cặp ``(robots, stations)`` (§4.2)."""
    records: list[dict[str, Any]] = []
    if df_b.empty:
        return pd.DataFrame()

    work = df_b.copy()
    work["robots"] = pd.to_numeric(work["robots"]).astype(int)
    work["stations"] = pd.to_numeric(work["stations"]).astype(int)

    for (k, s), grp in work.groupby(["robots", "stations"], sort=True):
        seeds = sorted({int(x) for x in grp["seed"].unique()})
        n_inst = len(seeds)
        n_base_infeas = 0
        min_alphas: list[float] = []
        min_b_maxes: list[float] = []
        n_ub = 0
        unsolved_diags: list[str] = []

        for sd in seeds:
            sub = grp[grp["seed"] == sd]
            if (sub["status"] == "base_infeasible").any():
                n_base_infeas += 1
                continue
            solved_rows = sub[sub["status"] == "solved"]
            if not solved_rows.empty:
                first_solved = solved_rows.iloc[0]
                min_alphas.append(float(first_solved["alpha"]))
                min_b_maxes.append(float(first_solved["B_max"]))
                ub_val = first_solved["scan_upper_bound"]
                if ub_val is True or str(ub_val).lower() == "true":
                    n_ub += 1
            else:
                # Không giải được ở mọi α ≤ 4.0: lấy chẩn đoán trên dòng cuối.
                diag_vals = [
                    str(v) for v in sub["diagnosis"] if pd.notna(v) and str(v).strip() != ""
                ]
                if diag_vals:
                    unsolved_diags.append(diag_vals[-1])

        s_alphas = pd.Series(min_alphas, dtype=float)
        s_bmax = pd.Series(min_b_maxes, dtype=float)
        records.append(
            {
                "part": "B",
                "robots": int(k),
                "stations": int(s),
                "n_instances": n_inst,
                "share_base_infeasible": round(n_base_infeas / n_inst, 4),
                "share_solved_by_4": round(len(min_alphas) / n_inst, 4),
                "median_min_alpha": round(float(s_alphas.median()), 4)
                if not s_alphas.empty
                else float("nan"),
                "p90_min_alpha": round(float(s_alphas.quantile(0.9)), 4)
                if not s_alphas.empty
                else float("nan"),
                "median_min_B_max": round(float(s_bmax.median()), 2)
                if not s_bmax.empty
                else float("nan"),
                "n_upper_bound": n_ub,
                "top_diagnosis": _top_diagnosis(unsolved_diags),
            }
        )

    return pd.DataFrame(records)


def _summarize_part_c(df_c: pd.DataFrame) -> pd.DataFrame:
    """Tổng hợp Phần C theo ``(n_tasks, stations, rho, alpha)`` (§4.3)."""
    if df_c.empty:
        return pd.DataFrame()

    work = df_c.copy()
    work["n_tasks"] = pd.to_numeric(work["n_tasks"]).astype(int)
    work["stations"] = pd.to_numeric(work["stations"]).astype(int)
    work["rho"] = pd.to_numeric(work["rho"]).astype(int)
    work["alpha"] = pd.to_numeric(work["alpha"]).astype(float)
    work["utilisation"] = pd.to_numeric(work["utilisation"]).astype(float)
    work["cost_num"] = pd.to_numeric(work["cost"], errors="coerce")

    setup_rank = {setup: idx for idx, setup in enumerate(_C_SETUPS)}
    records: list[dict[str, Any]] = []

    for (alpha, n_tasks, stations, rho), grp in work.groupby(
        ["alpha", "n_tasks", "stations", "rho"], sort=True
    ):
        n_inst = len(grp)
        solved_mask = grp["status"] == "solved"
        solved_charges = grp.loc[solved_mask, "cost_num"].dropna()
        diags = grp["diagnosis"].fillna("").astype(str)

        rec: dict[str, Any] = {
            "part": "C",
            "n_tasks": int(n_tasks),
            "utilisation": round(float(grp["utilisation"].iloc[0]), 4),
            "stations": int(stations),
            "rho": int(rho),
            "alpha": float(alpha),
            "n_instances": n_inst,
            "share_solved": round(float(solved_mask.mean()), 4),
            "mean_charge_minutes": (
                round(float(solved_charges.mean()), 2) if not solved_charges.empty else float("nan")
            ),
            "top_diagnosis": _top_diagnosis(diags[diags != ""].tolist()),
            "_setup_rank": setup_rank.get((int(stations), int(rho)), 99),
        }
        for code in DIAGNOSIS_CODES:
            rec[f"share_{code}"] = round(float((diags == code).mean()), 4)
        records.append(rec)

    out = pd.DataFrame(records)
    out = (
        out.sort_values(["alpha", "n_tasks", "_setup_rank"], kind="mergesort")
        .drop(columns=["_setup_rank"])
        .reset_index(drop=True)
    )
    return out


def _quartile_bucket_summary(
    cells_df: pd.DataFrame,
    col: str,
    prefix: str,
) -> pd.DataFrame:
    """Chia cột số ``col`` thành tối đa 4 nhóm tứ phân vị và tính ``share_solved``."""
    valid = cells_df.dropna(subset=[col]).copy()
    if valid.empty:
        return pd.DataFrame()
    valid[col] = valid[col].astype(float)
    n_unique = int(valid[col].nunique())
    if n_unique <= 1:
        val = float(valid[col].iloc[0])
        return pd.DataFrame(
            [
                {
                    "part": "D",
                    "group": f"{prefix}: [{val:.2f}, {val:.2f}]",
                    "n_instances": len(valid),
                    "share_solved": round(float((valid["status"] == "solved").mean()), 4),
                    "baseline_status": "",
                    "best_cells": "",
                    "_lo": val,
                    "_hi": val,
                }
            ]
        )

    q_count = min(4, n_unique)
    valid["_bin"] = pd.qcut(valid[col], q=q_count, duplicates="drop")
    rows: list[dict[str, Any]] = []
    for _interval, grp in valid.groupby("_bin", observed=True):
        lo = float(grp[col].min())
        hi = float(grp[col].max())
        rows.append(
            {
                "part": "D",
                "group": f"{prefix}: [{lo:.2f}, {hi:.2f}]",
                "n_instances": len(grp),
                "share_solved": round(float((grp["status"] == "solved").mean()), 4),
                "baseline_status": "",
                "best_cells": "",
                "_lo": lo,
                "_hi": hi,
            }
        )
    return pd.DataFrame(rows)


def _summarize_part_d(df_d: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Tổng hợp Phần D: từng instance, theo nhóm ``mean_detour`` và theo ``t_depot_station``."""
    if df_d.empty:
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()

    work = df_d.copy()
    work["stations"] = pd.to_numeric(work["stations"]).astype(int)
    work["t_depot_station"] = pd.to_numeric(work["t_depot_station"], errors="coerce")
    work["mean_detour"] = pd.to_numeric(work["mean_detour"], errors="coerce")

    inst_rows: list[dict[str, Any]] = []
    for sd in sorted({int(x) for x in work["seed"].unique()}):
        sub = work[work["seed"] == sd]
        base_rows = sub[sub["stations"] == 0]
        cell_rows = sub[sub["stations"] == 1]
        base_status = str(base_rows["status"].iloc[0]) if not base_rows.empty else ""
        solved_cells = cell_rows[cell_rows["status"] == "solved"].dropna(subset=["mean_detour"])
        solved_cells = solved_cells.sort_values(
            ["mean_detour", "t_depot_station", "station_cell"],
            kind="mergesort",
        )
        best_3 = "; ".join(
            f"({r['station_cell']})[d={float(r['mean_detour']):.2f}]"
            for _, r in solved_cells.head(3).iterrows()
        )
        inst_rows.append(
            {
                "part": "D",
                "group": f"instance:seed{sd}",
                "n_instances": len(cell_rows),
                "share_solved": round(float((cell_rows["status"] == "solved").mean()), 4)
                if not cell_rows.empty
                else 0.0,
                "baseline_status": base_status,
                "best_cells": best_3,
            }
        )

    all_cells = work[work["stations"] == 1]
    detour_df = _quartile_bucket_summary(all_cells, "mean_detour", "detour")
    depot_df = _quartile_bucket_summary(all_cells, "t_depot_station", "depot")
    return pd.DataFrame(inst_rows), detour_df, depot_df


def _summarize_part_e(df_e: pd.DataFrame) -> pd.DataFrame:
    """Tổng hợp Phần E theo ``(algo_or_method, alpha)`` (§4.5)."""
    if df_e.empty:
        return pd.DataFrame()

    work = df_e.copy()
    work["alpha"] = pd.to_numeric(work["alpha"]).astype(float)
    work["extra_minutes"] = pd.to_numeric(work["extra_minutes"], errors="coerce")
    work["travel_minutes"] = pd.to_numeric(work["travel_minutes"], errors="coerce")
    work["n_triangle_violations"] = pd.to_numeric(
        work["n_triangle_violations"], errors="coerce"
    ).fillna(0)

    algo_rank = {a: idx for idx, a in enumerate(ALGO_ORDER)}
    records: list[dict[str, Any]] = []
    for (algo, alpha), grp in work.groupby(["algo_or_method", "alpha"], sort=True):
        solved = grp[grp["status"] == "solved"]
        solved_travel = solved["travel_minutes"].dropna()
        diags = grp["diagnosis"].fillna("").astype(str)
        records.append(
            {
                "part": "E",
                "algo_or_method": str(algo),
                "alpha": float(alpha),
                "n_instances": len(grp),
                "share_solved": round(float((grp["status"] == "solved").mean()), 4),
                "mean_extra_minutes": round(float(grp["extra_minutes"].mean()), 2),
                "mean_travel_minutes": (
                    round(float(solved_travel.mean()), 2)
                    if not solved_travel.empty
                    else float("nan")
                ),
                "share_triangle_violation": round(
                    float((grp["n_triangle_violations"] >= 1).mean()), 4
                ),
                "top_diagnosis": _top_diagnosis(diags[diags != ""].tolist()),
                "_arank": algo_rank.get(str(algo), 99),
            }
        )

    out = pd.DataFrame(records)
    out = (
        out.sort_values(["_arank", "alpha"], kind="mergesort")
        .drop(columns=["_arank"])
        .reset_index(drop=True)
    )
    return out


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    """Tổng hợp cả 5 phần Exp 3+ thành một bảng duy nhất có cột ``part`` (đặc tả §16.2).

    Gắn vào ``summary.attrs``: ``skipped_base_infeasible`` (dict theo phần),
    ``status_disagreements``, ``hardest_alpha``, ``hardest_alpha_by_method``,
    ``demo_checkpoints`` (Phần A) và các bảng con ``part_a``, ``part_b``, ``part_c``,
    ``part_d_instances``, ``part_d_detour``, ``part_d_depot``, ``part_e``.
    """
    sum_a, info_a = _summarize_part_a(df[df["part"] == "A"])
    sum_b = _summarize_part_b(df[df["part"] == "B"])
    sum_c = _summarize_part_c(df[df["part"] == "C"])
    sum_d_inst, sum_d_detour, sum_d_depot = _summarize_part_d(df[df["part"] == "D"])
    sum_e = _summarize_part_e(df[df["part"] == "E"])

    d_frames = [
        f.drop(columns=["_lo", "_hi"], errors="ignore")
        for f in (sum_d_inst, sum_d_detour, sum_d_depot)
        if not f.empty
    ]
    sum_d = pd.concat(d_frames, ignore_index=True) if d_frames else pd.DataFrame()

    non_empty = [f for f in (sum_a, sum_b, sum_c, sum_d, sum_e) if not f.empty]
    combined = pd.concat(non_empty, ignore_index=True) if non_empty else pd.DataFrame()

    # Đặt cột "part" đầu tiên để dễ đọc trên CSV và UI.
    if not combined.empty and "part" in combined.columns:
        cols = ["part", *(c for c in combined.columns if c != "part")]
        combined = combined[cols]

    skipped = (
        dict(df.attrs["skipped_base_infeasible"])
        if "skipped_base_infeasible" in df.attrs
        else _infer_skipped_draws(df)
    )
    combined.attrs["skipped_base_infeasible"] = skipped
    combined.attrs["status_disagreements"] = status_disagreements(df)
    combined.attrs.update(info_a)
    combined.attrs["part_a"] = sum_a
    combined.attrs["part_b"] = sum_b
    combined.attrs["part_c"] = sum_c
    combined.attrs["part_d_instances"] = sum_d_inst
    combined.attrs["part_d_detour"] = sum_d_detour
    combined.attrs["part_d_depot"] = sum_d_depot
    combined.attrs["part_e"] = sum_e
    return combined


def _plot_threshold(df_a: pd.DataFrame, sum_a: pd.DataFrame, hardest_alpha: Any) -> Figure:
    """Phần A — % khả thi theo α (trái) và mốc kiểm chứng demo (phải) (đặc tả §12.2)."""
    methods = [m for m in METHOD_ORDER if m in set(sum_a.get("algo_or_method", []))]
    ref_method = (
        _CSP_METHOD if _CSP_METHOD in methods else (methods[-1] if methods else _CSP_METHOD)
    )
    fig, axes = new_figure(1, 2, figsize=(11.8, 4.5))

    ax_l = axes[0]
    ref_sub = sum_a[sum_a["algo_or_method"] == ref_method] if not sum_a.empty else sum_a
    alphas = [float(a) for a in ref_sub.get("alpha", [])]
    pcts = [float(p) for p in ref_sub.get("pct_solved", [])]
    ax_l.plot(
        alphas,
        pcts,
        marker="o",
        linewidth=2.3,
        markersize=6,
        color=PALETTE[0],
        label=f"% khả thi ({METHOD_LABELS.get(ref_method, ref_method)})",
    )
    if alphas:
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

    ax_r = axes[1]
    demo_df = df_a[(df_a["case"] != "random") & (df_a["algo_or_method"] == ref_method)]
    labels: list[str] = []
    heights: list[float] = []
    colors: list[str] = []
    statuses: list[str] = []
    for _, row in demo_df.iterrows():
        iid = str(row["instance_id"]).removeprefix("demo-")
        st_val = str(row["status"])
        labels.append(iid.replace("no-station-", "0K:").replace("station-", "K:"))
        heights.append(1.0 if st_val == "solved" else 0.15)
        colors.append(STATUS_COLORS.get(st_val, "#64748B"))
        statuses.append(st_val)

    x_demo = list(range(len(labels)))
    bars = ax_r.bar(x_demo, heights, width=0.65, color=colors)
    for bar, st_val in zip(bars, statuses, strict=True):
        ax_r.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.04,
            "✓" if st_val == "solved" else "✗",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
            color=STATUS_COLORS.get(st_val, "#334155"),
        )
    ax_r.set_ylim(0.0, 1.22)
    ax_r.set_yticks([0.15, 1.0], ["Vô nghiệm", "Khả thi"])
    ax_r.set_xticks(x_demo, labels, rotation=32, ha="right", fontsize=8.5)
    ax_r.set_xlabel("Mốc demo (0K: không trạm theo B_max; K: khoảng cách trạm x)")
    ax_r.set_title("Mốc ngưỡng trên instance demo (§12.2)", fontsize=11, fontweight="bold")
    style_axes(ax_r)

    fig.suptitle(
        "Exp 3+ (Phần A) — Ngưỡng dung lượng pin: tỷ lệ khả thi và mốc demo",
        fontsize=12,
        y=1.02,
    )
    fig.tight_layout()
    return fig


def _plot_hardness(sum_a: pd.DataFrame, hardest_alpha: Any) -> Figure:
    """Phần A — trung vị số lời gọi (trái) và thời gian giải (phải) theo α cho 4 phương pháp."""
    methods = [m for m in METHOD_ORDER if m in set(sum_a.get("algo_or_method", []))]
    fig, axes = new_figure(1, 2, figsize=(11.8, 4.5))

    ax_c = axes[0]
    has_zero = bool((sum_a["median_calls"] <= 0).any()) if not sum_a.empty else False
    for method in methods:
        sub = sum_a[sum_a["algo_or_method"] == method]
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
    elif methods:
        ax_c.set_yscale("log")
    ax_c.set_xlabel("Hệ số dung lượng pin α")
    ax_c.set_ylabel("Trung vị số lời gọi đệ quy (thang log)")
    ax_c.set_title("Số lời gọi đệ quy theo α", fontsize=11, fontweight="bold")
    style_axes(ax_c)

    ax_t = axes[1]
    for method in methods:
        sub = sum_a[sum_a["algo_or_method"] == method]
        ax_t.plot(
            sub["alpha"],
            [max(float(v), 1e-4) for v in sub["median_time_ms"]],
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
    if methods:
        ax_t.set_yscale("log")
    ax_t.set_xlabel("Hệ số dung lượng pin α")
    ax_t.set_ylabel("Trung vị thời gian giải (ms, thang log)")
    ax_t.set_title("Thời gian giải trung vị theo α", fontsize=11, fontweight="bold")
    style_axes(ax_t)

    handles, labels = ax_t.get_legend_handles_labels()
    fig.suptitle(
        "Exp 3+ (Phần A) — Độ khó tìm kiếm (dễ – khó – dễ) quanh ngưỡng dung lượng pin",
        fontsize=12,
        y=0.99,
    )
    if handles:
        fig.legend(
            handles,
            labels,
            frameon=False,
            fontsize=9,
            loc="upper center",
            bbox_to_anchor=(0.5, 0.92),
            ncol=len(labels),
        )
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.86))
    return fig


def _plot_fleet(sum_b: pd.DataFrame) -> Figure:
    """Vẽ biểu đồ ``fleet`` (Phần B): trung vị min α và tỷ lệ khả thi theo (k, s) (§4.2)."""
    fig, axes = new_figure(1, 2, figsize=(11.8, 4.6))
    ax_l, ax_r = axes[0], axes[1]

    stations_list = sorted(int(s) for s in sum_b["stations"].unique())
    k_list = sorted(int(k) for k in sum_b["robots"].unique())
    markers = ("o", "s", "^", "E")

    for idx, s in enumerate(stations_list):
        sub = sum_b[sum_b["stations"] == s].sort_values("robots")
        color = PALETTE[idx % len(PALETTE)]
        marker = markers[idx % len(markers)]
        label = f"{s} trạm"

        valid = sub.dropna(subset=["median_min_alpha"])
        if not valid.empty:
            ax_l.plot(
                valid["robots"],
                valid["median_min_alpha"],
                linestyle="-",
                linewidth=2.2,
                color=color,
                label=label,
            )
            for _, row in valid.iterrows():
                rx = float(row["robots"])
                ry = float(row["median_min_alpha"])
                n_ub = int(row["n_upper_bound"]) if pd.notna(row["n_upper_bound"]) else 0
                is_ub = n_ub > 0
                ax_l.plot(
                    [rx],
                    [ry],
                    marker=marker,
                    markersize=7.0,
                    color=color,
                    markerfacecolor="white" if is_ub else color,
                    markeredgewidth=1.8 if is_ub else 1.0,
                    zorder=4,
                )
                txt = f"≤{ry:.2f} ({n_ub})" if is_ub else f"{ry:.2f}"
                # Tách nhãn theo s để tránh chồng nhau tại k=2 (s=1,2) và k=4 (s=0,1).
                if s == 0:
                    y_off = 12 if is_ub else 8
                elif s == 1:
                    y_off = 5 if rx < 3.5 else 2
                    if rx >= 3.5:
                        y_off = 1
                else:
                    y_off = -13
                x_off = -18 if (s == 1 and rx >= 3.5) else 0
                ax_l.annotate(
                    txt,
                    (rx, ry),
                    textcoords="offset points",
                    xytext=(x_off, y_off),
                    ha="center",
                    fontsize=7.6,
                    color=color,
                )

        ax_r.plot(
            sub["robots"],
            sub["share_solved_by_4"] * 100.0,
            marker=marker,
            linewidth=2.2,
            markersize=6.5,
            color=color,
            label=label,
        )

    ax_l.set_xticks(k_list)
    y_min_l, y_max_l = ax_l.get_ylim()
    ax_l.set_ylim(y_min_l - 0.12, y_max_l + 0.14)
    ax_l.set_xlabel("Số robot (k)")
    ax_l.set_ylabel("Trung vị α tối thiểu (× chuyến đi-về TB)")
    ax_l.set_title("Dung lượng pin tối thiểu cần thiết (trên ca khả thi)", fontsize=10.5)
    ax_l.legend(frameon=False, fontsize=9)
    style_axes(ax_l)

    ax_r.set_xticks(k_list)
    ax_r.set_ylim(-4.0, 106.0)
    ax_r.set_xlabel("Số robot (k)")
    ax_r.set_ylabel("Tỷ lệ khả thi ở α ≤ 4.0 (%)")
    ax_r.set_title("Tỷ lệ kho giải được trong ngưỡng α ≤ 4.0", fontsize=10.5)
    ax_r.legend(frameon=False, fontsize=9, loc="lower right")
    style_axes(ax_r)

    fig.suptitle(
        "Exp 3+ (Phần B) — Pin tối thiểu (× chuyến đi-về TB) theo số robot và số trạm",
        fontsize=12,
        fontweight="bold",
        y=1.01,
    )
    fig.text(
        0.5,
        -0.02,
        "≤ (điểm rỗng, số trong ngoặc là số kho cận trên): "
        "trung vị gồm lần quét có timeout (cận trên).",
        ha="center",
        fontsize=8.8,
        color="#475569",
    )
    fig.tight_layout(rect=(0.0, 0.03, 1.0, 0.98))
    return fig


def _plot_sharing(sum_c: pd.DataFrame) -> Figure:
    """Vẽ biểu đồ ``sharing`` (Phần C): tỷ lệ khả thi theo N (utilisation) và cấu hình trạm."""
    alphas = sorted(float(a) for a in sum_c["alpha"].unique())
    n_panels = max(1, len(alphas))
    fig, axes = new_figure(1, n_panels, figsize=(6.0 * n_panels, 4.6), sharey=True)
    if n_panels == 1:
        axes = [axes]

    setup_meta: dict[tuple[int, int], tuple[str, str, str, str]] = {
        (0, 1): ("0 trạm", PALETTE[4], "--", "x"),
        (1, 1): ("1 trạm (ρ=1)", PALETTE[0], "-", "o"),
        (2, 1): ("2 trạm (ρ=1)", PALETTE[2], "-", "s"),
        (1, 2): ("1 trạm nhanh (ρ=2)", PALETTE[1], "-.", "^"),
    }

    for ax, alpha in zip(axes, alphas, strict=True):
        sub_a = sum_c[sum_c["alpha"] == alpha]
        ns = sorted(int(n) for n in sub_a["n_tasks"].unique())
        tick_labels = [f"{n}\n({round(100 * n / (_C_N_ROBOTS * _C_N_SLOTS))}%)" for n in ns]

        for setup in _C_SETUPS:
            st, rho = setup
            sub = sub_a[(sub_a["stations"] == st) & (sub_a["rho"] == rho)].sort_values("n_tasks")
            if sub.empty:
                continue
            lbl, color, ls, mk = setup_meta[setup]
            ax.plot(
                sub["n_tasks"],
                sub["share_solved"] * 100.0,
                marker=mk,
                linestyle=ls,
                linewidth=2.1,
                markersize=6,
                color=color,
                label=lbl,
            )

        ax.set_xticks(ns, tick_labels)
        ax.set_ylim(-4.0, 106.0)
        ax.set_xlabel("Số task N (mức sử dụng slot N / 6)")
        ax.set_title(f"α = {alpha:g} (B_max ≈ {alpha:g}× chuyến đi-về TB)", fontsize=10.5)
        style_axes(ax)

    axes[0].set_ylabel("Tỷ lệ khả thi (%)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle(
        "Exp 3+ (Phần C) — Dùng chung trạm sạc cho 2 robot khi khối lượng N tăng",
        fontsize=12,
        fontweight="bold",
        y=0.99,
    )
    fig.legend(
        handles,
        labels,
        frameon=False,
        fontsize=9,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.92),
        ncol=len(labels),
    )
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.86))
    return fig


def _plot_placement(df_d: pd.DataFrame, sum_d_detour: pd.DataFrame) -> Figure:
    """Vẽ biểu đồ ``placement`` (Phần D): bản đồ nhiệt instance 0 và khả thi theo nhóm detour."""
    fig, axes = new_figure(1, 2, figsize=(12.0, 4.9))
    ax_l, ax_r = axes[0], axes[1]

    # Trái: bản đồ nhiệt instance tiêu biểu (ưu tiên instance đầu tiên có ô solved, fallback 0).
    seeds_c = sorted({int(s) for s in df_d["seed"].unique()})
    if seeds_c:
        seed0 = seeds_c[0]
        for sd in seeds_c:
            sub_sd = df_d[(df_d["seed"] == sd) & (pd.to_numeric(df_d["stations"]) == 1)]
            if (sub_sd["status"] == "solved").any():
                seed0 = sd
                break
        inst0 = energy_instance(
            seed0,
            size=_GRID_SIZE,
            n_tasks=_D_N_TASKS,
            n_robots=_D_N_ROBOTS,
            n_slots=_D_N_SLOTS,
            n_stations=_D_N_STATIONS,
            eligibility_p=0.0,
            window_p=0.0,
            precedence_p=0.0,
            unavailable_p=0.0,
        )
        n_rows = len(inst0.grid)
        n_cols = len(inst0.grid[0])

        # Mã màu: 0=kệ(#), 1=ô chậm(~), 2=depot/pickup, 3=solved,
        #         4=station_shortage, 5=chain_battery, 6=task_battery, 7=khác/timeout
        code_grid = [[7 for _ in range(n_cols)] for _ in range(n_rows)]
        for r in range(n_rows):
            for c in range(n_cols):
                ch = inst0.grid[r][c]
                if ch == "#":
                    code_grid[r][c] = 0
                elif ch == "~":
                    code_grid[r][c] = 1

        code_grid[inst0.depot[0]][inst0.depot[1]] = 2
        for task in inst0.tasks:
            code_grid[task.pickup[0]][task.pickup[1]] = 2

        sub0 = df_d[(df_d["seed"] == seed0) & (pd.to_numeric(df_d["stations"]) == 1)]
        for _, row in sub0.iterrows():
            cell_str = str(row["station_cell"])
            if "," not in cell_str:
                continue
            rr, cc = (int(p) for p in cell_str.split(","))
            st = str(row["status"])
            diag = str(row["diagnosis"]) if pd.notna(row["diagnosis"]) else ""
            if st == "solved":
                code_grid[rr][cc] = 3
            elif diag == "station_shortage":
                code_grid[rr][cc] = 4
            elif diag == "chain_battery":
                code_grid[rr][cc] = 5
            elif diag == "task_battery":
                code_grid[rr][cc] = 6
            else:
                code_grid[rr][cc] = 7

        cmap = ListedColormap(
            [
                "#334155",  # 0: kệ #
                "#CBD5E1",  # 1: ô chậm ~
                "#2563EB",  # 2: depot / pickup
                "#22C55E",  # 3: solved
                "#F59E0B",  # 4: station_shortage
                "#EF4444",  # 5: chain_battery
                "#A855F7",  # 6: task_battery
                "#94A3B8",  # 7: khác / timeout
            ]
        )
        ax_l.imshow(code_grid, cmap=cmap, vmin=0, vmax=7, origin="upper")

        # Đường lưới nhẹ + nhãn D, T1..T4, ~
        ax_l.set_xticks(range(n_cols))
        ax_l.set_yticks(range(n_rows))
        ax_l.set_xticks([x - 0.5 for x in range(1, n_cols)], minor=True)
        ax_l.set_yticks([y - 0.5 for y in range(1, n_rows)], minor=True)
        ax_l.grid(which="minor", color="#FFFFFF", linewidth=0.8)
        ax_l.tick_params(which="minor", bottom=False, left=False)

        ax_l.text(
            inst0.depot[1],
            inst0.depot[0],
            "E",
            ha="center",
            va="center",
            color="white",
            fontweight="bold",
            fontsize=9,
        )
        for task in inst0.tasks:
            ax_l.text(
                task.pickup[1],
                task.pickup[0],
                task.id,
                ha="center",
                va="center",
                color="white",
                fontweight="bold",
                fontsize=8,
            )
        for r in range(n_rows):
            for c in range(n_cols):
                if inst0.grid[r][c] == "~":
                    ax_l.text(c, r, "~", ha="center", va="center", color="#334155", fontsize=9)

        legend_items = [
            Patch(facecolor="#22C55E", label="Khả thi"),
            Patch(facecolor="#F59E0B", label="Thiếu trạm"),
            Patch(facecolor="#EF4444", label="Chuỗi pin"),
            Patch(facecolor="#A855F7", label="Pin task"),
            Patch(facecolor="#2563EB", label="Depot / Task"),
            Patch(facecolor="#334155", label="Kệ (#)"),
            Patch(facecolor="#CBD5E1", label="Ô chậm (~)"),
        ]
        ax_l.legend(
            handles=legend_items,
            loc="upper center",
            bbox_to_anchor=(0.5, -0.10),
            ncol=4,
            frameon=False,
            fontsize=7.8,
        )
        ax_l.set_title(f"Bản đồ vị trí đặt trạm (seed={seed0})", fontsize=10.5)

    # Phải: tỷ lệ khả thi theo nhóm tứ phân vị mean_detour trên toàn bộ instance.
    if not sum_d_detour.empty:
        labels = [str(g).removeprefix("detour: ") for g in sum_d_detour["group"]]
        pcts = [float(v) * 100.0 for v in sum_d_detour["share_solved"]]
        xs = list(range(len(labels)))
        bars = ax_r.bar(xs, pcts, width=0.6, color=PALETTE[0])
        for bar, pct in zip(bars, pcts, strict=True):
            ax_r.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 1.5,
                f"{pct:.1f}%",
                ha="center",
                va="bottom",
                fontsize=9,
                fontweight="bold",
            )
        ax_r.set_xticks(xs, labels, rotation=15, ha="right", fontsize=8.5)
        ax_r.set_ylim(0.0, 112.0)
        ax_r.set_xlabel("Nhóm tứ phân vị độ vòng TB: T(d,k) + T(k,p) − T(d,p) (phút)")
        ax_r.set_ylabel("Tỷ lệ vị trí khả thi (%)")
        ax_r.set_title("Tỷ lệ khả thi theo độ vòng trung bình (mọi instance)", fontsize=10.5)
        style_axes(ax_r)

    fig.suptitle(
        "Exp 3+ (Phần D) — Ảnh hưởng của vị trí đặt một trạm sạc (α = 1.5)",
        fontsize=12,
        fontweight="bold",
        y=1.01,
    )
    fig.tight_layout()
    return fig


def _plot_algorithms(sum_e: pd.DataFrame) -> Figure:
    """Vẽ biểu đồ ``algorithms`` (Phần E): tỷ lệ khả thi theo α cho 5 thuật toán (§4.5)."""
    fig, ax = new_figure(1, 1, figsize=(8.8, 4.6))

    for algo in ALGO_ORDER:
        sub = sum_e[sum_e["algo_or_method"] == algo].sort_values("alpha")
        if sub.empty:
            continue
        ls, mk = ALGO_STYLES.get(algo, ("-", "o"))
        ax.plot(
            sub["alpha"],
            sub["share_solved"] * 100.0,
            marker=mk,
            linestyle=ls,
            linewidth=2.2,
            markersize=6.5,
            color=ALGO_COLORS.get(algo, PALETTE[0]),
            label=ALGO_LABELS.get(algo, algo),
        )

    alphas = sorted(float(a) for a in sum_e["alpha"].unique())
    ax.set_xticks(alphas)
    ax.set_ylim(-4.0, 106.0)
    ax.set_xlabel("Hệ số dung lượng pin α (B_max ≈ α × chuyến đi-về TB A*)")
    ax.set_ylabel("Tỷ lệ kho khả thi (%)")
    ax.set_title(
        "Exp 3+ (Phần E) — Tỷ lệ khả thi theo thuật toán tìm chặng và hệ số pin α",
        fontsize=11.5,
        fontweight="bold",
    )
    ax.legend(frameon=False, fontsize=9.5, loc="lower right")
    style_axes(ax)
    fig.tight_layout()
    return fig


def plot(df: pd.DataFrame) -> list[Figure]:
    """Vẽ 6 biểu đồ Exp 3+ theo đúng thứ tự ``CHART_NAMES`` (A: 2 hình; B, C, D, E: mỗi phần 1)."""
    summary = summarize(df)
    hardest_alpha = summary.attrs.get("hardest_alpha")
    return [
        _plot_threshold(df[df["part"] == "A"], summary.attrs["part_a"], hardest_alpha),
        _plot_hardness(summary.attrs["part_a"], hardest_alpha),
        _plot_fleet(summary.attrs["part_b"]),
        _plot_sharing(summary.attrs["part_c"]),
        _plot_placement(df[df["part"] == "D"], summary.attrs["part_d_detour"]),
        _plot_algorithms(summary.attrs["part_e"]),
    ]


def main(argv: Sequence[str] | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Điểm vào dòng lệnh: chạy Exp 3+, lưu CSV/PNG và in bảng tóm tắt (ARCHITECTURE §8)."""
    args = parse_args(
        argv,
        description=(
            "Experiment 3+ — Ngưỡng pin, quy mô đội robot, dùng chung trạm, vị trí trạm "
            "và thuật toán chặng."
        ),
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

    attrs = summary_df.attrs
    part_elapsed = raw_df.attrs.get("part_elapsed_s", {})
    mode_label = "nhanh (quick)" if args.quick else "đầy đủ (full)"
    print(f"[Exp 3+ — {mode_label}] Hoàn thành sau {elapsed_s:.2f}s ({len(raw_df)} dòng).")
    print(f"  Thời gian theo phần (s): {part_elapsed}")
    print(f"  Bỏ qua Base-infeasible: {attrs['skipped_base_infeasible']}")
    print(
        f"  Phần A — nhất quán (status_disagreements): {attrs['status_disagreements']}  |  "
        f"vùng khó nhất ({_CSP_METHOD}): α = {attrs['hardest_alpha']}"
    )
    print(f"  Phần A — mốc demo: {attrs['demo_checkpoints']}")
    print(f"  CSV: {raw_path.name}, {sum_path.name}")
    print(f"  PNG: {', '.join(p.name for p in fig_paths)}")
    return raw_df, summary_df


if __name__ == "__main__":
    main()
