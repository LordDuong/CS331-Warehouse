"""CSP model of the Extended scheduling problem."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from warehouse.battery import (
    ActivityCost,
    activity_cost,
    charge_activities,
    is_feasible,
    one_slot_upper_bound,
    start_upper_bound,
    task_activities,
    transition,
)
from warehouse.models import (
    CSP,
    Activity,
    BinaryConstraint,
    EnergyConfig,
    GlobalCheck,
    Instance,
    LegTable,
    Robot,
    Var,
)
from warehouse.scheduling import build_base_csp

_VALID_TASK_MODES = frozenset({"direct", "pre", "post"})
_IDLE_ACTIVITY = Activity(kind="idle")
_XVal = tuple[str, int, Activity]


def _is_exact_int(value: object) -> bool:
    """Return whether a value is an integer and not a bool."""
    return isinstance(value, int) and not isinstance(value, bool)


def xvar(task_id: str) -> tuple[str, str]:
    """Return the variable of a task."""
    return ("X", task_id)


def yvar(robot_id: str, slot: int) -> tuple[str, str, int]:
    """Return the charging variable of a robot and slot."""
    return ("Y", robot_id, slot)


def _require_energy_enabled(instance: Instance) -> EnergyConfig:
    """Return the battery settings, or raise if they are disabled."""
    if instance.energy is None or not instance.energy.enabled:
        raise ValueError(
            "The battery configuration of this instance is off (instance.energy must be set and "
            "enabled)."
        )
    energy = instance.energy
    if not _is_exact_int(energy.rho) or energy.rho < 1:
        raise ValueError(f"The charging rate rho must be an integer ≥ 1, got {energy.rho!r}.")
    if not _is_exact_int(energy.mu) or energy.mu < 0:
        raise ValueError(f"The battery reserve mu must be an integer ≥ 0, got {energy.mu!r}.")
    return energy


def _require_robot_battery(robot: Robot, mu: int) -> tuple[int, int]:
    """Return a robot's battery size and start level."""
    if not _is_exact_int(robot.B_max) or robot.B_max is None or robot.B_max < 1:
        raise ValueError(
            f"Robot '{robot.id}' needs an integer B_max ≥ 1 when the battery is on, got "
            f"{robot.B_max!r}."
        )
    if not _is_exact_int(robot.b0) or robot.b0 is None:
        raise ValueError(
            f"Robot '{robot.id}' needs an integer b0 when the battery is on, got {robot.b0!r}."
        )
    if not (mu <= robot.b0 <= robot.B_max):
        raise ValueError(
            f"The initial battery b0={robot.b0} of robot '{robot.id}' does not satisfy "
            f"μ={mu} ≤ b0 ≤ B_max={robot.B_max}."
        )
    return robot.B_max, robot.b0


def _normalize_modes(modes: Sequence[str]) -> frozenset[str]:
    """Check the task modes and make sure ``direct`` is included."""
    if isinstance(modes, (str, bytes)):
        raise ValueError(
            "Parameter 'modes' must be a sequence of mode names (e.g. ('direct', 'pre', 'post')), "
            f"not the single string {modes!r}."
        )
    unknown = [m for m in modes if m not in _VALID_TASK_MODES]
    if unknown:
        valid = ", ".join(sorted(_VALID_TASK_MODES))
        raise ValueError(f"Invalid task mode: {unknown!r}. Supported: {valid}.")
    return frozenset(modes) | {"direct"}


def _build_task_domains_with_costs(
    instance: Instance,
    legs: LegTable,
    *,
    battery_filter: bool,
    modes: Sequence[str],
) -> tuple[dict[str, list[_XVal]], dict[Activity, ActivityCost]]:
    """Build the task domains and keep the activity costs."""
    energy = _require_energy_enabled(instance)
    allowed_modes = _normalize_modes(modes)

    rho = energy.rho
    mu = energy.mu
    refill = energy.refill
    slot_starts = tuple(instance.slot_start(j) for j in range(1, instance.m + 1))

    robot_bounds: dict[str, tuple[int, int]] = {}
    if battery_filter:
        for robot in instance.robots:
            robot_bounds[robot.id] = _require_robot_battery(robot, mu)

    cost_cache: dict[Activity, ActivityCost] = {_IDLE_ACTIVITY: ActivityCost(tau=0, e1=None, e2=0)}
    result: dict[str, list[_XVal]] = {}

    for task in instance.tasks:
        candidates = [
            act for act in task_activities(instance, task.id) if act.kind in allowed_modes
        ]
        act_costs: list[tuple[Activity, ActivityCost]] = []
        for act in candidates:
            cost = activity_cost(act, legs)
            if cost is None:
                continue
            cost_cache[act] = cost
            act_costs.append((act, cost))

        e_t, l_t = task.window
        dom: list[_XVal] = []
        for robot in instance.robots:
            if robot.id not in task.eligible:
                continue
            b_max, b0 = robot_bounds[robot.id] if battery_filter else (0, 0)
            for slot in range(1, instance.m + 1):
                if slot not in robot.available or not (e_t <= slot <= l_t):
                    continue
                slot_len = instance.slots[slot - 1]
                b_bar = (
                    start_upper_bound(b0, b_max, rho, slot_starts[slot - 1], refill)
                    if battery_filter
                    else 0
                )
                for act, cost in act_costs:
                    if cost.tau > slot_len:
                        continue
                    if battery_filter and not is_feasible(
                        act, cost, b_bar, slot_len, b_max, rho, mu
                    ):
                        continue
                    dom.append((robot.id, slot, act))
        result[task.id] = dom

    return result, cost_cache


