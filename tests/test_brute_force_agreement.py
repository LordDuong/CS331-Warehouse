"""Agreement tests between the CSP solvers and brute force."""

from __future__ import annotations

from typing import Any

import pytest

from tests.brute_force import Schedule, brute_force, check_schedule
from warehouse.csp import METHODS, solve
from warehouse.generator import small_energy_instance
from warehouse.models import Activity, Instance
from warehouse.scheduling_energy import build_energy_csp, xvar, yvar
from warehouse.search import build_leg_table

pytestmark = pytest.mark.slow


def _decode_assignment(instance: Instance, assignment: dict[Any, Any]) -> Schedule:
    """Convert a CSP assignment to a schedule."""
    schedule: Schedule = {
        (robot.id, slot): ("idle", None, None)
        for robot in instance.robots
        for slot in range(1, instance.m + 1)
    }
    occupied: set[tuple[str, int]] = set()

    for task in instance.tasks:
        r_id, slot, act = assignment[xvar(task.id)]
        assert isinstance(act, Activity)
        key = (r_id, slot)
        assert key not in occupied
        occupied.add(key)
        schedule[key] = (act.kind, act.task, act.station)

    for robot in instance.robots:
        for slot in range(1, instance.m + 1):
            st = assignment[yvar(robot.id, slot)]
            if st is not None:
                key = (robot.id, slot)
                assert key not in occupied
                occupied.add(key)
                schedule[key] = ("charge", None, st)

    return schedule


@pytest.mark.slow
def test_brute_force_agreement_320_seeds_and_kind_coverage() -> None:
    seen_kinds: set[str] = set()
    solved_count = 0
    infeasible_count = 0

    for seed in range(320):
        inst = small_energy_instance(seed)
        legs = build_leg_table(inst, "ucs")
        bf_status, bf_sched = brute_force(inst, legs)

        if bf_status == "solved":
            solved_count += 1
            assert bf_sched is not None
            bf_errors = check_schedule(inst, legs, bf_sched)
            assert bf_errors == [], f"seed={seed}"
            for kind, _task, _station in bf_sched.values():
                seen_kinds.add(kind)
        else:
            infeasible_count += 1
            assert bf_sched is None

        csp = build_energy_csp(inst, legs)
        for method in METHODS:
            res = solve(csp, method, time_limit_s=10)
            assert res.status != "timeout", f"seed={seed}, method={method}"
            assert res.status == bf_status, f"seed={seed}, method={method}"
            if res.status == "solved":
                sched = _decode_assignment(inst, res.assignment)
                errors = check_schedule(inst, legs, sched)
                assert errors == [], f"seed={seed}, method={method}"

    assert solved_count > 0 and infeasible_count > 0
    expected_kinds = {"direct", "pre", "post", "charge", "idle"}
    assert expected_kinds <= seen_kinds


@pytest.mark.slow
def test_brute_force_agreement_100_seeds_partial_check_false() -> None:
    for seed in range(100):
        inst = small_energy_instance(seed)
        legs = build_leg_table(inst, "ucs")
        bf_status, _ = brute_force(inst, legs)

        csp = build_energy_csp(inst, legs, partial_check=False)
        for method in METHODS:
            res = solve(csp, method, time_limit_s=10)
            assert res.status != "timeout", f"seed={seed} ({method}, partial_check=False): timeout."
            assert res.status == bf_status, (
                f"seed={seed} ({method}, partial_check=False): "
                f"CSP={res.status} vs brute_force={bf_status}."
            )
            if res.status == "solved":
                sched = _decode_assignment(inst, res.assignment)
                errors = check_schedule(inst, legs, sched)
                assert errors == [], f"seed={seed}, method={method}"


@pytest.mark.slow
def test_brute_force_agreement_100_seeds_drop_station() -> None:
    for seed in range(100):
        inst = small_energy_instance(seed)
        legs = build_leg_table(inst, "ucs")
        bf_status, bf_sched = brute_force(inst, legs, drop_station=True)
        if bf_status == "solved":
            assert bf_sched is not None
            assert check_schedule(inst, legs, bf_sched, drop_station=True) == []

        csp = build_energy_csp(inst, legs, drop_station=True)
        for method in METHODS:
            res = solve(csp, method, time_limit_s=10)
            assert res.status != "timeout", f"seed={seed} ({method}, drop_station=True): timeout."
            assert res.status == bf_status, (
                f"seed={seed} ({method}, drop_station=True): "
                f"CSP={res.status} vs brute_force={bf_status}."
            )
            if res.status == "solved":
                sched = _decode_assignment(inst, res.assignment)
                errors = check_schedule(inst, legs, sched, drop_station=True)
                assert errors == [], f"seed={seed}, method={method}"
