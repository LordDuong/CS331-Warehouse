"""Cầu nối JSON duy nhất giữa trang web HTML/JS và lõi Python ``warehouse`` (MS15 §4.2, MS16 §4.3).

Module này chạy bên trong Pyodide với tên top-level ``bridge`` và trong bộ kiểm thử CPython
với tên ``web.bridge``. Chỉ import thư viện chuẩn Python, ``warehouse.*``, ``ui.validation``,
``ui.timeline`` và ``ui.leg_quality`` (quy tắc R1, R7). Mọi hàm công khai nhận tham số nguyên
thủy và trả về chuỗi JSON UTF-8 có cờ ``"ok": true | false``, không bao giờ ném ngoại lệ sang
JavaScript.
"""

from __future__ import annotations

import json
import math
from typing import Any

from ui.leg_quality import ALGO_ORDER, compare_plans, leg_quality, plan_summary_row
from ui.validation import base_checks
from warehouse import generator, instance_io
from warehouse.demo import BASE_STEPS, ENERGY_STEPS, DemoStep, base_default, energy_default
from warehouse.energy import energy_map_matrix
from warehouse.grid import Grid
from warehouse.instance_io import InstanceError
from warehouse.models import Cell, Instance, Plan, TimetableRow
from warehouse.planner import (
    activity_segments,
    mode_table,
    plan_base,
    plan_energy,
    round_trip_table,
)
from warehouse.scheduling import round_trip
from warehouse.search import ALGORITHMS, leg_points, search
from warehouse.search_energy import energy_search

_ALGO_ORDER: tuple[str, ...] = ALGO_ORDER

_STATUS_LABELS: dict[str, str] = {
    "solved": "Feasible",
    "infeasible": "Infeasible",
    "timeout": "Time limit reached",
}

_MODE_LABELS: dict[str, str] = {
    "direct": "direct",
    "pre": "charge before",
    "post": "charge after",
}


def _dumps(payload: dict[str, Any]) -> str:
    """Tuần tự hóa từ điển kết quả sang chuỗi JSON giữ nguyên ký tự Unicode (MS15 §4.2)."""
    return json.dumps(payload, ensure_ascii=False)


def _count(n: int, noun: str) -> str:
    """Ghép số lượng với danh từ tiếng Anh, thêm "s" khi khác 1."""
    return f"{n} {noun}" if n == 1 else f"{n} {noun}s"


def _error(message: str) -> str:
    """Đóng gói phản hồi lỗi chuẩn ``{"ok": false, "error": ...}`` gửi về JavaScript."""
    return _dumps({"ok": False, "error": message})


def _to_cell(raw: Any, label: str) -> Cell:
    """Chuyển tọa độ ``[row, col]`` từ JSON sang tuple ``(int, int)`` trước khi gọi lõi."""
    if not isinstance(raw, (list, tuple)) or len(raw) != 2:
        raise ValueError(f"Coordinate {label} must be a [row, column] pair, got {raw!r}.")
    r, c = raw[0], raw[1]
    if (
        isinstance(r, bool)
        or isinstance(c, bool)
        or not isinstance(r, int)
        or not isinstance(c, int)
    ):
        raise ValueError(f"Coordinate {label} must be two integers, got {raw!r}.")
    return (r, c)


def _serialize_step(step: DemoStep, default_inst: Instance) -> dict[str, Any]:
    """Chuyển một ``DemoStep`` và instance sau khi áp dụng sang dict JSON (MS15 §4.2)."""
    applied = step.apply(default_inst)
    return {
        "id": step.id,
        "title": step.title,
        "note": step.note,
        "expect_status": step.expect_status,
        "expect_code": step.expect_code,
        "expect_tasks": list(step.expect_tasks),
        "expect_no_stations": step.expect_no_stations,
        "instance": instance_io.to_dict(applied),
    }


def demo_catalog() -> str:
    """Trả về danh mục kịch bản demo Base (6 bước) và Base + pin (7 bước) dạng JSON (MS15 §4.2)."""
    try:
        base_inst = base_default()
        energy_inst = energy_default()
        return _dumps(
            {
                "ok": True,
                "base": {
                    "instance": instance_io.to_dict(base_inst),
                    "steps": [_serialize_step(step, base_inst) for step in BASE_STEPS],
                },
                "energy": {
                    "instance": instance_io.to_dict(energy_inst),
                    "steps": [_serialize_step(step, energy_inst) for step in ENERGY_STEPS],
                },
            }
        )
    except Exception as exc:  # noqa: BLE001
        return _error(str(exc))


