"""Tests for the independent plan validator."""

from __future__ import annotations

from dataclasses import replace

from tests.schedule_validator import validate_plan
from warehouse.demo import ENERGY_STEPS, base_default, energy_default
from warehouse.instance_io import from_dict
from warehouse.models import Instance, Plan, Route, TimetableRow
from warehouse.planner import plan_base, plan_energy, with_charge_params


def _replace_row(plan: Plan, robot: str, slot: int, new_row: TimetableRow) -> Plan:
    """Return a copy of a plan with one timetable row replaced."""
    new_rows = tuple(
        new_row if (r.robot == robot and r.slot == slot) else r for r in plan.timetable
    )
    return replace(plan, timetable=new_rows)


def _replace_route(plan: Plan, robot: str, slot: int, new_route: Route) -> Plan:
    """Return a copy of a plan with one route replaced."""
    new_routes = dict(plan.routes)
    new_routes[(robot, slot)] = new_route
    return replace(plan, routes=new_routes)


def test_valid_base_and_energy_demo_plans_pass() -> None:
    base_inst = base_default()
    base_plan = plan_base(base_inst)
    assert validate_plan(base_inst, base_plan) == []

    default_energy = energy_default()
    for step_id in ("energy-1", "energy-2", "energy-5", "energy-6b"):
        step = next(s for s in ENERGY_STEPS if s.id == step_id)
        inst = step.apply(default_energy)
        plan = plan_energy(inst)
        assert plan.status == "solved"
        assert validate_plan(inst, plan) == []


def test_validator_catches_wrong_battery_end(energy_instance: Instance) -> None:
    plan = plan_energy(energy_instance)
    assert validate_plan(energy_instance, plan) == []

    target = next(r for r in plan.timetable if r.activity == "charge")
    assert target.battery_end is not None
    corrupted = _replace_row(
        plan,
        target.robot,
        target.slot,
        replace(target, battery_end=target.battery_end + 1),
    )
    errors = validate_plan(energy_instance, corrupted)
    assert errors
    assert any("battery_end" in err or "battery_start" in err for err in errors)


def test_validator_catches_broken_battery_continuity(energy_instance: Instance) -> None:
    plan = plan_energy(energy_instance)
    slot1_r1 = next(r for r in plan.timetable if r.robot == "R1" and r.slot == 1)
    assert slot1_r1.battery_start is not None and slot1_r1.battery_end is not None
    corrupted = _replace_row(
        plan,
        "R1",
        1,
        replace(
            slot1_r1,
            battery_start=slot1_r1.battery_start - 1,
            battery_end=slot1_r1.battery_end - 1,
        ),
    )
    errors = validate_plan(energy_instance, corrupted)
    assert errors
    assert any("battery_start" in err for err in errors)


def test_validator_catches_route_through_shelf(energy_instance: Instance) -> None:
    plan = plan_energy(energy_instance)
    charge_row = next(r for r in plan.timetable if r.activity == "charge")
    orig_route = plan.routes[(charge_row.robot, charge_row.slot)]
    assert energy_instance.grid[2][3] == "#"
    bad_cells = tuple((2, 3) if c == (2, 4) else c for c in orig_route.cells)
    corrupted = _replace_route(
        plan,
        charge_row.robot,
        charge_row.slot,
        replace(orig_route, cells=bad_cells),
    )
    errors = validate_plan(energy_instance, corrupted)
    assert errors
    assert any("or a shelf" in err for err in errors)


