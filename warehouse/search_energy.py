"""Tìm đường trên không gian trạng thái (ô, pin) có sạc và cắt tỉa — M2 (đặc tả §7, §10).

Cài đặt Bài toán con 1b: xác định robot xuất phát từ ``start`` với mức pin ``b_start`` có tới
được ``goal`` mà không để pin xuống dưới ``μ`` hay không (được sạc tại các trạm đang hoạt động,
không giới hạn số trạm và thời gian slot), với cả 5 thuật toán (BFS, DFS, UCS, Greedy, A*) và hai
quy tắc cắt tỉa tùy chọn (energy map và cắt tỉa trội).

Đây là truy vấn độc lập cho Exp 1+ và ô "Tìm đường có pin" ở tab 2; không được ``planner.py``
import (đặc tả §9, Phụ lục B).
"""

from __future__ import annotations

import heapq
import time
from collections import deque
from itertools import count
from typing import Literal, NamedTuple

from warehouse.energy import energy_to_goal, energy_to_stations
from warehouse.grid import Grid
from warehouse.models import Cell, EnergySearchResult, Instance, Outcome
from warehouse.search import ALGORITHMS, heuristic, search

_ActionKind = Literal["start", "move", "charge"]
_StepAction = Literal["move", "charge"]


class _Node(NamedTuple):
    """Một nút đẩy vào frontier, lưu chỉ số nút cha để truy ngược an toàn khi cắt tỉa trội."""

    cell: Cell
    battery: int
    g: int
    parent: int
    action: _ActionKind


def _is_exact_int(value: object) -> bool:
    """Kiểm tra giá trị là số nguyên thuần (loại trừ kiểu bool)."""
    return isinstance(value, int) and not isinstance(value, bool)


def _validate_inputs(
    instance: Instance,
    b_start: int,
    algo: str,
    b_max: int | None,
) -> tuple[int, int, int]:
    """Kiểm tra tham số đầu vào và trích xuất ``(B, rho, mu)`` (đặc tả §7, ARCHITECTURE C1)."""
    if algo not in ALGORITHMS:
        valid = ", ".join(ALGORITHMS)
        raise ValueError(f"Thuật toán tìm đường không hợp lệ: '{algo}'. Chọn một trong: {valid}.")

    if instance.energy is None:
        raise ValueError("Instance không có cấu hình pin (instance.energy là None).")

    rho = instance.energy.rho
    mu = instance.energy.mu
    if not _is_exact_int(rho) or rho < 1:
        raise ValueError(f"Tốc độ sạc rho phải là số nguyên ≥ 1, nhận được {rho!r}.")
    if not _is_exact_int(mu) or mu < 0:
        raise ValueError(f"Mức pin dự trữ mu phải là số nguyên ≥ 0, nhận được {mu!r}.")

    if b_max is not None:
        b_cap: int | None = b_max
    elif instance.robots:
        b_cap = instance.robots[0].B_max
    else:
        b_cap = None

    if b_cap is None or not _is_exact_int(b_cap) or b_cap < 0:
        raise ValueError(
            "Không xác định được dung lượng pin B_max hợp lệ "
            "(cần truyền b_max hoặc khai báo robots[0].B_max)."
        )

    if not _is_exact_int(b_start) or not (mu <= b_start <= b_cap):
        raise ValueError(
            f"Pin đầu b_start={b_start!r} không hợp lệ; "
            f"phải là số nguyên thỏa μ={mu} ≤ b_start ≤ B={b_cap}."
        )

    return b_cap, rho, mu


def _build_min_energy_map(
    grid: Grid,
    goal: Cell,
    active_stations: frozenset[Cell],
) -> dict[Cell, int]:
    """Tính ``min(e_g(c), e_K(c))`` cho cắt tỉa theo energy map (đặc tả §7, §10).

    Các ô không tới được cả đích lẫn bất kỳ trạm đang hoạt động nào không có mặt trong từ điển
    (tương ứng giá trị ``∞``).
    """
    e_g = energy_to_goal(grid, goal)
    e_k = energy_to_stations(grid, active_stations)
    min_energy: dict[Cell, int] = dict(e_g)
    for cell, dist in e_k.items():
        prev = min_energy.get(cell)
        if prev is None or dist < prev:
            min_energy[cell] = dist
    return min_energy


