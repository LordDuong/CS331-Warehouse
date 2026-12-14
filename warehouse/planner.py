"""Tích hợp lập lịch, giải thích vô nghiệm và các hàm chỉnh sửa thuần — Module M6 bản Base.

Thực hiện đặc tả §2 (B3), §9 ("Trạng thái"), §14.3 và ARCHITECTURE §5.6, C3, C4, C11, C12.
Module này chỉ dùng M1 (``search``), M3 (``csp``) và M4 (``scheduling``); không import
``search_energy`` (đặc tả §9, Phụ lục B).
"""

from __future__ import annotations

import time
from collections.abc import Iterable
from dataclasses import replace
from typing import Any

from warehouse.csp import solve
from warehouse.instance_io import InstanceError, from_dict, to_dict
from warehouse.models import (
    CSP,
    Cell,
    Diagnosis,
    Instance,
    LegTable,
    Plan,
    Route,
    TimetableRow,
)
from warehouse.scheduling import build_base_csp, round_trip
from warehouse.search import build_leg_table

_ALLOWED_TASK_KEYS = frozenset({"pickup", "eligible", "window", "after"})


def _is_int(value: Any) -> bool:
    """Kiểm tra giá trị là số nguyên thực sự (loại trừ bool)."""
    return isinstance(value, int) and not isinstance(value, bool)


def _revalidate(instance: Instance) -> Instance:
    """Chuẩn hóa và kiểm tra lại toàn bộ quy tắc loader cho Instance mới tạo (ARCHITECTURE §5.6)."""
    return from_dict(to_dict(instance))


def feasible_slots(instance: Instance, legs: LegTable) -> dict[str, list[int]]:
    """Tính tập slot khả thi hiển thị cho bảng round trip của từng task (ARCHITECTURE §5.6).

    Với mỗi task ``t``, khởi đầu từ ``fits_t = {j ∈ [e_t, l_t] : round_trip(t) ≤ L_j}`` và
    khoảng ``[min(fits_t), max(fits_t)]``, lan truyền ràng buộc thứ tự ``e_u ≥ e_t + 1`` và
    ``l_t ≤ l_u - 1`` (với ``t ∈ u.after``) tới điểm bất động, rồi trả về ``fits_t ∩ [e_t, l_t]``.
    """
    m = instance.m
    fits: dict[str, list[int]] = {}
    lo: dict[str, int] = {}
    hi: dict[str, int] = {}

    for task in instance.tasks:
        rt = round_trip(legs, task.id)
        e_t, l_t = task.window
        task_fits = [
            j for j in range(e_t, l_t + 1) if rt is not None and rt <= instance.slots[j - 1]
        ]
        fits[task.id] = task_fits
        if task_fits:
            lo[task.id] = task_fits[0]
            hi[task.id] = task_fits[-1]
        else:
            # Khoảng rỗng được chuẩn hóa về (m + 1, 0) để lan truyền và dừng trên chu trình.
            lo[task.id] = m + 1
            hi[task.id] = 0

    changed = True
    while changed:
        changed = False
        for task in instance.tasks:
            u = task.id
            for pred in task.after:
                new_lo_u = min(m + 1, max(lo[u], lo[pred] + 1))
                new_hi_u = hi[u]
                if new_lo_u > new_hi_u:
                    new_lo_u = m + 1
                    new_hi_u = 0

                new_lo_pred = lo[pred]
                new_hi_pred = max(0, min(hi[pred], hi[u] - 1))
                if new_lo_pred > new_hi_pred:
                    new_lo_pred = m + 1
                    new_hi_pred = 0

                if new_lo_u != lo[u] or new_hi_u != hi[u]:
                    lo[u], hi[u] = new_lo_u, new_hi_u
                    changed = True
                if new_lo_pred != lo[pred] or new_hi_pred != hi[pred]:
                    lo[pred], hi[pred] = new_lo_pred, new_hi_pred
                    changed = True

    return {
        task.id: [j for j in fits[task.id] if lo[task.id] <= j <= hi[task.id]]
        for task in instance.tasks
    }


