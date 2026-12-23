"""Tests for energy maps."""

from __future__ import annotations

from warehouse.energy import (
    energy_map_matrix,
    energy_to_goal,
    energy_to_stations,
    reverse_dijkstra,
)
from warehouse.grid import Grid
from warehouse.models import Cell, Instance
from warehouse.search import search

TERRAIN = {"#": "shelf", ".": "normal", "~": "slow"}
COST = {"normal": 1, "slow": 5}


def _all_cells(grid: Grid) -> list[Cell]:
    """List every cell of a grid."""
    return [(r, c) for r in range(grid.height) for c in range(grid.width)]


def test_energy_to_goal_matches_ucs_for_every_passable_cell(
    energy_instance: Instance,
    demo_grid: Grid,
) -> None:
    goal_a = energy_instance.task("A").pickup
    emap = energy_to_goal(demo_grid, goal_a)

    for cell in _all_cells(demo_grid):
        if demo_grid.passable(cell):
            ucs_res = search(demo_grid, cell, goal_a, "ucs")
            assert ucs_res.found
            assert cell in emap
            assert emap[cell] == ucs_res.cost
        else:
            assert cell not in emap

    assert emap[goal_a] == 0
    assert emap[energy_instance.depot] == 8


def test_energy_to_stations_matches_min_ucs_and_reference_values(
    energy_instance: Instance,
    demo_grid: Grid,
) -> None:
    depot = energy_instance.depot
    cell_k = energy_instance.point_cell("K")
    cell_l = energy_instance.point_cell("L")

    emap_kl = energy_to_stations(demo_grid, [cell_k, cell_l])
    for cell in _all_cells(demo_grid):
        if demo_grid.passable(cell):
            cost_k = search(demo_grid, cell, cell_k, "ucs").cost
            cost_l = search(demo_grid, cell, cell_l, "ucs").cost
            assert cost_k is not None and cost_l is not None
            assert emap_kl[cell] == min(cost_k, cost_l)
        else:
            assert cell not in emap_kl

    assert emap_kl[depot] == 2
    assert emap_kl[cell_k] == 0
    assert emap_kl[cell_l] == 0

    emap_k = energy_to_stations(demo_grid, [cell_k])
    assert emap_k[depot] == 2
    assert emap_k[cell_k] == 0
    assert emap_k[cell_l] == 4


def test_energy_to_stations_empty_returns_empty_dict_and_all_none_matrix(
    demo_grid: Grid,
) -> None:
    assert energy_to_stations(demo_grid, []) == {}

    matrix = energy_map_matrix(demo_grid, [])
    assert len(matrix) == demo_grid.height
    assert all(len(row) == demo_grid.width for row in matrix)
    assert all(val is None for row in matrix for val in row)


def test_energy_map_matrix_shape_shelves_and_values(
    energy_instance: Instance,
    demo_grid: Grid,
) -> None:
    targets = [energy_instance.point_cell("K"), energy_instance.point_cell("L")]
    expected = energy_to_stations(demo_grid, targets)
    matrix = energy_map_matrix(demo_grid, targets)

    assert len(matrix) == demo_grid.height
    assert all(len(row) == demo_grid.width for row in matrix)

    for r in range(demo_grid.height):
        for c in range(demo_grid.width):
            cell = (r, c)
            if not demo_grid.passable(cell):
                assert matrix[r][c] is None
            else:
                assert matrix[r][c] == expected[cell]


def test_walled_off_region_absent_from_maps_and_none_in_matrix() -> None:
    grid = Grid(("..#..", "..#..", "..#.."), TERRAIN, COST)
    target = (0, 0)

    emap_goal = energy_to_goal(grid, target)
    emap_st = energy_to_stations(grid, [target])
    matrix = energy_map_matrix(grid, [target])

    assert emap_goal == emap_st
    for r in range(3):
        for c in range(2):
            assert emap_goal[(r, c)] == r + c
            assert matrix[r][c] == r + c
        for c in range(2, 5):
            assert (r, c) not in emap_goal
            assert matrix[r][c] is None


def test_weighted_entering_cost_and_special_targets() -> None:
    grid = Grid((".~.",), TERRAIN, COST)

    to_right = energy_to_goal(grid, (0, 2))
    assert to_right == {(0, 2): 0, (0, 1): 1, (0, 0): 6}

    to_slow = energy_to_goal(grid, (0, 1))
    assert to_slow == {(0, 1): 0, (0, 0): 5, (0, 2): 5}

    grid_with_shelf = Grid((".#.",), TERRAIN, COST)
    targets = [(0, 0), (0, 0), (0, 1), (-1, 0), (0, 99)]
    snapshot = list(targets)
    res = reverse_dijkstra(grid_with_shelf, targets)
    assert targets == snapshot
    assert res == {(0, 0): 0}
    assert energy_to_goal(grid_with_shelf, (0, 1)) == {}
