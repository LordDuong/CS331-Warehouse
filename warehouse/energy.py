"""Energy maps computed by Dijkstra on the reversed graph."""

from __future__ import annotations

import heapq
from collections.abc import Iterable
from itertools import count

from warehouse.grid import Grid
from warehouse.models import Cell


def reverse_dijkstra(grid: Grid, targets: Iterable[Cell]) -> dict[Cell, int]:
    """Return the least energy from every cell to the nearest target."""
    dist: dict[Cell, int] = {}
    heap: list[tuple[int, int, Cell]] = []
    tie = count()

    for target in targets:
        if grid.passable(target) and target not in dist:
            dist[target] = 0
            heap.append((0, next(tie), target))

    if not heap:
        return dist

    heapq.heapify(heap)
    done: set[Cell] = set()

    while heap:
        cur_d, _, v = heapq.heappop(heap)
        if v in done:
            continue
        done.add(v)
        ev = grid.energy(v)
        for u in grid.neighbors(v):
            if u in done:
                continue
            nd = cur_d + ev
            prev = dist.get(u)
            if prev is None or nd < prev:
                dist[u] = nd
                heapq.heappush(heap, (nd, next(tie), u))

    return dist


def energy_to_goal(grid: Grid, goal: Cell) -> dict[Cell, int]:
    """Return the least energy from every cell to the goal."""
    return reverse_dijkstra(grid, (goal,))


def energy_to_stations(grid: Grid, cells: Iterable[Cell]) -> dict[Cell, int]:
    """Return the least energy from every cell to the nearest station."""
    return reverse_dijkstra(grid, cells)


def energy_map_matrix(grid: Grid, cells: Iterable[Cell]) -> list[list[int | None]]:
    """Return the energy to the nearest station as a matrix."""
    dist = energy_to_stations(grid, cells)
    return [[dist.get((r, c)) for c in range(grid.width)] for r in range(grid.height)]