def round_trip_table(instance: Instance, legs: LegTable) -> list[dict[str, Any]]:
    """Tạo bảng chặng đi, chặng về, tổng đi-về và slot khả thi cho từng task (ARCHITECTURE §5.6).

    Mỗi dòng có các khóa ``{"task", "outward", "return", "round_trip", "feasible_slots"}``;
    các chặng không tới được mang giá trị ``None``.
    """
    fslots = feasible_slots(instance, legs)
    rows: list[dict[str, Any]] = []
    for task in instance.tasks:
        out_leg = legs[("depot", task.id)]
        back_leg = legs[(task.id, "depot")]
        rows.append(
            {
                "task": task.id,
                "outward": out_leg.time,
                "return": back_leg.time,
                "round_trip": round_trip(legs, task.id),
                "feasible_slots": fslots[task.id],
            }
        )
    return rows


def explain_base_infeasibility(instance: Instance, legs: LegTable, csp: CSP) -> Diagnosis:
    """Giải thích nguyên nhân Base CSP vô nghiệm bằng chẩn đoán tiếng Việt (ARCHITECTURE §5.6).

    - Nếu có task mang miền rỗng sau lọc đơn U1/U2: trả về ``code="task_domain_empty"`` kèm
      tất cả task miền rỗng theo thứ tự trong ``instance`` và lý do cụ thể cho từng task.
    - Ngược lại: trả về ``code="pairwise_conflict"`` khi mọi task đều có ứng viên nhưng
      ràng buộc C1 (1 task/robot/slot) và C2 (thứ tự) không thể đồng thời thỏa mãn.
    """
    empty_tasks = [task for task in instance.tasks if not csp.domains.get(task.id)]
    if empty_tasks:
        lines: list[str] = ["Không thể xếp lịch: có task không còn cặp (robot, slot) hợp lệ."]
        for task in empty_tasks:
            rt = round_trip(legs, task.id)
            e_t, l_t = task.window
            if rt is None:
                row, col = task.pickup
                lines.append(
                    f"- Task {task.id}: không có đường đi giữa depot và ô lấy hàng ({row}, {col})."
                )
                continue

            window_slots = list(range(e_t, l_t + 1))
            allowed_slots = [
                j
                for j in window_slots
                if any(j in instance.robot(rid).available for rid in task.eligible)
            ]
            if not allowed_slots:
                lines.append(
                    f"- Task {task.id}: không có robot đủ điều kiện nào sẵn sàng "
                    f"trong cửa sổ [{e_t}, {l_t}]."
                )
            else:
                slots_desc = ", ".join(
                    f"Slot {j} ({instance.slots[j - 1]} phút)" for j in allowed_slots
                )
                lines.append(
                    f"- Task {task.id}: cần {rt} phút đi-về, dài hơn mọi slot dùng được "
                    f"trong cửa sổ [{e_t}, {l_t}]: {slots_desc}."
                )

        return Diagnosis(
            code="task_domain_empty",
            step=None,
            tasks=tuple(task.id for task in empty_tasks),
            message="\n".join(lines),
        )

    return Diagnosis(
        code="pairwise_conflict",
        step=None,
        tasks=(),
        message=(
            "Mọi task đều có ít nhất một cặp (robot, slot) ứng viên, nhưng không thể "
            "đồng thời thỏa mãn ràng buộc C1 (mỗi robot tối đa 1 task mỗi slot) và "
            "C2 (thứ tự thực hiện giữa các task)."
        ),
    )


