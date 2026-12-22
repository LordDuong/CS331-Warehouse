"""Experiment 4 — Pin, đội robot và trạm sạc: 3 phần trên cùng mã nguồn bản Extended (đặc tả §16.2).

Tên module và tiền tố ``exp3p`` được giữ nguyên cho ổn định tên tệp; tên hiển thị là "Exp 4".

- Phần A (battery threshold): 30 instance 10×10 khả thi ở bản Base (4 task, 2 robot, 3 slot,
  1 trạm), quét 15 mức ``α ∈ {0.5, 0.75, …, 4.0}`` với ``B_max = max(1, round(α × mean_rt))``,
  giải bằng cả 3 phương pháp CSP (cộng ``mac`` nếu có), tìm vùng khó nhất; kèm các mốc kiểm
  chứng demo (``demo.ENERGY_CHECKPOINTS`` và quét demo không trạm ``B_max = 24…30``).
- Phần B (fleet sizing): với 6 task / 4 slot, quét hệ số pin ``α ∈ [1.0, 4.0]`` tăng dần
  (dừng ở lần ``solved`` đầu tiên nhờ Tính chất 1 §8.2) theo cặp ``(số robot k, số trạm s)``.
- Phần C (station sharing): 2 robot, 3 slot, tăng khối lượng ``N ∈ {2..6}`` trên cùng bản đồ
  và cùng ``B_max`` (tính từ round trip TB của đủ 6 task), so sánh 4 cấu hình trạm
  ``(0,1), (1,1), (2,1), (1,2)`` ở ``α ∈ {1.5, 2.5}`` kèm phân bố chẩn đoán 5 bước.

Seed của lượt rút ``idx`` trong phần ``P``: ``base_seed * 1_000_000 + PART_OFFSETS[P] + idx``;
lượt rút có CSP Base không ``solved`` (``bt_mrv_fc``, ngoài phép đo) bị bỏ qua và đếm vào
``attrs["skipped_base_infeasible"]``. Các offset giữ nguyên nên số liệu tái lập.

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
    "diagnosis",
    "scan_upper_bound",
)
CHART_NAMES: tuple[str, ...] = (
    "threshold",
    "hardness",
    "fleet",
    "sharing",
)
PARTS: tuple[str, ...] = ("A", "B", "C")

PART_OFFSETS: dict[str, int] = {
    "A": 300_000,
    "B": 500_000,
    "C": 510_000,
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

# Cấu hình Phần A (ngưỡng pin; bộ sinh giữ xác suất ràng buộc phụ mặc định của bộ sinh)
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

# Số lượng instance & giới hạn thời gian cho Phần B–C (Phần A có cấu hình riêng ở trên)
_FULL_N_INST = 20
_FULL_TIME_LIMIT_S = 3.0
_QUICK_N_INST = 2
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
            raise ValueError(f"Task '{task.id}' không liên thông với depot trong Exp 4.")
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
) -> Instance:
    """Tạo biến thể từ ``base`` qua ``instance_io.to_dict`` → sửa → ``from_dict`` (§4.1).

    Giữ ``n_robots`` robot đầu, ``n_stations`` trạm đầu, ``n_tasks`` task đầu, cập nhật
    ``eligible``/``after`` tương ứng và (tùy chọn) đổi ``rho``.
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
                f"Không tìm đủ {target} instance Standard-feasible cho Exp 4 Phần {part} "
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
                f"Không tìm đủ {target} instance Standard-feasible cho Exp 4 Phần A "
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


