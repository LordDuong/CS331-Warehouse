"""Bộ kiểm chứng độc lập phát lại từng ô lưới cho kế hoạch Base và Base + pin (MS09 §4.5).

Oracle độc lập: chỉ được import thư viện chuẩn cùng ``warehouse.models``, ``warehouse.grid`` và
``warehouse.instance_io``; tuyệt đối không import ``warehouse.battery``,
``warehouse.scheduling_energy`` hay ``warehouse.planner`` (kiểm tra bằng AST ở
``tests/test_architecture.py``).
"""

from __future__ import annotations

from warehouse.grid import Grid
from warehouse.instance_io import to_dict, validate
from warehouse.models import Instance, Plan, Station, TimetableRow

_VALID_ACTIVITIES = frozenset({"task", "charge", "idle"})
_VALID_MODES = frozenset({"direct", "pre", "post", "none"})


def _is_int(value: object) -> bool:
    """Kiểm tra giá trị là số nguyên thuần (loại trừ kiểu bool)."""
    return isinstance(value, int) and not isinstance(value, bool)


def validate_plan(instance: Instance, plan: Plan) -> list[str]:
    """Kiểm tra độc lập toàn bộ ràng buộc của kế hoạch Base hoặc Base + pin (MS09 §4.5).

    Trả về danh sách thông điệp lỗi tiếng Việt (danh sách rỗng nghĩa là kế hoạch hợp lệ):
    1. Đúng một dòng cho mỗi cặp ``(robot, slot)``; mỗi task đúng một lần; đủ điều kiện robot,
       sẵn sàng theo slot, cửa sổ ``[e_t, l_t]``, thứ tự nghiêm ngặt ``slot(pred) < slot(task)``.
    2. Mọi lộ trình khác ``idle`` bắt đầu và kết thúc tại depot, đi 4 hướng qua ô đi được;
       ``Σ τ(cells[1:]) + charge_minutes == end - start``; ``end ≤ slot_end``; task ghé ô lấy
       hàng đúng thứ tự (sau ``charge_at`` với ``pre``, trước ``charge_at`` với ``post``).
    3. Với kế hoạch pin: phát lại mức pin từng ô dọc theo ``Route.cells``, trừ ``e(cell)`` khi
       bước vào ô, cộng ``min(B_max - b, ρ · charge_minutes)`` tại ``charge_at`` (phải là ô của
       trạm đang hoạt động), luôn giữ ``b ≥ μ`` sau mỗi bước và khớp ``battery_end`` cũng như tính
       liên tục / ``refill`` giữa các slot.
    4. Không có hai robot dùng chung một trạm sạc trong cùng một slot.
    5. Với kế hoạch Base: các trường pin là ``None``, ``charge_minutes == 0``, không có trạm/sạc.
    """
    errors: list[str] = []

    inst_errors = validate(to_dict(instance))
    if inst_errors:
        errors.extend(f"Instance không hợp lệ: {err}" for err in inst_errors)
        return errors

    if plan.status != "solved":
        errors.append(
            f"Chỉ có thể kiểm chứng kế hoạch có status='solved', nhận được {plan.status!r}."
        )
        return errors

    if plan.diagnosis is not None:
        errors.append(f"Kế hoạch 'solved' phải có diagnosis=None, nhận được {plan.diagnosis!r}.")

    robot_map = {r.id: r for r in instance.robots}
    robot_order = {r.id: idx for idx, r in enumerate(instance.robots)}
    task_map = {t.id: t for t in instance.tasks}
    expected_pairs = {
        (robot.id, slot) for robot in instance.robots for slot in range(1, instance.m + 1)
    }

    # 1. Kiểm tra phủ đúng 1-1 các cặp (robot, slot) trong timetable và routes.
    row_by_pair: dict[tuple[str, int], TimetableRow] = {}
    for idx, row in enumerate(plan.timetable):
        if row.robot not in robot_map:
            errors.append(f"Dòng {idx}: mã robot '{row.robot}' không tồn tại trong instance.")
            continue
        if not _is_int(row.slot) or not (1 <= row.slot <= instance.m):
            errors.append(
                f"Dòng {idx}: slot {row.slot!r} của robot '{row.robot}' "
                f"nằm ngoài [1, {instance.m}]."
            )
            continue
        pair = (row.robot, row.slot)
        if pair in row_by_pair:
            errors.append(f"Trùng dòng thời gian biểu cho cặp (robot, slot)={pair}.")
        else:
            row_by_pair[pair] = row

    missing_rows = sorted(
        expected_pairs - set(row_by_pair.keys()),
        key=lambda p: (p[1], robot_order[p[0]]),
    )
    for pair in missing_rows:
        errors.append(f"Thiếu dòng thời gian biểu cho cặp (robot, slot)={pair}.")

    route_keys = set(plan.routes.keys())
    for pair in sorted(expected_pairs - route_keys, key=lambda p: (p[1], robot_order[p[0]])):
        errors.append(f"Thiếu lộ trình trong plan.routes cho cặp (robot, slot)={pair}.")
    for extra_key in sorted(route_keys - expected_pairs, key=str):
        errors.append(f"Khóa lộ trình thừa trong plan.routes: {extra_key!r}.")

    is_battery = instance.energy_enabled
    active_stations: dict[str, Station] = (
        {s.id: s for s in instance.active_stations()} if is_battery else {}
    )
    grid = Grid.from_instance(instance)

    assigned_slot: dict[str, int] = {}
    station_usage: dict[tuple[int, str], list[str]] = {}

    ordered_pairs = sorted(row_by_pair.keys(), key=lambda p: (p[1], robot_order[p[0]]))

    # 2. Kiểm tra từng dòng: ràng buộc Base, hình học lộ trình, thời gian và điểm ghé.
    for robot_id, slot in ordered_pairs:
        row = row_by_pair[(robot_id, slot)]
        robot = robot_map[robot_id]
        slot_start = instance.slot_start(slot)
        slot_end = instance.slot_end(slot)
        route = plan.routes.get((robot_id, slot))

        if row.activity not in _VALID_ACTIVITIES:
            errors.append(f"({robot_id}, slot {slot}): activity không hợp lệ {row.activity!r}.")
        if row.mode not in _VALID_MODES:
            errors.append(f"({robot_id}, slot {slot}): mode không hợp lệ {row.mode!r}.")
        if not _is_int(row.start) or row.start != slot_start:
            errors.append(
                f"({robot_id}, slot {slot}): start={row.start!r} không khớp T_j={slot_start}."
            )
        if not _is_int(row.end):
            errors.append(f"({robot_id}, slot {slot}): end={row.end!r} không phải số nguyên.")
        else:
            if _is_int(row.start) and row.end < row.start:
                errors.append(
                    f"({robot_id}, slot {slot}): end={row.end} nhỏ hơn start={row.start}."
                )
            if row.end > slot_end:
                errors.append(
                    f"({robot_id}, slot {slot}): end={row.end} vượt cuối slot {slot_end}."
                )
        if not _is_int(row.charge_minutes) or row.charge_minutes < 0:
            errors.append(
                f"({robot_id}, slot {slot}): charge_minutes={row.charge_minutes!r} không hợp lệ."
            )

        # Kiểm tra riêng cho kế hoạch Base (MS09 §4.5 mục 5).
        if not is_battery:
            if row.battery_start is not None or row.battery_end is not None:
                errors.append(
                    f"({robot_id}, slot {slot}): kế hoạch Base phải có battery_start và "
                    "battery_end là None."
                )
            if row.charge_minutes != 0:
                errors.append(
                    f"({robot_id}, slot {slot}): kế hoạch Base phải có charge_minutes == 0."
                )
            if row.station is not None:
                errors.append(f"({robot_id}, slot {slot}): kế hoạch Base phải có station is None.")
            if row.activity == "charge":
                errors.append(
                    f"({robot_id}, slot {slot}): kế hoạch Base không được có hoạt động 'charge'."
                )
            if row.activity == "task" and row.mode != "direct":
                errors.append(
                    f"({robot_id}, slot {slot}): task trong kế hoạch Base phải có mode='direct'."
                )
            if route is not None and route.charge_at is not None:
                errors.append(
                    f"({robot_id}, slot {slot}): lộ trình Base phải có charge_at is None."
                )

        if row.station is not None:
            station_usage.setdefault((slot, row.station), []).append(robot_id)

        if row.activity == "idle":
            if row.task_id is not None:
                errors.append(f"({robot_id}, slot {slot}): dòng idle phải có task_id=None.")
            if row.mode != "none":
                errors.append(f"({robot_id}, slot {slot}): dòng idle phải có mode='none'.")
            if row.station is not None:
                errors.append(f"({robot_id}, slot {slot}): dòng idle phải có station=None.")
            if row.charge_minutes != 0:
                errors.append(f"({robot_id}, slot {slot}): dòng idle phải có charge_minutes=0.")
            if _is_int(row.start) and _is_int(row.end) and row.end != row.start:
                errors.append(
                    f"({robot_id}, slot {slot}): dòng idle phải có end==start "
                    f"({row.end} != {row.start})."
                )
            if route is not None:
                if route.cells != ():
                    errors.append(f"({robot_id}, slot {slot}): dòng idle phải có route.cells=().")
                if route.charge_at is not None:
                    errors.append(
                        f"({robot_id}, slot {slot}): dòng idle phải có route.charge_at=None."
                    )
            continue

        # Dòng khác idle (task hoặc charge): robot phải sẵn sàng ở slot này.
        if slot not in robot.available:
            errors.append(
                f"({robot_id}, slot {slot}): robot '{robot_id}' không sẵn sàng ở slot {slot}."
            )

        if row.activity == "task":
            if row.task_id is None or row.task_id not in task_map:
                errors.append(f"({robot_id}, slot {slot}): task_id={row.task_id!r} không tồn tại.")
            else:
                task = task_map[row.task_id]
                if row.task_id in assigned_slot:
                    errors.append(f"Task '{row.task_id}' bị gán nhiều hơn một lần.")
                else:
                    assigned_slot[row.task_id] = slot
                if robot_id not in task.eligible:
                    errors.append(
                        f"({robot_id}, slot {slot}): robot '{robot_id}' không đủ điều kiện "
                        f"làm task '{task.id}'."
                    )
                e_t, l_t = task.window
                if not (e_t <= slot <= l_t):
                    errors.append(
                        f"({robot_id}, slot {slot}): slot {slot} của task '{task.id}' "
                        f"nằm ngoài cửa sổ [{e_t}, {l_t}]."
                    )

            if row.mode not in {"direct", "pre", "post"}:
                errors.append(
                    f"({robot_id}, slot {slot}): dòng task phải có mode thuộc "
                    f"{{'direct', 'pre', 'post'}}, nhận {row.mode!r}."
                )
            elif row.mode == "direct":
                if row.station is not None:
                    errors.append(
                        f"({robot_id}, slot {slot}): chế độ 'direct' không được có station."
                    )
                if row.charge_minutes != 0:
                    errors.append(
                        f"({robot_id}, slot {slot}): chế độ 'direct' phải có charge_minutes=0."
                    )
            else:
                if row.station is None or row.station not in active_stations:
                    errors.append(
                        f"({robot_id}, slot {slot}): chế độ '{row.mode}' dùng trạm "
                        f"{row.station!r} không tồn tại hoặc đang tắt."
                    )

        elif row.activity == "charge":
            if row.task_id is not None:
                errors.append(f"({robot_id}, slot {slot}): dòng charge phải có task_id=None.")
            if row.mode != "none":
                errors.append(f"({robot_id}, slot {slot}): dòng charge phải có mode='none'.")
            if row.station is None or row.station not in active_stations:
                errors.append(
                    f"({robot_id}, slot {slot}): dòng charge dùng trạm "
                    f"{row.station!r} không tồn tại hoặc đang tắt."
                )

        # Kiểm tra lộ trình của dòng khác idle.
        if route is None:
            continue
        cells = route.cells
        if not cells:
            errors.append(
                f"({robot_id}, slot {slot}): lộ trình của hoạt động '{row.activity}' bị rỗng."
            )
            continue

        if cells[0] != instance.depot:
            errors.append(
                f"({robot_id}, slot {slot}): lộ trình bắt đầu tại {cells[0]}, "
                f"không phải depot {instance.depot}."
            )
        if cells[-1] != instance.depot:
            errors.append(
                f"({robot_id}, slot {slot}): lộ trình kết thúc tại {cells[-1]}, "
                f"không phải depot {instance.depot}."
            )

        all_passable = True
        for step_idx, cell in enumerate(cells):
            if not grid.passable(cell):
                all_passable = False
                errors.append(
                    f"({robot_id}, slot {slot}): ô {cell} (chỉ số {step_idx}) nằm ngoài lưới "
                    "hoặc là kệ hàng không đi qua được."
                )

        for step_idx, (c_prev, c_next) in enumerate(zip(cells, cells[1:], strict=False)):
            dist = abs(c_prev[0] - c_next[0]) + abs(c_prev[1] - c_next[1])
            if dist != 1:
                errors.append(
                    f"({robot_id}, slot {slot}): bước {step_idx}→{step_idx + 1} từ {c_prev} "
                    f"tới {c_next} không kề 4 hướng."
                )

        if all_passable and _is_int(row.start) and _is_int(row.end) and _is_int(row.charge_minutes):
            travel_time = sum(grid.tau(c) for c in cells[1:])
            if travel_time + row.charge_minutes != row.end - row.start:
                errors.append(
                    f"({robot_id}, slot {slot}): tổng thời gian đi ({travel_time}) + sạc "
                    f"({row.charge_minutes}) = {travel_time + row.charge_minutes} khác "
                    f"end - start ({row.end - row.start})."
                )

        # Kiểm tra charge_at, trạm sạc và thứ tự ghé ô lấy hàng.
        needs_station = row.activity == "charge" or (
            row.activity == "task" and row.mode in {"pre", "post"}
        )
        if not needs_station:
            if route.charge_at is not None:
                errors.append(
                    f"({robot_id}, slot {slot}): hoạt động không ghé trạm phải có charge_at=None."
                )
            if row.activity == "task" and row.task_id in task_map:
                pickup = task_map[row.task_id].pickup
                if pickup not in cells:
                    errors.append(
                        f"({robot_id}, slot {slot}): lộ trình task '{row.task_id}' "
                        f"không đi qua ô lấy hàng {pickup}."
                    )
        else:
            valid_charge_at = _is_int(route.charge_at) and 0 <= route.charge_at < len(cells)
            if not valid_charge_at:
                errors.append(
                    f"({robot_id}, slot {slot}): charge_at={route.charge_at!r} không hợp lệ "
                    f"với độ dài lộ trình {len(cells)}."
                )
            else:
                assert route.charge_at is not None
                charge_cell = cells[route.charge_at]
                if row.station in active_stations:
                    st_cell = active_stations[row.station].cell
                    if charge_cell != st_cell:
                        errors.append(
                            f"({robot_id}, slot {slot}): điểm sạc cells[{route.charge_at}]="
                            f"{charge_cell} không phải tọa độ trạm '{row.station}' ({st_cell})."
                        )
                if row.activity == "task" and row.task_id in task_map:
                    pickup = task_map[row.task_id].pickup
                    if row.mode == "pre" and pickup not in cells[route.charge_at :]:
                        errors.append(
                            f"({robot_id}, slot {slot}): chế độ 'pre' của task '{row.task_id}' "
                            f"phải ghé ô lấy hàng {pickup} sau điểm sạc "
                            f"charge_at={route.charge_at}."
                        )
                    elif row.mode == "post" and pickup not in cells[: route.charge_at + 1]:
                        errors.append(
                            f"({robot_id}, slot {slot}): chế độ 'post' của task '{row.task_id}' "
                            f"phải ghé ô lấy hàng {pickup} trước điểm sạc "
                            f"charge_at={route.charge_at}."
                        )

    # Kiểm tra mọi task đều được gán và thỏa thứ tự nghiêm ngặt (C2).
    for task in instance.tasks:
        if task.id not in assigned_slot:
            errors.append(f"Task '{task.id}' bị thiếu trong thời gian biểu.")

    for task in instance.tasks:
        if task.id not in assigned_slot:
            continue
        t_slot = assigned_slot[task.id]
        for pred_id in task.after:
            if pred_id in assigned_slot and not (assigned_slot[pred_id] < t_slot):
                errors.append(
                    f"Vi phạm thứ tự: task '{pred_id}' (slot {assigned_slot[pred_id]}) phải ở "
                    f"slot sớm hơn hẳn task '{task.id}' (slot {t_slot})."
                )

    # 4. Độc quyền trạm: mỗi trạm tối đa một robot trong mỗi slot.
    for (slot, station_id), users in sorted(station_usage.items()):
        if len(users) > 1:
            errors.append(
                f"Trạm sạc '{station_id}' ở slot {slot} bị nhiều robot dùng cùng lúc: "
                f"{', '.join(users)}."
            )

    # 3. Phát lại pin từng ô lưới dọc lộ trình cho kế hoạch pin (MS09 §4.5 mục 3).
    if is_battery:
        assert instance.energy is not None
        rho = instance.energy.rho
        mu = instance.energy.mu
        refill = instance.energy.refill

        for robot in instance.robots:
            assert robot.B_max is not None and robot.b0 is not None
            b_max = robot.B_max
            b0 = robot.b0
            prev_end: int | None = None

            for slot in range(1, instance.m + 1):
                row = row_by_pair.get((robot.id, slot))
                if row is None:
                    prev_end = None
                    continue

                if not _is_int(row.battery_start) or not _is_int(row.battery_end):
                    errors.append(
                        f"({robot.id}, slot {slot}): kế hoạch pin phải có battery_start và "
                        f"battery_end nguyên (nhận {row.battery_start!r}, {row.battery_end!r})."
                    )
                    prev_end = None
                    continue

                assert row.battery_start is not None and row.battery_end is not None
                if refill:
                    expected_start: int | None = b_max
                elif slot == 1:
                    expected_start = b0
                else:
                    expected_start = prev_end

                if expected_start is not None and row.battery_start != expected_start:
                    errors.append(
                        f"({robot.id}, slot {slot}): battery_start={row.battery_start} không khớp "
                        f"mức kỳ vọng {expected_start}."
                    )

                if row.battery_start < mu:
                    errors.append(
                        f"({robot.id}, slot {slot}): battery_start={row.battery_start} < μ={mu}."
                    )
                if row.battery_start > b_max:
                    errors.append(
                        f"({robot.id}, slot {slot}): battery_start={row.battery_start} "
                        f"> B_max={b_max}."
                    )

                b = row.battery_start
                if row.activity == "idle":
                    if b != row.battery_end:
                        errors.append(
                            f"({robot.id}, slot {slot}): dòng idle có battery_start={b} "
                            f"nhưng battery_end={row.battery_end}."
                        )
                else:
                    route = plan.routes.get((robot.id, slot))
                    if (
                        route is not None
                        and route.cells
                        and all(grid.passable(c) for c in route.cells)
                        and _is_int(row.charge_minutes)
                        and row.charge_minutes >= 0
                    ):
                        charged_here = False
                        for step_idx, cell in enumerate(route.cells):
                            if step_idx > 0:
                                b -= grid.energy(cell)
                                if b < mu:
                                    errors.append(
                                        f"({robot.id}, slot {slot}): pin tụt xuống {b} < μ={mu} "
                                        f"tại ô {cell} (bước {step_idx})."
                                    )
                            if route.charge_at is not None and step_idx == route.charge_at:
                                charged_here = True
                                if (
                                    row.station is None
                                    or row.station not in active_stations
                                    or cell != active_stations[row.station].cell
                                ):
                                    errors.append(
                                        f"({robot.id}, slot {slot}): sạc tại ô {cell} không phải "
                                        f"trạm đang bật '{row.station}'."
                                    )
                                else:
                                    gain = max(0, min(b_max - b, rho * row.charge_minutes))
                                    b += gain

                        if row.charge_minutes > 0 and not charged_here:
                            errors.append(
                                f"({robot.id}, slot {slot}): có "
                                f"charge_minutes={row.charge_minutes} nhưng không thực hiện sạc "
                                "tại chỉ số charge_at hợp lệ."
                            )

                        if b != row.battery_end:
                            errors.append(
                                f"({robot.id}, slot {slot}): battery_end ghi {row.battery_end} "
                                f"nhưng phát lại từng ô cho kết quả {b}."
                            )

                prev_end = row.battery_end

    return errors
