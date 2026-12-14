"""Bộ kiểm chứng độc lập cho kế hoạch Base (MS03 §5).

Không import ``warehouse.scheduling`` hay ``warehouse.planner``; tự kiểm tra mọi ràng buộc
từ ``Instance``, ``Grid.tau`` và ``Plan``.
"""

from __future__ import annotations

from warehouse.grid import Grid
from warehouse.models import Cell, Instance, Plan


def _assert_valid_path(
    grid: Grid,
    path: tuple[Cell, ...],
    start: Cell,
    goal: Cell,
) -> None:
    """Kiểm tra đường đi đi-về hợp lệ, liên thông 4 hướng và không đi vào kệ."""
    assert len(path) >= 1, "Đường đi của chặng khả thi không được rỗng."
    assert path[0] == start, f"Điểm đầu {path[0]} phải là {start}."
    assert path[-1] == goal, f"Điểm cuối {path[-1]} phải là {goal}."
    for cell in path:
        assert grid.passable(cell), f"Ô {cell} trên đường đi không đi qua được."
    for prev_c, next_c in zip(path, path[1:], strict=False):
        manhattan = abs(prev_c[0] - next_c[0]) + abs(prev_c[1] - next_c[1])
        assert manhattan == 1, f"Bước đi không hợp lệ từ {prev_c} tới {next_c}."


def assert_valid_base_plan(instance: Instance, plan: Plan) -> None:
    """Kiểm tra độc lập toàn bộ bất biến của một kế hoạch Base đã giải (MS03 §5)."""
    assert plan.status == "solved", f"Kỳ vọng status='solved', nhận được {plan.status!r}."
    assert plan.diagnosis is None, (
        f"Kế hoạch khả thi phải có diagnosis=None, nhận {plan.diagnosis!r}."
    )

    expected_keys_order = [
        (slot, robot.id) for slot in range(1, instance.m + 1) for robot in instance.robots
    ]
    assert len(plan.timetable) == len(expected_keys_order), (
        f"Số dòng timetable phải là {len(expected_keys_order)}, nhận {len(plan.timetable)}."
    )
    actual_keys_order = [(row.slot, row.robot) for row in plan.timetable]
    assert actual_keys_order == expected_keys_order, (
        "Timetable phải có đúng một dòng cho mỗi (slot, robot) theo thứ tự slot tăng dần, "
        "robot theo thứ tự instance."
    )

    expected_route_keys = {
        (robot.id, slot) for robot in instance.robots for slot in range(1, instance.m + 1)
    }
    assert set(plan.routes.keys()) == expected_route_keys, (
        "plan.routes phải chứa đúng tất cả cặp (robot_id, slot)."
    )

    grid = Grid.from_instance(instance)
    assigned_slot: dict[str, int] = {}
    seen_robot_slot: set[tuple[str, int]] = set()

    for row in plan.timetable:
        key = (row.robot, row.slot)
        assert key not in seen_robot_slot, f"Trùng cặp (robot, slot)={key}."
        seen_robot_slot.add(key)

        slot_start = instance.slot_start(row.slot)
        slot_end = instance.slot_end(row.slot)
        assert row.start == slot_start, (
            f"Giờ bắt đầu của {key} là {row.start}, kỳ vọng T_j={slot_start}."
        )
        assert row.charge_minutes == 0, "Lịch Base phải có charge_minutes == 0."
        assert row.station is None, "Lịch Base phải có station is None."
        assert row.battery_start is None and row.battery_end is None, (
            "Lịch Base phải có battery_start và battery_end là None."
        )

        route = plan.routes[key]
        assert route.charge_at is None, "Lịch Base phải có Route.charge_at is None."

        if row.activity == "idle":
            assert row.task_id is None
            assert row.mode == "none"
            assert row.end == row.start
            assert route.cells == ()
            continue

        assert row.activity == "task", f"Hoạt động Base không hợp lệ: {row.activity!r}."
        assert row.mode == "direct", f"Chế độ task Base phải là 'direct', nhận {row.mode!r}."
        assert row.task_id is not None

        task_id = row.task_id
        assert task_id not in assigned_slot, f"Task {task_id!r} bị gán nhiều hơn một lần."
        assigned_slot[task_id] = row.slot

        task = instance.task(task_id)
        robot = instance.robot(row.robot)

        assert row.robot in task.eligible, f"Robot {row.robot} không đủ điều kiện làm {task_id}."
        assert row.slot in robot.available, f"Robot {row.robot} không sẵn sàng ở slot {row.slot}."
        e_t, l_t = task.window
        assert e_t <= row.slot <= l_t, (
            f"Slot {row.slot} của task {task_id} nằm ngoài cửa sổ [{e_t}, {l_t}]."
        )

        out_leg = plan.legs[("depot", task_id)]
        back_leg = plan.legs[(task_id, "depot")]
        assert out_leg.found and back_leg.found, (
            f"Task {task_id} được gán nhưng chặng không tới được."
        )
        _assert_valid_path(grid, out_leg.path, instance.depot, task.pickup)
        _assert_valid_path(grid, back_leg.path, task.pickup, instance.depot)

        # Tính lại thời gian đi-về độc lập trực tiếp từ Grid.tau trên lộ trình từng chặng.
        recomputed_rt = sum(grid.tau(c) for c in out_leg.path[1:]) + sum(
            grid.tau(c) for c in back_leg.path[1:]
        )
        assert row.end - row.start == recomputed_rt, (
            f"Thời lượng {row.end - row.start} của task {task_id} lệch với "
            f"tổng τ tính lại ({recomputed_rt})."
        )
        assert row.end <= slot_end, (
            f"Task {task_id} kết thúc lúc {row.end} vượt quá cuối slot {slot_end}."
        )

        expected_cells = out_leg.path + back_leg.path[1:]
        assert route.cells == expected_cells, f"Route.cells của {key} không khớp ghép chặng đi-về."
        assert sum(grid.tau(c) for c in route.cells[1:]) == recomputed_rt

    expected_tasks = {task.id for task in instance.tasks}
    assert set(assigned_slot.keys()) == expected_tasks, (
        f"Tập task được gán {set(assigned_slot.keys())} không khớp {expected_tasks}."
    )

    for task in instance.tasks:
        for pred_id in task.after:
            assert assigned_slot[pred_id] < assigned_slot[task.id], (
                f"Vi phạm thứ tự: {pred_id} (slot {assigned_slot[pred_id]}) phải trước hẳn "
                f"{task.id} (slot {assigned_slot[task.id]})."
            )
