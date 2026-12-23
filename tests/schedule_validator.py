"""Independent validator that replays a plan cell by cell."""

from __future__ import annotations

from warehouse.grid import Grid
from warehouse.instance_io import to_dict, validate
from warehouse.models import Instance, Plan, Station, TimetableRow

_VALID_ACTIVITIES = frozenset({"task", "charge", "idle"})
_VALID_MODES = frozenset({"direct", "pre", "post", "none"})


def _is_int(value: object) -> bool:
    """Return whether a value is an integer and not a bool."""
    return isinstance(value, int) and not isinstance(value, bool)


def validate_plan(instance: Instance, plan: Plan) -> list[str]:
    """Return every rule that a Standard or Extended plan breaks."""
    errors: list[str] = []

    inst_errors = validate(to_dict(instance))
    if inst_errors:
        errors.extend(f"Invalid instance: {err}" for err in inst_errors)
        return errors

    if plan.status != "solved":
        errors.append(f"Only solved plans can be checked, got status {plan.status!r}.")
        return errors

    if plan.diagnosis is not None:
        errors.append(f"A solved plan must have diagnosis=None, got {plan.diagnosis!r}.")

    robot_map = {r.id: r for r in instance.robots}
    robot_order = {r.id: idx for idx, r in enumerate(instance.robots)}
    task_map = {t.id: t for t in instance.tasks}
    expected_pairs = {
        (robot.id, slot) for robot in instance.robots for slot in range(1, instance.m + 1)
    }

    row_by_pair: dict[tuple[str, int], TimetableRow] = {}
    for idx, row in enumerate(plan.timetable):
        if row.robot not in robot_map:
            errors.append(f"Row {idx}: robot '{row.robot}' does not exist.")
            continue
        if not _is_int(row.slot) or not (1 <= row.slot <= instance.m):
            errors.append(
                f"Row {idx}: slot {row.slot!r} of robot '{row.robot}' is outside [1, {instance.m}]."
            )
            continue
        pair = (row.robot, row.slot)
        if pair in row_by_pair:
            errors.append(f"Duplicate timetable row for (robot, slot)={pair}.")
        else:
            row_by_pair[pair] = row

    missing_rows = sorted(
        expected_pairs - set(row_by_pair.keys()),
        key=lambda p: (p[1], robot_order[p[0]]),
    )
    for pair in missing_rows:
        errors.append(f"Missing timetable row for (robot, slot)={pair}.")

    route_keys = set(plan.routes.keys())
    for pair in sorted(expected_pairs - route_keys, key=lambda p: (p[1], robot_order[p[0]])):
        errors.append(f"Missing route for (robot, slot)={pair}.")
    for extra_key in sorted(route_keys - expected_pairs, key=str):
        errors.append(f"Unexpected route key: {extra_key!r}.")

    is_battery = instance.energy_enabled
    active_stations: dict[str, Station] = (
        {s.id: s for s in instance.active_stations()} if is_battery else {}
    )
    grid = Grid.from_instance(instance)

    assigned_slot: dict[str, int] = {}
    station_usage: dict[tuple[int, str], list[str]] = {}

    ordered_pairs = sorted(row_by_pair.keys(), key=lambda p: (p[1], robot_order[p[0]]))

    for robot_id, slot in ordered_pairs:
        row = row_by_pair[(robot_id, slot)]
        robot = robot_map[robot_id]
        slot_start = instance.slot_start(slot)
        slot_end = instance.slot_end(slot)
        route = plan.routes.get((robot_id, slot))

        if row.activity not in _VALID_ACTIVITIES:
            errors.append(f"({robot_id}, slot {slot}): invalid activity {row.activity!r}.")
        if row.mode not in _VALID_MODES:
            errors.append(f"({robot_id}, slot {slot}): invalid mode {row.mode!r}.")
        if not _is_int(row.start) or row.start != slot_start:
            errors.append(
                f"({robot_id}, slot {slot}): start={row.start!r} does not match the "
                f"slot start {slot_start}."
            )
        if not _is_int(row.end):
            errors.append(f"({robot_id}, slot {slot}): end={row.end!r} is not an integer.")
        else:
            if _is_int(row.start) and row.end < row.start:
                errors.append(
                    f"({robot_id}, slot {slot}): end={row.end} is before start={row.start}."
                )
            if row.end > slot_end:
                errors.append(
                    f"({robot_id}, slot {slot}): end={row.end} is after the end of the "
                    f"slot, {slot_end}."
                )
        if not _is_int(row.charge_minutes) or row.charge_minutes < 0:
            errors.append(
                f"({robot_id}, slot {slot}): charge_minutes={row.charge_minutes!r} is invalid."
            )

        if not is_battery:
            if row.battery_start is not None or row.battery_end is not None:
                errors.append(
                    f"({robot_id}, slot {slot}): a Standard plan must have battery_start and "
                    "battery_end None."
                )
            if row.charge_minutes != 0:
                errors.append(
                    f"({robot_id}, slot {slot}): a Standard plan must have charge_minutes == 0."
                )
            if row.station is not None:
                errors.append(f"({robot_id}, slot {slot}): a Standard plan must have station None.")
            if row.activity == "charge":
                errors.append(f"({robot_id}, slot {slot}): a Standard plan must not charge.")
            if row.activity == "task" and row.mode != "direct":
                errors.append(
                    f"({robot_id}, slot {slot}): a task in a Standard plan must have mode='direct'."
                )
            if route is not None and route.charge_at is not None:
                errors.append(
                    f"({robot_id}, slot {slot}): a Standard route must have charge_at None."
                )

        if row.station is not None:
            station_usage.setdefault((slot, row.station), []).append(robot_id)

        if row.activity == "idle":
            if row.task_id is not None:
                errors.append(f"({robot_id}, slot {slot}): an idle row must have task_id=None.")
            if row.mode != "none":
                errors.append(f"({robot_id}, slot {slot}): an idle row must have mode='none'.")
            if row.station is not None:
                errors.append(f"({robot_id}, slot {slot}): an idle row must have station=None.")
            if row.charge_minutes != 0:
                errors.append(f"({robot_id}, slot {slot}): an idle row must have charge_minutes=0.")
            if _is_int(row.start) and _is_int(row.end) and row.end != row.start:
                errors.append(
                    f"({robot_id}, slot {slot}): an idle row must have end==start "
                    f"({row.end} != {row.start})."
                )
            if route is not None:
                if route.cells != ():
                    errors.append(
                        f"({robot_id}, slot {slot}): an idle row must have route.cells=()."
                    )
                if route.charge_at is not None:
                    errors.append(
                        f"({robot_id}, slot {slot}): an idle row must have route.charge_at=None."
                    )
            continue

        if slot not in robot.available:
            errors.append(
                f"({robot_id}, slot {slot}): robot '{robot_id}' is not available in slot {slot}."
            )

        if row.activity == "task":
            if row.task_id is None or row.task_id not in task_map:
                errors.append(f"({robot_id}, slot {slot}): task_id={row.task_id!r} does not exist.")
            else:
                task = task_map[row.task_id]
                if row.task_id in assigned_slot:
                    errors.append(f"Task '{row.task_id}' is assigned more than once.")
                else:
                    assigned_slot[row.task_id] = slot
                if robot_id not in task.eligible:
                    errors.append(
                        f"({robot_id}, slot {slot}): robot '{robot_id}' is not eligible "
                        f"for task '{task.id}'."
                    )
                e_t, l_t = task.window
                if not (e_t <= slot <= l_t):
                    errors.append(
                        f"({robot_id}, slot {slot}): slot {slot} of task '{task.id}' "
                        f"is outside the window [{e_t}, {l_t}]."
                    )

            if row.mode not in {"direct", "pre", "post"}:
                errors.append(
                    f"({robot_id}, slot {slot}): a task row must have a mode in "
                    f"{{'direct', 'pre', 'post'}}, got {row.mode!r}."
                )
            elif row.mode == "direct":
                if row.station is not None:
                    errors.append(f"({robot_id}, slot {slot}): 'direct' must have no station.")
                if row.charge_minutes != 0:
                    errors.append(
                        f"({robot_id}, slot {slot}): 'direct' must have charge_minutes=0."
                    )
            else:
                if row.station is None or row.station not in active_stations:
                    errors.append(
                        f"({robot_id}, slot {slot}): '{row.mode}' uses station "
                        f"{row.station!r} , which is off or does not exist."
                    )

        elif row.activity == "charge":
            if row.task_id is not None:
                errors.append(f"({robot_id}, slot {slot}): a charge row must have task_id=None.")
            if row.mode != "none":
                errors.append(f"({robot_id}, slot {slot}): a charge row must have mode='none'.")
            if row.station is None or row.station not in active_stations:
                errors.append(
                    f"({robot_id}, slot {slot}): the charge row uses station "
                    f"{row.station!r} , which is off or does not exist."
                )

        if route is None:
            continue
        cells = route.cells
        if not cells:
            errors.append(f"({robot_id}, slot {slot}): the route of '{row.activity}' is empty.")
            continue

        if cells[0] != instance.depot:
            errors.append(
                f"({robot_id}, slot {slot}): the route starts at {cells[0]}, "
                f"not at the depot {instance.depot}."
            )
        if cells[-1] != instance.depot:
            errors.append(
                f"({robot_id}, slot {slot}): the route ends at {cells[-1]}, "
                f"not at the depot {instance.depot}."
            )

        all_passable = True
        for step_idx, cell in enumerate(cells):
            if not grid.passable(cell):
                all_passable = False
                errors.append(
                    f"({robot_id}, slot {slot}): cell {cell} (index {step_idx}) is outside "
                    "the grid "
                    "or a shelf."
                )

        for step_idx, (c_prev, c_next) in enumerate(zip(cells, cells[1:], strict=False)):
            dist = abs(c_prev[0] - c_next[0]) + abs(c_prev[1] - c_next[1])
            if dist != 1:
                errors.append(
                    f"({robot_id}, slot {slot}): step {step_idx}→{step_idx + 1} from {c_prev} "
                    f"to {c_next} is not to a neighbour."
                )

        if all_passable and _is_int(row.start) and _is_int(row.end) and _is_int(row.charge_minutes):
            travel_time = sum(grid.tau(c) for c in cells[1:])
            if travel_time + row.charge_minutes != row.end - row.start:
                errors.append(
                    f"({robot_id}, slot {slot}): travel time ({travel_time}) + charging "
                    f"({row.charge_minutes}) = {travel_time + row.charge_minutes} differs from "
                    f"end - start ({row.end - row.start})."
                )

        needs_station = row.activity == "charge" or (
            row.activity == "task" and row.mode in {"pre", "post"}
        )
        if not needs_station:
            if route.charge_at is not None:
                errors.append(
                    f"({robot_id}, slot {slot}): an activity without a station must have "
                    "charge_at=None."
                )
            if row.activity == "task" and row.task_id in task_map:
                pickup = task_map[row.task_id].pickup
                if pickup not in cells:
                    errors.append(
                        f"({robot_id}, slot {slot}): the route of task '{row.task_id}' "
                        f"does not pass the pickup cell {pickup}."
                    )
        else:
            valid_charge_at = _is_int(route.charge_at) and 0 <= route.charge_at < len(cells)
            if not valid_charge_at:
                errors.append(
                    f"({robot_id}, slot {slot}): charge_at={route.charge_at!r} is invalid "
                    f"for a route of length {len(cells)}."
                )
            else:
                assert route.charge_at is not None
                charge_cell = cells[route.charge_at]
                if row.station in active_stations:
                    st_cell = active_stations[row.station].cell
                    if charge_cell != st_cell:
                        errors.append(
                            f"({robot_id}, slot {slot}): charging cell cells[{route.charge_at}]="
                            f"{charge_cell} is not the cell of station '{row.station}' ({st_cell})."
                        )
                if row.activity == "task" and row.task_id in task_map:
                    pickup = task_map[row.task_id].pickup
                    if row.mode == "pre" and pickup not in cells[route.charge_at :]:
                        errors.append(
                            f"({robot_id}, slot {slot}): 'pre' of task '{row.task_id}' "
                            f"must visit the pickup cell {pickup} after charging "
                            f"charge_at={route.charge_at}."
                        )
                    elif row.mode == "post" and pickup not in cells[: route.charge_at + 1]:
                        errors.append(
                            f"({robot_id}, slot {slot}): 'post' of task '{row.task_id}' "
                            f"must visit the pickup cell {pickup} before charging "
                            f"charge_at={route.charge_at}."
                        )

    for task in instance.tasks:
        if task.id not in assigned_slot:
            errors.append(f"Task '{task.id}' is missing from the timetable.")

    for task in instance.tasks:
        if task.id not in assigned_slot:
            continue
        t_slot = assigned_slot[task.id]
        for pred_id in task.after:
            if pred_id in assigned_slot and not (assigned_slot[pred_id] < t_slot):
                errors.append(
                    f"Precedence broken: task '{pred_id}' (slot {assigned_slot[pred_id]}) "
                    "must be in "
                    f"an earlier slot than task '{task.id}' (slot {t_slot})."
                )

    for (slot, station_id), users in sorted(station_usage.items()):
        if len(users) > 1:
            errors.append(
                f"Station '{station_id}' in slot {slot} is used by several robots: "
                f"{', '.join(users)}."
            )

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
                        f"({robot.id}, slot {slot}): an Extended plan must have integer "
                        "battery_start and "
                        f"battery_end (got {row.battery_start!r}, {row.battery_end!r})."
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
                        f"({robot.id}, slot {slot}): battery_start={row.battery_start} does not "
                        "match "
                        f"the expected level {expected_start}."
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
                            f"({robot.id}, slot {slot}): an idle row has battery_start={b} "
                            f"but battery_end={row.battery_end}."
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
                                        f"({robot.id}, slot {slot}): "
                                        f"the battery drops to {b} < μ={mu} "
                                        f"at cell {cell} (step {step_idx})."
                                    )
                            if route.charge_at is not None and step_idx == route.charge_at:
                                charged_here = True
                                if (
                                    row.station is None
                                    or row.station not in active_stations
                                    or cell != active_stations[row.station].cell
                                ):
                                    errors.append(
                                        f"({robot.id}, slot {slot}): "
                                        f"charging at cell {cell}, which is not "
                                        f"the active station '{row.station}'."
                                    )
                                else:
                                    gain = max(0, min(b_max - b, rho * row.charge_minutes))
                                    b += gain

                        if row.charge_minutes > 0 and not charged_here:
                            errors.append(
                                f"({robot.id}, slot {slot}): has "
                                f"charge_minutes={row.charge_minutes} but does not charge "
                                "at a valid charge_at index."
                            )

                        if b != row.battery_end:
                            errors.append(
                                f"({robot.id}, slot {slot}): battery_end ghi {row.battery_end} "
                                f"but the replay gives {b}."
                            )

                prev_end = row.battery_end

    return errors
