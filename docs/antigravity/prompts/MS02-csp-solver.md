# MS02 — Generic CSP solver with global checks (module M3)

> New Antigravity conversation (Planning mode): `Execute @docs/antigravity/prompts/MS02-csp-solver.md`

## 0. Read first

- `AGENTS.md`.
- `docs/ARCHITECTURE.md` §3 (CSP counting), §4 (`CSP`, `SolveResult`), §5.4, §6 (C7, C8).
- `docs/spec/SPEC-base-pin.md` §8.6 (why global checks exist, FC on them, MAC note), §10
  (`BATTERY_OK` is the future global check), §14.3 (`solve` signature, `binary_constraints`,
  `global_checks`), §14.4 (counting).
- `docs/spec/ASSIGNMENT.md` — Module 2 "Required implementation" and "Required output".
- Reference only: `legacy/robot-warehouse-simulator/warehouse/csp.py` (different method names, no global
  checks, counts root failures — do not copy).

## 1. Preconditions

MS01 approved (tag `ms01`); `uv run pytest` is green.

## 2. Goal

A problem-independent solver: Backtracking, Backtracking + MRV, Backtracking + MRV + Forward Checking,
supporting binary constraints **and** multi-variable global checks evaluated on partial assignments
(needed later for the battery chain constraint C5). It must distinguish proved infeasibility from timeout.

## 3. Files you may create/modify

`warehouse/csp.py`, `tests/test_csp.py`, `docs/milestones/MS02-handoff.md`.

## 4. Specification (ARCHITECTURE §5.4)

```python
METHODS = ("bt", "bt_mrv", "bt_mrv_fc")
def solve(csp: CSP, method: str, time_limit_s: float | None = 10) -> SolveResult
```

Algorithm (pseudocode; keep this structure so the counts below are reproducible):

```text
solve(csp, method, limit):
    validate: every constrained/scoped variable is in csp.variables; every variable has a domain;
              unknown method -> ValueError
    t0 = perf_counter()
    if some domain is empty: return SolveResult(method, "infeasible", {}, calls=0, backtracks=0, ms)
    result = RECURSE({}, copy_of_domains, depth=0)        # Timeout exception -> status "timeout", {}
    return solved/infeasible with calls, backtracks, time_ms

RECURSE(assignment, domains, depth):
    calls += 1; if perf_counter() > deadline: raise Timeout
    if all variables assigned: return copy(assignment)
    var = SELECT(assignment, domains)
    for val in domains[var]:                               # current domain order
        if not CONSISTENT(var, val, assignment, domains): continue
        assignment[var] = val
        new_domains = domains
        if method == "bt_mrv_fc":
            new_domains = FORWARD_CHECK(var, val, assignment, domains)
            if new_domains is None: del assignment[var]; continue     # wipe-out, no recursive call
        result = RECURSE(assignment, new_domains, depth + 1)
        if result is not None: return result
        del assignment[var]
    if depth > 0: backtracks += 1                          # root failure is NOT a backtrack (C7)
    return None

CONSISTENT(var, val, assignment, domains):
    every binary constraint between var and an ASSIGNED neighbour holds, and
    every global check whose scope contains var returns True on (assignment ∪ {var: val}, domains)

SELECT(assignment, domains):
    bt        -> first unassigned variable in declaration order
    bt_mrv    -> min over unassigned v of (LEGAL(v), -DEGREE(v), declaration index)
                 LEGAL(v) = number of values w in domains[v] with CONSISTENT(v, w, assignment, domains)
    bt_mrv_fc -> min over unassigned v of (len(domains[v]), -DEGREE(v), declaration index)
    DEGREE(v) = number of binary constraints linking v to UNASSIGNED variables

FORWARD_CHECK(var, val, assignment, domains):
    nd = shallow copy of domains (copy-on-write lists); nd[var] = [val]
    for each binary constraint (var, Z) with Z unassigned:
        nd[Z] = [w for w in nd[Z] if constraint(val, w)];  if empty: return None
    for each global check (scope, fn) with var in scope:
        for Z in scope, unassigned, in declaration order:
            nd[Z] = [w for w in nd[Z] if fn(assignment ∪ {Z: w}, nd)];  if empty: return None
    return nd
```

Notes:
- Binary constraints are stored as `(x, y, fn(val_x, val_y))`; index them for both directions
  (orient the function for `(y, x)`). Several constraints may link the same pair.
- Global checks are `(scope: frozenset, fn(assignment, domains) -> bool)`. They must accept a
  **partial** assignment and only return False when no completion can satisfy them. Treat `domains`
  as read-only inside `fn`.
- Never mutate `csp.domains` or the caller's lists. `SolveResult.assignment` is `{}` unless solved.
- `time_limit_s=None` ⇒ no limit. `time_limit_s=0` ⇒ the first call times out.
- Docstrings (Vietnamese) explain BT, MRV, FC, completeness, and why partial global checks keep the
  solver complete (spec §8.6, Properties 1 and 3).

## 5. Required tests (`tests/test_csp.py`)

1. **Hand-traced counts** (exact numbers; variables declared in the order shown):
   - Triangle 2-colouring: variables `X, Y, Z`, domains `[1, 2]`, constraints `X≠Y, Y≠Z, X≠Z` ⇒
     infeasible; `(calls, backtracks)` = `bt (5, 4)`, `bt_mrv (5, 4)`, `bt_mrv_fc (3, 2)`.
   - Global sum ≤ 3: variables `a, b, c`, domains `[3, 2, 1]` (in this order), no binary constraints,
     one global check on `{a, b, c}`: sum of assigned values ≤ 3 ⇒ solved with `{a: 1, b: 1, c: 1}`;
     `bt (8, 4)`, `bt_mrv (8, 4)`, `bt_mrv_fc (5, 1)`.
   - Global sum ≤ 2 (same otherwise) ⇒ infeasible; `bt (4, 3)`, `bt_mrv (4, 3)`, `bt_mrv_fc (2, 1)`.
2. N-queens (binary CSP) for n = 1..8: all methods agree; n = 2 and 3 infeasible, others solved with a
   valid placement.
3. Australia map colouring (AIMA): 3 colours solved and valid; 2 colours infeasible; methods agree.
4. Empty initial domain ⇒ `infeasible`, `calls == 0`, `backtracks == 0`.
5. Timeout vs infeasibility: pigeonhole (n + 1 variables, all-different, domain size n) with n = 5 and no
   limit ⇒ `infeasible`; with n = 10, method `bt`, `time_limit_s=0.01` ⇒ `timeout` and
   `assignment == {}`; `time_limit_s=0` on any CSP ⇒ `timeout`.
6. The input CSP's domains are unchanged after solving (deep comparison).
7. Global checks are only evaluated when the assignment touches their scope (count invocations with a
   wrapper; assigning a variable outside the scope must not call it).
8. Agreement on ≥ 100 seeded random graph-colouring CSPs (random graphs, 2–4 colours): all three
   methods return the same status (no time limit) and every solution satisfies all constraints.
9. Unknown method ⇒ `ValueError`.

## 6. Out of scope

`mac` (MS13), anything warehouse-specific. Keep `csp.py` free of scheduling knowledge.

## 7. Definition of Done

```bash
uv run ruff format . && uv run ruff check . && uv run pytest
```

## 8. Hand-off

Write `docs/milestones/MS02-handoff.md`; include a table of the hand-traced counts as produced by your
implementation, then stop.