def task_domains(
    instance: Instance,
    legs: LegTable,
    *,
    battery_filter: bool,
    modes: Sequence[str] = ("direct", "pre", "post"),
) -> dict[str, list[_XVal]]:
    """Return the domain of every task variable."""
    domains_by_task, _ = _build_task_domains_with_costs(
        instance,
        legs,
        battery_filter=battery_filter,
        modes=modes,
    )
    return domains_by_task


def _c1_different_robot_slot(val_a: _XVal, val_b: _XVal) -> bool:
    """Two tasks must not share a robot and a slot."""
    return val_a[0] != val_b[0] or val_a[1] != val_b[1]


def _c2_strictly_earlier_slot(val_u: _XVal, val_t: _XVal) -> bool:
    """A predecessor must be in an earlier slot."""
    return val_u[1] < val_t[1]


def _make_c3(robot_id: str, slot: int) -> Callable[[str | None, _XVal], bool]:
    """A robot that only charges in a slot has no task in it."""

    def _c3(y_val: str | None, x_val: _XVal) -> bool:
        return y_val is None or x_val[0] != robot_id or x_val[1] != slot

    return _c3


def _c4_xx_different_station(val_a: _XVal, val_b: _XVal) -> bool:
    """Two tasks must not use one station in the same slot."""
    st_a = val_a[2].station
    if st_a is None or st_a != val_b[2].station:
        return True
    return val_a[1] != val_b[1] or val_a[0] == val_b[0]


def _make_c4_xy(robot_id: str, slot: int) -> Callable[[_XVal, str | None], bool]:
    """A task and a charging robot must not share a station."""

    def _c4_xy(x_val: _XVal, y_val: str | None) -> bool:
        if y_val is None:
            return True
        return x_val[1] != slot or x_val[0] == robot_id or x_val[2].station != y_val

    return _c4_xy


def _c4_yy_different_station(y_a: str | None, y_b: str | None) -> bool:
    """Two charging robots must not share a station."""
    return y_a is None or y_b is None or y_a != y_b


def _activity_for_robot_slot(
    robot_id: str,
    slot: int,
    x_vars: tuple[tuple[str, str], ...],
    y_var: tuple[str, str, int],
    charge_act_by_station: Mapping[str, Activity],
    assignment: Mapping[Any, Any],
    domains: Mapping[Any, Sequence[Any]],
) -> Activity | None:
    """Return a robot's activity in a slot, or ``None`` if still unknown."""
    for xv in x_vars:
        if xv in assignment:
            val = assignment[xv]
            if val[0] == robot_id and val[1] == slot:
                return val[2]

    if y_var in assignment:
        y_val = assignment[y_var]
        if y_val is not None:
            cached = charge_act_by_station.get(y_val)
            return cached if cached is not None else Activity(kind="charge", station=y_val)

        for xv in x_vars:
            if xv in assignment:
                continue
            for val in domains.get(xv, ()):
                if val[0] == robot_id and val[1] == slot:
                    return None
        return _IDLE_ACTIVITY

    return None


def activity_of(
    instance: Instance,
    robot_id: str,
    slot: int,
    assignment: Mapping[Any, Any],
    domains: Mapping[Any, Sequence[Any]],
) -> Activity | None:
    """Return a robot's activity in a slot, or ``None`` if still unknown."""
    instance.robot(robot_id)
    if not (1 <= slot <= instance.m):
        raise ValueError(f"Slot {slot} is invalid; it must be in the range [1, {instance.m}].")

    all_x_vars = tuple(xvar(task.id) for task in instance.tasks)
    return _activity_for_robot_slot(
        robot_id,
        slot,
        all_x_vars,
        yvar(robot_id, slot),
        {},
        assignment,
        domains,
    )


