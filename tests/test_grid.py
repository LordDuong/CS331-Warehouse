"""Tests for the grid."""

from __future__ import annotations

import pytest

from warehouse.grid import NEIGHBOR_ORDER, Grid
from warehouse.instance_io import DEFAULT_COST, DEFAULT_TERRAIN


def test_demo_grid_kinds_passable_and_costs(demo_grid: Grid) -> None:
    assert demo_grid.height == 8
    assert demo_grid.width == 9
    assert demo_grid.min_tau == 1

    assert demo_grid.kind((0, 0)) == "shelf"
    assert demo_grid.passable((0, 0)) is False
    with pytest.raises(ValueError, match="shelf"):
        demo_grid.tau((0, 0))
    with pytest.raises(ValueError, match="shelf"):
        demo_grid.energy((0, 0))

    for cell in ((3, 4), (7, 4), (1, 4), (3, 2)):
        assert demo_grid.kind(cell) == "normal"
        assert demo_grid.passable(cell) is True
        assert demo_grid.tau(cell) == 1
        assert demo_grid.energy(cell) == 1

    for slow_cell in ((5, 4), (6, 4)):
        assert demo_grid.kind(slow_cell) == "slow"
        assert demo_grid.passable(slow_cell) is True
        assert demo_grid.tau(slow_cell) == 5
        assert demo_grid.energy(slow_cell) == 5


@pytest.mark.parametrize("cell", [(-1, 0), (0, -1), (8, 0), (0, 9), (10, 10)])
def test_out_of_bounds_handling(demo_grid: Grid, cell: tuple[int, int]) -> None:
    assert demo_grid.in_bounds(cell) is False
    assert demo_grid.passable(cell) is False
    assert list(demo_grid.neighbors(cell)) == []

    with pytest.raises(ValueError, match="outside the"):
        demo_grid.kind(cell)
    with pytest.raises(ValueError, match="outside the"):
        demo_grid.tau(cell)
    with pytest.raises(ValueError, match="outside the"):
        demo_grid.energy(cell)


def test_neighbors_exact_order_on_open_3x3() -> None:
    assert NEIGHBOR_ORDER == ((-1, 0), (1, 0), (0, -1), (0, 1))
    grid = Grid(["...", "...", "..."], DEFAULT_TERRAIN, DEFAULT_COST)

    assert list(grid.neighbors((1, 1))) == [(0, 1), (2, 1), (1, 0), (1, 2)]
    assert list(grid.neighbors((0, 0))) == [(1, 0), (0, 1)]
    assert list(grid.neighbors((2, 2))) == [(1, 2), (2, 1)]


def test_neighbors_filters_shelves() -> None:
    grid = Grid([".#.", "...", "#.."], DEFAULT_TERRAIN, DEFAULT_COST)
    assert list(grid.neighbors((1, 1))) == [(2, 1), (1, 0), (1, 2)]


def test_min_tau_custom_cost_and_input_isolation() -> None:
    rows = ["...", ".~."]
    terrain = {"#": "shelf", ".": "normal", "~": "slow"}
    cost = {"normal": 2, "slow": 7, "shelf": 0}
    grid = Grid(rows, terrain, cost)

    assert grid.min_tau == 2
    assert grid.tau((0, 0)) == 2
    assert grid.energy((1, 1)) == 7

    rows[0] = "###"
    cost["normal"] = 99
    assert grid.passable((0, 0)) is True
    assert grid.tau((0, 0)) == 2


def test_invalid_grid_construction_raises() -> None:
    with pytest.raises(ValueError):
        Grid([], DEFAULT_TERRAIN, DEFAULT_COST)
    with pytest.raises(ValueError):
        Grid([""], DEFAULT_TERRAIN, DEFAULT_COST)
    with pytest.raises(ValueError):
        Grid(["...", ".."], DEFAULT_TERRAIN, DEFAULT_COST)
    with pytest.raises(ValueError):
        Grid(["..X"], DEFAULT_TERRAIN, DEFAULT_COST)
    with pytest.raises(ValueError):
        Grid(["..."], DEFAULT_TERRAIN, {"normal": 0, "slow": 5})
    with pytest.raises(ValueError):
        Grid(["..."], DEFAULT_TERRAIN, {})