def _successors(
    grid: Grid,
    cell: Cell,
    battery: int,
    cur_g: int,
    b_cap: int,
    rho: int,
    mu: int,
    active_stations: frozenset[Cell],
    min_energy: dict[Cell, int] | None,
) -> list[tuple[Cell, int, int, _StepAction]]:
    """Sinh các trạng thái kế tiếp theo đúng thứ tự: đi 4 hướng rồi sạc 1 phút (đặc tả §7)."""
    result: list[tuple[Cell, int, int, _StepAction]] = []

    for nxt in grid.neighbors(cell):
        b2 = battery - grid.energy(nxt)
        if b2 < mu:
            continue
        if min_energy is not None:
            # Cắt tỉa energy map: từ nxt không đủ pin tới đích và cũng không tới được trạm nào.
            req = min_energy.get(nxt)
            if req is None or b2 - mu < req:
                continue
        result.append((nxt, b2, cur_g + grid.tau(nxt), "move"))

    if cell in active_stations and battery < b_cap:
        b2 = min(b_cap, battery + rho)
        # Ô trạm đang hoạt động có e_K[cell] = 0 nên b2 - mu >= 0 luôn vượt qua kiểm tra energy map.
        result.append((cell, b2, cur_g + 1, "charge"))

    return result


def _is_dominated_cost(entries: list[tuple[int, int]], b: int, g: int) -> bool:
    """Kiểm tra có ``(b', g')`` nào trội hơn ``(b, g)`` (``b' ≥ b`` và ``g' ≤ g``) không (§7)."""
    return any(bp >= b and gp <= g for bp, gp in entries)


def _insert_pareto_cost(entries: list[tuple[int, int]], b: int, g: int) -> bool:
    """Chèn ``(b, g)`` vào biên Pareto của một ô nếu không bị trội; trả về ``True`` nếu chèn."""
    if _is_dominated_cost(entries, b, g):
        return False
    # Loại các cặp cũ bị (b, g) trội; nhờ tính bắc cầu, tập trạng thái bị chặn không thay đổi.
    entries[:] = [(bp, gp) for bp, gp in entries if not (b >= bp and g <= gp)]
    entries.append((b, g))
    return True


def _run_bfs(
    grid: Grid,
    start: Cell,
    b_start: int,
    goal: Cell,
    b_cap: int,
    rho: int,
    mu: int,
    active_stations: frozenset[Cell],
    min_energy: dict[Cell, int] | None,
    prune_dominance: bool,
) -> tuple[list[_Node], int | None, int]:
    """BFS trên ``(ô, pin)`` dùng hàng đợi FIFO, tối thiểu tổng số hành động đi + sạc (§7)."""
    nodes: list[_Node] = [_Node(start, b_start, 0, -1, "start")]
    frontier: deque[int] = deque([0])
    expanded = 0

    if prune_dominance:
        max_pushed_b: dict[Cell, int] = {start: b_start}
        max_expanded_b: dict[Cell, int] = {}
    else:
        pushed_exact: set[tuple[Cell, int]] = {(start, b_start)}
        closed_exact: set[tuple[Cell, int]] = set()

    while frontier:
        idx = frontier.popleft()
        node = nodes[idx]
        c, b, g = node.cell, node.battery, node.g

        if prune_dominance:
            if b <= max_expanded_b.get(c, -1):
                continue
            max_expanded_b[c] = b
        else:
            state = (c, b)
            if state in closed_exact:
                continue
            closed_exact.add(state)

        expanded += 1
        if c == goal:
            return nodes, idx, expanded

        for nxt, b2, ng, act in _successors(
            grid, c, b, g, b_cap, rho, mu, active_stations, min_energy
        ):
            if prune_dominance:
                # Trong FIFO, trạng thái đẩy trước cùng ô với pin >= b2 luôn được pop trước.
                if b2 <= max_pushed_b.get(nxt, -1):
                    continue
                max_pushed_b[nxt] = b2
            else:
                nxt_state = (nxt, b2)
                if nxt_state in pushed_exact:
                    continue
                pushed_exact.add(nxt_state)
            nxt_idx = len(nodes)
            nodes.append(_Node(nxt, b2, ng, idx, act))
            frontier.append(nxt_idx)

    return nodes, None, expanded


