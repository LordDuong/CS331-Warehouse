# MS09 hand-off — `plan_energy`, timetable with charging, 5-step diagnosis, independent validator (module M6)

- Date: 2026-12-15
- Agent / model: Antigravity (Gemini)
- Prompt: `docs/antigravity/prompts/MS09-plan-energy-diagnosis.md`

## 1. Summary

Implemented the "Base + pin" planner layer in `warehouse/planner.py` (module M6): `plan_energy` (enforcing `algo ∈ {"ucs", "astar"}` and `energy_enabled`, decoding X/Y assignments into per-(slot, robot) `TimetableRow`s via `battery.transition`, concatenating `Route(cells, charge_at)` paths from M1 legs, and recording `n_x_vars`/`n_y_vars`), the 5-step relaxation diagnosis (`diagnose_detail` / `diagnose`, without ever importing or calling `search_energy`), the display/Gantt helpers (`mode_table`, `activity_segments`), and all 5 pure loader-revalidated battery edit helpers (`with_battery`, `with_station_active`, `with_station_cell`, `with_refill`, `with_charge_params`).

Added `energy_default()`, the 7 Tab-2 demo scenarios (`ENERGY_STEPS`), and the 5 threshold/station-distance checkpoints (`ENERGY_CHECKPOINTS`) in `warehouse/demo.py` (with an optional backward-compatible `expect_no_stations: bool = False` field on `DemoStep`). Built an independent cell-by-cell oracle in `tests/schedule_validator.py` (AST-verified independent in `tests/test_architecture.py`) validating both Base and battery plans, and verified all acceptance criteria across 64 new tests with zero edits to frozen Base functions or MS06–MS08 modules.

## 2. Files

| File | Created / Modified | Purpose |
|---|---|---|
| `warehouse/planner.py` | Modified | Added `plan_energy`, `diagnose_detail`, `diagnose`, `mode_table`, `activity_segments`, `with_battery`, `with_station_active`, `with_station_cell`, `with_refill`, `with_charge_params` (frozen Base functions untouched) |
| `warehouse/demo.py` | Modified | Added `expect_no_stations: bool = False` on `DemoStep`, `energy_default`, `ENERGY_STEPS` (7 steps), `ENERGY_CHECKPOINTS` (5 checkpoints); frozen Base steps untouched |
| `tests/schedule_validator.py` | Created | Independent cell-by-cell plan oracle `validate_plan(instance, plan) -> list[str]` for Base and battery plans |
| `tests/test_architecture.py` | Modified | Added `test_schedule_validator_is_independent` AST guard only |
| `tests/test_schedule_validator.py` | Created | Valid demo plans + corruption tests (wrong `battery_end`, continuity, shelf traversal, station conflict, missing task, precedence, non-station/inactive charging, battery `< μ`, `pre`/`post` order, Base corruptions) |
| `tests/test_planner_energy.py` | Created | Validator checks on demo/regression/50 random seeds/Base-equivalent plans, Step-2 exact timetable & `activity_segments`, Base equivalence, error/timeout handling, `mode_table`, all 5 diagnosis steps + timeout, battery edit purity & validation |
| `tests/test_demo_energy.py` | Created | All 7 `ENERGY_STEPS` across `bt`/`bt_mrv`/`bt_mrv_fc`, all 5 `ENERGY_CHECKPOINTS` with `bt_mrv_fc`, `diagnose() == diagnose_detail().message` |
| `docs/milestones/MS09-handoff.md` | Created | This hand-off note |

## 3. Public API added or changed