def check_instance(instance_json: str) -> str:
    """Kiểm tra tính hợp lệ của chuỗi JSON instance bằng bộ nạp ``instance_io`` (MS15 §4.2)."""
    try:
        instance_io.loads(instance_json)
        return _dumps({"ok": True})
    except InstanceError as exc:
        return _error(str(exc))
    except Exception as exc:  # noqa: BLE001
        return _error(f"Instance validation error: {exc}")


def _build_events(instance: Instance, mode: str, plan_obj: Plan) -> dict[str, list[dict[str, Any]]]:
    """Dựng chuỗi sự kiện theo thời gian cho từng robot để hoạt hình và biểu đồ pin (MS15 §4.2.1).

    Với mỗi robot và mỗi slot ``j = 1..m`` bắt đầu tại ``T_j``:
    1. Phát ``"start"`` tại ``depot`` với mức pin ``row.battery_start`` (``None`` ở Base).
    2. Nếu ``idle``: dừng slot tại đây.
    3. Với từng ô ``cells[i]`` (``i ≥ 1``): cộng ``τ(cell)``, trừ ``e(cell)`` (nếu có pin), phát
       ``"pickup"`` ở lần đầu tới ô lấy hàng của task hoặc ``"move"``. Khi ``i == route.charge_at``
       và ``row.charge_minutes > 0``: phát từng phút ``"charge"`` (``t += 1``,
       ``battery = min(B_max, battery + ρ)``).
    4. Sau ô cuối cùng: phát ``"end"`` tại cùng thời điểm ``t`` và ô cuối (depot).
    """
    events_by_robot: dict[str, list[dict[str, Any]]] = {r.id: [] for r in instance.robots}
    if plan_obj.status != "solved":
        return events_by_robot

    grid = Grid.from_instance(instance)
    row_by_key: dict[tuple[str, int], TimetableRow] = {
        (row.robot, row.slot): row for row in plan_obj.timetable
    }
    is_energy = mode == "energy"
    rho = instance.energy.rho if instance.energy is not None else 1
    depot_xy = [instance.depot[0], instance.depot[1]]

    for robot in instance.robots:
        robot_events = events_by_robot[robot.id]
        b_max = robot.B_max

        for slot in range(1, instance.m + 1):
            row = row_by_key[(robot.id, slot)]
            t = instance.slot_start(slot)
            battery: int | None = row.battery_start if is_energy else None

            robot_events.append(
                {
                    "t": t,
                    "cell": list(depot_xy),
                    "battery": battery,
                    "phase": "start",
                    "slot": slot,
                    "task": row.task_id,
                }
            )

            if row.activity == "idle":
                continue

            route = plan_obj.routes[(robot.id, slot)]
            cells = route.cells
            pickup_cell: Cell | None = (
                instance.task(row.task_id).pickup
                if row.activity == "task" and row.task_id is not None
                else None
            )
            picked_up = False

            for idx in range(1, len(cells)):
                cell = cells[idx]
                t += grid.tau(cell)
                if battery is not None:
                    battery -= grid.energy(cell)

                if pickup_cell is not None and not picked_up and cell == pickup_cell:
                    phase = "pickup"
                    picked_up = True
                else:
                    phase = "move"

                robot_events.append(
                    {
                        "t": t,
                        "cell": [cell[0], cell[1]],
                        "battery": battery,
                        "phase": phase,
                        "slot": slot,
                        "task": row.task_id,
                    }
                )

                if (
                    route.charge_at is not None
                    and idx == route.charge_at
                    and row.charge_minutes > 0
                ):
                    assert battery is not None and b_max is not None
                    for _ in range(row.charge_minutes):
                        t += 1
                        battery = min(b_max, battery + rho)
                        robot_events.append(
                            {
                                "t": t,
                                "cell": [cell[0], cell[1]],
                                "battery": battery,
                                "phase": "charge",
                                "slot": slot,
                                "task": row.task_id,
                            }
                        )

            end_cell = cells[-1] if cells else instance.depot
            robot_events.append(
                {
                    "t": t,
                    "cell": [end_cell[0], end_cell[1]],
                    "battery": battery,
                    "phase": "end",
                    "slot": slot,
                    "task": row.task_id,
                }
            )

    return events_by_robot


