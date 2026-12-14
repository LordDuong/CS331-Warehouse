"""M1 – Tìm đường (Path Planning). Tự cài, không dùng thư viện search.

Năm thuật toán: BFS, DFS, UCS, Greedy Best-First, A*.
Heuristic (Greedy, A*): Manhattan × chi phí nhỏ nhất mỗi bước (= 1) → admissible,
nên A* luôn cho cùng chi phí tối ưu với UCS.

Mọi thuật toán trả về SearchResult với: tìm được không, đường đi, số bước,
tổng chi phí (phút), số node mở rộng, thời gian chạy (ms).
"""
from __future__ import annotations

import heapq
import time
from collections import deque
from dataclasses import dataclass, field
from itertools import count
from typing import Callable

from .grid import Cell, Grid

INF = float("inf")


@dataclass
class SearchResult:
    algorithm: str
    found: bool
    path: list[Cell] = field(default_factory=list)
    steps: int = 0
    cost: float = INF
    expanded: int = 0
    runtime_ms: float = 0.0

    def as_row(self) -> dict:
        return {
            "algorithm": self.algorithm,
            "found": self.found,
            "steps": self.steps if self.found else None,
            "cost": self.cost if self.found else None,
            "expanded": self.expanded,
            "runtime_ms": round(self.runtime_ms, 3),
        }


def manhattan(a: Cell, b: Cell) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def path_cost(grid: Grid, path: list[Cell]) -> int:
    """Tổng chi phí các ô đi vào (không tính ô xuất phát)."""
    return sum(grid.cost(c) for c in path[1:])


def _reconstruct(parent: dict[Cell, Cell | None], goal: Cell) -> list[Cell]:
    path = [goal]
    while parent[path[-1]] is not None:
        path.append(parent[path[-1]])
    path.reverse()
    return path


def _result(name, grid, parent, goal, expanded, t0, found) -> SearchResult:
    ms = (time.perf_counter() - t0) * 1000
    if not found:
        return SearchResult(name, False, expanded=expanded, runtime_ms=ms)
    path = _reconstruct(parent, goal)
    return SearchResult(name, True, path, len(path) - 1, path_cost(grid, path), expanded, ms)


def _check(name, grid, start, goal, t0):
    """Ca đặc biệt: ô không đi được hoặc start = goal."""
    if not grid.passable(start) or not grid.passable(goal):
        return SearchResult(name, False, runtime_ms=(time.perf_counter() - t0) * 1000)
    if start == goal:
        return SearchResult(name, True, [start], 0, 0, 0, (time.perf_counter() - t0) * 1000)
    return None


def bfs(grid: Grid, start: Cell, goal: Cell) -> SearchResult:
    t0 = time.perf_counter()
    if (r := _check("BFS", grid, start, goal, t0)) is not None:
        return r
    frontier = deque([start])
    parent: dict[Cell, Cell | None] = {start: None}
    expanded = 0
    while frontier:
        cur = frontier.popleft()
        expanded += 1
        if cur == goal:
            return _result("BFS", grid, parent, goal, expanded, t0, True)
        for n in grid.neighbors(cur):
            if n not in parent:
                parent[n] = cur
                frontier.append(n)
    return _result("BFS", grid, parent, goal, expanded, t0, False)


def dfs(grid: Grid, start: Cell, goal: Cell) -> SearchResult:
    t0 = time.perf_counter()
    if (r := _check("DFS", grid, start, goal, t0)) is not None:
        return r
    stack = [start]
    parent: dict[Cell, Cell | None] = {start: None}
    visited: set[Cell] = set()
    expanded = 0
    while stack:
        cur = stack.pop()
        if cur in visited:
            continue
        visited.add(cur)
        expanded += 1
        if cur == goal:
            return _result("DFS", grid, parent, goal, expanded, t0, True)
        # đẩy ngược để hàng xóm đầu tiên (phải) được duyệt trước
        for n in reversed(list(grid.neighbors(cur))):
            if n not in visited:
                parent[n] = cur
                stack.append(n)
    return _result("DFS", grid, parent, goal, expanded, t0, False)


