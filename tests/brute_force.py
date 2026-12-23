"""Independent brute-force solver for small Extended instances."""

from __future__ import annotations

from collections import defaultdict

from warehouse.models import Instance, LegTable, Robot

ActivityTuple = tuple[str, str | None, str | None]
Schedule = dict[tuple[str, int], ActivityTuple]
_RobotSeq = tuple[tuple[ActivityTuple, ...], frozenset[str], dict[str, int]]


def _leg_cost(legs: LegTable, u: str, v: str) -> tuple[int, int] | None:
    """Return the time and energy of a leg, or ``None`` if unreachable."""
    leg = legs.get((u, v))
    if leg is None or leg.time is None or leg.energy is None:
        return None
    return leg.time, leg.energy


def _local_activity_cost(
    kind: str,
    task_id: str | None,
    station_id: str | None,
    legs: LegTable,
) -> tuple[int, int | None, int] | None:
    """Compute an activity's time and energies directly from the legs."""
    if kind == "idle":
        return 0, None, 0

    if kind == "direct":
        assert task_id is not None
        leg_out = _leg_cost(legs, "depot", task_id)
        leg_back = _leg_cost(legs, task_id, "depot")
        if leg_out is None or leg_back is None:
            return None
        return leg_out[0] + leg_back[0], None, leg_out[1] + leg_back[1]

    if kind == "pre":
        assert task_id is not None and station_id is not None
        leg1 = _leg_cost(legs, "depot", station_id)
        leg2 = _leg_cost(legs, station_id, task_id)
        leg3 = _leg_cost(legs, task_id, "depot")
        if leg1 is None or leg2 is None or leg3 is None:
            return None
        return (
            leg1[0] + leg2[0] + leg3[0],
            leg1[1],
            leg2[1] + leg3[1],
        )

    if kind == "post":
        assert task_id is not None and station_id is not None
        leg1 = _leg_cost(legs, "depot", task_id)
        leg2 = _leg_cost(legs, task_id, station_id)
        leg3 = _leg_cost(legs, station_id, "depot")
        if leg1 is None or leg2 is None or leg3 is None:
            return None
        return (
            leg1[0] + leg2[0] + leg3[0],
            leg1[1] + leg2[1],
            leg3[1],
        )

    if kind == "charge":
        assert station_id is not None
        leg1 = _leg_cost(legs, "depot", station_id)
        leg2 = _leg_cost(legs, station_id, "depot")
        if leg1 is None or leg2 is None:
            return None
        return leg1[0] + leg2[0], leg1[1], leg2[1]

    return None


def _local_transition(
    kind: str,
    tau: int,
    e1: int | None,
    e2: int,
    b: int,
    slot_len: int,
    b_max: int,
    rho: int,
    mu: int,
) -> tuple[bool, int | None, str | None]:
    """Apply an activity's battery change directly."""
    if tau > slot_len:
        return False, None, f"travel time τ={tau} exceeds slot length L={slot_len}"

    if kind == "idle":
        return True, b, None

    if kind == "direct":
        b_end = b - e2
        if b_end < mu:
            return False, None, f"battery at the depot {b_end} < μ={mu} (b={b}, E={e2})"
        return True, b_end, None

    assert e1 is not None
    b1 = b - e1
    if b1 < mu:
        return False, None, f"battery at the station b1={b1} < μ={mu} (b={b}, E1={e1})"

    need_full = 0 if b1 >= b_max else (b_max - b1 + rho - 1) // rho
    delta = min(need_full, slot_len - tau)
    b2 = min(b_max, b1 + rho * delta)
    b_end = b2 - e2
    if b_end < mu:
        return False, None, f"battery at the depot b'={b_end} < μ={mu} (b2={b2}, E2={e2})"
    return True, b_end, None