def _build_explain(instance: Instance, mode: str, plan_obj: Plan) -> list[dict[str, str]]:
    """Tạo danh sách câu giải thích tiếng Anh tất định cho bảng 'Vì sao?' (MS15 §4.2.2)."""
    items: list[dict[str, str]] = []

    status_label = _STATUS_LABELS.get(plan_obj.status, plan_obj.status)
    calls = int(plan_obj.stats.get("calls", 0))
    backtracks = int(plan_obj.stats.get("backtracks", 0))
    items.append(
        {
            "kind": "summary",
            "text": (
                f"{_count(len(instance.tasks), 'task')}, {_count(len(instance.robots), 'robot')}, "
                f"{_count(instance.m, 'slot')} — "
                f"{status_label}; the CSP solver made {_count(calls, 'call')} and "
                f"{_count(backtracks, 'backtrack')}"
            ),
        }
    )

    if plan_obj.status == "solved":
        for row in plan_obj.timetable:
            slot_len = instance.slots[row.slot - 1]
            duration = row.end - row.start
            if row.activity == "task" and row.task_id is not None:
                task = instance.task(row.task_id)
                e_t, l_t = task.window
                if mode == "base":
                    text = (
                        f"{task.id} → {row.robot}, slot {row.slot}: round trip {duration} min ≤ "
                        f"slot {slot_len} min; window [{e_t}, {l_t}]; {row.robot} is eligible"
                    )
                else:
                    if row.mode == "direct":
                        mode_desc = _MODE_LABELS["direct"]
                    else:
                        mode_label = _MODE_LABELS.get(row.mode, row.mode)
                        mode_desc = (
                            f"{mode_label} at station {row.station} ({row.mode})"
                            if row.station is not None
                            else row.mode
                        )
                    charge_desc = (
                        f", charging {row.charge_minutes} min"
                        if row.charge_minutes > 0
                        else ", no charging"
                    )
                    text = (
                        f"{task.id} → {row.robot}, slot {row.slot} ({mode_desc}): "
                        f"total {duration} min ≤ slot {slot_len} min; window [{e_t}, {l_t}]; "
                        f"battery {row.battery_start} → {row.battery_end}{charge_desc}"
                    )
                items.append({"kind": "assignment", "text": text})
            elif row.activity == "charge":
                items.append(
                    {
                        "kind": "charge",
                        "text": (
                            f"{row.robot}, slot {row.slot}: charge only at station {row.station} "
                            f"(charging {row.charge_minutes} min, total {duration} min ≤ "
                            f"slot {slot_len} min; battery {row.battery_start} → {row.battery_end})"
                        ),
                    }
                )
        return items

    if plan_obj.diagnosis is not None:
        diag = plan_obj.diagnosis
        for raw_line in diag.message.splitlines():
            line = raw_line.strip()
            if line:
                items.append({"kind": "reason", "text": line})

        if diag.code in ("task_domain_empty", "task_time_or_base"):
            all_slots_desc = ", ".join(
                f"Slot {j} is {instance.slots[j - 1]} min" for j in range(1, instance.m + 1)
            )
            for tid in diag.tasks:
                task = instance.task(tid)
                rt = round_trip(plan_obj.legs, tid)
                e_t, l_t = task.window
                if rt is None:
                    text = (
                        f"{tid}: no path between the depot and the pickup cell "
                        f"({task.pickup[0]}, {task.pickup[1]})"
                    )
                else:
                    win_slots = list(range(e_t, l_t + 1))
                    short_slots = [j for j in win_slots if instance.slots[j - 1] < rt]
                    if len(win_slots) == 1 and short_slots:
                        j = short_slots[0]
                        text = (
                            f"{tid}: round trip {rt} min, but Slot {j} is only "
                            f"{instance.slots[j - 1]} min long (slots: {all_slots_desc})"
                        )
                    elif short_slots and len(short_slots) == len(win_slots):
                        short_desc = ", ".join(
                            f"Slot {j} is only {instance.slots[j - 1]} min" for j in short_slots
                        )
                        text = (
                            f"{tid}: round trip {rt} min, longer than every slot in the window "
                            f"[{e_t}, {l_t}] ({short_desc}; slots: {all_slots_desc})"
                        )
                    else:
                        text = (
                            f"{tid}: round trip {rt} min, window [{e_t}, {l_t}] "
                            f"(slots: {all_slots_desc})"
                        )
                items.append({"kind": "reason", "text": text})

    return items


