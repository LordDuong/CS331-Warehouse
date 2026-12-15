"""Tính vị trí từng robot theo thời điểm t (phút nguyên) trên kế hoạch Base (MS14 §4.5)."""

from __future__ import annotations

from warehouse.grid import Grid
from warehouse.models import Cell, Instance, Plan


def _active_slot(instance: Instance, minute: int) -> tuple[int, int] | None:
    """Tìm cặp ``(slot_1_based, phút_đã_trôi_trong_slot)`` chứa thời điểm ``minute``."""
    elapsed_before = 0
    for slot_idx, length in enumerate(instance.slots, start=1):
        if elapsed_before <= minute < elapsed_before + length:
            return slot_idx, minute - elapsed_before
        elapsed_before += length
    return None


def robot_positions(instance: Instance, plan: Plan, minute: int) -> dict[str, Cell]:
    """Tính tọa độ của từng robot tại phút nguyên ``minute`` theo ``plan.routes`` (MS14 §4.5).

    Với slot ``j`` thỏa ``T_j ≤ minute < T_j + L_j`` và ``e = minute − T_j``:
    - Nếu robot đang làm task với lộ trình ``plan.routes[(robot, j)].cells``, robot đứng ở ô
      cuối cùng có thời gian đi vào tích lũy (``Σ τ`` các ô đã đi vào) ``≤ e``.
    - Robot đang nghỉ, đã quay về depot, kế hoạch chưa khả thi, hoặc ``minute ≥ Σ L_j`` đều
      đứng tại ``instance.depot``.
    """
    if not isinstance(minute, int) or isinstance(minute, bool):
        raise ValueError(f"Thời điểm 'minute' phải là số nguyên, nhận được {minute!r}.")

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