def battery_ok(
    instance: Instance,
    legs: LegTable,
    robot_id: str,
    assignment: Mapping[Any, Any],
    domains: Mapping[Any, Sequence[Any]],
) -> bool:
    """Check a robot's battery over the slots of a partial assignment."""
    energy = _require_energy_enabled(instance)
    robot = instance.robot(robot_id)
    b_max, b0 = _require_robot_battery(robot, energy.mu)

    rho = energy.rho
    mu = energy.mu
    refill = energy.refill

    b = b0
    for slot in range(1, instance.m + 1):
        if refill:
            b = b_max
        slot_len = instance.slots[slot - 1]
        act = activity_of(instance, robot_id, slot, assignment, domains)
        if act is None:
            # Unknown activity: assume the best case, so no solution is lost.
            b = one_slot_upper_bound(b, slot_len, b_max, rho)
            continue
        cost = activity_cost(act, legs)
        if cost is None:
            return False
        tr = transition(act, cost, b, slot_len, b_max, rho, mu)
        if not tr.feasible or tr.b_end is None:
            return False
        b = tr.b_end
    return True


def _make_battery_check(
    *,
    robot: Robot,
    b_max: int,
    b0: int,
    slots: tuple[int, ...],
    rho: int,
    mu: int,
    refill: bool,
    robot_x_vars: tuple[tuple[str, str], ...],
    y_vars: tuple[tuple[str, str, int], ...],
    scope: frozenset[Var],
    charge_act_by_station: Mapping[str, Activity],
    cost_cache: Mapping[Activity, ActivityCost],
    partial_check: bool,
) -> Callable[[dict[Any, Any], dict[Any, Any]], bool]:
    """Build the battery check of one robot."""
    robot_id = robot.id
    m = len(slots)

    def _check(assignment: dict[Any, Any], domains: dict[Any, Any]) -> bool:
        if not partial_check and not scope.issubset(assignment):
            return True
        b = b0
        for idx in range(m):
            if refill:
                b = b_max
            slot = idx + 1
            slot_len = slots[idx]
            act = _activity_for_robot_slot(
                robot_id,
                slot,
                robot_x_vars,
                y_vars[idx],
                charge_act_by_station,
                assignment,
                domains,
            )
            if act is None:
                # Unknown activity: assume the best case, so no solution is lost.
                b = one_slot_upper_bound(b, slot_len, b_max, rho)
                continue
            cost = cost_cache.get(act)
            if cost is None:
                return False
            tr = transition(act, cost, b, slot_len, b_max, rho, mu)
            if not tr.feasible or tr.b_end is None:
                return False
            b = tr.b_end
        return True

    return _check


