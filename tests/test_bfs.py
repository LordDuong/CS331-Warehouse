"""Tests for BFS on both problems."""

from __future__ import annotations

import random
from collections import deque
from dataclasses import replace

from tests.schedule_validator import validate_plan
from ui.leg_quality import leg_quality
from warehouse import generator
from warehouse.demo import ENERGY_STEPS, base_default, energy_default
from warehouse.grid import Grid
from warehouse.models import Cell, Instance
from warehouse.planner import plan_base, plan_energy, with_battery, with_station_active
from warehouse.scheduling import round_trip
from warehouse.search import bfs, build_leg_table
from warehouse.search_energy import energy_search


def _brute_force_min_moves(grid: Grid, start: Cell, goal: Cell) -> int | None:
    """Compute the fewest moves without using ``search.py``."""
    if start == goal:
        return 0
    dist: dict[Cell, int] = {start: 0}
    queue: deque[Cell] = deque([start])
    while queue:
        r, c = queue.popleft()
        d = dist[(r, c)]
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if not grid.in_bounds((nr, nc)) or not grid.passable((nr, nc)):
                continue
            if (nr, nc) not in dist:
                if (nr, nc) == goal:
                    return d + 1
                dist[(nr, nc)] = d + 1
                queue.append((nr, nc))
    return None


def _relaxed_energy_demo(slot_len: int, battery_cap: int) -> Instance:
    """Return the Extended demo with long slots and a large battery."""
    inst = energy_default()
    inst = replace(inst, slots=tuple(slot_len for _ in inst.slots))
    return with_battery(inst, B_max=battery_cap, b0=battery_cap)


def test_bfs_base_search_fewest_moves_demo_round_trips_and_trace() -> None:
    for seed in range(20):
        rng = random.Random(1000 + seed)
        rows, start, goal = generator.search_case(seed, size=10, density=0.2, weighted=True)
        grid = Grid(rows, {"#": "shelf", ".": "normal", "~": "slow"}, {"normal": 1, "slow": 5})
        expected_moves = _brute_force_min_moves(grid, start, goal)
        res = bfs(grid, start, goal)
        if expected_moves is None:
            assert not res.found
            assert res.moves is None
        else:
            assert res.found
            assert res.moves == expected_moves
        events: list[tuple[str, Cell]] = []
        traced = bfs(
            grid,
            start,
            goal,
            trace=lambda kind, cell, buf=events: buf.append((kind, cell)),
        )
        assert traced.found == res.found
        assert traced.path == res.path
        assert traced.moves == res.moves
        assert traced.cost == res.cost
        assert traced.expanded == res.expanded
        assert sum(1 for k, _ in events if k == "expand") == res.expanded
        _ = rng

    demo = base_default()
    legs = build_leg_table(demo, "bfs")
    assert {t.id: round_trip(legs, t.id) for t in demo.tasks} == {
        "A": 24,
        "B": 12,
        "C": 8,
        "D": 24,
    }


def test_bfs_base_plan_infeasible_a_d() -> None:
    plan = plan_base(base_default(), algo="bfs", method="bt_mrv_fc")
    assert plan.status == "infeasible"
    assert plan.diagnosis is not None
    assert plan.diagnosis.code == "task_domain_empty"
    assert plan.diagnosis.tasks == ("A", "D")


def test_bfs_energy_steps_relaxed_table_and_r9() -> None:
    default_energy = energy_default()
    for step in ENERGY_STEPS:
        inst = step.apply(default_energy)
        plan = plan_energy(inst, algo="bfs", method="bt_mrv_fc")
        assert plan.status == "infeasible"
        assert plan.diagnosis is not None
        assert plan.diagnosis.step == 1
        assert plan.diagnosis.code == "task_time_or_base"
        assert plan.diagnosis.tasks == ("A", "D")

    for slot_len, b_cap, expected_charge in (
        (24, 26, None),
        (24, 40, 0),
        (36, 26, None),
        (36, 40, 0),
    ):
        inst = _relaxed_energy_demo(slot_len, b_cap)
        plan = plan_energy(inst, algo="bfs", method="bt_mrv_fc")
        assert plan.status == "solved"
        assert validate_plan(inst, plan) == []
        if expected_charge is not None:
            assert sum(r.charge_minutes for r in plan.timetable) == expected_charge

    unlimited = with_battery(default_energy, B_max=10_000, b0=10_000)
    assert unlimited.energy is not None
    for st in unlimited.energy.stations:
        unlimited = with_station_active(unlimited, st.id, False)
    assert plan_energy(unlimited, algo="bfs").status == plan_base(unlimited, algo="bfs").status

    relaxed_unlim = _relaxed_energy_demo(24, 10_000)
    assert relaxed_unlim.energy is not None
    for st in relaxed_unlim.energy.stations:
        relaxed_unlim = with_station_active(relaxed_unlim, st.id, False)
    assert (
        plan_energy(relaxed_unlim, algo="bfs").status == plan_base(relaxed_unlim, algo="bfs").status
    )


def test_bfs_energy_plans_pass_validator_on_seeds_0_19() -> None:
    for seed in range(20):
        inst = generator.energy_instance(seed, n_stations=1 + seed % 2)
        plan = plan_energy(inst, algo="bfs", method="bt_mrv_fc", time_limit_s=5.0)
        if plan.status == "solved":
            assert validate_plan(inst, plan) == []


def test_bfs_energy_search_1b_demo_table() -> None:
    inst = energy_default()
    start = inst.depot
    goal = inst.task("A").pickup

    r5 = energy_search(inst, start, 5, goal, "bfs", b_max=26)
    assert r5.outcome == "with_charge"
    assert r5.cost == 19
    assert r5.charge_minutes == 7

    r8 = energy_search(inst, start, 8, goal, "bfs", b_max=26)
    assert r8.outcome == "no_charge"
    assert r8.cost == 8

    r12 = energy_search(inst, start, 12, goal, "bfs", b_max=26)
    assert r12.outcome == "no_charge"
    assert r12.cost == 12
    assert r12.moves == 4

    r26 = energy_search(inst, start, 26, goal, "bfs", b_max=26)
    assert r26.outcome == "no_charge"
    assert r26.cost == 12


def test_bfs_leg_quality_on_demo() -> None:
    inst = energy_default()
    legs = build_leg_table(inst, "bfs")
    q = leg_quality(inst, legs, "bfs")
    assert q["algo"] == "bfs"
    assert q["optimal"] is False
    assert q["extra_minutes"] == 16
    assert q["n_triangle_violations"] == 0
    assert q["triangle_violations"] == []

    by_task = {rt["task"]: rt for rt in q["round_trips"]}
    assert by_task["A"] == {"task": "A", "algo_minutes": 24, "optimal_minutes": 16}
    assert by_task["D"] == {"task": "D", "algo_minutes": 24, "optimal_minutes": 16}