```python
# warehouse/planner.py
def plan_energy(
    instance: Instance,
    algo: str = "astar",
    method: str = "bt_mrv_fc",
    time_limit_s: float | None = 10,
) -> Plan: ...
def diagnose_detail(
    instance: Instance,
    legs: LegTable,
    method: str = "bt_mrv_fc",
    time_limit_s: float | None = 10,
) -> Diagnosis: ...
def diagnose(
    instance: Instance,
    legs: LegTable,
    method: str = "bt_mrv_fc",
    time_limit_s: float | None = 10,
) -> str: ...
def mode_table(instance: Instance, legs: LegTable) -> list[dict[str, Any]]: ...
def activity_segments(
    instance: Instance,
    legs: LegTable,
    row: TimetableRow,
) -> list[dict[str, Any]]: ...
def with_battery(
    instance: Instance,
    *,
    B_max: int | None = None,
    b0: int | None = None,
    robot_id: str | None = None,
) -> Instance: ...
def with_station_active(instance: Instance, station_id: str, active: bool) -> Instance: ...
def with_station_cell(instance: Instance, station_id: str, cell: Cell) -> Instance: ...
def with_refill(instance: Instance, on: bool) -> Instance: ...
def with_charge_params(
    instance: Instance,
    *,
    rho: int | None = None,
    mu: int | None = None,
) -> Instance: ...

# warehouse/demo.py
# DemoStep extended with trailing default field: expect_no_stations: bool = False
def energy_default() -> Instance: ...
ENERGY_STEPS: tuple[DemoStep, ...]
ENERGY_CHECKPOINTS: tuple[DemoStep, ...]

# tests/schedule_validator.py
def validate_plan(instance: Instance, plan: Plan) -> list[str]: ...
```

## 4. Acceptance criteria

