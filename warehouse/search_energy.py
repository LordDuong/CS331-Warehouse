"""Search on (cell, battery) states with charging."""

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
    """Search node with a link to its parent."""

    cell: Cell
    battery: int
    g: int
    parent: int
    action: _ActionKind


def _is_exact_int(value: object) -> bool:
    """Return whether a value is an integer and not a bool."""
    return isinstance(value, int) and not isinstance(value, bool)


def _validate_inputs(
    instance: Instance,
    b_start: int,
    algo: str,
    b_max: int | None,
) -> tuple[int, int, int]:
    """Check the inputs and return the battery settings."""
    if algo not in ALGORITHMS:
        valid = ", ".join(ALGORITHMS)
        raise ValueError(f"Invalid search algorithm: '{algo}'. Choose one of: {valid}.")

    if instance.energy is None:
        raise ValueError("The instance has no battery configuration (instance.energy is None).")

    rho = instance.energy.rho
    mu = instance.energy.mu
    if not _is_exact_int(rho) or rho < 1:
        raise ValueError(f"The charging rate rho must be an integer ≥ 1, got {rho!r}.")
    if not _is_exact_int(mu) or mu < 0:
        raise ValueError(f"The battery reserve mu must be an integer ≥ 0, got {mu!r}.")

    if b_max is not None:
        b_cap: int | None = b_max
    elif instance.robots:
        b_cap = instance.robots[0].B_max
    else:
        b_cap = None

    if b_cap is None or not _is_exact_int(b_cap) or b_cap < 0:
        raise ValueError(
            "Could not determine a valid battery capacity B_max "
            "(pass b_max or set robots[0].B_max)."
        )

    if not _is_exact_int(b_start) or not (mu <= b_start <= b_cap):
        raise ValueError(
            f"Invalid initial battery b_start={b_start!r}; "
            f"it must be an integer with μ={mu} ≤ b_start ≤ B={b_cap}."
        )

    return b_cap, rho, mu


def _build_min_energy_map(
    grid: Grid,
    goal: Cell,
    active_stations: frozenset[Cell],
) -> dict[Cell, int]:
    """Return the least energy to the goal or a station."""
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
    """Yield the next states: four moves, then one minute of charging."""
    result: list[tuple[Cell, int, int, _StepAction]] = []

    for nxt in grid.neighbors(cell):
        b2 = battery - grid.energy(nxt)
        if b2 < mu:
            continue
        if min_energy is not None:
            req = min_energy.get(nxt)
            if req is None or b2 - mu < req:
                continue
        result.append((nxt, b2, cur_g + grid.tau(nxt), "move"))

    if cell in active_stations and battery < b_cap:
        b2 = min(b_cap, battery + rho)
        result.append((cell, b2, cur_g + 1, "charge"))

    return result


def _is_dominated_cost(entries: list[tuple[int, int]], b: int, g: int) -> bool:
    """Return whether a state with more battery and lower cost is known."""
    return any(bp >= b and gp <= g for bp, gp in entries)


def _insert_pareto_cost(entries: list[tuple[int, int]], b: int, g: int) -> bool:
    """Add a state to its cell's Pareto front unless it is dominated."""
    if _is_dominated_cost(entries, b, g):
        return False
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
    """BFS on (cell, battery) states."""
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
    """DFS on (cell, battery) states."""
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
    """Greedy search on (cell, battery) states."""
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
    """UCS or A* on (cell, battery) states."""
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
    """Build the result of a successful search."""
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
    """Build the failed result: no path, or not enough battery."""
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
    """Find a path that respects the battery and may stop to charge."""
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
    else:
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
