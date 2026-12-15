# MS08 hand-off — Battery CSP, independent brute force, agreement test (module M5)

- Date: 2026-12-15
- Agent / model: Antigravity (Gemini)
- Prompt: `docs/antigravity/prompts/MS08-energy-csp-brute-force.md`

## 1. Summary

Implemented the "Base + pin" CSP formulation in `warehouse/scheduling_energy.py` (module M5): task variables `("X", t)` with `direct`/`pre`/`post` modes, charging variables `("Y", r, j)`, unary filters U1–U4, minimal binary constraints C1–C4 (X–X, X–Y, Y–Y station exclusivity with `drop_station` toggle), `drop_battery` delegation to `build_base_csp`, `task_domains` (for MS09 diagnosis steps 1–2), and the chain-battery global check C5 (`activity_of` / `battery_ok`) using precomputed `ActivityCost` caches and the sound partial-assignment rule from spec §8.6 & §10.

Added the seeded `small_energy_instance(seed)` generator to `warehouse/generator.py` (without modifying any frozen Base function), built an independent brute-force oracle and schedule checker in `tests/brute_force.py` with local spec §8.1–§8.2 arithmetic (verified independent via AST in `tests/test_architecture.py`), and proved 100% agreement across 320 seeded random instances (`0..319`) for `bt`, `bt_mrv`, and `bt_mrv_fc`, plus 100-seed checks with `partial_check=False` and `drop_station=True`. All 7 demo cases, Base equivalence across 55 instances, and v1-bug regression tests pass with zero edits to frozen Base files or MS06/MS07 modules.

## 2. Files

| File | Created / Modified | Purpose |
|---|---|---|
| `warehouse/scheduling_energy.py` | Created | Module M5: `xvar`, `yvar`, `task_domains`, `activity_of`, `battery_ok`, `build_energy_csp` (U1–U4, C1–C4, C5) |
| `warehouse/generator.py` | Modified | Added `small_energy_instance(seed)` only (no changes to existing Base generators) |
| `tests/brute_force.py` | Created | Independent oracle `brute_force` and `check_schedule` re-implementing spec §8.1–§8.2 locally |
| `tests/test_architecture.py` | Modified | Added `test_brute_force_oracle_is_independent` AST check |
| `tests/conftest.py` | Modified | Added `v1_regression_legs` fixture only |
| `tests/test_scheduling_energy.py` | Created | Fast tests: demo shapes (`B_max=26`, `B_max=15`), v1-bug regression, Base equivalence (55 instances), 7 demo cases, toggles, C4 X–X/X–Y/Y–Y, validation |
| `tests/test_brute_force_agreement.py` | Created | `@pytest.mark.slow` agreement tests: seeds `0..319` + 5-kind coverage, seeds `0..99` (`partial_check=False` & `drop_station=True`) |
| `docs/milestones/MS08-handoff.md` | Created | This hand-off note |

## 3. Public API added or changed

```python
# warehouse/scheduling_energy.py
def xvar(task_id: str) -> tuple[str, str]: ...
def yvar(robot_id: str, slot: int) -> tuple[str, str, int]: ...
def task_domains(
    instance: Instance,
    legs: LegTable,
    *,
    battery_filter: bool,
    modes: Sequence[str] = ("direct", "pre", "post"),
) -> dict[str, list[tuple[str, int, Activity]]]: ...
def activity_of(
    instance: Instance,
    robot_id: str,
    slot: int,
    assignment: Mapping[Any, Any],
    domains: Mapping[Any, Sequence[Any]],
) -> Activity | None: ...
def battery_ok(
    instance: Instance,
    legs: LegTable,
    robot_id: str,
    assignment: Mapping[Any, Any],
    domains: Mapping[Any, Sequence[Any]],
) -> bool: ...
def build_energy_csp(
    instance: Instance,
    legs: LegTable,
    drop_battery: bool = False,
    drop_station: bool = False,
    *,
    modes: Sequence[str] = ("direct", "pre", "post"),
    partial_check: bool = True,
) -> CSP: ...

# warehouse/generator.py
def small_energy_instance(seed: int) -> Instance: ...

# tests/brute_force.py
def brute_force(
    instance: Instance,
    legs: LegTable,
    *,
    drop_station: bool = False,
) -> tuple[str, Schedule | None]: ...
def check_schedule(
    instance: Instance,
    legs: LegTable,
    schedule: Schedule,
    *,
    drop_station: bool = False,
) -> list[str]: ...
```

## 4. Acceptance criteria

