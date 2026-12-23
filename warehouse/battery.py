"""Battery model of one slot."""

from __future__ import annotations

from dataclasses import dataclass

from warehouse.models import Activity, Instance, LegTable

_STATION_KINDS = frozenset({"pre", "post", "charge"})
_ALL_KINDS = frozenset({"direct", "pre", "post", "charge", "idle"})


@dataclass(frozen=True)
class ActivityCost:
    """Time and energy used by an activity."""

    tau: int
    e1: int | None
    e2: int


@dataclass(frozen=True)
class Transition:
    """Battery levels before, during and after an activity."""

    feasible: bool
    b_end: int | None
    b_station: int | None
    charge_minutes: int
    b_after_charge: int | None
    duration: int


def _require_leg(legs: LegTable, u: str, v: str) -> tuple[int, int] | None:
    """Return the time and energy of a leg, or ``None`` if unreachable."""
    leg = legs.get((u, v))
    if leg is None or leg.time is None or leg.energy is None:
        return None
    return leg.time, leg.energy


def _validate_non_negative(name: str, value: int) -> None:
    """Check that a value is a non-negative integer."""
    if value < 0:
        raise ValueError(f"Parameter {name} must be ≥ 0, got {value}.")


def _validate_rho(rho: int) -> None:
    """Check that the charge rate is a positive integer."""
    if rho < 1:
        raise ValueError(f"Charging rate rho must be an integer ≥ 1, got {rho}.")


def activity_cost(activity: Activity, legs: LegTable) -> ActivityCost | None:
    """Compute an activity's time and its energy before and after charging."""
    kind = activity.kind
    if kind == "idle":
        if activity.task is not None or activity.station is not None:
            raise ValueError("Activity 'idle' cannot have a task or a station.")
        return ActivityCost(tau=0, e1=None, e2=0)

    if kind == "direct":
        if activity.task is None or activity.station is not None:
            raise ValueError("Activity 'direct' needs a task and no station.")
        p = activity.task
        d_p = _require_leg(legs, "depot", p)
        p_d = _require_leg(legs, p, "depot")
        if d_p is None or p_d is None:
            return None
        return ActivityCost(tau=d_p[0] + p_d[0], e1=None, e2=d_p[1] + p_d[1])

    if kind == "pre":
        if activity.task is None or activity.station is None:
            raise ValueError("Activity 'pre' needs both a task and a station.")
        p, k = activity.task, activity.station
        d_k = _require_leg(legs, "depot", k)
        k_p = _require_leg(legs, k, p)
        p_d = _require_leg(legs, p, "depot")
        if d_k is None or k_p is None or p_d is None:
            return None
        return ActivityCost(
            tau=d_k[0] + k_p[0] + p_d[0],
            e1=d_k[1],
            e2=k_p[1] + p_d[1],
        )

    if kind == "post":
        if activity.task is None or activity.station is None:
            raise ValueError("Activity 'post' needs both a task and a station.")
        p, k = activity.task, activity.station
        d_p = _require_leg(legs, "depot", p)
        p_k = _require_leg(legs, p, k)
        k_d = _require_leg(legs, k, "depot")
        if d_p is None or p_k is None or k_d is None:
            return None
        return ActivityCost(
            tau=d_p[0] + p_k[0] + k_d[0],
            e1=d_p[1] + p_k[1],
            e2=k_d[1],
        )

    if kind == "charge":
        if activity.task is not None or activity.station is None:
            raise ValueError("Activity 'charge' needs a station and no task.")
        k = activity.station
        d_k = _require_leg(legs, "depot", k)
        k_d = _require_leg(legs, k, "depot")
        if d_k is None or k_d is None:
            return None
        return ActivityCost(tau=d_k[0] + k_d[0], e1=d_k[1], e2=k_d[1])

    raise ValueError(f"Invalid activity kind: {kind!r}.")


def transition(
    activity: Activity,
    cost: ActivityCost,
    b: int,
    L: int,
    B: int,
    rho: int,
    mu: int,
) -> Transition:
    """Compute the battery after an activity, or report it as infeasible."""
    _validate_rho(rho)
    _validate_non_negative("mu", mu)
    _validate_non_negative("B", B)
    _validate_non_negative("L", L)

    kind = activity.kind
    if kind not in _ALL_KINDS:
        raise ValueError(f"Invalid activity kind: {kind!r}.")
    if kind in _STATION_KINDS and cost.e1 is None:
        raise ValueError(f"Activity '{kind}' uses a station and needs cost.e1 to be set.")

    if cost.tau > L:
        return Transition(
            feasible=False,
            b_end=None,
            b_station=None,
            charge_minutes=0,
            b_after_charge=None,
            duration=cost.tau,
        )

    if kind == "idle":
        return Transition(
            feasible=True,
            b_end=b,
            b_station=None,
            charge_minutes=0,
            b_after_charge=None,
            duration=0,
        )

    if kind == "direct":
        b_end = b - cost.e2
        return Transition(
            feasible=b_end >= mu,
            b_end=b_end,
            b_station=None,
            charge_minutes=0,
            b_after_charge=None,
            duration=cost.tau,
        )

    # Battery on arrival at the station.
    assert cost.e1 is not None
    b1 = b - cost.e1
    if b1 < mu:
        return Transition(
            feasible=False,
            b_end=None,
            b_station=b1,
            charge_minutes=0,
            b_after_charge=None,
            duration=cost.tau,
        )

    # Charge until the battery is full or the slot has no time left.
    need_to_full = 0 if b1 >= B else (B - b1 + rho - 1) // rho
    delta = min(need_to_full, L - cost.tau)
    b2 = min(B, b1 + rho * delta)
    b_end = b2 - cost.e2
    if b_end < mu:
        return Transition(
            feasible=False,
            b_end=b_end,
            b_station=b1,
            charge_minutes=0,
            b_after_charge=b2,
            duration=cost.tau,
        )

    return Transition(
        feasible=True,
        b_end=b_end,
        b_station=b1,
        charge_minutes=delta,
        b_after_charge=b2,
        duration=cost.tau + delta,
    )


def is_feasible(
    activity: Activity,
    cost: ActivityCost,
    b: int,
    L: int,
    B: int,
    rho: int,
    mu: int,
) -> bool:
    """Return whether an activity fits the slot and the battery."""
    return transition(activity, cost, b, L, B, rho, mu).feasible


def one_slot_upper_bound(b: int, L: int, B: int, rho: int) -> int:
    """Return the highest battery possible after an unknown slot."""
    _validate_rho(rho)
    _validate_non_negative("B", B)
    _validate_non_negative("L", L)
    return min(B, b + rho * L)


def start_upper_bound(b0: int, B: int, rho: int, T_j: int, refill: bool) -> int:
    """Return the highest battery possible at the start of a slot."""
    _validate_rho(rho)
    _validate_non_negative("B", B)
    _validate_non_negative("T_j", T_j)
    if refill:
        return B
    return min(B, b0 + rho * T_j)


def task_activities(instance: Instance, task_id: str) -> list[Activity]:
    """List the possible activities of a task."""
    activities: list[Activity] = [Activity(kind="direct", task=task_id)]
    for station in instance.active_stations():
        activities.append(Activity(kind="pre", task=task_id, station=station.id))
        activities.append(Activity(kind="post", task=task_id, station=station.id))
    return activities


def charge_activities(instance: Instance) -> list[Activity]:
    """List the charge-only activities."""
    return [Activity(kind="charge", station=station.id) for station in instance.active_stations()]