def _run_dfs(
    grid: Grid,
    start: Cell,
    b_start: int,
    goal: Cell,
    b_cap: int,
    rho: int,
    mu: int,
    active_stations: frozenset[Cell],
    min_energy: dict[Cell, int] | None,
    prune_dominance: bool,
) -> tuple[list[_Node], int | None, int]:
    """DFS trên ``(ô, pin)`` dùng ngăn xếp LIFO, đẩy ngược để nhánh đầu tiên duyệt trước (§7)."""
    nodes: list[_Node] = [_Node(start, b_start, 0, -1, "start")]
    stack: list[int] = [0]
    expanded = 0

    if prune_dominance:
        max_expanded_b: dict[Cell, int] = {}
    else:
        closed_exact: set[tuple[Cell, int]] = set()

    while stack:
        idx = stack.pop()
        node = nodes[idx]
        c, b, g = node.cell, node.battery, node.g

        if prune_dominance:
            if b <= max_expanded_b.get(c, -1):
                continue
            max_expanded_b[c] = b
        else:
            state = (c, b)
            if state in closed_exact:
                continue
            closed_exact.add(state)

        expanded += 1
        if c == goal:
            return nodes, idx, expanded

        succs = _successors(grid, c, b, g, b_cap, rho, mu, active_stations, min_energy)
        for nxt, b2, ng, act in reversed(succs):
            if prune_dominance:
                if b2 <= max_expanded_b.get(nxt, -1):
                    continue
            elif (nxt, b2) in closed_exact:
                continue
            nxt_idx = len(nodes)
            nodes.append(_Node(nxt, b2, ng, idx, act))
            stack.append(nxt_idx)

    return nodes, None, expanded


def _run_greedy(
    grid: Grid,
    start: Cell,
    b_start: int,
    goal: Cell,
    b_cap: int,
    rho: int,
    mu: int,
    active_stations: frozenset[Cell],
    min_energy: dict[Cell, int] | None,
    prune_dominance: bool,
) -> tuple[list[_Node], int | None, int]:
    """Greedy Best-First trên ``(ô, pin)`` xếp ưu tiên theo ``h(c)`` với phá hòa FIFO (§7)."""
    nodes: list[_Node] = [_Node(start, b_start, 0, -1, "start")]
    tie = count()
    heap: list[tuple[int, int, int]] = [(heuristic(grid, start, goal), next(tie), 0)]
    expanded = 0

    if prune_dominance:
        max_pushed_b: dict[Cell, int] = {start: b_start}
        max_expanded_b: dict[Cell, int] = {}
    else:
        pushed_exact: set[tuple[Cell, int]] = {(start, b_start)}
        closed_exact: set[tuple[Cell, int]] = set()

    while heap:
        _, _, idx = heapq.heappop(heap)
        node = nodes[idx]
        c, b, g = node.cell, node.battery, node.g

        if prune_dominance:
            if b <= max_expanded_b.get(c, -1):
                continue
            max_expanded_b[c] = b
        else:
            state = (c, b)
            if state in closed_exact:
                continue
            closed_exact.add(state)

        expanded += 1
        if c == goal:
            return nodes, idx, expanded

        for nxt, b2, ng, act in _successors(
            grid, c, b, g, b_cap, rho, mu, active_stations, min_energy
        ):
            if prune_dominance:
                # Vì h chỉ phụ thuộc ô nxt, trạng thái đẩy trước với pin >= b2 luôn pop trước.
                if b2 <= max_pushed_b.get(nxt, -1):
                    continue
                max_pushed_b[nxt] = b2
            else:
                nxt_state = (nxt, b2)
                if nxt_state in pushed_exact:
                    continue
                pushed_exact.add(nxt_state)
            nxt_idx = len(nodes)
            nodes.append(_Node(nxt, b2, ng, idx, act))
            heapq.heappush(heap, (heuristic(grid, nxt, goal), next(tie), nxt_idx))

    return nodes, None, expanded