def build_energy_csp(
    instance: Instance,
    legs: LegTable,
    drop_battery: bool = False,
    drop_station: bool = False,
    *,
    modes: Sequence[str] = ("direct", "pre", "post"),
    partial_check: bool = True,
) -> CSP:
    """Build the Extended CSP from the leg table."""
    energy = _require_energy_enabled(instance)
    if drop_battery:
        return build_base_csp(instance, legs)

    rho = energy.rho
    mu = energy.mu
    refill = energy.refill
    m = instance.m
    slot_starts = tuple(instance.slot_start(j) for j in range(1, m + 1))

    robot_bounds: dict[str, tuple[int, int]] = {
        robot.id: _require_robot_battery(robot, mu) for robot in instance.robots
    }

    x_doms_by_task, cost_cache = _build_task_domains_with_costs(
        instance,
        legs,
        battery_filter=True,
        modes=modes,
    )

    variables: list[Var] = [xvar(task.id) for task in instance.tasks]
    domains: dict[Var, list[Any]] = {
        xvar(task.id): list(x_doms_by_task[task.id]) for task in instance.tasks
    }

    charge_acts = charge_activities(instance)
    charge_pairs: list[tuple[str, Activity, ActivityCost]] = []
    charge_act_by_station: dict[str, Activity] = {}
    for act in charge_acts:
        assert act.station is not None
        cost = activity_cost(act, legs)
        if cost is None:
            continue
        cost_cache[act] = cost
        charge_act_by_station[act.station] = act
        charge_pairs.append((act.station, act, cost))

    y_stations: dict[tuple[str, int], set[str]] = {}
    for robot in instance.robots:
        b_max, b0 = robot_bounds[robot.id]
        for slot in range(1, m + 1):
            yv = yvar(robot.id, slot)
            variables.append(yv)
            dom_y: list[str | None] = [None]
            st_set: set[str] = set()
            if slot in robot.available:
                slot_len = instance.slots[slot - 1]
                b_bar = start_upper_bound(b0, b_max, rho, slot_starts[slot - 1], refill)
                for st_id, act, cost in charge_pairs:
                    if cost.tau <= slot_len and is_feasible(
                        act, cost, b_bar, slot_len, b_max, rho, mu
                    ):
                        dom_y.append(st_id)
                        st_set.add(st_id)
            domains[yv] = dom_y
            y_stations[(robot.id, slot)] = st_set

    task_ids = [task.id for task in instance.tasks]
    task_robot_slots: dict[str, set[tuple[str, int]]] = {}
    task_slots: dict[str, set[int]] = {}
    task_station_use: dict[str, dict[tuple[int, str], set[str]]] = {}
    task_robots: dict[str, set[str]] = {}

    for tid in task_ids:
        rslots: set[tuple[str, int]] = set()
        tslots: set[int] = set()
        trobots: set[str] = set()
        st_use: dict[tuple[int, str], set[str]] = {}
        for r_id, slot, act in x_doms_by_task[tid]:
            rslots.add((r_id, slot))
            tslots.add(slot)
            trobots.add(r_id)
            if act.station is not None:
                st_use.setdefault((slot, act.station), set()).add(r_id)
        task_robot_slots[tid] = rslots
        task_slots[tid] = tslots
        task_robots[tid] = trobots
        task_station_use[tid] = st_use

    binary_constraints: list[BinaryConstraint] = []

    for i, tid_i in enumerate(task_ids):
        rs_i = task_robot_slots[tid_i]
        if not rs_i:
            continue
        xv_i = xvar(tid_i)
        for tid_k in task_ids[i + 1 :]:
            if not rs_i.isdisjoint(task_robot_slots[tid_k]):
                binary_constraints.append((xv_i, xvar(tid_k), _c1_different_robot_slot))

    for task in instance.tasks:
        slots_t = task_slots[task.id]
        if not slots_t:
            continue
        min_t = min(slots_t)
        xv_t = xvar(task.id)
        for pred_id in dict.fromkeys(task.after):
            slots_u = task_slots[pred_id]
            if slots_u and max(slots_u) >= min_t:
                binary_constraints.append((xvar(pred_id), xv_t, _c2_strictly_earlier_slot))

    for robot in instance.robots:
        for slot in range(1, m + 1):
            if not y_stations[(robot.id, slot)]:
                continue
            yv = yvar(robot.id, slot)
            c3_fn = _make_c3(robot.id, slot)
            key = (robot.id, slot)
            for tid in task_ids:
                if key in task_robot_slots[tid]:
                    binary_constraints.append((yv, xvar(tid), c3_fn))

    if not drop_station:
        for i, tid_i in enumerate(task_ids):
            use_i = task_station_use[tid_i]
            if not use_i:
                continue
            xv_i = xvar(tid_i)
            for tid_k in task_ids[i + 1 :]:
                use_k = task_station_use[tid_k]
                if not use_k:
                    continue
                if any(
                    len(robots_i | use_k[key]) >= 2
                    for key, robots_i in use_i.items()
                    if key in use_k
                ):
                    binary_constraints.append((xv_i, xvar(tid_k), _c4_xx_different_station))

        for tid in task_ids:
            use_t = task_station_use[tid]
            if not use_t:
                continue
            xv_t = xvar(tid)
            for robot in instance.robots:
                for slot in range(1, m + 1):
                    st_set = y_stations[(robot.id, slot)]
                    if not st_set:
                        continue
                    if any(
                        any(rx != robot.id for rx in use_t.get((slot, st), ())) for st in st_set
                    ):
                        binary_constraints.append(
                            (xv_t, yvar(robot.id, slot), _make_c4_xy(robot.id, slot))
                        )

        robot_ids = [robot.id for robot in instance.robots]
        for slot in range(1, m + 1):
            for i, r_a in enumerate(robot_ids):
                st_a = y_stations[(r_a, slot)]
                if not st_a:
                    continue
                yv_a = yvar(r_a, slot)
                for r_b in robot_ids[i + 1 :]:
                    if not st_a.isdisjoint(y_stations[(r_b, slot)]):
                        binary_constraints.append((yv_a, yvar(r_b, slot), _c4_yy_different_station))

    global_checks: list[GlobalCheck] = []
    for robot in instance.robots:
        b_max, b0 = robot_bounds[robot.id]
        y_vars = tuple(yvar(robot.id, slot) for slot in range(1, m + 1))
        robot_x_vars = tuple(xvar(tid) for tid in task_ids if robot.id in task_robots[tid])
        scope: frozenset[Var] = frozenset(y_vars) | frozenset(robot_x_vars)
        check_fn = _make_battery_check(
            robot=robot,
            b_max=b_max,
            b0=b0,
            slots=instance.slots,
            rho=rho,
            mu=mu,
            refill=refill,
            robot_x_vars=robot_x_vars,
            y_vars=y_vars,
            scope=scope,
            charge_act_by_station=charge_act_by_station,
            cost_cache=cost_cache,
            partial_check=partial_check,
        )
        global_checks.append((scope, check_fn))

    return CSP(
        variables=variables,
        domains=domains,
        binary_constraints=binary_constraints,
        global_checks=global_checks,
    )