def _enumerate_robot_sequences(
    instance: Instance,
    robot: Robot,
    active_station_ids: tuple[str, ...],
    cost_map: dict[ActivityTuple, tuple[int, int | None, int]],
) -> list[_RobotSeq]:
    """List every battery-feasible activity sequence of one robot."""
    assert instance.energy is not None
    assert robot.B_max is not None and robot.b0 is not None
    b_max = robot.B_max
    b0 = robot.b0
    rho = instance.energy.rho
    mu = instance.energy.mu
    refill = instance.energy.refill
    m = instance.m

    slot_candidates: list[list[ActivityTuple]] = []
    for slot in range(1, m + 1):
        if slot not in robot.available:
            slot_candidates.append([("idle", None, None)])
            continue
        cands: list[ActivityTuple] = [("idle", None, None)]
        for sid in active_station_ids:
            act_charge: ActivityTuple = ("charge", None, sid)
            if act_charge in cost_map:
                cands.append(act_charge)
        for task in instance.tasks:
            if robot.id not in task.eligible:
                continue
            if not (task.window[0] <= slot <= task.window[1]):
                continue
            act_direct: ActivityTuple = ("direct", task.id, None)
            if act_direct in cost_map:
                cands.append(act_direct)
            for sid in active_station_ids:
                act_pre: ActivityTuple = ("pre", task.id, sid)
                if act_pre in cost_map:
                    cands.append(act_pre)
                act_post: ActivityTuple = ("post", task.id, sid)
                if act_post in cost_map:
                    cands.append(act_post)
        slot_candidates.append(cands)

    sequences: list[_RobotSeq] = []
    chosen: list[ActivityTuple] = []
    used_tasks: dict[str, int] = {}

    def _dfs(slot_idx: int, battery: int) -> None:
        if slot_idx == m:
            sequences.append((tuple(chosen), frozenset(used_tasks), dict(used_tasks)))
            return
        cur_b = b_max if refill else battery
        slot = slot_idx + 1
        slot_len = instance.slots[slot_idx]
        for act in slot_candidates[slot_idx]:
            task_id = act[1]
            if task_id is not None and task_id in used_tasks:
                continue
            tau, e1, e2 = cost_map[act]
            ok, b_next, _reason = _local_transition(
                act[0], tau, e1, e2, cur_b, slot_len, b_max, rho, mu
            )
            if not ok or b_next is None:
                continue
            chosen.append(act)
            if task_id is not None:
                used_tasks[task_id] = slot
            _dfs(slot_idx + 1, b_next)
            if task_id is not None:
                del used_tasks[task_id]
            chosen.pop()

    _dfs(0, b0)
    return sequences


def _precedence_ok(instance: Instance, task_slot: dict[str, int]) -> bool:
    """Check that every task comes after its predecessors."""
    for task in instance.tasks:
        t_slot = task_slot[task.id]
        for pred_id in task.after:
            if task_slot[pred_id] >= t_slot:
                return False
    return True


