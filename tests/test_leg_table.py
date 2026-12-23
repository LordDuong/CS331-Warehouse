"""Tests for the leg table."""

from __future__ import annotations

from dataclasses import replace

import pytest

from warehouse.grid import Grid
from warehouse.models import Instance, Leg
from warehouse.search import build_leg_table, leg_points, path_cost


def _with_grid_cell(instance: Instance, cell: tuple[int, int], ch: str) -> Instance:
    """Return a copy of an instance with one cell changed."""
    r, c = cell
    rows = list(instance.grid)
    rows[r] = rows[r][:c] + ch + rows[r][c + 1 :]
    return replace(instance, grid=tuple(rows))


def _round_trips(instance: Instance, algo: str = "astar") -> dict[str, int | None]:
    """Return each task's round-trip time."""
    legs = build_leg_table(instance, algo=algo)
    result: dict[str, int | None] = {}
    for task in instance.tasks:
        out_leg = legs["depot", task.id]
        back_leg = legs[task.id, "depot"]
        if out_leg.time is None or back_leg.time is None:
            result[task.id] = None
        else:
            result[task.id] = out_leg.time + back_leg.time
    return result


def test_energy_demo_leg_table_matches_architecture_reference(energy_instance: Instance) -> None:
    points = leg_points(energy_instance)
    assert list(points.keys()) == ["depot", "A", "B", "C", "D", "K", "L"]

    legs = build_leg_table(energy_instance)
    assert len(legs) == 49

    expected_rows = {
        "depot": {"depot": 0, "A": 8, "B": 6, "C": 4, "D": 8, "K": 2, "L": 2},
        "K": {"depot": 2, "A": 10, "B": 8, "C": 6, "D": 10, "K": 0, "L": 4},
        "L": {"depot": 2, "A": 10, "B": 8, "C": 6, "D": 10, "K": 4, "L": 0},
    }
    for src, row in expected_rows.items():
        for dst, expected_time in row.items():
            assert legs[src, dst].time == expected_time

    grid = Grid.from_instance(energy_instance)
    for (u, v), leg in legs.items():
        assert leg.found is True
        assert leg.time == legs[v, u].time
        assert leg.energy == leg.time
        assert leg.path[0] == energy_instance.point_cell(u)
        assert leg.path[-1] == energy_instance.point_cell(v)
        assert path_cost(grid, leg.path) == leg.time

    for point_id, cell in points.items():
        assert legs[point_id, point_id] == Leg(time=0, energy=0, path=(cell,))


def test_base_demo_leg_table_has_25_keys(base_instance: Instance) -> None:
    points = leg_points(base_instance)
    assert list(points.keys()) == ["depot", "A", "B", "C", "D"]

    legs = build_leg_table(base_instance)
    assert len(legs) == 25
    assert _round_trips(base_instance) == {"A": 16, "B": 12, "C": 8, "D": 16}


def test_round_trips_across_reference_instances(
    energy_instance: Instance,
    figure2_instance: Instance,
    legacy_instance: Instance,
) -> None:
    assert _round_trips(energy_instance) == {"A": 16, "B": 12, "C": 8, "D": 16}
    assert _round_trips(figure2_instance) == {"A": 16, "B": 12, "C": 8, "D": 16}
    assert _round_trips(legacy_instance) == {"A": 16, "B": 12, "C": 18, "D": 14}


def test_build_leg_table_honours_algorithm_choice(energy_instance: Instance) -> None:
    legs_bfs = build_leg_table(energy_instance, "bfs")
    assert legs_bfs["depot", "A"].time == 12
    assert legs_bfs["depot", "A"].energy == 12


def test_demo_with_shelf_at_6_6_changes_only_task_a(energy_instance: Instance) -> None:
    modified = _with_grid_cell(energy_instance, (6, 6), "#")
    legs = build_leg_table(modified)

    assert legs["depot", "A"].time == 10
    assert legs["A", "depot"].time == 10
    assert legs["depot", "B"].time == 6
    assert legs["depot", "C"].time == 4
    assert legs["depot", "D"].time == 8


def test_legacy_with_shelf_at_9_3_increases_task_c_round_trip(legacy_instance: Instance) -> None:
    modified = _with_grid_cell(legacy_instance, (9, 3), "#")
    assert _round_trips(modified)["C"] == 22


def test_walled_in_pickup_yields_unreachable_leg(base_instance: Instance) -> None:
    blocked = _with_grid_cell(_with_grid_cell(base_instance, (6, 8), "#"), (7, 7), "#")
    legs = build_leg_table(blocked)

    assert legs["depot", "D"] == Leg(time=None, energy=None, path=())
    assert legs["depot", "D"].found is False
    assert legs["D", "depot"] == Leg(time=None, energy=None, path=())
    assert legs["D", "depot"].found is False
    assert legs["D", "D"] == Leg(time=0, energy=0, path=((7, 8),))


def test_build_leg_table_computes_both_directions_without_assuming_symmetry(
    base_instance: Instance,
) -> None:
    asym_inst = replace(
        base_instance,
        grid=(".~.",),
        depot=(0, 0),
        tasks=(replace(base_instance.task("A"), pickup=(0, 1)),),
    )
    legs = build_leg_table(asym_inst)
    assert legs["depot", "A"].time == 5
    assert legs["depot", "A"].energy == 5
    assert legs["A", "depot"].time == 1
    assert legs["A", "depot"].energy == 1


def test_build_leg_table_unknown_algo_raises(base_instance: Instance) -> None:
    with pytest.raises(ValueError, match="astar"):
        build_leg_table(base_instance, algo="invalid")
