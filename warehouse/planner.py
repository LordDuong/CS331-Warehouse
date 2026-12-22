"""Tích hợp lập lịch, giải thích vô nghiệm và các hàm chỉnh sửa thuần — Module M6 (Base + pin).

Thực hiện đặc tả §2 (B3, P4), §9, §14.3 và ARCHITECTURE §5.6, C3, C4, C11, C12.
Module này chỉ dùng M1 (``search``), M3 (``csp``), M4 (``scheduling``) và M5
(``battery``, ``scheduling_energy``); không import ``search_energy`` (đặc tả §9, Phụ lục B).
"""

from __future__ import annotations

import time
from collections.abc import Iterable
from dataclasses import replace
from typing import Any, Literal

from warehouse.battery import activity_cost, task_activities, transition
from warehouse.csp import solve
from warehouse.instance_io import InstanceError, from_dict, to_dict
from warehouse.models import (
    CSP,
    Activity,
    Cell,
    Diagnosis,
    Instance,
    LegTable,
    Plan,
    Route,
    TimetableRow,
)
from warehouse.scheduling import build_base_csp, round_trip
from warehouse.scheduling_energy import build_energy_csp, task_domains, xvar, yvar
from warehouse.search import ALGORITHMS, build_leg_table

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
        lines: list[str] = [
            "No schedule is possible: some tasks have no valid (robot, slot) pair left."
        ]
        for task in empty_tasks:
            rt = round_trip(legs, task.id)
            e_t, l_t = task.window
            if rt is None:
                row, col = task.pickup
                lines.append(
                    f"- Task {task.id}: no path between the depot and the pickup cell ({row}, "
                    f"{col})."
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
                    f"- Task {task.id}: no eligible robot is available "
                    f"in the window [{e_t}, {l_t}]."
                )
            else:
                slots_desc = ", ".join(
                    f"Slot {j} ({instance.slots[j - 1]} min)" for j in allowed_slots
                )
                lines.append(
                    f"- Task {task.id}: the round trip takes {rt} min, longer than every usable "
                    "slot "
                    f"in the window [{e_t}, {l_t}]: {slots_desc}."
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
            "Every task has at least one candidate (robot, slot) pair, but constraints "
            "C1 (at most 1 task per robot and slot) and "
            "C2 (precedence between tasks) cannot be satisfied together."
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

    limit_desc = f"{time_limit_s:g}s" if time_limit_s is not None else "unlimited"
    timeout_diag = Diagnosis(
        code="inconclusive",
        step=None,
        tasks=(),
        message=(
            f"Time limit reached ({limit_desc}); it is not known yet whether the problem is "
            "feasible or infeasible."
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
            f"Slot {slot!r} is invalid; it must be an integer in [1, {instance.m}]."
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
        raise InstanceError(f"A cell must be a pair of integers (row, col), got {cell!r}.")
    row, col = cell[0], cell[1]
    height = len(instance.grid)
    width = len(instance.grid[0]) if height > 0 else 0
    if not (0 <= row < height and 0 <= col < width):
        raise InstanceError(f"Cell ({row}, {col}) is outside the {height}x{width} grid.")
    if not isinstance(char, str) or len(char) != 1:
        raise InstanceError(f"A terrain character must be a 1-character string, got {char!r}.")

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
        raise InstanceError(f"Robot '{robot_id}' not found.")
    if isinstance(slots, (str, bytes)) or not isinstance(slots, Iterable):
        raise InstanceError(
            f"The available slots of robot '{robot_id}' must be a collection of integers."
        )
    slot_list = list(slots)
    for slot_val in slot_list:
        if not _is_int(slot_val):
            raise InstanceError(
                f"A slot in 'available' of robot '{robot_id}' must be an integer, got {slot_val!r}."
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
            f"Invalid arguments for with_task: {', '.join(unknown)}. Supported: {allowed}."
        )

    if not any(t.id == task_id for t in instance.tasks):
        raise InstanceError(f"Task '{task_id}' not found.")

    updates: dict[str, Any] = {}
    if "pickup" in changes:
        raw_pickup = changes["pickup"]
        if not isinstance(raw_pickup, (tuple, list)) or len(raw_pickup) != 2:
            raise InstanceError(
                f"The pickup cell of task '{task_id}' must have exactly 2 items [row, column], "
                f"got {raw_pickup!r}."
            )
        updates["pickup"] = (raw_pickup[0], raw_pickup[1])

    if "eligible" in changes:
        raw_eligible = changes["eligible"]
        if isinstance(raw_eligible, (str, bytes)) or not isinstance(raw_eligible, Iterable):
            raise InstanceError(
                f"Field 'eligible' of task '{task_id}' must be a collection of robot ids."
            )
        elig_list = list(raw_eligible)
        for rid in elig_list:
            if not isinstance(rid, str):
                raise InstanceError(
                    f"A robot id in 'eligible' of task '{task_id}' must be a string, got {rid!r}."
                )
        updates["eligible"] = frozenset(elig_list)

    if "window" in changes:
        raw_window = changes["window"]
        if not isinstance(raw_window, (tuple, list)) or len(raw_window) != 2:
            raise InstanceError(
                f"The 'window' of task '{task_id}' must have exactly 2 items [e_t, l_t], "
                f"got {raw_window!r}."
            )
        updates["window"] = (raw_window[0], raw_window[1])

    if "after" in changes:
        raw_after = changes["after"]
        if isinstance(raw_after, (str, bytes)) or not isinstance(raw_after, Iterable):
            raise InstanceError(f"Field 'after' of task '{task_id}' must be a list of task ids.")
        updates["after"] = tuple(raw_after)

    new_tasks = tuple(replace(t, **updates) if t.id == task_id else t for t in instance.tasks)
    return _revalidate(replace(instance, tasks=new_tasks))


# ---------------------------------------------------------------------------
# Phần mở rộng Base + pin (MS09 — đặc tả §9, §14.3; ARCHITECTURE §5.6)
# ---------------------------------------------------------------------------


def _leg_path(legs: LegTable, u: str, v: str) -> tuple[Cell, ...]:
    """Lấy đường đi của chặng ``(u, v)`` từ bảng chặng; báo lỗi nếu chặng không tồn tại."""
    leg = legs.get((u, v))
    if leg is None or not leg.found or not leg.path:
        raise ValueError(f"No valid path found for leg ({u!r}, {v!r}).")
    return leg.path


def _leg_time(legs: LegTable, u: str, v: str) -> int:
    """Lấy thời gian di chuyển (phút) của chặng ``(u, v)`` từ bảng chặng."""
    leg = legs.get((u, v))
    if leg is None or leg.time is None:
        raise ValueError(f"No valid time found for leg ({u!r}, {v!r}).")
    return leg.time


def _build_energy_route(act: Activity, legs: LegTable) -> Route:
    """Ghép lộ trình ``Route(cells, charge_at)`` cho một hoạt động từ bảng chặng (MS09 §4.1)."""
    if act.kind == "idle":
        return Route(cells=(), charge_at=None)

    if act.kind == "direct":
        assert act.task is not None
        p_dp = _leg_path(legs, "depot", act.task)
        p_pd = _leg_path(legs, act.task, "depot")
        return Route(cells=p_dp + p_pd[1:], charge_at=None)

    if act.kind == "pre":
        assert act.task is not None and act.station is not None
        p_dk = _leg_path(legs, "depot", act.station)
        p_kp = _leg_path(legs, act.station, act.task)
        p_pd = _leg_path(legs, act.task, "depot")
        return Route(
            cells=p_dk + p_kp[1:] + p_pd[1:],
            charge_at=len(p_dk) - 1,
        )

    if act.kind == "post":
        assert act.task is not None and act.station is not None
        p_dp = _leg_path(legs, "depot", act.task)
        p_pk = _leg_path(legs, act.task, act.station)
        p_kd = _leg_path(legs, act.station, "depot")
        return Route(
            cells=p_dp + p_pk[1:] + p_kd[1:],
            charge_at=len(p_dp) + len(p_pk) - 2,
        )

    if act.kind == "charge":
        assert act.station is not None
        p_dk = _leg_path(legs, "depot", act.station)
        p_kd = _leg_path(legs, act.station, "depot")
        return Route(
            cells=p_dk + p_kd[1:],
            charge_at=len(p_dk) - 1,
        )

    raise ValueError(f"Invalid activity kind: {act.kind!r}.")


def diagnose_detail(
    instance: Instance,
    legs: LegTable,
    method: str = "bt_mrv_fc",
    time_limit_s: float | None = 10,
) -> Diagnosis:
    """Chẩn đoán nguyên nhân vô nghiệm của bài toán Base + pin theo 5 bước (đặc tả §9; §5.6).

    Kiểm tra lần lượt các bài toán nới lỏng và dừng ở bước đầu tiên khớp (không bao giờ gọi
    ``search_energy``):
    1. Miền rỗng sau U1–U2 → ``task_time_or_base`` (liệt kê mọi task).
    2. Miền chỉ rỗng sau U3 → ``task_battery`` (liệt kê mọi task).
    3. Giải CSP Base vô nghiệm → ``base_infeasible``.
    4. Giải CSP có pin với ``drop_station=True`` khả thi → ``station_shortage``.
    5. Còn lại → ``chain_battery`` (kèm ``no_stations=True`` khi không có trạm sạc bật).

    Nếu bước nới lỏng 3 hoặc 4 bị timeout thì trả về ``Diagnosis(code="inconclusive", step=None)``.
    """
    # Bước 1: lọc U1–U2 (chưa xét pin).
    doms_no_battery = task_domains(instance, legs, battery_filter=False)
    empty_step1 = tuple(task.id for task in instance.tasks if not doms_no_battery.get(task.id))
    if empty_step1:
        tasks_desc = ", ".join(empty_step1)
        return Diagnosis(
            code="task_time_or_base",
            step=1,
            tasks=empty_step1,
            message=(
                f"Step 1 — Not enough time, or a Standard constraint of a single task is violated "
                f"({tasks_desc}): no valid value is left after filtering with U1–U2."
            ),
            no_stations=False,
        )

    # Bước 2: lọc thêm U3 (pin tại cận trên b̄_j(r)); mọi task rỗng lúc này đều rỗng chỉ vì pin.
    doms_with_battery = task_domains(instance, legs, battery_filter=True)
    empty_step2 = tuple(task.id for task in instance.tasks if not doms_with_battery.get(task.id))
    if empty_step2:
        tasks_desc = ", ".join(empty_step2)
        return Diagnosis(
            code="task_battery",
            step=2,
            tasks=empty_step2,
            message=(
                f"Step 2 — Task {tasks_desc}: needs more battery than is possible, even with "
                "charging "
                "(the domain only becomes empty after the battery filter U3)."
            ),
            no_stations=False,
        )

    # Bước 3: bỏ toàn bộ ràng buộc pin (giải bài toán Base).
    base_res = solve(build_base_csp(instance, legs), method, time_limit_s)
    if base_res.status == "timeout":
        return Diagnosis(
            code="inconclusive",
            step=None,
            tasks=(),
            message=(
                "Time limit reached while checking the relaxation in step 3 (solving Standard): "
                "the cause of infeasibility is not known yet."
            ),
            no_stations=False,
        )
    if base_res.status == "infeasible":
        return Diagnosis(
            code="base_infeasible",
            step=3,
            tasks=(),
            message=(
                "Step 3 — The cause is in the Standard problem (time, precedence or robot "
                "constraints): "
                "it is still infeasible without any battery constraint."
            ),
            no_stations=False,
        )

    # Bước 4: bỏ ràng buộc độc quyền trạm C4 (chỉ có ý nghĩa khi có ít nhất 1 trạm đang bật;
    # khi K = ∅ thì C4 vốn rỗng nên drop_station=True cho đúng cùng CSP vô nghiệm).
    active_stations = instance.active_stations()
    if active_stations:
        relaxed_res = solve(
            build_energy_csp(instance, legs, drop_station=True),
            method,
            time_limit_s,
        )
        if relaxed_res.status == "timeout":
            return Diagnosis(
                code="inconclusive",
                step=None,
                tasks=(),
                message=(
                    "Time limit reached while checking the relaxation in step 4 (without "
                    "constraint C4): "
                    "the cause of infeasibility is not known yet."
                ),
                no_stations=False,
            )
        if relaxed_res.status == "solved":
            return Diagnosis(
                code="station_shortage",
                step=4,
                tasks=(),
                message=(
                    "Step 4 — Not enough charging stations: robots compete for the same station "
                    "in a slot "
                    "(a feasible schedule exists once the station constraint C4 is dropped)."
                ),
                no_stations=False,
            )

    # Bước 5: còn lại là thiếu pin theo chuỗi slot (kèm thông báo khi không có trạm sạc nào).
    no_stations = not active_stations
    if no_stations:
        message = (
            "Step 5 — Not enough battery across the slots, and no charging station is active "
            "(each single trip is valid, but the whole chain of slots exceeds the battery "
            "capacity)."
        )
    else:
        message = (
            "Step 5 — Not enough battery across the slots: each single trip is valid, but "
            "the battery cannot last through all slots, even without the station limit."
        )
    return Diagnosis(
        code="chain_battery",
        step=5,
        tasks=(),
        message=message,
        no_stations=no_stations,
    )


def diagnose(
    instance: Instance,
    legs: LegTable,
    method: str = "bt_mrv_fc",
    time_limit_s: float | None = 10,
) -> str:
    """Trả về thông điệp tiếng Việt chẩn đoán nguyên nhân vô nghiệm (đặc tả §9, §14.3; C3)."""
    return diagnose_detail(instance, legs, method, time_limit_s).message


def plan_energy(
    instance: Instance,
    algo: str = "astar",
    method: str = "bt_mrv_fc",
    time_limit_s: float | None = 10,
) -> Plan:
    """Lập kế hoạch Base + pin: tính bảng chặng M1, dựng và giải CSP M5/M3 (đặc tả §9, §14.3).

    Chấp nhận cả 5 thuật toán tìm đường trong ``ALGORITHMS`` (C12 sửa đổi ngày 19/12/2026) và
    yêu cầu ``instance.energy_enabled`` là ``True``. Chỉ ``ucs`` và ``astar`` bảo đảm chặng
    nhanh nhất; với ``bfs``, ``dfs`` hoặc ``greedy``, các chặng có thể dài hơn (tốn nhiều phút
    và nhiều pin hơn vì ``e = τ``) và bất đẳng thức tam giác (đặc tả §6) có thể bị vi phạm.
    Kết quả lập lịch và phán quyết ``infeasible`` khi đó là chính xác **với bảng chặng của thuật
    toán đã chọn**, không chứng minh kho vô nghiệm với đường tối ưu. Khi giải được, phát lại
    mức pin từng robot theo ``battery.transition`` (đặt lại ``B_max`` đầu mỗi slot nếu bật
    ``refill``), tạo đúng một ``TimetableRow`` cho mỗi ``(slot, robot)`` và ghép
    ``Route(cells, charge_at)`` từ bảng chặng. Khi vô nghiệm, gọi ``diagnose_detail`` (5 bước,
    không gọi ``search_energy``); khi timeout, trả về ``Diagnosis(code="inconclusive", step=None)``.
    """
    if algo not in ALGORITHMS:
        valid = ", ".join(ALGORITHMS)
        raise ValueError(f"Invalid search algorithm: '{algo}'. Choose one of: {valid}.")
    if not instance.energy_enabled or instance.energy is None:
        raise ValueError(
            "The battery mode of this instance is off (instance.energy must be set and "
            "enabled=True)."
        )

    t_legs0 = time.perf_counter()
    legs = build_leg_table(instance, algo)
    legs_time_ms = (time.perf_counter() - t_legs0) * 1000.0

    csp = build_energy_csp(instance, legs)
    res = solve(csp, method, time_limit_s)

    n_x_vars = len(instance.tasks)
    n_y_vars = len(instance.robots) * instance.m
    stats: dict[str, Any] = {
        "algo": algo,
        "method": method,
        "calls": res.calls,
        "backtracks": res.backtracks,
        "time_ms": res.time_ms,
        "legs_time_ms": legs_time_ms,
        "n_variables": len(csp.variables),
        "n_values": sum(len(dom) for dom in csp.domains.values()),
        "n_x_vars": n_x_vars,
        "n_y_vars": n_y_vars,
    }

    if res.status == "solved":
        energy = instance.energy
        x_by_robot_slot: dict[tuple[str, int], Activity] = {}
        for task in instance.tasks:
            r_id, slot, act = res.assignment[xvar(task.id)]
            x_by_robot_slot[(r_id, slot)] = act

        battery_by_robot: dict[str, int] = {}
        for robot in instance.robots:
            assert robot.b0 is not None
            battery_by_robot[robot.id] = robot.b0

        rows: list[TimetableRow] = []
        routes: dict[tuple[str, int], Route] = {}

        for slot in range(1, instance.m + 1):
            start = instance.slot_start(slot)
            slot_len = instance.slots[slot - 1]
            for robot in instance.robots:
                assert robot.B_max is not None
                key = (robot.id, slot)
                b_start = robot.B_max if energy.refill else battery_by_robot[robot.id]

                act = x_by_robot_slot.get(key)
                if act is None:
                    y_val = res.assignment.get(yvar(robot.id, slot))
                    if y_val is not None:
                        act = Activity(kind="charge", station=y_val)
                    else:
                        act = Activity(kind="idle")

                cost = activity_cost(act, legs)
                assert cost is not None
                tr = transition(act, cost, b_start, slot_len, robot.B_max, energy.rho, energy.mu)
                assert tr.feasible and tr.b_end is not None
                battery_by_robot[robot.id] = tr.b_end

                row_activity: Literal["task", "charge", "idle"]
                row_mode: Literal["direct", "pre", "post", "none"]
                if act.kind in ("direct", "pre", "post"):
                    row_activity = "task"
                    row_task_id = act.task
                    row_mode = act.kind
                    row_station = act.station
                elif act.kind == "charge":
                    row_activity = "charge"
                    row_task_id = None
                    row_mode = "none"
                    row_station = act.station
                else:
                    row_activity = "idle"
                    row_task_id = None
                    row_mode = "none"
                    row_station = None

                rows.append(
                    TimetableRow(
                        slot=slot,
                        robot=robot.id,
                        activity=row_activity,
                        task_id=row_task_id,
                        mode=row_mode,
                        station=row_station,
                        start=start,
                        end=start + tr.duration,
                        charge_minutes=tr.charge_minutes,
                        battery_start=b_start,
                        battery_end=tr.b_end,
                    )
                )
                routes[key] = _build_energy_route(act, legs)

        return Plan(
            status="solved",
            timetable=tuple(rows),
            routes=routes,
            legs=legs,
            diagnosis=None,
            stats=stats,
        )

    if res.status == "infeasible":
        diagnosis = diagnose_detail(instance, legs, method, time_limit_s)
        return Plan(
            status="infeasible",
            timetable=(),
            routes={},
            legs=legs,
            diagnosis=diagnosis,
            stats=stats,
        )

    limit_desc = f"{time_limit_s:g}s" if time_limit_s is not None else "unlimited"
    timeout_diag = Diagnosis(
        code="inconclusive",
        step=None,
        tasks=(),
        message=(
            f"Time limit reached ({limit_desc}); it is not known yet whether the problem is "
            "feasible or infeasible."
        ),
        no_stations=False,
    )
    return Plan(
        status="timeout",
        timetable=(),
        routes={},
        legs=legs,
        diagnosis=timeout_diag,
        stats=stats,
    )


def mode_table(instance: Instance, legs: LegTable) -> list[dict[str, Any]]:
    """Tạo bảng các chế độ hoạt động ứng viên cho từng task (đặc tả §8.1, §15; ARCHITECTURE §5.6).

    Với mỗi task và mỗi hoạt động trong ``battery.task_activities``, trả về một dict có các khóa
    ``{"task", "mode", "station", "tau", "E1", "E2", "fits_slots"}``, trong đó ``fits_slots`` là
    các slot ``j`` thuộc cửa sổ ``[e_t, l_t]`` thỏa ``tau ≤ L_j``.
    """
    rows: list[dict[str, Any]] = []
    for task in instance.tasks:
        e_t, l_t = task.window
        for act in task_activities(instance, task.id):
            cost = activity_cost(act, legs)
            if cost is None:
                tau: int | None = None
                e1: int | None = None
                e2: int | None = None
                fits: list[int] = []
            else:
                tau = cost.tau
                e1 = cost.e1
                e2 = cost.e2
                fits = [j for j in range(e_t, l_t + 1) if tau <= instance.slots[j - 1]]
            rows.append(
                {
                    "task": task.id,
                    "mode": act.kind,
                    "station": act.station,
                    "tau": tau,
                    "E1": e1,
                    "E2": e2,
                    "fits_slots": fits,
                }
            )
    return rows


def activity_segments(
    instance: Instance,
    legs: LegTable,
    row: TimetableRow,
) -> list[dict[str, Any]]:
    """Tách một dòng thời gian biểu thành các đoạn di chuyển/sạc cho biểu đồ Gantt (§5.6, §15).

    Trả về danh sách dict có khóa ``{"kind", "start", "end"}``, ``kind ∈ {"travel", "charge"}``:
    - ``idle``: ``[]``.
    - ``direct``: ``[travel start → end]``.
    - ``pre``: travel ``T(d, k)``, charge ``Δ`` (bỏ nếu ``Δ == 0``), travel phần còn lại.
    - ``post``: travel ``T(d, p) + T(p, k)``, charge ``Δ`` (bỏ nếu ``Δ == 0``), travel ``T(k, d)``.
    - ``charge``: travel ``T(d, k)``, charge ``Δ`` (bỏ nếu ``Δ == 0``), travel ``T(k, d)``.
    """
    _ = instance  # giữ tham số hợp đồng §5.6 để tương thích UI và mở rộng sau này
    if row.activity == "idle":
        return []

    if row.activity == "task" and row.mode == "direct":
        return [{"kind": "travel", "start": row.start, "end": row.end}]

    if row.activity == "task" and row.mode == "pre":
        if row.task_id is None or row.station is None:
            raise ValueError("A task row in 'pre' mode needs both task_id and station.")
        t_before = _leg_time(legs, "depot", row.station)
    elif row.activity == "task" and row.mode == "post":
        if row.task_id is None or row.station is None:
            raise ValueError("A task row in 'post' mode needs both task_id and station.")
        t_before = _leg_time(legs, "depot", row.task_id) + _leg_time(legs, row.task_id, row.station)
    elif row.activity == "charge":
        if row.station is None:
            raise ValueError("A 'charge' activity row needs a station.")
        t_before = _leg_time(legs, "depot", row.station)
    else:
        raise ValueError(
            f"The combination activity={row.activity!r}, mode={row.mode!r} "
            "is not valid for activity_segments."
        )

    t1 = row.start + t_before
    t2 = t1 + row.charge_minutes
    segments: list[dict[str, Any]] = [{"kind": "travel", "start": row.start, "end": t1}]
    if row.charge_minutes > 0:
        segments.append({"kind": "charge", "start": t1, "end": t2})
    segments.append({"kind": "travel", "start": t2, "end": row.end})
    return segments


def with_battery(
    instance: Instance,
    *,
    B_max: int | None = None,
    b0: int | None = None,
    robot_id: str | None = None,
) -> Instance:
    """Trả về bản sao Instance mới sau khi cập nhật ``B_max`` và/hoặc ``b0`` (đặc tả §12.2; §5.6).

    - Nếu ``robot_id is None``: áp dụng cho mọi robot; ngược lại chỉ cập nhật robot có mã đó.
    - Nếu truyền ``B_max`` mà không truyền ``b0``: đặt luôn ``b0 = B_max`` (theo quy ước §12.2
      "b0 = B_max trừ khi ghi khác").
    - Kiểm tra lại toàn bộ quy tắc loader (``InstanceError`` nếu không hợp lệ).
    """
    if not instance.energy_enabled:
        raise InstanceError(
            "The battery mode of this instance is off; B_max and b0 cannot be edited."
        )
    if robot_id is not None and not any(r.id == robot_id for r in instance.robots):
        raise InstanceError(f"Robot '{robot_id}' not found.")

    new_robots = []
    for r in instance.robots:
        if robot_id is None or r.id == robot_id:
            if B_max is not None and b0 is None:
                new_b_max: int | None = B_max
                new_b0: int | None = B_max
            else:
                new_b_max = r.B_max if B_max is None else B_max
                new_b0 = r.b0 if b0 is None else b0
            new_robots.append(replace(r, B_max=new_b_max, b0=new_b0))
        else:
            new_robots.append(r)

    return _revalidate(replace(instance, robots=tuple(new_robots)))


def with_station_active(instance: Instance, station_id: str, active: bool) -> Instance:
    """Trả về bản sao Instance mới với trạng thái bật/tắt mới của trạm ``station_id`` (§5.6)."""
    if instance.energy is None:
        raise InstanceError(
            "The instance has no battery configuration ('energy'), so it has no stations."
        )
    if not any(s.id == station_id for s in instance.energy.stations):
        raise InstanceError(f"Charging station '{station_id}' not found.")
    if not isinstance(active, bool):
        raise InstanceError(
            f"The 'active' state of charging station '{station_id}' must be a bool, got {active!r}."
        )

    new_stations = tuple(
        replace(s, active=active) if s.id == station_id else s for s in instance.energy.stations
    )
    return _revalidate(replace(instance, energy=replace(instance.energy, stations=new_stations)))


def with_station_cell(instance: Instance, station_id: str, cell: Cell) -> Instance:
    """Trả về bản sao Instance mới với tọa độ ô mới của trạm sạc ``station_id`` (§5.6)."""
    if instance.energy is None:
        raise InstanceError(
            "The instance has no battery configuration ('energy'), so it has no stations."
        )
    if not any(s.id == station_id for s in instance.energy.stations):
        raise InstanceError(f"Charging station '{station_id}' not found.")
    if (
        not isinstance(cell, (tuple, list))
        or len(cell) != 2
        or not (_is_int(cell[0]) and _is_int(cell[1]))
    ):
        raise InstanceError(
            f"The cell of charging station '{station_id}' must be a pair of integers (row, col), "
            f"got {cell!r}."
        )

    new_cell: Cell = (cell[0], cell[1])
    new_stations = tuple(
        replace(s, cell=new_cell) if s.id == station_id else s for s in instance.energy.stations
    )
    return _revalidate(replace(instance, energy=replace(instance.energy, stations=new_stations)))


def with_refill(instance: Instance, on: bool) -> Instance:
    """Trả về bản sao Instance mới với cờ ``refill`` (pin đầy lại mỗi slot) mới (§5.6)."""
    if instance.energy is None:
        raise InstanceError(
            "The instance has no battery configuration ('energy'); refill cannot be edited."
        )
    if not isinstance(on, bool):
        raise InstanceError(f"The 'refill' flag must be a bool, got {on!r}.")

    return _revalidate(replace(instance, energy=replace(instance.energy, refill=on)))


def with_charge_params(
    instance: Instance,
    *,
    rho: int | None = None,
    mu: int | None = None,
) -> Instance:
    """Trả về bản sao Instance mới với tốc độ sạc ``rho`` và/hoặc pin dự trữ ``mu`` mới (§5.6)."""
    if instance.energy is None:
        raise InstanceError(
            "The instance has no battery configuration ('energy'); rho/mu cannot be edited."
        )

    new_rho = instance.energy.rho if rho is None else rho
    new_mu = instance.energy.mu if mu is None else mu
    return _revalidate(replace(instance, energy=replace(instance.energy, rho=new_rho, mu=new_mu)))