def brute_force(
    instance: Instance,
    legs: LegTable,
    *,
    drop_station: bool = False,
) -> tuple[str, Schedule | None]:
    """List every valid schedule of a small instance."""
    assert instance.energy is not None and instance.energy.enabled, (
        "brute_force needs an instance with batteries enabled."
    )
    active_stations = instance.active_stations()
    assert len(instance.robots) <= 2, (
        f"brute_force supports at most 2 robots, got {len(instance.robots)}."
    )
    assert instance.m <= 3, f"brute_force supports at most 3 slots, got {instance.m}."
    assert len(instance.tasks) <= 3, (
        f"brute_force supports at most 3 tasks, got {len(instance.tasks)}."
    )
    assert len(active_stations) <= 2, (
        f"brute_force supports at most 2 active stations, got {len(active_stations)}."
    )
    for robot in instance.robots:
        assert robot.B_max is not None and robot.b0 is not None, (
            f"Robot '{robot.id}' has no B_max or b0."
        )

    active_station_ids = tuple(s.id for s in active_stations)

    cost_map: dict[ActivityTuple, tuple[int, int | None, int]] = {}
    all_acts: list[ActivityTuple] = [("idle", None, None)]
    for sid in active_station_ids:
        all_acts.append(("charge", None, sid))
    for task in instance.tasks:
        all_acts.append(("direct", task.id, None))
        for sid in active_station_ids:
            all_acts.append(("pre", task.id, sid))
            all_acts.append(("post", task.id, sid))

    for act in all_acts:
        computed = _local_activity_cost(act[0], act[1], act[2], legs)
        if computed is not None:
            cost_map[act] = computed

    all_task_ids = frozenset(task.id for task in instance.tasks)
    n_robots = len(instance.robots)

    if n_robots == 0:
        if not all_task_ids:
            return "solved", {}
        return "infeasible", None

    robot_seqs = [
        _enumerate_robot_sequences(instance, robot, active_station_ids, cost_map)
        for robot in instance.robots
    ]

    if n_robots == 1:
        r0 = instance.robots[0]
        for acts0, tasks0, slots0 in robot_seqs[0]:
            if tasks0 != all_task_ids:
                continue
            if not _precedence_ok(instance, slots0):
                continue
            schedule: Schedule = {(r0.id, slot_idx + 1): act for slot_idx, act in enumerate(acts0)}
            return "solved", schedule
        return "infeasible", None

    r0, r1 = instance.robots[0], instance.robots[1]
    r1_by_tasks: dict[frozenset[str], list[_RobotSeq]] = defaultdict(list)
    for seq1 in robot_seqs[1]:
        r1_by_tasks[seq1[1]].append(seq1)

    m = instance.m
    for acts0, tasks0, slots0 in robot_seqs[0]:
        needed_tasks = all_task_ids - tasks0
        candidates1 = r1_by_tasks.get(needed_tasks)
        if not candidates1:
            continue
        for acts1, _tasks1, slots1 in candidates1:
            if not drop_station:
                clash = False
                for idx in range(m):
                    st0 = acts0[idx][2]
                    st1 = acts1[idx][2]
                    if st0 is not None and st0 == st1:
                        clash = True
                        break
                if clash:
                    continue
            combined_slots = {**slots0, **slots1}
            if not _precedence_ok(instance, combined_slots):
                continue
            schedule = {}
            for idx in range(m):
                schedule[(r0.id, idx + 1)] = acts0[idx]
                schedule[(r1.id, idx + 1)] = acts1[idx]
            return "solved", schedule

    return "infeasible", None