def _run_weighted(
    grid: Grid,
    start: Cell,
    b_start: int,
    goal: Cell,
    b_cap: int,
    rho: int,
    mu: int,
    active_stations: frozenset[Cell],
    min_energy: dict[Cell, int] | None,
    prune_dominance: bool,
    *,
    use_heuristic: bool,
) -> tuple[list[_Node], int | None, int]:
    """UCS (``use_heuristic=False``) hoặc A* (``use_heuristic=True``) trên ``(ô, pin)`` (§7, §10).

    Với cắt tỉa trội: loại trạng thái ``(c, b, g)`` nếu tại ``c`` đã có ``(b', g')`` thỏa
    ``b' ≥ b`` và ``g' ≤ g``; bảo toàn chi phí tối ưu vì ``h(c)`` admissible và consistent.
    """
    nodes: list[_Node] = [_Node(start, b_start, 0, -1, "start")]
    tie = count()
    start_priority = heuristic(grid, start, goal) if use_heuristic else 0
    heap: list[tuple[int, int, int]] = [(start_priority, next(tie), 0)]
    expanded = 0

    if prune_dominance:
        pushed_pareto: dict[Cell, list[tuple[int, int]]] = {start: [(b_start, 0)]}
        expanded_at: dict[Cell, list[tuple[int, int]]] = {}
    else:
        best_g: dict[tuple[Cell, int], int] = {(start, b_start): 0}
        closed_exact: set[tuple[Cell, int]] = set()

    while heap:
        _, _, idx = heapq.heappop(heap)
        node = nodes[idx]
        c, b, g = node.cell, node.battery, node.g

        if prune_dominance:
            exp_list = expanded_at.setdefault(c, [])
            if not _insert_pareto_cost(exp_list, b, g):
                continue
        else:
            state = (c, b)
            if state in closed_exact:
                continue
            closed_exact.add(state)

        expanded += 1
        if c == goal:
            return nodes, idx, expanded

        for nxt, b2, ng, act in _successors(
            grid, c, b, g, b_cap, rho, mu, active_stations, min_energy
        ):
            if prune_dominance:
                # Vì h chỉ phụ thuộc nxt, cặp (b', g') đã đẩy với b' >= b2 và g' <= ng luôn có
                # f' <= f và bộ đếm nhỏ hơn nên chắc chắn được pop trước.
                pareto = pushed_pareto.setdefault(nxt, [])
                if not _insert_pareto_cost(pareto, b2, ng):
                    continue
            else:
                nxt_state = (nxt, b2)
                if nxt_state in closed_exact:
                    continue
                prev_g = best_g.get(nxt_state)
                if prev_g is not None and ng >= prev_g:
                    continue
                best_g[nxt_state] = ng
            nxt_idx = len(nodes)
            nodes.append(_Node(nxt, b2, ng, idx, act))
            prio = ng + heuristic(grid, nxt, goal) if use_heuristic else ng
            heapq.heappush(heap, (prio, next(tie), nxt_idx))

    return nodes, None, expanded


def _reconstruct_found(
    algo: str,
    nodes: list[_Node],
    goal_idx: int,
    expanded: int,
    elapsed_ms: float,
) -> EnergySearchResult:
    """Truy ngược chuỗi nút từ ``goal_idx`` về gốc và đóng gói ``EnergySearchResult`` (C5)."""
    chain: list[_Node] = []
    cur = goal_idx
    while cur != -1:
        node = nodes[cur]
        chain.append(node)
        cur = node.parent
    chain.reverse()

    states = tuple((node.cell, node.battery) for node in chain)
    path_cells: list[Cell] = [chain[0].cell]
    moves = 0
    charge_minutes = 0
    for node in chain[1:]:
        if node.action == "move":
            moves += 1
        elif node.action == "charge":
            charge_minutes += 1
        if node.cell != path_cells[-1]:
            path_cells.append(node.cell)

    outcome: Outcome = "with_charge" if charge_minutes > 0 else "no_charge"
    return EnergySearchResult(
        algo=algo,
        found=True,
        path=tuple(path_cells),
        moves=moves,
        cost=nodes[goal_idx].g,
        expanded=expanded,
        time_ms=elapsed_ms,
        outcome=outcome,
        charge_minutes=charge_minutes,
        states_generated=len(nodes),
        states=states,
    )


