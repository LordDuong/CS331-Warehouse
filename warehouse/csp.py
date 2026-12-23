"""Generic CSP solver: backtracking with optional MRV and forward checking."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from warehouse.models import CSP, SolveResult, Var

METHODS: tuple[str, ...] = ("bt", "bt_mrv", "bt_mrv_fc")

_BinaryFn = Callable[[Any, Any], bool]
_GlobalFn = Callable[[dict[Any, Any], dict[Any, Any]], bool]
_IndexedGlobal = tuple[tuple[Var, ...], _GlobalFn]


class _Timeout(Exception):
    """Raised to stop the recursion at the time limit."""


def _flip(fn: _BinaryFn) -> _BinaryFn:
    """Swap the arguments of a binary constraint."""

    def _flipped(val_y: Any, val_x: Any) -> bool:
        return fn(val_x, val_y)

    return _flipped


def _validate_csp(csp: CSP, method: str) -> None:
    """Check the solver name and the CSP structure."""
    if method not in METHODS:
        supported = ", ".join(METHODS)
        raise ValueError(f"Invalid CSP method: {method!r}. Supported: {supported}.")

    seen: set[Var] = set()
    for var in csp.variables:
        if var in seen:
            raise ValueError(f"The CSP variable list contains a duplicate: {var!r}.")
        seen.add(var)

    for var in csp.variables:
        if var not in csp.domains:
            raise ValueError(f"CSP variable {var!r} has no declared domain.")

    for var_x, var_y, _fn in csp.binary_constraints:
        if var_x not in seen:
            raise ValueError(f"A binary constraint refers to an unknown CSP variable: {var_x!r}.")
        if var_y not in seen:
            raise ValueError(f"A binary constraint refers to an unknown CSP variable: {var_y!r}.")

    for scope, _fn in csp.global_checks:
        for var in scope:
            if var not in seen:
                raise ValueError(f"A global constraint refers to an unknown CSP variable: {var!r}.")


def solve(
    csp: CSP,
    method: str,
    time_limit_s: float | None = 10,
) -> SolveResult:
    """Solve a CSP with ``bt``, ``bt_mrv`` or ``bt_mrv_fc``."""
    _validate_csp(csp, method)

    t0 = time.perf_counter()
    variables = list(csp.variables)
    n_vars = len(variables)

    if any(len(csp.domains[var]) == 0 for var in variables):
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return SolveResult(
            method=method,
            status="infeasible",
            assignment={},
            calls=0,
            backtracks=0,
            time_ms=elapsed_ms,
        )

    # Index the constraints by variable, in both directions.
    order_index: dict[Var, int] = {var: idx for idx, var in enumerate(variables)}
    arcs: dict[Var, list[tuple[Var, _BinaryFn]]] = {var: [] for var in variables}
    self_constraints: dict[Var, list[_BinaryFn]] = {var: [] for var in variables}

    for var_x, var_y, fn in csp.binary_constraints:
        if var_x == var_y:
            self_constraints[var_x].append(fn)
        else:
            arcs[var_x].append((var_y, fn))
            arcs[var_y].append((var_x, _flip(fn)))

    global_checks_by_var: dict[Var, list[_IndexedGlobal]] = {var: [] for var in variables}
    for scope, fn in csp.global_checks:
        scope_set = set(scope)
        ordered_scope = tuple(var for var in variables if var in scope_set)
        indexed: _IndexedGlobal = (ordered_scope, fn)
        for var in ordered_scope:
            global_checks_by_var[var].append(indexed)

    deadline = None if time_limit_s is None else t0 + time_limit_s
    use_fc = method == "bt_mrv_fc"
    calls = 0
    backtracks = 0

    def _is_consistent(
        var: Var,
        val: Any,
        assignment: dict[Var, Any],
        domains: dict[Var, list[Any]],
    ) -> bool:
        for self_fn in self_constraints[var]:
            if not self_fn(val, val):
                return False
        for other, fn in arcs[var]:
            if other in assignment and not fn(val, assignment[other]):
                return False
        checks = global_checks_by_var[var]
        if checks:
            trial = {**assignment, var: val}
            for _scope, fn in checks:
                if not fn(trial, domains):
                    return False
        return True

    def _degree(var: Var, assignment: dict[Var, Any]) -> int:
        return sum(1 for other, _fn in arcs[var] if other not in assignment)

    def _select_variable(
        assignment: dict[Var, Any],
        domains: dict[Var, list[Any]],
    ) -> Var:
        unassigned = [var for var in variables if var not in assignment]
        if method == "bt":
            return unassigned[0]
        # MRV: fewest legal values first, then highest degree.
        if method == "bt_mrv":

            def mrv_key(var: Var) -> tuple[int, int, int]:
                legal = sum(1 for w in domains[var] if _is_consistent(var, w, assignment, domains))
                return (legal, -_degree(var, assignment), order_index[var])

            return min(unassigned, key=mrv_key)

        def fc_key(var: Var) -> tuple[int, int, int]:
            return (len(domains[var]), -_degree(var, assignment), order_index[var])

        return min(unassigned, key=fc_key)

    def _forward_check(
        var: Var,
        val: Any,
        assignment: dict[Var, Any],
        domains: dict[Var, list[Any]],
    ) -> dict[Var, list[Any]] | None:
        # Copy the domains so that backtracking needs no undo.
        nd = dict(domains)
        nd[var] = [val]
        for other, fn in arcs[var]:
            if other in assignment:
                continue
            pruned = [w for w in nd[other] if fn(val, w)]
            if not pruned:
                return None
            nd[other] = pruned
        for ordered_scope, fn in global_checks_by_var[var]:
            for other in ordered_scope:
                if other in assignment:
                    continue
                pruned = [w for w in nd[other] if fn({**assignment, other: w}, nd)]
                if not pruned:
                    return None
                nd[other] = pruned
        return nd

    def _recurse(
        assignment: dict[Var, Any],
        domains: dict[Var, list[Any]],
        depth: int,
    ) -> dict[Var, Any] | None:
        nonlocal calls, backtracks
        calls += 1
        if deadline is not None and time.perf_counter() >= deadline:
            raise _Timeout
        if len(assignment) == n_vars:
            return dict(assignment)

        var = _select_variable(assignment, domains)
        for val in domains[var]:
            if not _is_consistent(var, val, assignment, domains):
                continue
            assignment[var] = val
            next_domains = domains
            if use_fc:
                pruned_domains = _forward_check(var, val, assignment, domains)
                if pruned_domains is None:
                    del assignment[var]
                    continue
                next_domains = pruned_domains
            result = _recurse(assignment, next_domains, depth + 1)
            if result is not None:
                return result
            del assignment[var]

        if depth > 0:
            backtracks += 1
        return None

    init_domains: dict[Var, list[Any]] = {var: list(csp.domains[var]) for var in variables}
    try:
        solution = _recurse({}, init_domains, 0)
    except _Timeout:
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return SolveResult(
            method=method,
            status="timeout",
            assignment={},
            calls=calls,
            backtracks=backtracks,
            time_ms=elapsed_ms,
        )

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    if solution is not None:
        return SolveResult(
            method=method,
            status="solved",
            assignment=solution,
            calls=calls,
            backtracks=backtracks,
            time_ms=elapsed_ms,
        )
    return SolveResult(
        method=method,
        status="infeasible",
        assignment={},
        calls=calls,
        backtracks=backtracks,
        time_ms=elapsed_ms,
    )