def check_schedule(
    instance: Instance,
    legs: LegTable,
    schedule: Schedule,
    *,
    drop_station: bool = False,
) -> list[str]:
    """Check a schedule independently of the solver."""
    errors: list[str] = []
    if instance.energy is None or not instance.energy.enabled:
        return ["Batteries are not enabled in the instance."]

    energy = instance.energy
    rho = energy.rho
    mu = energy.mu
    refill = energy.refill
    m = instance.m
    active_station_ids = {s.id for s in instance.active_stations()}
    task_by_id = {task.id: task for task in instance.tasks}
    robot_by_id = {robot.id: robot for robot in instance.robots}

    expected_keys = {(robot.id, slot) for robot in instance.robots for slot in range(1, m + 1)}
    actual_keys = set(schedule.keys())
    missing_keys = sorted(expected_keys - actual_keys)
    extra_keys = sorted(actual_keys - expected_keys)
    if missing_keys:
        errors.append(f"Missing (robot, slot) pairs: {missing_keys}.")
    if extra_keys:
        errors.append(f"Invalid (robot, slot) pairs: {extra_keys}.")

    task_occurrences: dict[str, list[tuple[str, int]]] = {task.id: [] for task in instance.tasks}
    station_usage_by_slot: dict[int, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))

    for robot in instance.robots:
        for slot in range(1, m + 1):
            key = (robot.id, slot)
            if key not in schedule:
                continue
            entry = schedule[key]
            if not isinstance(entry, tuple) or len(entry) != 3:
                errors.append(f"Entry {key} must be (kind, task, station), got {entry!r}.")
                continue
            kind, task_id, station_id = entry

            if kind == "idle":
                if task_id is not None or station_id is not None:
                    errors.append(f"{key}: 'idle' must have no task and no station.")
                continue

            if slot not in robot.available:
                errors.append(
                    f"{key}: robot '{robot.id}' is not available in slot {slot} but does '{kind}'."
                )

            if kind == "charge":
                if task_id is not None:
                    errors.append(f"{key}: 'charge' must have no task ({task_id!r}).")
                if station_id not in active_station_ids:
                    errors.append(f"{key}: station '{station_id}' is off or does not exist.")
                else:
                    assert station_id is not None
                    station_usage_by_slot[slot][station_id].append(robot.id)
                continue

            if kind in ("direct", "pre", "post"):
                if task_id not in task_by_id:
                    errors.append(f"{key}: task '{task_id}' does not exist.")
                else:
                    assert task_id is not None
                    task = task_by_id[task_id]
                    task_occurrences[task_id].append(key)
                    if robot.id not in task.eligible:
                        errors.append(
                            f"{key}: robot '{robot.id}' is not eligible for task '{task_id}'."
                        )
                    if not (task.window[0] <= slot <= task.window[1]):
                        errors.append(
                            f"{key}: slot {slot} is outside the window {task.window} "
                            f"of task '{task_id}'."
                        )

                if kind == "direct":
                    if station_id is not None:
                        errors.append(f"{key}: 'direct' must not visit a station ({station_id!r}).")
                else:
                    if station_id not in active_station_ids:
                        errors.append(
                            f"{key}: '{kind}' uses station '{station_id}', "
                            "which is off or does not exist."
                        )
                    else:
                        assert station_id is not None
                        station_usage_by_slot[slot][station_id].append(robot.id)
                continue

            errors.append(f"{key}: invalid activity '{kind}'.")

    task_slot: dict[str, int] = {}
    for task_id, occs in task_occurrences.items():
        if len(occs) == 0:
            errors.append(f"Task '{task_id}' is not in the schedule.")
        elif len(occs) > 1:
            errors.append(f"Task '{task_id}' is assigned more than once, at {occs}.")
        else:
            task_slot[task_id] = occs[0][1]

    for task in instance.tasks:
        if task.id not in task_slot:
            continue
        for pred_id in task.after:
            if pred_id in task_slot and task_slot[pred_id] >= task_slot[task.id]:
                errors.append(
                    f"Precedence broken: task '{pred_id}' (slot {task_slot[pred_id]}) "
                    f"must come before task '{task.id}' (slot {task_slot[task.id]})."
                )

    if not drop_station:
        for slot, by_station in sorted(station_usage_by_slot.items()):
            for station_id, robots_using in sorted(by_station.items()):
                if len(robots_using) > 1:
                    errors.append(
                        f"Station conflict in slot {slot}: '{station_id}' "
                        f"is shared by {robots_using}."
                    )

    for robot_id, robot in robot_by_id.items():
        if robot.B_max is None or robot.b0 is None:
            errors.append(f"Robot '{robot_id}' has no B_max or b0.")
            continue
        b_max = robot.B_max
        b = robot.b0
        for slot in range(1, m + 1):
            key = (robot_id, slot)
            if key not in schedule:
                break
            entry = schedule[key]
            if not isinstance(entry, tuple) or len(entry) != 3:
                break
            kind, task_id, station_id = entry
            if kind not in ("idle", "charge", "direct", "pre", "post"):
                break
            if kind in ("direct", "pre", "post") and task_id not in task_by_id:
                break
            if kind in ("charge", "pre", "post") and station_id not in active_station_ids:
                break

            if refill:
                b = b_max
            computed = _local_activity_cost(kind, task_id, station_id, legs)
            if computed is None:
                errors.append(f"{key}: activity {entry} has an unreachable leg.")
                break
            tau, e1, e2 = computed
            ok, b_next, reason = _local_transition(
                kind, tau, e1, e2, b, instance.slots[slot - 1], b_max, rho, mu
            )
            if not ok or b_next is None:
                errors.append(f"{key}: battery or time rule broken by {entry} ({reason}).")
                break
            b = b_next

    return errors