def _not_found_result(
    algo: str,
    grid: Grid,
    start: Cell,
    goal: Cell,
    expanded: int,
    states_generated: int,
    elapsed_ms: float,
    *,
    check_grid: bool,
) -> EnergySearchResult:
    """Đóng gói kết quả không tìm thấy và phân loại ``no_path`` / ``insufficient_battery`` (§7).

    Lưu ý: ``elapsed_ms`` đã được đo trước bước gọi BFS kiểm tra liên thông lưới (MS07 §4).
    """
    if not check_grid:
        outcome: Outcome = "no_path"
    else:
        outcome = "insufficient_battery" if search(grid, start, goal, "bfs").found else "no_path"
    return EnergySearchResult(
        algo=algo,
        found=False,
        path=(),
        moves=None,
        cost=None,
        expanded=expanded,
        time_ms=elapsed_ms,
        outcome=outcome,
        charge_minutes=0,
        states_generated=states_generated,
        states=(),
    )


def energy_search(
    instance: Instance,
    start: Cell,
    b_start: int,
    goal: Cell,
    algo: str,
    prune_energy_map: bool = True,
    prune_dominance: bool = True,
    *,
    b_max: int | None = None,
) -> EnergySearchResult:
    """Tìm đường có pin trên không gian trạng thái ``(ô, pin)`` (đặc tả §7, §10, §14.2–§14.4).

    Chạy một trong 5 thuật toán (``bfs``, ``dfs``, ``ucs``, ``greedy``, ``astar``) từ trạng thái
    đầu ``(start, b_start)`` tới bất kỳ trạng thái nào có ô bằng ``goal`` với pin luôn ``≥ μ``.
    Tại ô trạm sạc đang hoạt động và ``b < B``, robot có thể sạc thêm 1 phút (tăng ``ρ`` pin,
    chặn trên bởi ``B``).

    Tham số cắt tỉa:
    - ``prune_energy_map``: loại trạng thái kế tiếp ``(n, b2)`` khi
      ``b2 - μ < min(e_g(n), e_K(n))`` (tính bằng Dijkstra ngược từ ``warehouse.energy``).
    - ``prune_dominance``: với UCS/A*, bỏ nút có ``(b', g')`` đã mở tại cùng ô với
      ``b' ≥ b, g' ≤ g``; với BFS/DFS/Greedy, bỏ nút có ``b' ≥ b`` đã mở tại cùng ô.
    - ``b_max``: dung lượng pin tối đa ``B``; mặc định lấy ``instance.robots[0].B_max`` (C1).
    """
    b_cap, rho, mu = _validate_inputs(instance, b_start, algo, b_max)
    grid = Grid.from_instance(instance)

    t0 = time.perf_counter()
    if not grid.passable(start) or not grid.passable(goal):
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return _not_found_result(algo, grid, start, goal, 0, 0, elapsed_ms, check_grid=False)

    active_stations = frozenset(station.cell for station in instance.active_stations())
    min_energy = _build_min_energy_map(grid, goal, active_stations) if prune_energy_map else None

    if algo == "bfs":
        nodes, goal_idx, expanded = _run_bfs(
            grid, start, b_start, goal, b_cap, rho, mu, active_stations, min_energy, prune_dominance
        )
    elif algo == "dfs":
        nodes, goal_idx, expanded = _run_dfs(
            grid, start, b_start, goal, b_cap, rho, mu, active_stations, min_energy, prune_dominance
        )
    elif algo == "greedy":
        nodes, goal_idx, expanded = _run_greedy(
            grid, start, b_start, goal, b_cap, rho, mu, active_stations, min_energy, prune_dominance
        )
    elif algo == "ucs":
        nodes, goal_idx, expanded = _run_weighted(
            grid,
            start,
            b_start,
            goal,
            b_cap,
            rho,
            mu,
            active_stations,
            min_energy,
            prune_dominance,
            use_heuristic=False,
        )
    else:  # algo == "astar"
        nodes, goal_idx, expanded = _run_weighted(
            grid,
            start,
            b_start,
            goal,
            b_cap,
            rho,
            mu,
            active_stations,
            min_energy,
            prune_dominance,
            use_heuristic=True,
        )

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    if goal_idx is not None:
        return _reconstruct_found(algo, nodes, goal_idx, expanded, elapsed_ms)

    return _not_found_result(
        algo, grid, start, goal, expanded, len(nodes), elapsed_ms, check_grid=True
    )