def _best_first(name: str, grid: Grid, start: Cell, goal: Cell,
                priority: Callable[[float, Cell], float], use_cost: bool) -> SearchResult:
    """Khung chung cho UCS, Greedy, A* (hàng đợi ưu tiên)."""
    t0 = time.perf_counter()
    if (r := _check(name, grid, start, goal, t0)) is not None:
        return r
    tie = count()
    g: dict[Cell, float] = {start: 0}
    parent: dict[Cell, Cell | None] = {start: None}
    heap = [(priority(0, start), next(tie), start)]
    closed: set[Cell] = set()
    expanded = 0
    while heap:
        _, _, cur = heapq.heappop(heap)
        if cur in closed:
            continue
        closed.add(cur)
        expanded += 1
        if cur == goal:
            return _result(name, grid, parent, goal, expanded, t0, True)
        for n in grid.neighbors(cur):
            if n in closed:
                continue
            ng = g[cur] + grid.cost(n)
            if use_cost:
                if ng < g.get(n, INF):
                    g[n] = ng
                    parent[n] = cur
                    heapq.heappush(heap, (priority(ng, n), next(tie), n))
            elif n not in parent:  # Greedy: lần đầu thấy là giữ
                g[n] = ng
                parent[n] = cur
                heapq.heappush(heap, (priority(ng, n), next(tie), n))
    return _result(name, grid, parent, goal, expanded, t0, False)


def ucs(grid: Grid, start: Cell, goal: Cell) -> SearchResult:
    return _best_first("UCS", grid, start, goal, lambda g, n: g, True)


def greedy(grid: Grid, start: Cell, goal: Cell) -> SearchResult:
    h = lambda n: manhattan(n, goal) * grid.min_step_cost
    return _best_first("Greedy", grid, start, goal, lambda g, n: h(n), False)


def astar(grid: Grid, start: Cell, goal: Cell) -> SearchResult:
    h = lambda n: manhattan(n, goal) * grid.min_step_cost
    return _best_first("A*", grid, start, goal, lambda g, n: g + h(n), True)


ALGORITHMS: dict[str, Callable[[Grid, Cell, Cell], SearchResult]] = {
    "bfs": bfs, "dfs": dfs, "ucs": ucs, "greedy": greedy, "astar": astar,
}


def search(grid: Grid, start: Cell, goal: Cell, algorithm: str = "astar") -> SearchResult:
    key = algorithm.lower().replace("*", "star").replace("-", "").replace(" ", "")
    if key not in ALGORITHMS:
        raise ValueError(f"Thuật toán không hỗ trợ: {algorithm}. Chọn trong {list(ALGORITHMS)}")
    return ALGORITHMS[key](grid, start, goal)


def dijkstra_to(grid: Grid, targets: list[Cell]) -> dict[Cell, int]:
    """Chi phí nhỏ nhất từ MỌI ô tới ô đích gần nhất trong `targets`.

    Multi-source Dijkstra (UCS nhiều nguồn) chạy trên đồ thị NGƯỢC: vì chi phí
    tính theo ô đi vào, đi u → v tốn cost(v), nên d(u) = min_v cost(v) + d(v).
    Dùng cho energy map (M4) và heuristic chính xác của Space-Time A* (M6).
    """
    dist: dict[Cell, int] = {}
    heap: list[tuple[int, int, Cell]] = []
    tie = count()
    for t in targets:
        if grid.passable(t):
            dist[t] = 0
            heap.append((0, next(tie), t))
    heapq.heapify(heap)
    done: set[Cell] = set()
    while heap:
        d, _, v = heapq.heappop(heap)
        if v in done:
            continue
        done.add(v)
        cv = grid.cost(v)
        for u in grid.neighbors(v):
            nd = d + cv
            if nd < dist.get(u, 1 << 30):
                dist[u] = nd
                heapq.heappush(heap, (nd, next(tie), u))
    return dist