def plan_base(
    instance: Instance,
    algo: str = "astar",
    method: str = "bt_mrv_fc",
    time_limit_s: float | None = 10,
) -> Plan:
    """Lập kế hoạch Base: tính bảng chặng M1, dựng và giải CSP M4/M3 (đặc tả §14.3; §5.6).

    Hỗ trợ cả 5 thuật toán tìm đường (C12) và các phương pháp giải CSP hợp lệ. Khi tìm thấy
    lời giải, sinh đúng một ``TimetableRow`` cho mỗi cặp ``(slot, robot)`` (gồm cả dòng nghỉ,
    C11) cùng lộ trình đi-về ``Route`` tương ứng (C4). Khi vô nghiệm hoặc timeout, trả về
    chẩn đoán ``Diagnosis`` (C3).
    """
    t_legs0 = time.perf_counter()
    legs = build_leg_table(instance, algo)
    legs_time_ms = (time.perf_counter() - t_legs0) * 1000.0

    csp = build_base_csp(instance, legs)
    res = solve(csp, method, time_limit_s)

    stats: dict[str, Any] = {
        "algo": algo,
        "method": method,
        "calls": res.calls,
        "backtracks": res.backtracks,
        "time_ms": res.time_ms,
        "legs_time_ms": legs_time_ms,
        "n_variables": len(csp.variables),
        "n_values": sum(len(dom) for dom in csp.domains.values()),
    }

    if res.status == "solved":
        by_robot_slot: dict[tuple[str, int], str] = {
            (robot_id, slot): task_id for task_id, (robot_id, slot) in res.assignment.items()
        }
        rows: list[TimetableRow] = []
        routes: dict[tuple[str, int], Route] = {}

        for slot in range(1, instance.m + 1):
            start = instance.slot_start(slot)
            for robot in instance.robots:
                key = (robot.id, slot)
                task_id = by_robot_slot.get(key)
                if task_id is not None:
                    rt = round_trip(legs, task_id)
                    assert rt is not None
                    out_path = legs[("depot", task_id)].path
                    back_path = legs[(task_id, "depot")].path
                    rows.append(
                        TimetableRow(
                            slot=slot,
                            robot=robot.id,
                            activity="task",
                            task_id=task_id,
                            mode="direct",
                            station=None,
                            start=start,
                            end=start + rt,
                            charge_minutes=0,
                            battery_start=None,
                            battery_end=None,
                        )
                    )
                    routes[key] = Route(cells=out_path + back_path[1:], charge_at=None)
                else:
                    rows.append(
                        TimetableRow(
                            slot=slot,
                            robot=robot.id,
                            activity="idle",
                            task_id=None,
                            mode="none",
                            station=None,
                            start=start,
                            end=start,
                            charge_minutes=0,
                            battery_start=None,
                            battery_end=None,
                        )
                    )
                    routes[key] = Route(cells=(), charge_at=None)

        return Plan(
            status="solved",
            timetable=tuple(rows),
            routes=routes,
            legs=legs,
            diagnosis=None,
            stats=stats,
        )

    if res.status == "infeasible":
        diagnosis = explain_base_infeasibility(instance, legs, csp)
        return Plan(
            status="infeasible",
            timetable=(),
            routes={},
            legs=legs,
            diagnosis=diagnosis,
            stats=stats,
        )

    limit_desc = f"{time_limit_s:g}s" if time_limit_s is not None else "không giới hạn"
    timeout_diag = Diagnosis(
        code="inconclusive",
        step=None,
        tasks=(),
        message=(
            f"Hết giới hạn thời gian ({limit_desc}); chưa kết luận được bài toán có lịch "
            "khả thi hay vô nghiệm."
        ),
    )
    return Plan(
        status="timeout",
        timetable=(),
        routes={},
        legs=legs,
        diagnosis=timeout_diag,
        stats=stats,
    )


def with_slot_length(instance: Instance, slot: int, minutes: int) -> Instance:
    """Trả về bản sao Instance mới với độ dài slot ``slot`` (1-based) là ``minutes`` (§5.6)."""
    if not _is_int(slot) or not (1 <= slot <= instance.m):
        raise InstanceError(
            f"Slot {slot!r} không hợp lệ; phải là số nguyên trong [1, {instance.m}]."
        )
    slots_list = list(instance.slots)
    slots_list[slot - 1] = minutes
    return _revalidate(replace(instance, slots=tuple(slots_list)))


def with_cell(instance: Instance, cell: Cell, char: str) -> Instance:
    """Trả về bản sao Instance mới với ký tự địa hình tại ``cell`` đổi thành ``char`` (§5.6)."""
    if (
        not isinstance(cell, (tuple, list))
        or len(cell) != 2
        or not (_is_int(cell[0]) and _is_int(cell[1]))
    ):
        raise InstanceError(f"Tọa độ ô phải là cặp hai số nguyên (row, col), nhận được {cell!r}.")
    row, col = cell[0], cell[1]
    height = len(instance.grid)
    width = len(instance.grid[0]) if height > 0 else 0
    if not (0 <= row < height and 0 <= col < width):
        raise InstanceError(f"Tọa độ ô ({row}, {col}) nằm ngoài phạm vi lưới {height}x{width}.")
    if not isinstance(char, str) or len(char) != 1:
        raise InstanceError(f"Ký tự địa hình phải là chuỗi đúng 1 ký tự, nhận được {char!r}.")

    rows = list(instance.grid)
    rows[row] = rows[row][:col] + char + rows[row][col + 1 :]
    return _revalidate(replace(instance, grid=tuple(rows)))


