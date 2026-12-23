"""Robot positions over time."""

from __future__ import annotations

from warehouse.grid import Grid
from warehouse.models import Cell, Instance, Plan


def _active_slot(instance: Instance, minute: int) -> tuple[int, int] | None:
    """Return the slot containing ``minute`` and the minutes elapsed in it."""
    elapsed_before = 0
    for slot_idx, length in enumerate(instance.slots, start=1):
        if elapsed_before <= minute < elapsed_before + length:
            return slot_idx, minute - elapsed_before
        elapsed_before += length
    return None


def robot_positions(instance: Instance, plan: Plan, minute: int) -> dict[str, Cell]:
    """Return every robot's cell at a given minute."""
    if not isinstance(minute, int) or isinstance(minute, bool):
        raise ValueError(f"'minute' must be an integer, got {minute!r}.")

    depot: Cell = (int(instance.depot[0]), int(instance.depot[1]))
    if plan.status != "solved" or minute < 0:
        return {robot.id: depot for robot in instance.robots}

    slot_info = _active_slot(instance, minute)
    if slot_info is None:
        return {robot.id: depot for robot in instance.robots}

    slot_idx, elapsed = slot_info
    grid = Grid.from_instance(instance)
    positions: dict[str, Cell] = {}

    for robot in instance.robots:
        route = plan.routes.get((robot.id, slot_idx))
        if route is None or not route.cells:
            positions[robot.id] = depot
            continue

        cells = route.cells
        pos: Cell = (int(cells[0][0]), int(cells[0][1]))
        cum_time = 0
        for next_cell in cells[1:]:
            step_cell: Cell = (int(next_cell[0]), int(next_cell[1]))
            cum_time += grid.tau(step_cell)
            if cum_time <= elapsed:
                pos = step_cell
            else:
                break
        positions[robot.id] = pos

    return positions