| Criterion (prompt §4–§5) | Evidence (test node id / command output) | Status |
|---|---|---|
| `validate_plan` independent oracle (AST guard; catches all required corruptions + passes valid Base/energy plans) | `tests/test_architecture.py::test_schedule_validator_is_independent`, `tests/test_schedule_validator.py` (10 passed) | ✅ |
| Solved plans pass `validate_plan`: demo steps 1, 2, 5, 6b; v1 regression; 50 `small_energy_instance` seeds; Base-equivalent instances | `tests/test_planner_energy.py::test_solved_demo_steps_pass_validator_all_methods`, `test_v1_regression_plan_energy_passes_validator`, `test_50_small_energy_instances_solved_plans_pass_validator`, `test_base_equivalence_at_plan_level` | ✅ |
| Step 2 exact values (B in slot 3 `14 → 2`; B's robot `charge` at K in slot 2 `10 → 14`, `charge_minutes=8`, `end-start=12`; `activity_segments` `[16,18]/[18,26]/[26,28]`) | `tests/test_planner_energy.py::test_step_2_exact_timetable_and_activity_segments[bt..bt_mrv_fc]`, `test_activity_segments_pre_and_zero_charge_omitted` | ✅ |
| Plan-level Base equivalence (`B_max = b0 = 10**6`, no active station) vs `plan_base` on demo, figure-2, legacy | `tests/test_planner_energy.py::test_base_equivalence_at_plan_level` | ✅ |
| `plan_energy` rejects non-optimal `algo` and energy-disabled instances; `time_limit_s=0` ⇒ `timeout` + `inconclusive`; `stats` includes `n_x_vars`, `n_y_vars` | `tests/test_planner_energy.py::test_plan_energy_validation_ucs_and_timeout`, `test_solved_demo_steps_pass_validator_all_methods` | ✅ |
| `mode_table` on demo matches `(A, direct) τ 16 [1]`, `(A, pre K) τ 20 []`, `(B, pre K) τ 16 [1, 3]`, `(C, post K) τ 12 [1, 2, 3]` | `tests/test_planner_energy.py::test_mode_table_on_demo_and_unreachable` | ✅ |
| 5-step diagnosis never imports `search_energy`; all 5 steps + `no_stations` + timeout `inconclusive`; `diagnose() == diagnose_detail().message` | `tests/test_architecture.py::test_planner_does_not_import_search_energy`, `tests/test_planner_energy.py::test_all_five_diagnosis_steps_and_timeout` | ✅ |
| Pure, re-validated battery edit helpers (`with_battery`, `with_station_active`, `with_station_cell`, `with_refill`, `with_charge_params`) | `tests/test_planner_energy.py::test_battery_edit_helpers_are_pure_and_revalidated` | ✅ |
| All 7 `ENERGY_STEPS` match across `bt`, `bt_mrv`, `bt_mrv_fc`; all 5 `ENERGY_CHECKPOINTS` match with `bt_mrv_fc` | `tests/test_demo_energy.py` (28 passed) + §5 acceptance script output | ✅ |

## 5. Definition of Done output

```text
$ uv run ruff format . && uv run ruff check . && uv run pytest
52 files left unchanged
All checks passed!
........................................................................ [ 18%]
........................................................................ [ 36%]
........................................................................ [ 54%]
........................................................................ [ 73%]
........................................................................ [ 91%]
.................................                                        [100%]
393 passed, 3 deselected in 26.41s

$ uv run pytest -m slow
...                                                                      [100%]
3 passed, 393 deselected in 2.52s

$ uv run pytest -v tests/test_architecture.py tests/test_schedule_validator.py tests/test_planner_energy.py tests/test_demo_energy.py
collected 69 items
tests/test_architecture.py ......                                        [  8%]
tests/test_schedule_validator.py ..........                              [ 23%]
tests/test_planner_energy.py .........................                   [ 59%]
tests/test_demo_energy.py ............................                   [100%]
69 passed in 0.71s

$ uv run python -c "
from warehouse.demo import ENERGY_STEPS, energy_default
from warehouse.planner import plan_energy
for s in ENERGY_STEPS:
    p = plan_energy(s.apply(energy_default()))
    print(s.id, p.status, p.diagnosis.code if p.diagnosis else '-', p.diagnosis.tasks if p.diagnosis else '')"
energy-1 solved -
energy-2 solved -
energy-3 infeasible task_battery ('A', 'D')
energy-4 infeasible chain_battery ()
energy-5 solved -
energy-6a infeasible station_shortage ()
energy-6b solved -
```

### Step-2 (`energy-2`, `B_max = 26`, K active) timetable

| Slot | Robot | Activity | Task | Mode | Station | Start–End (min) | Charge (min) | Battery |
|---:|---|---|---|---|---|---:|---:|---:|
| 1 | R1 | `task` | `A` | `direct` | `None` | 0–16 | 0 | 26 → 10 |
| 1 | R2 | `task` | `D` | `direct` | `None` | 0–16 | 0 | 26 → 10 |
| 2 | R1 | `charge` | `None` | `none` | `K` | 16–28 | 8 | 10 → 14 |
| 2 | R2 | `task` | `C` | `direct` | `None` | 16–24 | 0 | 10 → 2 |
| 3 | R1 | `task` | `B` | `direct` | `None` | 28–40 | 0 | 14 → 2 |
| 3 | R2 | `idle` | `None` | `none` | `None` | 28–28 | 0 | 2 → 2 |

`activity_segments` for `(R1, slot 2)` charge row:
`[{'kind': 'travel', 'start': 16, 'end': 18}, {'kind': 'charge', 'start': 18, 'end': 26}, {'kind': 'travel', 'start': 26, 'end': 28}]`.

## 6. Deviations from spec / ARCHITECTURE / prompt

Minor backward-compatible design notes (approved in the implementation plan):
- Added trailing default field `expect_no_stations: bool = False` to `DemoStep` in `warehouse/demo.py` so `ENERGY_STEPS` (`energy-4`) and `ENERGY_CHECKPOINTS` (`no-station-27`) carry their `no_stations` expectation cleanly while remaining 100% compatible with `BASE_STEPS` and `ui/tab_base.py`.
- In `diagnose_detail`, Step 4 (`drop_station=True`) is skipped when `not instance.active_stations()`, since C4 adds zero constraints when `K = ∅` and `drop_station=True` produces an identical CSP; execution proceeds directly to Step 5 (`chain_battery`, `no_stations=True`).
- On `v1_regression_instance`, `pre(t, k)` and `post(t, k)` have symmetric costs (`τ = 4, E1 = 2, E2 = 2, Δ = 16, b_end = 17`) and `task_activities` orders `pre` before `post`, so `plan_energy` selects `pre(t, k)` in slot 1 (validated cleanly by `validate_plan`).

## 7. Known issues / limitations

None. All 393 fast tests and 3 slow agreement tests pass cleanly with zero ruff issues and no changes to frozen Base functions or MS06–MS08 modules.

## 8. Questions for the architect

None.