def with_robot_availability(
    instance: Instance,
    robot_id: str,
    slots: Iterable[int],
) -> Instance:
    """Trả về bản sao Instance mới với tập slot sẵn sàng mới của ``robot_id`` (§5.6)."""
    if not any(r.id == robot_id for r in instance.robots):
        raise InstanceError(f"Không tìm thấy robot '{robot_id}'.")
    if isinstance(slots, (str, bytes)) or not isinstance(slots, Iterable):
        raise InstanceError(
            f"Danh sách slot sẵn sàng của robot '{robot_id}' phải là một tập hợp số nguyên."
        )
    slot_list = list(slots)
    for slot_val in slot_list:
        if not _is_int(slot_val):
            raise InstanceError(
                f"Slot trong 'available' của robot '{robot_id}' phải là số nguyên, "
                f"nhận được {slot_val!r}."
            )

    new_robots = tuple(
        replace(r, available=frozenset(slot_list)) if r.id == robot_id else r
        for r in instance.robots
    )
    return _revalidate(replace(instance, robots=new_robots))


def with_task(instance: Instance, task_id: str, **changes: Any) -> Instance:
    """Trả về bản sao Instance mới với thuộc tính cập nhật của task ``task_id`` (§5.6).

    Chỉ chấp nhận các khóa ``pickup``, ``eligible``, ``window``, ``after``; khóa lạ làm phát
    sinh ``ValueError``, giá trị vi phạm ràng buộc loader làm phát sinh ``InstanceError``.
    """
    unknown = sorted(set(changes) - _ALLOWED_TASK_KEYS)
    if unknown:
        allowed = ", ".join(sorted(_ALLOWED_TASK_KEYS))
        raise ValueError(
            f"Tham số không hợp lệ cho with_task: {', '.join(unknown)}. Chỉ hỗ trợ: {allowed}."
        )

    if not any(t.id == task_id for t in instance.tasks):
        raise InstanceError(f"Không tìm thấy task '{task_id}'.")

    updates: dict[str, Any] = {}
    if "pickup" in changes:
        raw_pickup = changes["pickup"]
        if not isinstance(raw_pickup, (tuple, list)) or len(raw_pickup) != 2:
            raise InstanceError(
                f"Tọa độ pickup của task '{task_id}' phải gồm đúng 2 phần tử [hàng, cột], "
                f"nhận được {raw_pickup!r}."
            )
        updates["pickup"] = (raw_pickup[0], raw_pickup[1])

    if "eligible" in changes:
        raw_eligible = changes["eligible"]
        if isinstance(raw_eligible, (str, bytes)) or not isinstance(raw_eligible, Iterable):
            raise InstanceError(f"Trường 'eligible' của task '{task_id}' phải là tập hợp mã robot.")
        elig_list = list(raw_eligible)
        for rid in elig_list:
            if not isinstance(rid, str):
                raise InstanceError(
                    f"Mã robot trong 'eligible' của task '{task_id}' phải là chuỗi, "
                    f"nhận được {rid!r}."
                )
        updates["eligible"] = frozenset(elig_list)

    if "window" in changes:
        raw_window = changes["window"]
        if not isinstance(raw_window, (tuple, list)) or len(raw_window) != 2:
            raise InstanceError(
                f"Cửa sổ 'window' của task '{task_id}' phải gồm đúng 2 phần tử [e_t, l_t], "
                f"nhận được {raw_window!r}."
            )
        updates["window"] = (raw_window[0], raw_window[1])

    if "after" in changes:
        raw_after = changes["after"]
        if isinstance(raw_after, (str, bytes)) or not isinstance(raw_after, Iterable):
            raise InstanceError(f"Trường 'after' của task '{task_id}' phải là danh sách mã task.")
        updates["after"] = tuple(raw_after)

    new_tasks = tuple(replace(t, **updates) if t.id == task_id else t for t in instance.tasks)
    return _revalidate(replace(instance, tasks=new_tasks))