def run(quick: bool = False, seed: int = 0) -> pd.DataFrame:
    """Chạy toàn bộ 3 phần (A–C) của Experiment 4 (đặc tả §16.2).

    Bảng chặng được tính ngoài phép đo thời gian giải CSP; ``attrs`` giữ số lượt rút bị bỏ
    qua (``skipped_base_infeasible``) và thời gian chạy (``part_elapsed_s``) theo từng phần.
    """
    time_limit_s = _QUICK_TIME_LIMIT_S if quick else _FULL_TIME_LIMIT_S
    runners = {
        "A": lambda: _run_part_a(seed, quick=quick),
        "B": lambda: _run_part_b(seed, quick=quick, time_limit_s=time_limit_s),
        "C": lambda: _run_part_c(seed, quick=quick, time_limit_s=time_limit_s),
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


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    """Tổng hợp cả 3 phần Exp 4 thành một bảng duy nhất có cột ``part`` (đặc tả §16.2).

    Gắn vào ``summary.attrs``: ``skipped_base_infeasible`` (dict theo phần),
    ``status_disagreements``, ``hardest_alpha``, ``hardest_alpha_by_method``,
    ``demo_checkpoints`` (Phần A) và các bảng con ``part_a``, ``part_b``, ``part_c``.
    """
    sum_a, info_a = _summarize_part_a(df[df["part"] == "A"])
    sum_b = _summarize_part_b(df[df["part"] == "B"])
    sum_c = _summarize_part_c(df[df["part"] == "C"])
    non_empty = [f for f in (sum_a, sum_b, sum_c) if not f.empty]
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
        label=f"% feasible ({METHOD_LABELS.get(ref_method, ref_method)})",
    )
    if alphas:
        ax_l.fill_between(alphas, pcts, alpha=0.12, color=PALETTE[0])
    if hardest_alpha is not None:
        ax_l.axvline(
            hardest_alpha,
            color="#DC2626",
            linestyle="--",
            linewidth=1.4,
            label=f"Hardest region (α = {hardest_alpha:g})",
        )
    ax_l.set_ylim(-3.0, 105.0)
    ax_l.set_xlabel("Battery factor α (B_max ≈ α × mean round trip)")
    ax_l.set_ylabel("Feasible instances (%)")
    ax_l.set_title("Feasibility transition on random instances", fontsize=11, fontweight="bold")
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
    ax_r.set_yticks([0.15, 1.0], ["Infeasible", "Feasible"])
    ax_r.set_xticks(x_demo, labels, rotation=32, ha="right", fontsize=8.5)
    ax_r.set_xlabel("Demo checkpoint (0K: no station, by B_max; K: station distance x)")
    ax_r.set_title("Thresholds on the demo instance", fontsize=11, fontweight="bold")
    style_axes(ax_r)

    fig.suptitle(
        "Exp 4 (Part A) — Battery threshold: feasible share and demo checkpoints",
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
    ax_c.set_xlabel("Battery factor α")
    ax_c.set_ylabel("Median recursive calls (log scale)")
    ax_c.set_title("Recursive calls by α", fontsize=11, fontweight="bold")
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
            label=f"Hardest (α = {hardest_alpha:g})",
        )
    if methods:
        ax_t.set_yscale("log")
    ax_t.set_xlabel("Battery factor α")
    ax_t.set_ylabel("Median solving time (ms, log scale)")
    ax_t.set_title("Median solving time by α", fontsize=11, fontweight="bold")
    style_axes(ax_t)

    handles, labels = ax_t.get_legend_handles_labels()
    fig.suptitle(
        "Exp 4 (Part A) — Search difficulty (easy – hard – easy) around the battery threshold",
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
    markers = ("o", "s", "^", "D")

    for idx, s in enumerate(stations_list):
        sub = sum_b[sum_b["stations"] == s].sort_values("robots")
        color = PALETTE[idx % len(PALETTE)]
        marker = markers[idx % len(markers)]
        label = f"{s} station" if s == 1 else f"{s} stations"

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
    ax_l.set_xlabel("Number of robots (k)")
    ax_l.set_ylabel("Median minimum α (× mean round trip)")
    ax_l.set_title("Minimum battery capacity needed (feasible cases)", fontsize=10.5)
    ax_l.legend(frameon=False, fontsize=9)
    style_axes(ax_l)

    ax_r.set_xticks(k_list)
    ax_r.set_ylim(-4.0, 106.0)
    ax_r.set_xlabel("Number of robots (k)")
    ax_r.set_ylabel("Feasible at α ≤ 4.0 (%)")
    ax_r.set_title("Share of warehouses solved with α ≤ 4.0", fontsize=10.5)
    ax_r.legend(frameon=False, fontsize=9, loc="lower right")
    style_axes(ax_r)

    fig.suptitle(
        "Exp 4 (Part B) — Minimum battery (× mean round trip) by robots and stations",
        fontsize=12,
        fontweight="bold",
        y=1.01,
    )
    fig.text(
        0.5,
        -0.02,
        "≤ (hollow marker; the number in brackets counts upper-bound cases): "
        "the median includes scans with a timeout (upper bound).",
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
        (0, 1): ("0 stations", PALETTE[4], "--", "x"),
        (1, 1): ("1 station (ρ=1)", PALETTE[0], "-", "o"),
        (2, 1): ("2 stations (ρ=1)", PALETTE[2], "-", "s"),
        (1, 2): ("1 fast station (ρ=2)", PALETTE[1], "-.", "^"),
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
        ax.set_xlabel("Number of tasks N (slot utilisation N / 6)")
        ax.set_title(f"α = {alpha:g} (B_max ≈ {alpha:g}× mean round trip)", fontsize=10.5)
        style_axes(ax)

    axes[0].set_ylabel("Feasible (%)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle(
        "Exp 4 (Part C) — Two robots sharing charging stations as the workload N grows",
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


def plot(df: pd.DataFrame) -> list[Figure]:
    """Vẽ 4 biểu đồ Exp 4 theo đúng thứ tự ``CHART_NAMES`` (A: 2 hình; B, C: mỗi phần 1)."""
    summary = summarize(df)
    hardest_alpha = summary.attrs.get("hardest_alpha")
    return [
        _plot_threshold(df[df["part"] == "A"], summary.attrs["part_a"], hardest_alpha),
        _plot_hardness(summary.attrs["part_a"], hardest_alpha),
        _plot_fleet(summary.attrs["part_b"]),
        _plot_sharing(summary.attrs["part_c"]),
    ]


def main(argv: Sequence[str] | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Điểm vào dòng lệnh: chạy Exp 4, lưu CSV/PNG và in bảng tóm tắt (ARCHITECTURE §8)."""
    args = parse_args(
        argv,
        description=("Experiment 4 — Ngưỡng pin, quy mô đội robot và dùng chung trạm sạc."),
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
    print(f"[Exp 4 — {mode_label}] Hoàn thành sau {elapsed_s:.2f}s ({len(raw_df)} dòng).")
    print(f"  Thời gian theo phần (s): {part_elapsed}")
    print(f"  Bỏ qua Standard-infeasible: {attrs['skipped_base_infeasible']}")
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
