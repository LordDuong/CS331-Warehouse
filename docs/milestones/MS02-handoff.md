# MS02 hand-off — Generic CSP solver with global checks (module M3)

- Date: 2026-12-15
- Agent / model: Antigravity (Gemini)
- Prompt: `docs/antigravity/prompts/MS02-csp-solver.md`

## 1. Summary

Implemented Module M3 of the *Smart Warehouse Robot Simulator (Base + pin)*: the problem-independent finite-domain CSP solver in `warehouse/csp.py`. The solver supports `bt` (Backtracking), `bt_mrv` (Backtracking + MRV counting legal values against the current partial assignment per C8, breaking ties by unassigned binary degree then declaration order), and `bt_mrv_fc` (Backtracking + MRV + Forward Checking across both binary constraints and multi-variable partial global checks). Binary constraints are indexed bidirectionally (preserving multiple constraints per pair), global checks are indexed by scope variables in declaration order so out-of-scope assignments never invoke them, domains are copied on write without mutating inputs, and counting/timeout semantics follow spec §14.4 and C7. Added 47 unit tests in `tests/test_csp.py` covering all required benchmarks, exact hand-traced counts, timeout vs. infeasibility, immutability, scope isolation, and 120 seeded random graph-colouring agreement cases.

## 2. Files

| File | Created / Modified | Purpose |
|---|---|---|
| `warehouse/csp.py` | Created | Generic CSP solver (`METHODS`, `solve`) with binary constraints, partial global checks, MRV/degree ordering, forward checking, timeout handling, and Vietnamese docstrings |
| `tests/test_csp.py` | Created | 47 unit tests covering hand-traced counts, N-queens (1..8), Australia map colouring, empty domains, pigeonhole infeasibility/timeout, immutability, scope isolation, 120 random graph-colouring instances, validation, and tie-breaking/edge cases |
| `docs/milestones/MS02-handoff.md` | Created | This hand-off note |

## 3. Public API added or changed

```python
# warehouse/csp.py
METHODS: tuple[str, ...] = ("bt", "bt_mrv", "bt_mrv_fc")

def solve(
    csp: CSP,
    method: str,
    time_limit_s: float | None = 10,
) -> SolveResult: ...
```

## 4. Acceptance criteria

### Hand-traced counts (produced by implementation)

| Benchmark | Method | Status | Calls | Backtracks | Assignment | Expected `(calls, backtracks)` |
|---|---|---|---:|---:|---|---|
| Triangle 2-colouring (`X, Y, Z`, `[1, 2]`) | `bt` | `infeasible` | 5 | 4 | `{}` | `(5, 4)` ✅ |
| Triangle 2-colouring (`X, Y, Z`, `[1, 2]`) | `bt_mrv` | `infeasible` | 5 | 4 | `{}` | `(5, 4)` ✅ |
| Triangle 2-colouring (`X, Y, Z`, `[1, 2]`) | `bt_mrv_fc` | `infeasible` | 3 | 2 | `{}` | `(3, 2)` ✅ |
| Global sum ≤ 3 (`a, b, c`, `[3, 2, 1]`) | `bt` | `solved` | 8 | 4 | `{'a': 1, 'b': 1, 'c': 1}` | `(8, 4)` ✅ |
| Global sum ≤ 3 (`a, b, c`, `[3, 2, 1]`) | `bt_mrv` | `solved` | 8 | 4 | `{'a': 1, 'b': 1, 'c': 1}` | `(8, 4)` ✅ |
| Global sum ≤ 3 (`a, b, c`, `[3, 2, 1]`) | `bt_mrv_fc` | `solved` | 5 | 1 | `{'a': 1, 'b': 1, 'c': 1}` | `(5, 1)` ✅ |
| Global sum ≤ 2 (`a, b, c`, `[3, 2, 1]`) | `bt` | `infeasible` | 4 | 3 | `{}` | `(4, 3)` ✅ |
| Global sum ≤ 2 (`a, b, c`, `[3, 2, 1]`) | `bt_mrv` | `infeasible` | 4 | 3 | `{}` | `(4, 3)` ✅ |
| Global sum ≤ 2 (`a, b, c`, `[3, 2, 1]`) | `bt_mrv_fc` | `infeasible` | 2 | 1 | `{}` | `(2, 1)` ✅ |

### Verification matrix

