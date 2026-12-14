"""Acceptance test M1 – theo đề: nhiều bản đồ, start = goal, đích không tới được,
địa hình có trọng số, UCS và A* cho cùng chi phí tối ưu."""
import random

import pytest

from warehouse.grid import Grid
from warehouse.search import ALGORITHMS, dijkstra_to, path_cost, search

ALGOS = list(ALGORITHMS)


def valid_path(grid, path, start, goal):
    assert path[0] == start and path[-1] == goal
    for a, b in zip(path, path[1:]):
        assert abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1, "chỉ đi 4 hướng, mỗi bước 1 ô"
        assert grid.passable(b)


@pytest.mark.parametrize("algo", ALGOS)
def test_start_equals_goal(algo):
    g = Grid(["...", "...", "..."])
    r = search(g, (1, 1), (1, 1), algo)
    assert r.found and r.path == [(1, 1)] and r.cost == 0 and r.steps == 0


@pytest.mark.parametrize("algo", ALGOS)
def test_unreachable(algo):
    g = Grid(["..#..", "..#..", "..#.."])
    r = search(g, (0, 0), (4, 0), algo)
    assert not r.found and r.path == []


@pytest.mark.parametrize("algo", ALGOS)
def test_goal_is_obstacle(algo):
    g = Grid(["...", ".#.", "..."])
    assert not search(g, (0, 0), (1, 1), algo).found


@pytest.mark.parametrize("algo", ALGOS)
def test_paths_are_valid(algo):
    g = Grid([".....", ".##s.", "...s.", ".#...", "....."])
    r = search(g, (0, 0), (4, 4), algo)
    assert r.found
    valid_path(g, r.path, (0, 0), (4, 4))
    assert r.cost == path_cost(g, r.path)
    assert r.expanded > 0


def test_weighted_terrain_ucs_avoids_slow_cells():
    # đi thẳng qua 3 ô chậm tốn 15; đi vòng tốn 7
    g = Grid([".sss.", ".....", "....."])
    ucs = search(g, (0, 0), (4, 0), "ucs")
    bfs = search(g, (0, 0), (4, 0), "bfs")
    assert ucs.cost == 6  # vòng xuống hàng 1: 1 + 4 + 1
    assert bfs.steps <= ucs.steps
    assert bfs.cost >= ucs.cost


def test_ucs_equals_astar_on_many_maps():
    rng = random.Random(0)
    for seed in range(40):
        n = rng.choice([8, 12, 20])
        rows = ["".join(rng.choices(".s#", weights=[70, 12, 18])[0] for _ in range(n)) for _ in range(n)]
        rows[0] = "." + rows[0][1:]
        rows[-1] = rows[-1][:-1] + "."
        g = Grid(rows)
        u = search(g, (0, 0), (n - 1, n - 1), "ucs")
        a = search(g, (0, 0), (n - 1, n - 1), "astar")
        assert u.found == a.found
        if u.found:
            assert u.cost == a.cost, f"seed {seed}"
            assert a.expanded <= u.expanded


def test_dijkstra_to_matches_ucs():
    g = Grid([".....", ".##s.", "...s.", ".#...", "....C"])
    d = dijkstra_to(g, [(4, 4)])
    for c in g.all_passable():
        r = search(g, c, (4, 4), "ucs")
        assert d[c] == r.cost