def test_validator_catches_two_robots_on_one_station_same_slot(energy_instance: Instance) -> None:
    plan = plan_energy(energy_instance)
    charge_row = next(r for r in plan.timetable if r.activity == "charge")
    other_robot = next(r.id for r in energy_instance.robots if r.id != charge_row.robot)
    other_row = next(r for r in plan.timetable if r.robot == other_robot and r.slot == 2)

    k_route = plan.routes[(charge_row.robot, charge_row.slot)]
    assert other_row.battery_start is not None
    fake_charge_row = TimetableRow(
        slot=2,
        robot=other_robot,
        activity="charge",
        task_id=None,
        mode="none",
        station=charge_row.station,
        start=other_row.start,
        end=other_row.start + 12,
        charge_minutes=8,
        battery_start=other_row.battery_start,
        battery_end=min(26, other_row.battery_start - 2 + 8) - 2,
    )
    corrupted = _replace_row(plan, other_robot, 2, fake_charge_row)
    corrupted = _replace_route(corrupted, other_robot, 2, k_route)
    errors = validate_plan(energy_instance, corrupted)
    assert errors
    assert any("Station 'K'" in err and "slot 2" in err for err in errors)


def test_validator_catches_missing_task(energy_instance: Instance) -> None:
    plan = plan_energy(energy_instance)
    c_row = next(r for r in plan.timetable if r.task_id == "C")
    idle_replacement = TimetableRow(
        slot=c_row.slot,
        robot=c_row.robot,
        activity="idle",
        task_id=None,
        mode="none",
        station=None,
        start=c_row.start,
        end=c_row.start,
        charge_minutes=0,
        battery_start=c_row.battery_start,
        battery_end=c_row.battery_start,
    )
    corrupted = _replace_row(plan, c_row.robot, c_row.slot, idle_replacement)
    corrupted = _replace_route(corrupted, c_row.robot, c_row.slot, Route(cells=(), charge_at=None))
    errors = validate_plan(energy_instance, corrupted)
    assert errors
    assert any("Task 'C'" in err and "missing" in err for err in errors)


def test_validator_catches_precedence_violation() -> None:
    inst = from_dict(
        {
            "name": "prec_check",
            "grid": ["...."],
            "depot": [0, 0],
            "slots": [10, 10],
            "robots": [{"id": "R1", "available": [1, 2], "B_max": 20, "b0": 20}],
            "tasks": [
                {"id": "T1", "pickup": [0, 1], "eligible": ["R1"], "window": [1, 2], "after": []},
                {
                    "id": "T2",
                    "pickup": [0, 2],
                    "eligible": ["R1"],
                    "window": [1, 2],
                    "after": ["T1"],
                },
            ],
            "energy": {"enabled": True, "rho": 1, "mu": 0, "refill": False, "stations": []},
        }
    )
    plan = plan_energy(inst)
    assert validate_plan(inst, plan) == []

    r_slot1 = next(r for r in plan.timetable if r.slot == 1)
    r_slot2 = next(r for r in plan.timetable if r.slot == 2)
    assert r_slot1.task_id == "T1" and r_slot2.task_id == "T2"
    route_t1 = plan.routes[("R1", 1)]
    route_t2 = plan.routes[("R1", 2)]

    swapped_row1 = TimetableRow(
        slot=1,
        robot="R1",
        activity="task",
        task_id="T2",
        mode="direct",
        station=None,
        start=0,
        end=4,
        charge_minutes=0,
        battery_start=20,
        battery_end=16,
    )
    swapped_row2 = TimetableRow(
        slot=2,
        robot="R1",
        activity="task",
        task_id="T1",
        mode="direct",
        station=None,
        start=10,
        end=12,
        charge_minutes=0,
        battery_start=16,
        battery_end=14,
    )
    corrupted = replace(
        plan,
        timetable=(swapped_row1, swapped_row2),
        routes={("R1", 1): route_t2, ("R1", 2): route_t1},
    )
    errors = validate_plan(inst, corrupted)
    assert errors
    assert any("Precedence broken" in err for err in errors)