| Criterion (prompt §4–§5) | Evidence (test node id / command output) | Status |
|---|---|---|
| Exact hand-traced counts (triangle 2-colouring, global sum ≤ 3, global sum ≤ 2) | `tests/test_csp.py::test_hand_traced_triangle_2_coloring`, `test_hand_traced_global_sum_le_3`, `test_hand_traced_global_sum_le_2` (9 parametrised cases) | ✅ |
| N-queens `n = 1..8`: all methods agree; `n = 2, 3` infeasible; valid placements | `tests/test_csp.py::test_n_queens_1_to_8_all_methods_agree` (8 parametrised cases) | ✅ |
| Australia map colouring (AIMA): 3 colours solved & valid; 2 colours infeasible | `tests/test_csp.py::test_australia_map_coloring_3_and_2_colors` | ✅ |
| Empty initial domain ⇒ `infeasible`, `calls == 0`, `backtracks == 0` (C7) | `tests/test_csp.py::test_empty_initial_domain_returns_zero_calls_and_backtracks` (6 parametrised cases) | ✅ |
| Pigeonhole `n = 5` ⇒ `infeasible`; `n = 10`, `bt`, `0.01s` ⇒ `timeout`, `{}`; `time_limit_s=0` ⇒ `timeout` | `tests/test_csp.py::test_pigeonhole_infeasible_vs_timeout`, `test_zero_time_limit_times_out_immediately` | ✅ |
| Input `csp.domains` unchanged after solving (deep comparison) | `tests/test_csp.py::test_input_csp_domains_unchanged_after_solving` | ✅ |
| Global checks only evaluated when assignment touches their scope | `tests/test_csp.py::test_global_check_only_called_when_scope_touched`, `test_global_check_never_called_when_outside_subproblem_fails_first` | ✅ |
| Agreement on ≥ 100 seeded random graph-colouring CSPs (120 instances, 2–4 colours) | `tests/test_csp.py::test_random_graph_coloring_agreement_across_methods` | ✅ |
| Unknown method and invalid CSP structure ⇒ `ValueError` | `tests/test_csp.py::test_unknown_method_raises_value_error`, `test_invalid_csp_structure_raises_value_error` | ✅ |
| Additional coverage: asymmetric/multi binary constraints, MRV legal-value counting (C8), degree tie-breaking, domain-aware FC global check, determinism | `tests/test_csp.py::test_asymmetric_and_multiple_binary_constraints_between_same_pair`, `test_bt_mrv_counts_legal_values_not_raw_domain_size`, `test_degree_tiebreak_in_mrv_and_fc`, `test_global_check_observes_pruned_domains_in_forward_check`, `test_determinism_and_zero_variable_csp` | ✅ |
| Stdlib-only `warehouse/` and layer isolation; allowed file scope | `tests/test_architecture.py` (4 passed); `git status --short` lists only `warehouse/csp.py`, `tests/test_csp.py`, `docs/milestones/MS02-handoff.md` | ✅ |

## 5. Definition of Done output

```text
$ uv run ruff format . && uv run ruff check . && uv run pytest
15 files left unchanged
All checks passed!
........................................................................ [ 44%]
........................................................................ [ 88%]
..................                                                       [100%]
162 passed in 0.44s

$ uv run python -c "... hand-traced counts ..."
Triangle 2-colouring   | bt        | infeasible | calls=5 backtracks=4 assignment={}
Triangle 2-colouring   | bt_mrv    | infeasible | calls=5 backtracks=4 assignment={}
Triangle 2-colouring   | bt_mrv_fc | infeasible | calls=3 backtracks=2 assignment={}
Global sum <= 3        | bt        | solved     | calls=8 backtracks=4 assignment={'a': 1, 'b': 1, 'c': 1}
Global sum <= 3        | bt_mrv    | solved     | calls=8 backtracks=4 assignment={'a': 1, 'b': 1, 'c': 1}
Global sum <= 3        | bt_mrv_fc | solved     | calls=5 backtracks=1 assignment={'a': 1, 'b': 1, 'c': 1}
Global sum <= 2        | bt        | infeasible | calls=4 backtracks=3 assignment={}
Global sum <= 2        | bt_mrv    | infeasible | calls=4 backtracks=3 assignment={}
Global sum <= 2        | bt_mrv_fc | infeasible | calls=2 backtracks=1 assignment={}
```

## 6. Deviations from spec / ARCHITECTURE / prompt

None. (Note: the timeout guard uses `time.perf_counter() >= deadline` instead of strict `>` so that `time_limit_s=0` is guaranteed to time out on the very first recursive call even if two consecutive timer reads occur within the same clock tick.)

## 7. Known issues / limitations

- None.

## 8. Questions for the architect

- None.
