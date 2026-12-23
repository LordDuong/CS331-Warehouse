"""Tests for the five search algorithms."""

from __future__ import annotations

import random

import pytest

from warehouse.grid import Grid
from warehouse.instance_io import DEFAULT_COST, DEFAULT_TERRAIN
from warehouse.models import Cell, Instance, SearchResult
from warehouse.search import ALGORITHMS, heuristic, manhattan, path_cost, search

ALL_ALGOS: tuple[str, ...] = ("bfs", "dfs", "ucs", "greedy", "astar")


def _assert_valid_path(grid: Grid, start: Cell, goal: Cell, res: SearchResult) -> None:
    """Check that a found path is valid."""
    assert res.found is True
    assert len(res.path) >= 1
    assert res.path[0] == start
    assert res.path[-1] == goal
    assert res.moves == len(res.path) - 1
    assert res.cost == path_cost(grid, res.path)
    assert res.expanded >= 1
    assert res.time_ms >= 0.0

    for cell in res.path:
        assert grid.passable(cell)

    for prev_cell, cur_cell in zip(res.path, res.path[1:], strict=False):
        assert manhattan(prev_cell, cur_cell) == 1


def _make_random_grid(
    rng: random.Random,
    size: int,
    shelf_density: float,
    slow_ratio: float,
) -> tuple[Grid, Cell, Cell]:
    """Return a random grid with a start and a goal."""
    cells: list[list[str]] = []
    passable: list[Cell] = []
    for r in range(size):
        row_chars: list[str] = []
        for c in range(size):
            u = rng.random()
            if u < shelf_density:
                row_chars.append("#")
            elif u < shelf_density + (1.0 - shelf_density) * slow_ratio:
                row_chars.append("~")
                passable.append((r, c))
            else:
                row_chars.append(".")
                passable.append((r, c))
        cells.append(row_chars)

    if len(passable) < 2:
        cells[0][0] = "."
        cells[size - 1][size - 1] = "."
        passable = [(0, 0), (size - 1, size - 1)]

    start = rng.choice(passable)
    goal = rng.choice(passable)
    rows = ["".join(r) for r in cells]
    return Grid(rows, DEFAULT_TERRAIN, DEFAULT_COST), start, goal


@pytest.mark.parametrize("algo", ALL_ALGOS)
def test_start_equals_goal_expands_once(demo_grid: Grid, algo: str) -> None:
    start = (3, 4)
    res = search(demo_grid, start, start, algo)

    assert res.algo == algo
    assert res.found is True
    assert res.path == (start,)
    assert res.moves == 0
    assert res.cost == 0
    assert res.expanded == 1
    assert res.time_ms >= 0.0


@pytest.mark.parametrize("algo", ALL_ALGOS)
def test_unreachable_goal_walled_in(algo: str) -> None:
    grid = Grid(
        [
            ".....",
            "..###",
            "..#.#",
            "..###",
            ".....",
        ],
        DEFAULT_TERRAIN,
        DEFAULT_COST,
    )
    res = search(grid, (0, 0), (2, 3), algo)

    assert res.algo == algo
    assert res.found is False
    assert res.path == ()
    assert res.moves is None
    assert res.cost is None
    assert res.expanded > 0


@pytest.mark.parametrize("algo", ALL_ALGOS)
@pytest.mark.parametrize(
    ("start", "goal"),
    [
        ((3, 4), (0, 0)),
        ((0, 0), (3, 4)),
        ((3, 4), (-1, 4)),
        ((8, 0), (3, 4)),
    ],
)
def test_impassable_or_out_of_bounds_endpoints_expand_zero(
    demo_grid: Grid,
    algo: str,
    start: Cell,
    goal: Cell,
) -> None:
    res = search(demo_grid, start, goal, algo)

    assert res.found is False
    assert res.path == ()
    assert res.moves is None
    assert res.cost is None
    assert res.expanded == 0


@pytest.mark.parametrize("algo", ALL_ALGOS)
def test_corridor_expands_all_four_cells(algo: str) -> None:
    grid = Grid(["...."], DEFAULT_TERRAIN, DEFAULT_COST)
    res = search(grid, (0, 0), (0, 3), algo)

    _assert_valid_path(grid, (0, 0), (0, 3), res)
    assert res.path == ((0, 0), (0, 1), (0, 2), (0, 3))
    assert res.moves == 3
    assert res.cost == 3
    assert res.expanded == 4


def test_weighted_terrain_bfs_vs_ucs_astar() -> None:
    grid = Grid([".~~~.", ".....", "....."], DEFAULT_TERRAIN, DEFAULT_COST)
    start, goal = (0, 0), (0, 4)

    res_bfs = search(grid, start, goal, "bfs")
    res_ucs = search(grid, start, goal, "ucs")
    res_astar = search(grid, start, goal, "astar")
    res_dfs = search(grid, start, goal, "dfs")
    res_greedy = search(grid, start, goal, "greedy")

    for r in (res_bfs, res_ucs, res_astar, res_dfs, res_greedy):
        _assert_valid_path(grid, start, goal, r)

    assert res_bfs.moves == 4
    assert res_bfs.cost == 16
    assert res_ucs.cost == 6
    assert res_ucs.moves == 6
    assert res_astar.cost == 6
    assert res_astar.moves == 6
    assert res_astar.expanded <= res_ucs.expanded