def _validate_plan_params(mode: str, time_limit_s: float) -> float:
    """Kiểm tra ``mode`` và ``time_limit_s`` dùng chung cho ``plan`` và so sánh 5 thuật toán."""
    if mode not in ("base", "energy"):
        raise ValueError(f"Invalid planning mode: '{mode}'. Choose 'base' or 'energy'.")
    if isinstance(time_limit_s, bool) or not isinstance(time_limit_s, (int, float)):
        raise ValueError(f"The time limit must be a real number, got {time_limit_s!r}.")
    limit = float(time_limit_s)
    if not math.isfinite(limit) or limit < 0.0:
        raise ValueError(f"The time limit must be finite and ≥ 0, got {time_limit_s!r}.")
    return limit


def _serialize_timetable(plan_obj: Plan) -> list[dict[str, Any]]:
    """Chuyển ``plan_obj.timetable`` sang danh sách dict JSON."""
    return [
        {
            "slot": row.slot,
            "robot": row.robot,
            "activity": row.activity,
            "task_id": row.task_id,
            "mode": row.mode,
            "station": row.station,
            "start": row.start,
            "end": row.end,
            "charge_minutes": row.charge_minutes,
            "battery_start": row.battery_start,
            "battery_end": row.battery_end,
        }
        for row in plan_obj.timetable
    ]


def _serialize_routes(plan_obj: Plan) -> list[dict[str, Any]]:
    """Chuyển ``plan_obj.routes`` sang định dạng JSON dùng chung cho ``renderWarehouseGrid``."""
    return [
        {
            "robot": row.robot,
            "slot": row.slot,
            "cells": [[c[0], c[1]] for c in plan_obj.routes[(row.robot, row.slot)].cells],
            "charge_at": plan_obj.routes[(row.robot, row.slot)].charge_at,
        }
        for row in plan_obj.timetable
        if (row.robot, row.slot) in plan_obj.routes
    ]


def _serialize_outward_paths(instance: Instance, plan_obj: Plan) -> dict[str, list[list[int]]]:
    """Trích đường đi chiều đi ``depot → task`` cho từng task từ bảng chặng."""
    outward_paths: dict[str, list[list[int]]] = {}
    for task in instance.tasks:
        leg = plan_obj.legs.get(("depot", task.id))
        if leg is not None and leg.found and leg.path:
            outward_paths[task.id] = [[c[0], c[1]] for c in leg.path]
    return outward_paths


