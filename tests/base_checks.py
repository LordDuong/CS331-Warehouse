"""Independent checks for Standard plans."""

from __future__ import annotations

from warehouse.grid import Grid
from warehouse.models import Cell, Instance, Plan


def _assert_valid_path(
    grid: Grid,
    path: tuple[Cell, ...],
    start: Cell,
    goal: Cell,
) -> None:
    """Check that a round trip is connected and avoids shelves."""
    assert len(path) >= 1
    assert path[0] == start
    assert path[-1] == goal
    for cell in path:
        assert grid.passable(cell)
    for prev_c, next_c in zip(path, path[1:], strict=False):
        manhattan = abs(prev_c[0] - next_c[0]) + abs(prev_c[1] - next_c[1])
        assert manhattan == 1


def assert_valid_base_plan(instance: Instance, plan: Plan) -> None:
    """Check every rule of a solved Standard plan."""
    assert plan.status == "solved"
    assert plan.diagnosis is None

    expected_keys_order = [
        (slot, robot.id) for slot in range(1, instance.m + 1) for robot in instance.robots
    ]
    assert len(plan.timetable) == len(expected_keys_order)
    actual_keys_order = [(row.slot, row.robot) for row in plan.timetable]
    assert actual_keys_order == expected_keys_order

    expected_route_keys = {
        (robot.id, slot) for robot in instance.robots for slot in range(1, instance.m + 1)
    }
    assert set(plan.routes.keys()) == expected_route_keys

    grid = Grid.from_instance(instance)
    assigned_slot: dict[str, int] = {}
    seen_robot_slot: set[tuple[str, int]] = set()

    for row in plan.timetable:
        key = (row.robot, row.slot)
        assert key not in seen_robot_slot
        seen_robot_slot.add(key)

        slot_start = instance.slot_start(row.slot)
        slot_end = instance.slot_end(row.slot)
        assert row.start == slot_start
        assert row.charge_minutes == 0
        assert row.station is None
        assert row.battery_start is None and row.battery_end is None

        route = plan.routes[key]
        assert route.charge_at is None

        if row.activity == "idle":
            assert row.task_id is None
            assert row.mode == "none"
            assert row.end == row.start
            assert route.cells == ()
            continue

        assert row.activity == "task"
        assert row.mode == "direct"
        assert row.task_id is not None

        task_id = row.task_id
        assert task_id not in assigned_slot
        assigned_slot[task_id] = row.slot

        task = instance.task(task_id)
        robot = instance.robot(row.robot)

        assert row.robot in task.eligible
        assert row.slot in robot.available
        e_t, l_t = task.window
        assert e_t <= row.slot <= l_t

        out_leg = plan.legs[("depot", task_id)]
        back_leg = plan.legs[(task_id, "depot")]
        assert out_leg.found and back_leg.found
        _assert_valid_path(grid, out_leg.path, instance.depot, task.pickup)
        _assert_valid_path(grid, back_leg.path, task.pickup, instance.depot)

        recomputed_rt = sum(grid.tau(c) for c in out_leg.path[1:]) + sum(
            grid.tau(c) for c in back_leg.path[1:]
        )
        assert row.end - row.start == recomputed_rt
        assert row.end <= slot_end

        expected_cells = out_leg.path + back_leg.path[1:]
        assert route.cells == expected_cells
        assert sum(grid.tau(c) for c in route.cells[1:]) == recomputed_rt

    expected_tasks = {task.id for task in instance.tasks}
    assert set(assigned_slot.keys()) == expected_tasks

    for task in instance.tasks:
        for pred_id in task.after:
            assert assigned_slot[pred_id] < assigned_slot[task.id]