| Criterion (prompt §4–§5) | Evidence (test node id / command output) | Status |
|---|---|---|
| Demo shape (`assignment_energy`, K active, `B_max=26`): 4 X + 6 Y, `\|X_A\|=2`, `\|X_B\|=14`, `\|X_C\|=9`, `\|X_D\|=2`, every Y = `[None, "K"]` | `tests/test_scheduling_energy.py::test_demo_csp_shape_bmax26` | ✅ |
| `B_max=15`: `X_A` and `X_D` empty (U3 only; non-empty under U1–U2), `\|X_B\|=6`, `\|X_C\|=9` | `tests/test_scheduling_energy.py::test_demo_csp_shape_bmax15` | ✅ |
| v1-bug regression unit (`activity_of` & `battery_ok` partial/restricted/complete) | `tests/test_scheduling_energy.py::test_v1_bug_regression_unit` | ✅ |
| v1-bug regression end-to-end: all 3 methods solve with `pre`/`post`; `modes=("direct",)` infeasible | `tests/test_scheduling_energy.py::test_v1_bug_regression_end_to_end[bt..bt_mrv_fc]` | ✅ |
| Base equivalence: demo (+ Slot 1 = 15), figure-2, legacy (+ shelf `(9, 3)`), 50 `generator.base_instance` seeds | `tests/test_scheduling_energy.py::test_base_equivalence_named_and_50_random_instances` | ✅ |
| 7 demo cases statuses across `bt`, `bt_mrv`, `bt_mrv_fc` (Steps 1, 2, 3, 4, 5, 6a, 6b) | `tests/test_scheduling_energy.py::test_seven_demo_cases_statuses[bt..bt_mrv_fc]` | ✅ |
| `drop_station=True` makes Step 6a solved; `drop_battery=True` returns Base CSP; C4 X–X & X–Y conflicts | `tests/test_scheduling_energy.py::test_drop_station_makes_step6a_solved[...]`, `test_drop_battery_returns_base_csp`, `test_c4_xx_and_xy_station_conflicts_and_drop_station` | ✅ |
| `partial_check=False` agrees on 7 demo cases and 50 small instances | `tests/test_scheduling_energy.py::test_partial_check_false_agrees_on_demo_and_50_small_instances` | ✅ |
| Independent oracle AST check: `tests/brute_force.py` does not import `battery`, `scheduling_energy`, `planner` | `tests/test_architecture.py::test_brute_force_oracle_is_independent` | ✅ |
| Slow agreement: seeds `0..319` (`bt`, `bt_mrv`, `bt_mrv_fc`), no timeout, 100% verdict match, `check_schedule` passes, all 5 kinds covered | `tests/test_brute_force_agreement.py::test_brute_force_agreement_320_seeds_and_kind_coverage` (320/320) | ✅ |
| Slow agreement: seeds `0..99` with `partial_check=False` and `drop_station=True` | `tests/test_brute_force_agreement.py::test_brute_force_agreement_100_seeds_partial_check_false`, `test_brute_force_agreement_100_seeds_drop_station` | ✅ |

## 5. Definition of Done output

```text
$ uv run ruff format . && uv run ruff check . && uv run pytest
48 files left unchanged
All checks passed!
........................................................................ [ 21%]
........................................................................ [ 43%]
........................................................................ [ 65%]
........................................................................ [ 87%]
.........................................                                [100%]
329 passed, 3 deselected in 27.35s

$ uv run pytest -m slow
...                                                                      [100%]
3 passed, 329 deselected in 2.70s

$ uv run pytest -v tests/test_scheduling_energy.py tests/test_architecture.py
collected 27 items
tests/test_scheduling_energy.py ......................                   [ 81%]
tests/test_architecture.py .....                                         [100%]
27 passed in 1.17s

$ uv run pytest -v -m slow tests/test_brute_force_agreement.py
collected 3 items
tests/test_brute_force_agreement.py ...                                  [100%]
3 passed in 1.28s
```

### Agreement & coverage numbers (`small_energy_instance`, seeds `0..319`)

- **Total instances checked:** 320 (`0..319`), × 3 methods (`bt`, `bt_mrv`, `bt_mrv_fc`) = 960 CSP solves.
- **Disagreements / timeouts / `check_schedule` failures:** 0 / 0 / 0.
- **Verdict split:** 76 `solved`, 244 `infeasible`.
- **100-seed extra sweeps (`0..99`):** `partial_check=False` matched 100/100 (28 `solved`, 72 `infeasible`); `drop_station=True` matched 100/100 (28 `solved`, 72 `infeasible`).
- **Slow-suite runtime:** `2.70s` via `uv run pytest -m slow` (`1.28s` targeted).

Per-kind coverage across the 76 brute-force solutions (all 5 kinds covered):

| Activity kind | Slot occurrences in BF solutions | Distinct solved instances using kind |
|---|---:|---:|
| `direct` | 124 | 70 |
| `pre` | 48 | 36 |
| `post` | 6 | 6 |
| `charge` | 8 | 8 |
| `idle` | 208 | 76 |

### Seven demo cases (`calls / backtracks`, `data/assignment_energy.json`, A\* legs)

| Step | Setting | Status | `bt` (calls / bt) | `bt_mrv` (calls / bt) | `bt_mrv_fc` (calls / bt) |
|---|---|---|---:|---:|---:|
| 1 | `B_max = 30` | `solved` | 14 / 3 | 11 / 0 | 11 / 0 |
| 2 | `B_max = 26` (K active) | `solved` | 14 / 3 | 20 / 9 | 15 / 4 |
| 3 | `B_max = 15` | `infeasible` | 0 / 0 | 0 / 0 | 0 / 0 |
| 4 | `B_max = 26`, no active station | `infeasible` | 28 / 27 | 13 / 12 | 11 / 10 |
| 5 | Step 4 + `refill = True` | `solved` | 12 / 1 | 11 / 0 | 11 / 0 |
| 6a | `B_max = 26`, `b0(R2) = 22`, K only | `infeasible` | 106 / 105 | 45 / 44 | 19 / 18 |
| 6b | Step 6a + L active | `solved` | 21 / 10 | 32 / 21 | 13 / 2 |

## 6. Deviations from spec / ARCHITECTURE / prompt

None. Two small, backward-compatible additions to note:
- `tests/brute_force.py::check_schedule` accepts an optional keyword `*, drop_station: bool = False` (default `False`) so the same oracle checker can validate relaxed `drop_station=True` CSP solutions without relaxing the default check.
- `warehouse/generator.py::small_energy_instance` draws robot availability with `unavailable_p = 0.1` (always keeping at least 1 slot, matching `base_instance`) and draws `(B_max, b0)` per robot within the prompt's calibrated bounds so unavailable slots and heterogeneous robot batteries are also exercised in the 320-seed agreement suite.

## 7. Known issues / limitations

None. All 329 fast tests and 3 slow agreement tests pass cleanly with zero timeouts.

## 8. Questions for the architect

None.