def plan(
    instance_json: str,
    mode: str,
    algo: str,
    method: str,
    time_limit_s: float,
) -> str:
    """Chạy lập lịch Base hoặc Base + pin và trả về đầy đủ bảng, lộ trình, sự kiện, giải thích.

    Thực hiện MS15 §4.2, MS16 §4.3 và quy ước C12 sửa đổi + C17: luôn chạy đúng thuật toán
    ``algo`` người dùng chọn (không tự đổi sang A*) và đính kèm ``leg_quality``.
    """
    try:
        limit = _validate_plan_params(mode, time_limit_s)
        if algo not in ALGORITHMS:
            valid = ", ".join(_ALGO_ORDER)
            return _error(f"Invalid search algorithm: '{algo}'. Choose one of: {valid}.")

        instance = instance_io.loads(instance_json)

        if mode == "base":
            plan_obj = plan_base(instance, algo=algo, method=method, time_limit_s=limit)
        else:
            plan_obj = plan_energy(instance, algo=algo, method=method, time_limit_s=limit)

        points_map = leg_points(instance)
        points_json = {pid: [cell[0], cell[1]] for pid, cell in points_map.items()}
        legs_json = [
            {
                "from": u,
                "to": v,
                "time": plan_obj.legs[(u, v)].time,
                "energy": plan_obj.legs[(u, v)].energy,
            }
            for u in points_map
            for v in points_map
            if (u, v) in plan_obj.legs
        ]

        outward_paths = _serialize_outward_paths(instance, plan_obj)
        timetable_json = _serialize_timetable(plan_obj)
        routes_json = _serialize_routes(plan_obj)

        segments_json = [
            {
                "robot": row.robot,
                "slot": row.slot,
                "segments": activity_segments(instance, plan_obj.legs, row),
            }
            for row in plan_obj.timetable
            if row.activity != "idle"
        ]

        diagnosis_json: dict[str, Any] | None = None
        if plan_obj.diagnosis is not None:
            diagnosis_json = {
                "code": plan_obj.diagnosis.code,
                "step": plan_obj.diagnosis.step,
                "tasks": list(plan_obj.diagnosis.tasks),
                "message": plan_obj.diagnosis.message,
                "no_stations": plan_obj.diagnosis.no_stations,
            }

        rt_rows = round_trip_table(instance, plan_obj.legs) if mode == "base" else []
        m_rows = mode_table(instance, plan_obj.legs) if mode == "energy" else []
        checks_json = (
            [
                {"label": chk.label, "ok": chk.ok, "detail": chk.detail}
                for chk in base_checks(instance, plan_obj)
            ]
            if mode == "base"
            else []
        )

        events = _build_events(instance, mode, plan_obj)
        explain = _build_explain(instance, mode, plan_obj)
        quality = leg_quality(instance, plan_obj.legs, algo)

        return _dumps(
            {
                "ok": True,
                "mode": mode,
                "algo": algo,
                "leg_quality": quality,
                "status": plan_obj.status,
                "stats": dict(plan_obj.stats),
                "diagnosis": diagnosis_json,
                "timetable": timetable_json,
                "routes": routes_json,
                "segments": segments_json,
                "outward_paths": outward_paths,
                "points": points_json,
                "legs": legs_json,
                "round_trip": rt_rows,
                "mode_table": m_rows,
                "checks": checks_json,
                "events": events,
                "horizon": sum(instance.slots),
                "explain": explain,
            }
        )
    except Exception as exc:  # noqa: BLE001
        return _error(str(exc))


def compare_plan_algorithms(
    instance_json: str,
    mode: str,
    method: str,
    time_limit_s: float,
) -> str:
    """So sánh kết quả lập lịch của cả 5 thuật toán trên cùng kho và trả kèm lộ trình (C17)."""
    try:
        limit = _validate_plan_params(mode, time_limit_s)
        instance = instance_io.loads(instance_json)
        plans = compare_plans(instance, mode, method, limit)
        optimal_legs = plans["astar"].legs

        rows: list[dict[str, Any]] = []
        routes_by_algo: dict[str, list[dict[str, Any]]] = {}
        timetables_by_algo: dict[str, list[dict[str, Any]]] = {}
        outward_by_algo: dict[str, dict[str, list[list[int]]]] = {}

        for algo in _ALGO_ORDER:
            plan_obj = plans[algo]
            quality = leg_quality(instance, plan_obj.legs, algo, optimal_legs=optimal_legs)
            rows.append(plan_summary_row(instance, mode, algo, plan_obj, quality))
            routes_by_algo[algo] = _serialize_routes(plan_obj)
            timetables_by_algo[algo] = _serialize_timetable(plan_obj)
            outward_by_algo[algo] = _serialize_outward_paths(instance, plan_obj)

        optimal_round_trips = {
            task.id: round_trip(optimal_legs, task.id) for task in instance.tasks
        }

        return _dumps(
            {
                "ok": True,
                "mode": mode,
                "method": method,
                "rows": rows,
                "routes": routes_by_algo,
                "timetables": timetables_by_algo,
                "outward_paths": outward_by_algo,
                "optimal_round_trips": optimal_round_trips,
            }
        )
    except Exception as exc:  # noqa: BLE001
        return _error(str(exc))