def test_ucs_and_astar_same_cost_on_random_maps() -> None:
    sizes = (8, 12, 20)
    found_count = 0

    for seed in range(60):
        rng = random.Random(1000 + seed)
        size = sizes[seed % len(sizes)]
        shelf_density = rng.uniform(0.1, 0.3)
        slow_ratio = rng.uniform(0.1, 0.2)
        grid, start, goal = _make_random_grid(rng, size, shelf_density, slow_ratio)

        results = {algo: search(grid, start, goal, algo) for algo in ALL_ALGOS}

        found_flags = {r.found for r in results.values()}
        assert len(found_flags) == 1, f"seed={seed}"

        res_ucs = results["ucs"]
        res_astar = results["astar"]
        assert res_astar.expanded <= res_ucs.expanded, (
            f"Seed {seed}: A* expanded ({res_astar.expanded}) > UCS ({res_ucs.expanded})"
        )

        if res_ucs.found:
            found_count += 1
            for r in results.values():
                _assert_valid_path(grid, start, goal, r)
            assert res_ucs.cost == res_astar.cost
            assert results["bfs"].moves is not None
            for r in results.values():
                assert r.moves is not None
                assert r.cost is not None
                assert results["bfs"].moves <= r.moves
                assert res_ucs.cost <= r.cost
        else:
            for r in results.values():
                assert r.path == ()
                assert r.moves is None
                assert r.cost is None

    assert found_count >= 30


def test_demo_map_depot_to_task_a(energy_instance: Instance, demo_grid: Grid) -> None:
    start = energy_instance.depot
    goal = energy_instance.task("A").pickup
    assert start == (3, 4)
    assert goal == (7, 4)

    res_bfs = search(demo_grid, start, goal, "bfs")
    res_ucs = search(demo_grid, start, goal, "ucs")
    res_astar = search(demo_grid, start, goal, "astar")
    res_dfs = search(demo_grid, start, goal, "dfs")
    res_greedy = search(demo_grid, start, goal, "greedy")

    for r in (res_bfs, res_ucs, res_astar, res_dfs, res_greedy):
        _assert_valid_path(demo_grid, start, goal, r)

    assert res_bfs.moves == 4
    assert res_bfs.cost == 12
    assert res_bfs.path == ((3, 4), (4, 4), (5, 4), (6, 4), (7, 4))

    assert res_ucs.moves == 8
    assert res_ucs.cost == 8
    assert res_astar.moves == 8
    assert res_astar.cost == 8
    assert res_astar.expanded <= res_ucs.expanded


def test_figure2_map_depot_to_task_a(figure2_instance: Instance) -> None:
    grid = Grid.from_instance(figure2_instance)
    start = figure2_instance.depot
    goal = figure2_instance.task("A").pickup
    assert start == (0, 0)
    assert goal == (0, 4)

    res_bfs = search(grid, start, goal, "bfs")
    res_ucs = search(grid, start, goal, "ucs")
    res_astar = search(grid, start, goal, "astar")
    res_dfs = search(grid, start, goal, "dfs")
    res_greedy = search(grid, start, goal, "greedy")

    for r in (res_bfs, res_ucs, res_astar, res_dfs, res_greedy):
        _assert_valid_path(grid, start, goal, r)

    assert res_bfs.moves == 4
    assert res_bfs.cost == 12
    assert res_ucs.moves == 8
    assert res_ucs.cost == 8
    assert res_astar.moves == 8
    assert res_astar.cost == 8


@pytest.mark.parametrize("algo", ALL_ALGOS)
def test_determinism_repeated_runs(energy_instance: Instance, demo_grid: Grid, algo: str) -> None:
    start = energy_instance.depot
    goal = energy_instance.task("D").pickup

    r1 = search(demo_grid, start, goal, algo)
    r2 = search(demo_grid, start, goal, algo)

    assert r1.found == r2.found
    assert r1.path == r2.path
    assert r1.moves == r2.moves
    assert r1.cost == r2.cost
    assert r1.expanded == r2.expanded


def test_unknown_algorithm_raises_value_error(demo_grid: Grid) -> None:
    assert tuple(ALGORITHMS) == ALL_ALGOS
    with pytest.raises(ValueError, match="bfs"):
        search(demo_grid, (3, 4), (7, 4), "foo")


def test_heuristic_and_path_cost_helpers(demo_grid: Grid) -> None:
    assert manhattan((3, 4), (7, 4)) == 4
    assert heuristic(demo_grid, (3, 4), (7, 4)) == 4 * demo_grid.min_tau
    assert path_cost(demo_grid, ()) == 0
    assert path_cost(demo_grid, ((3, 4),)) == 0
    assert path_cost(demo_grid, ((3, 4), (4, 4), (5, 4))) == 6
