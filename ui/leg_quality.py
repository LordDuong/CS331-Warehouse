"""Đánh giá chất lượng bảng chặng (C17) và so sánh 5 thuật toán tìm đường (MS16 §4.2).

Module thuần chỉ import thư viện chuẩn Python và ``warehouse`` (quy tắc R7), dùng chung
cho cầu nối trang web ``web/bridge.py`` và giao diện Streamlit ``ui/tab_energy.py``.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from warehouse.models import Instance, LegTable, Plan
from warehouse.planner import plan_base, plan_energy
from warehouse.scheduling import round_trip
from warehouse.search import build_leg_table, leg_points

ALGO_ORDER: tuple[str, ...] = ("bfs", "dfs", "ucs", "greedy", "astar")
_OPTIMAL_ALGOS: frozenset[str] = frozenset({"ucs", "astar"})
_MAX_TRIANGLE_VIOLATIONS = 20


def leg_quality(
    instance: Instance,
    legs: LegTable,
    algo: str,
    optimal_legs: LegTable | None = None,
) -> dict[str, Any]:
    """Đánh giá chất lượng bảng chặng ``legs`` so với đường tối ưu A* (ARCHITECTURE C17, §6).

    Trả về từ điển gồm:
    - ``algo``: tên thuật toán;
    - ``optimal``: ``True`` nếu ``algo ∈ {"ucs", "astar"}``;
    - ``round_trips``: danh sách ``{task, algo_minutes, optimal_minutes}`` theo thứ tự task;
    - ``extra_minutes``: tổng ``algo_minutes - optimal_minutes`` trên các task đều tới được;
    - ``n_triangle_violations``: tổng số bộ ba ``(u, k, v)`` vi phạm bất đẳng thức tam giác
      (``u ≠ v`` trong ``{depot} ∪ tasks``, ``k`` là mọi trạm sạc bật hoặc tắt, cả ba chặng
      đều tới được và ``T(u, k) + T(k, v) < T(u, v)``);
    - ``triangle_violations``: tối đa 20 bộ ba đầu tiên theo thứ tự ``(u, k, v)`` trong
      ``leg_points(instance)``.
    """
    ref_legs = optimal_legs if optimal_legs is not None else build_leg_table(instance, "astar")

    round_trips: list[dict[str, Any]] = []
    extra_minutes = 0
    for task in instance.tasks:
        algo_min = round_trip(legs, task.id)
        opt_min = round_trip(ref_legs, task.id)
        round_trips.append(
            {
                "task": task.id,
                "algo_minutes": algo_min,
                "optimal_minutes": opt_min,
            }
        )
        if algo_min is not None and opt_min is not None:
            extra_minutes += algo_min - opt_min

    # Duyệt (u, k, v) đúng thứ tự vị trí trong leg_points(instance) (C17).
    points = leg_points(instance)
    pos = {pid: idx for idx, pid in enumerate(points)}
    endpoints = ["depot", *(task.id for task in instance.tasks)]
    endpoints.sort(key=pos.__getitem__)
    station_ids = (
        sorted((s.id for s in instance.energy.stations), key=pos.__getitem__)
        if instance.energy is not None
        else []
    )

    n_violations = 0
    violations: list[dict[str, Any]] = []
    for u in endpoints:
        for k in station_ids:
            leg_uk = legs.get((u, k))
            if leg_uk is None or not leg_uk.found or leg_uk.time is None:
                continue
            for v in endpoints:
                if v == u:
                    continue
                leg_kv = legs.get((k, v))
                leg_uv = legs.get((u, v))
                if (
                    leg_kv is None
                    or not leg_kv.found
                    or leg_kv.time is None
                    or leg_uv is None
                    or not leg_uv.found
                    or leg_uv.time is None
                ):
                    continue
                via_station = leg_uk.time + leg_kv.time
                direct = leg_uv.time
                if via_station < direct:
                    n_violations += 1
                    if len(violations) < _MAX_TRIANGLE_VIOLATIONS:
                        violations.append(
                            {
                                "u": u,
                                "k": k,
                                "v": v,
                                "via_station": via_station,
                                "direct": direct,
                            }
                        )

    return {
        "algo": algo,
        "optimal": algo in _OPTIMAL_ALGOS,
        "round_trips": round_trips,
        "extra_minutes": extra_minutes,
        "n_triangle_violations": n_violations,
        "triangle_violations": violations,
    }


def compare_plans(
    instance: Instance,
    mode: str,
    method: str,
    time_limit_s: float | None,
) -> dict[str, Plan]:
    """Chạy ``plan_base`` hoặc ``plan_energy`` lần lượt cho cả 5 thuật toán (MS16 §4.2).

    Trả về dict theo đúng thứ tự khóa ``ALGO_ORDER`` (``bfs, dfs, ucs, greedy, astar``).
    """
    if mode not in ("base", "energy"):
        raise ValueError(f"Chế độ lập lịch không hợp lệ: '{mode}'. Chọn 'base' hoặc 'energy'.")

    planner_fn = plan_base if mode == "base" else plan_energy
    return {
        algo: planner_fn(instance, algo=algo, method=method, time_limit_s=time_limit_s)
        for algo in ALGO_ORDER
    }


def plan_summary_row(
    instance: Instance,
    mode: str,
    algo: str,
    plan: Plan,
    quality: Mapping[str, Any],
) -> dict[str, Any]:
    """Tóm tắt phẳng, an toàn JSON cho một dòng trong bảng so sánh 5 thuật toán (MS16 §4.2).

    Khi ``plan.status != "solved"``, các chỉ số ``travel_minutes``, ``charge_minutes`` và
    ``n_charges`` mang giá trị ``None``.
    """
    del instance, mode  # giữ đúng chữ ký hợp đồng MS16 §4.2

    diag = plan.diagnosis
    n_assigned = sum(1 for row in plan.timetable if row.task_id is not None)

    if plan.status == "solved":
        travel_minutes: int | None = sum(
            row.end - row.start - row.charge_minutes
            for row in plan.timetable
            if row.activity != "idle"
        )
        charge_minutes: int | None = sum(row.charge_minutes for row in plan.timetable)
        n_charges: int | None = sum(
            1 for row in plan.timetable if row.activity == "charge" or row.mode in ("pre", "post")
        )
    else:
        travel_minutes = None
        charge_minutes = None
        n_charges = None

    return {
        "algo": algo,
        "optimal": bool(quality["optimal"]),
        "status": plan.status,
        "diagnosis_code": diag.code if diag is not None else None,
        "diagnosis_tasks": list(diag.tasks) if diag is not None else [],
        "diagnosis_message": diag.message if diag is not None else None,
        "n_assigned": n_assigned,
        "travel_minutes": travel_minutes,
        "charge_minutes": charge_minutes,
        "n_charges": n_charges,
        "extra_minutes": int(quality["extra_minutes"]),
        "n_triangle_violations": int(quality["n_triangle_violations"]),
        "round_trips": {entry["task"]: entry["algo_minutes"] for entry in quality["round_trips"]},
        "calls": int(plan.stats.get("calls", 0)),
        "backtracks": int(plan.stats.get("backtracks", 0)),
        "time_ms": float(plan.stats.get("time_ms", 0.0)),
    }