def _compare_search_impl(case_data: dict[str, Any], with_trace: bool) -> dict[str, Any]:
    """Chạy cả 5 thuật toán trên một ca tìm đường và kiểm tra nhất quán khi bật trace."""
    if not isinstance(case_data, dict):
        raise ValueError("The search case must be a JSON object (dict).")

    raw_grid = case_data.get("grid")
    if not isinstance(raw_grid, list) or not raw_grid:
        raise ValueError("The 'grid' field of the search case must be a non-empty list of strings.")
    terrain = case_data.get("terrain", instance_io.DEFAULT_TERRAIN)
    cost = case_data.get("cost", instance_io.DEFAULT_COST)
    start = _to_cell(case_data.get("start"), "start")
    goal = _to_cell(case_data.get("goal"), "goal")

    grid = Grid(raw_grid, terrain, cost)
    results: dict[str, dict[str, Any]] = {}

    for algo in _ALGO_ORDER:
        plain = search(grid, start, goal, algo)
        entry: dict[str, Any] = {
            "found": plain.found,
            "path": [[c[0], c[1]] for c in plain.path],
            "moves": plain.moves,
            "cost": plain.cost,
            "expanded": plain.expanded,
            "time_ms": plain.time_ms,
        }
        if with_trace:
            trace_events: list[list[Any]] = []

            def _on_event(kind: str, cell: Cell, buf: list[list[Any]] = trace_events) -> None:
                buf.append([kind, cell[0], cell[1]])

            traced = search(grid, start, goal, algo, trace=_on_event)
            if (
                traced.found != plain.found
                or traced.path != plain.path
                or traced.moves != plain.moves
                or traced.cost != plain.cost
                or traced.expanded != plain.expanded
            ):
                raise RuntimeError(
                    f"The traced search result differs from the normal run for algorithm '{algo}'."
                )
            entry["trace"] = trace_events
        results[algo] = entry

    return {"ok": True, "results": results}


def compare_search(case_json: str, with_trace: bool) -> str:
    """So sánh 5 thuật toán BFS/DFS/UCS/Greedy/A* và ghi trace tùy chọn (MS15 §4.2, C16).

    ``time_ms`` luôn lấy từ lượt chạy không gắn ``trace``; khi ``with_trace=True``, chạy thêm
    lượt thứ hai gắn ``trace`` và kiểm tra mọi chỉ số đường đi/mở rộng khớp tuyệt đối.
    """
    try:
        case_data = json.loads(case_json)
        return _dumps(_compare_search_impl(case_data, bool(with_trace)))
    except json.JSONDecodeError as exc:
        return _error(f"Invalid search case JSON: {exc}")
    except Exception as exc:  # noqa: BLE001
        return _error(str(exc))


def random_search_case(
    size: int,
    density: float,
    weighted: bool,
    seed: int,
    walled: bool,
) -> str:
    """Sinh ca tìm đường ngẫu nhiên Exp 1 dùng cùng bộ sinh với ``ui/route_panel`` (MS15 §4.2)."""
    try:
        size_i = int(size)
        density_f = float(density)
        weighted_b = bool(weighted)
        seed_i = int(seed)
        walled_b = bool(walled)

        if walled_b:
            grid_rows, start, goal = generator.walled_case(seed_i, size_i)
            label = (
                f"Random warehouse {size_i}×{size_i} — walled-in goal "
                f"(seed={seed_i}, fixed density=0.2, weighted)"
            )
        else:
            grid_rows, start, goal = generator.search_case(seed_i, size_i, density_f, weighted_b)
            cost_desc = "non-uniform cost (15% slow cells)" if weighted_b else "uniform cost"
            label = (
                f"Random warehouse {size_i}×{size_i} "
                f"(seed={seed_i}, density={density_f:g}, {cost_desc})"
            )

        return _dumps(
            {
                "ok": True,
                "label": label,
                "case": {
                    "grid": list(grid_rows),
                    "terrain": dict(instance_io.DEFAULT_TERRAIN),
                    "cost": dict(instance_io.DEFAULT_COST),
                    "start": [start[0], start[1]],
                    "goal": [goal[0], goal[1]],
                },
            }
        )
    except Exception as exc:  # noqa: BLE001
        return _error(str(exc))


