"""Năm thuật toán tìm đường trên lưới và bảng chặng (đặc tả §6, §14.3–§14.4)."""

from __future__ import annotations

import heapq
import time
from collections import deque
from collections.abc import Callable, Mapping, Sequence
from itertools import count

from warehouse.grid import Grid
from warehouse.models import Cell, Instance, Leg, LegTable, SearchResult


def manhattan(a: Cell, b: Cell) -> int:
    """Tính khoảng cách Manhattan |r1 - r2| + |c1 - c2| giữa hai ô (đặc tả §6)."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def heuristic(grid: Grid, cell: Cell, goal: Cell) -> int:
    """Tính heuristic h(c) = Manhattan(c, goal) * grid.min_tau, admissible (đặc tả §6)."""
    return manhattan(cell, goal) * grid.min_tau


def path_cost(grid: Grid, path: Sequence[Cell]) -> int:
    """Tính tổng thời gian Σ τ(c) trên các ô đi vào path[1:]; ô xuất phát tốn 0 (đặc tả §4, §6)."""
    return sum(grid.tau(c) for c in path[1:])


def _reconstruct(parent: Mapping[Cell, Cell | None], goal: Cell) -> tuple[Cell, ...]:
    """Truy ngược đường đi từ ô đích về ô xuất phát qua bảng cha."""
    cells: list[Cell] = [goal]
    cur = parent[goal]
    while cur is not None:
        cells.append(cur)
        cur = parent[cur]
    cells.reverse()
    return tuple(cells)


def _found_result(
    algo: str,
    grid: Grid,
    parent: Mapping[Cell, Cell | None],
    goal: Cell,
    expanded: int,
    t0: float,
) -> SearchResult:
    """Đóng gói kết quả tìm thấy đường gồm path, moves, cost và runtime (đặc tả §14.4)."""
    path = _reconstruct(parent, goal)
    cost = path_cost(grid, path)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return SearchResult(
        algo=algo,
        found=True,
        path=path,
        moves=len(path) - 1,
        cost=cost,
        expanded=expanded,
        time_ms=elapsed_ms,
    )


def _not_found_result(algo: str, expanded: int, t0: float) -> SearchResult:
    """Đóng gói kết quả không tìm thấy đường theo quy ước C6 và §14.4."""
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return SearchResult(
        algo=algo,
        found=False,
        path=(),
        moves=None,
        cost=None,
        expanded=expanded,
        time_ms=elapsed_ms,
    )


def bfs(
    grid: Grid,
    start: Cell,
    goal: Cell,
    *,
    trace: Callable[[str, Cell], None] | None = None,
) -> SearchResult:
    """Tìm đường theo chiều rộng (BFS) dùng FIFO, kiểm tra đích khi pop (đặc tả §6, §14.4, C9)."""
    t0 = time.perf_counter()
    if not grid.passable(start) or not grid.passable(goal):
        return _not_found_result("bfs", 0, t0)

    frontier: deque[Cell] = deque([start])
    # Đánh dấu đã chạm ngay khi đẩy vào frontier để mỗi ô chỉ vào hàng đợi một lần.
    parent: dict[Cell, Cell | None] = {start: None}
    expanded = 0
    if trace is not None:
        trace("push", start)

    while frontier:
        cur = frontier.popleft()
        expanded += 1
        if trace is not None:
            trace("expand", cur)
        if cur == goal:
            return _found_result("bfs", grid, parent, goal, expanded, t0)
        for nxt in grid.neighbors(cur):
            if nxt not in parent:
                parent[nxt] = cur
                frontier.append(nxt)
                if trace is not None:
                    trace("push", nxt)

    return _not_found_result("bfs", expanded, t0)


def dfs(
    grid: Grid,
    start: Cell,
    goal: Cell,
    *,
    trace: Callable[[str, Cell], None] | None = None,
) -> SearchResult:
    """Tìm đường theo chiều sâu (DFS) dùng LIFO, kiểm tra đích khi pop (đặc tả §6, §14.4, C9)."""
    t0 = time.perf_counter()
    if not grid.passable(start) or not grid.passable(goal):
        return _not_found_result("dfs", 0, t0)

    # Lưu (ô, cha) trên ngăn xếp để bảng cha chỉ ghi nhận khi ô thực sự được mở.
    stack: list[tuple[Cell, Cell | None]] = [(start, None)]
    visited: set[Cell] = set()
    parent: dict[Cell, Cell | None] = {}
    expanded = 0
    if trace is not None:
        trace("push", start)

    while stack:
        cur, par = stack.pop()
        if cur in visited:
            if trace is not None:
                trace("skip", cur)
            continue
        visited.add(cur)
        parent[cur] = par
        expanded += 1
        if trace is not None:
            trace("expand", cur)
        if cur == goal:
            return _found_result("dfs", grid, parent, goal, expanded, t0)
        # Đẩy ngược thứ tự ô kề để hướng đầu tiên (lên) được pop trước.
        for nxt in reversed(list(grid.neighbors(cur))):
            if nxt not in visited:
                stack.append((nxt, cur))
                if trace is not None:
                    trace("push", nxt)

    return _not_found_result("dfs", expanded, t0)


def ucs(
    grid: Grid,
    start: Cell,
    goal: Cell,
    *,
    trace: Callable[[str, Cell], None] | None = None,
) -> SearchResult:
    """Tìm đường chi phí đồng nhất (UCS) theo g(c), tối ưu thời gian τ (đặc tả §6, §14.4, C9)."""
    t0 = time.perf_counter()
    if not grid.passable(start) or not grid.passable(goal):
        return _not_found_result("ucs", 0, t0)

    tie = count()
    best_g: dict[Cell, int] = {start: 0}
    parent: dict[Cell, Cell | None] = {start: None}
    heap: list[tuple[int, int, Cell]] = [(0, next(tie), start)]
    closed: set[Cell] = set()
    expanded = 0
    if trace is not None:
        trace("push", start)

    while heap:
        cur_g, _, cur = heapq.heappop(heap)
        if cur in closed:
            if trace is not None:
                trace("skip", cur)
            continue
        closed.add(cur)
        expanded += 1
        if trace is not None:
            trace("expand", cur)
        if cur == goal:
            return _found_result("ucs", grid, parent, goal, expanded, t0)
        for nxt in grid.neighbors(cur):
            if nxt in closed:
                continue
            ng = cur_g + grid.tau(nxt)
            prev_g = best_g.get(nxt)
            if prev_g is None or ng < prev_g:
                best_g[nxt] = ng
                parent[nxt] = cur
                heapq.heappush(heap, (ng, next(tie), nxt))
                if trace is not None:
                    trace("push", nxt)

    return _not_found_result("ucs", expanded, t0)


def greedy(
    grid: Grid,
    start: Cell,
    goal: Cell,
    *,
    trace: Callable[[str, Cell], None] | None = None,
) -> SearchResult:
    """Tìm đường tham lam tốt nhất trước (Greedy Best-First) theo h(c) (đặc tả §6, §14.4, C9)."""
    t0 = time.perf_counter()
    if not grid.passable(start) or not grid.passable(goal):
        return _not_found_result("greedy", 0, t0)

    tie = count()
    parent: dict[Cell, Cell | None] = {start: None}
    heap: list[tuple[int, int, Cell]] = [(heuristic(grid, start, goal), next(tie), start)]
    closed: set[Cell] = set()
    expanded = 0
    if trace is not None:
        trace("push", start)

    while heap:
        _, _, cur = heapq.heappop(heap)
        if cur in closed:
            if trace is not None:
                trace("skip", cur)
            continue
        closed.add(cur)
        expanded += 1
        if trace is not None:
            trace("expand", cur)
        if cur == goal:
            return _found_result("greedy", grid, parent, goal, expanded, t0)
        for nxt in grid.neighbors(cur):
            if nxt in closed or nxt in parent:
                continue
            # Cha được cố định ngay ở lần phát hiện đầu tiên (ARCHITECTURE §5.3).
            parent[nxt] = cur
            heapq.heappush(heap, (heuristic(grid, nxt, goal), next(tie), nxt))
            if trace is not None:
                trace("push", nxt)

    return _not_found_result("greedy", expanded, t0)


def astar(
    grid: Grid,
    start: Cell,
    goal: Cell,
    *,
    trace: Callable[[str, Cell], None] | None = None,
) -> SearchResult:
    """Tìm đường A* theo f(c) = g(c) + h(c), tối ưu tổng thời gian τ (đặc tả §6, §14.4, C9)."""
    t0 = time.perf_counter()
    if not grid.passable(start) or not grid.passable(goal):
        return _not_found_result("astar", 0, t0)

    tie = count()
    best_g: dict[Cell, int] = {start: 0}
    parent: dict[Cell, Cell | None] = {start: None}
    heap: list[tuple[int, int, Cell]] = [(heuristic(grid, start, goal), next(tie), start)]
    closed: set[Cell] = set()
    expanded = 0
    if trace is not None:
        trace("push", start)

    while heap:
        _, _, cur = heapq.heappop(heap)
        if cur in closed:
            if trace is not None:
                trace("skip", cur)
            continue
        closed.add(cur)
        expanded += 1
        if trace is not None:
            trace("expand", cur)
        if cur == goal:
            return _found_result("astar", grid, parent, goal, expanded, t0)
        cur_g = best_g[cur]
        for nxt in grid.neighbors(cur):
            if nxt in closed:
                continue
            ng = cur_g + grid.tau(nxt)
            prev_g = best_g.get(nxt)
            if prev_g is None or ng < prev_g:
                best_g[nxt] = ng
                parent[nxt] = cur
                f_val = ng + heuristic(grid, nxt, goal)
                heapq.heappush(heap, (f_val, next(tie), nxt))
                if trace is not None:
                    trace("push", nxt)

    return _not_found_result("astar", expanded, t0)


ALGORITHMS: dict[str, Callable[[Grid, Cell, Cell], SearchResult]] = {
    "bfs": bfs,
    "dfs": dfs,
    "ucs": ucs,
    "greedy": greedy,
    "astar": astar,
}


def search(
    grid: Grid,
    start: Cell,
    goal: Cell,
    algo: str,
    *,
    trace: Callable[[str, Cell], None] | None = None,
) -> SearchResult:
    """Điều phối gọi một trong 5 thuật toán tìm đường theo tên chuẩn algo (đặc tả §14.3, C16)."""
    fn = ALGORITHMS.get(algo)
    if fn is None:
        valid = ", ".join(ALGORITHMS)
        raise ValueError(f"Thuật toán tìm đường không hợp lệ: '{algo}'. Chọn một trong: {valid}.")
    return fn(grid, start, goal, trace=trace)


def leg_points(instance: Instance) -> dict[str, Cell]:
    """Trả về dict có thứ tự các điểm bảng chặng: depot, task và mọi trạm (đặc tả §6)."""
    points: dict[str, Cell] = {"depot": instance.depot}
    for task in instance.tasks:
        points[task.id] = task.pickup
    if instance.energy is not None:
        for station in instance.energy.stations:
            points[station.id] = station.cell
    return points


def build_leg_table(instance: Instance, algo: str = "astar") -> LegTable:
    """Dựng bảng chặng cho mọi cặp điểm có thứ tự (depot, task, mọi trạm) (đặc tả §6, §14.3)."""
    if algo not in ALGORITHMS:
        valid = ", ".join(ALGORITHMS)
        raise ValueError(f"Thuật toán tìm đường không hợp lệ: '{algo}'. Chọn một trong: {valid}.")

    grid = Grid.from_instance(instance)
    points = leg_points(instance)
    # Ghi nhớ theo cặp ô có hướng (cell_u, cell_v) để không giả định đối xứng (đặc tả §6).
    cache: dict[tuple[Cell, Cell], Leg] = {}
    table: LegTable = {}

    for id_u, cell_u in points.items():
        for id_v, cell_v in points.items():
            if cell_u == cell_v:
                table[(id_u, id_v)] = Leg(time=0, energy=0, path=(cell_u,))
                continue

            pair = (cell_u, cell_v)
            leg = cache.get(pair)
            if leg is None:
                res = search(grid, cell_u, cell_v, algo)
                if not res.found:
                    leg = Leg(time=None, energy=None, path=())
                else:
                    # Tính năng lượng tách biệt qua grid.energy() dù đặc tả §4 chốt e = τ.
                    leg_energy = sum(grid.energy(c) for c in res.path[1:])
                    leg = Leg(time=res.cost, energy=leg_energy, path=res.path)
                cache[pair] = leg
            table[(id_u, id_v)] = leg

    return table