def test_validator_catches_charging_at_non_station_cell(energy_instance: Instance) -> None:
    plan = plan_energy(energy_instance)
    charge_row = next(r for r in plan.timetable if r.activity == "charge")
    orig_route = plan.routes[(charge_row.robot, charge_row.slot)]
    assert orig_route.charge_at is not None
    bad_charge_at = orig_route.charge_at - 1
    assert orig_route.cells[bad_charge_at] != (1, 4)
    corrupted = _replace_route(
        plan,
        charge_row.robot,
        charge_row.slot,
        replace(orig_route, charge_at=bad_charge_at),
    )
    errors = validate_plan(energy_instance, corrupted)
    assert errors
    assert any("is not the cell of station" in err for err in errors)


def test_validator_catches_battery_below_mu_and_base_corruptions(
    base_instance: Instance,
    energy_instance: Instance,
) -> None:
    plan_e = plan_energy(energy_instance)
    tighter_mu = with_charge_params(energy_instance, mu=11)
    errors_mu = validate_plan(tighter_mu, plan_e)
    assert errors_mu
    assert any("the battery drops" in err or "< μ=" in err for err in errors_mu)

    plan_b = plan_base(base_instance)
    assert validate_plan(base_instance, plan_b) == []
    first_row = plan_b.timetable[0]
    bad_base = _replace_row(
        plan_b,
        first_row.robot,
        first_row.slot,
        replace(first_row, battery_start=10, battery_end=10, charge_minutes=1),
    )
    errors_base = validate_plan(base_instance, bad_base)
    assert errors_base
    assert any("a Standard plan" in err for err in errors_base)


def test_validator_catches_pre_post_pickup_order_and_inactive_station(
    energy_instance: Instance,
    v1_regression_instance: Instance,
) -> None:
    plan = plan_energy(v1_regression_instance)
    assert validate_plan(v1_regression_instance, plan) == []

    t_row = next(r for r in plan.timetable if r.task_id == "t")
    assert t_row.mode in {"pre", "post"}

    ring_inst = from_dict(
        {
            "name": "ring_pre_post",
            "grid": ["...", ".#.", "..."],
            "depot": [0, 0],
            "slots": [12],
            "robots": [{"id": "R1", "available": [1], "B_max": 20, "b0": 10}],
            "tasks": [
                {"id": "T1", "pickup": [0, 2], "eligible": ["R1"], "window": [1, 1], "after": []}
            ],
            "energy": {
                "enabled": True,
                "rho": 2,
                "mu": 0,
                "refill": False,
                "stations": [{"id": "K1", "cell": [2, 0], "active": True}],
            },
        }
    )
    ring_cells = (
        (0, 0),
        (0, 1),
        (0, 2),
        (1, 2),
        (2, 2),
        (2, 1),
        (2, 0),
        (1, 0),
        (0, 0),
    )
    valid_ring_plan = Plan(
        status="solved",
        timetable=(
            TimetableRow(
                slot=1,
                robot="R1",
                activity="task",
                task_id="T1",
                mode="post",
                station="K1",
                start=0,
                end=10,
                charge_minutes=2,
                battery_start=10,
                battery_end=6,
            ),
        ),
        routes={("R1", 1): Route(cells=ring_cells, charge_at=6)},
        legs={},
        diagnosis=None,
        stats={},
    )
    assert validate_plan(ring_inst, valid_ring_plan) == []

    wrong_mode = _replace_row(
        valid_ring_plan,
        "R1",
        1,
        replace(valid_ring_plan.timetable[0], mode="pre"),
    )
    errors_mode = validate_plan(ring_inst, wrong_mode)
    assert errors_mode
    assert any("'pre' of task" in err for err in errors_mode)

    plan_e = plan_energy(energy_instance)
    charge_row = next(r for r in plan_e.timetable if r.activity == "charge")
    inactive_station_plan = _replace_row(
        plan_e,
        charge_row.robot,
        charge_row.slot,
        replace(charge_row, station="L"),
    )
    errors_inactive = validate_plan(energy_instance, inactive_station_plan)
    assert errors_inactive
    assert any("is off" in err or "is not the active station" in err for err in errors_inactive)