def random_instance(
    kind: str,
    seed: int,
    size: int,
    n_tasks: int,
    n_robots: int,
    n_slots: int,
    n_stations: int,
) -> str:
    """Sinh instance ngẫu nhiên Base hoặc Base + pin tất định theo seed (MS15 §4.2, §5.8)."""
    try:
        seed_i = int(seed)
        size_i = int(size)
        tasks_i = int(n_tasks)
        robots_i = int(n_robots)
        slots_i = int(n_slots)
        stations_i = int(n_stations)

        if kind == "base":
            inst = generator.base_instance(
                seed_i,
                size=size_i,
                n_tasks=tasks_i,
                n_robots=robots_i,
                n_slots=slots_i,
            )
        elif kind == "energy":
            inst = generator.energy_instance(
                seed_i,
                size=size_i,
                n_tasks=tasks_i,
                n_robots=robots_i,
                n_slots=slots_i,
                n_stations=stations_i,
            )
        else:
            return _error(f"Invalid instance type: '{kind}'. Choose 'base' or 'energy'.")

        return _dumps({"ok": True, "instance": instance_io.to_dict(inst)})
    except Exception as exc:  # noqa: BLE001
        return _error(str(exc))


def _run_energy_path_entry(
    instance: Instance,
    start_r: int,
    start_c: int,
    b_start: int,
    goal_r: int,
    goal_c: int,
    algo: str,
    prune_energy_map: bool,
    prune_dominance: bool,
    b_max: int | None = None,
) -> dict[str, Any]:
    """Chạy một lượt ``energy_search`` và trả về từ điển kết quả dùng chung (MS16 §4.3)."""
    res = energy_search(
        instance,
        (int(start_r), int(start_c)),
        int(b_start),
        (int(goal_r), int(goal_c)),
        algo,
        prune_energy_map=bool(prune_energy_map),
        prune_dominance=bool(prune_dominance),
        b_max=None if b_max is None else int(b_max),
    )
    return {
        "algo": res.algo,
        "found": res.found,
        "outcome": res.outcome,
        "cost": res.cost,
        "charge_minutes": res.charge_minutes,
        "moves": res.moves,
        "expanded": res.expanded,
        "states_generated": res.states_generated,
        "time_ms": res.time_ms,
        "path": [[c[0], c[1]] for c in res.path],
        "states": [[[c[0], c[1]], b] for c, b in res.states],
    }


def energy_path(
    instance_json: str,
    start_r: int,
    start_c: int,
    b_start: int,
    goal_r: int,
    goal_c: int,
    algo: str,
    prune_energy_map: bool,
    prune_dominance: bool,
    b_max: int | None = None,
) -> str:
    """Chạy truy vấn độc lập 'Tìm đường có pin' trên không gian ``(ô, pin)`` (đặc tả §7, §4.2)."""
    try:
        instance = instance_io.loads(instance_json)
        entry = _run_energy_path_entry(
            instance,
            start_r,
            start_c,
            b_start,
            goal_r,
            goal_c,
            algo,
            prune_energy_map,
            prune_dominance,
            b_max,
        )
        return _dumps({"ok": True, **entry})
    except Exception as exc:  # noqa: BLE001
        return _error(str(exc))


def compare_energy_paths(
    instance_json: str,
    start_r: int,
    start_c: int,
    b_start: int,
    goal_r: int,
    goal_c: int,
    prune_energy_map: bool,
    prune_dominance: bool,
    b_max: int | None = None,
) -> str:
    """Chạy truy vấn 1b 'Tìm đường có pin' cho cả 5 thuật toán theo ``ALGO_ORDER`` (MS16 §4.3)."""
    try:
        instance = instance_io.loads(instance_json)
        rows = [
            _run_energy_path_entry(
                instance,
                start_r,
                start_c,
                b_start,
                goal_r,
                goal_c,
                algo,
                prune_energy_map,
                prune_dominance,
                b_max,
            )
            for algo in _ALGO_ORDER
        ]
        return _dumps({"ok": True, "rows": rows})
    except Exception as exc:  # noqa: BLE001
        return _error(str(exc))


def energy_layer(instance_json: str) -> str:
    """Tính ma trận 2D năng lượng tối thiểu tới trạm sạc đang bật gần nhất (đặc tả §7, §4.2)."""
    try:
        instance = instance_io.loads(instance_json)
        active_cells = [s.cell for s in instance.active_stations()]
        matrix = energy_map_matrix(Grid.from_instance(instance), active_cells)
        return _dumps({"ok": True, "matrix": matrix})
    except Exception as exc:  # noqa: BLE001
        return _error(str(exc))
