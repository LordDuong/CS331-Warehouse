# MS03 hand-off — Base scheduling CSP, `plan_base`, demo steps (modules M4, M6-Base)

- Date: 2026-12-15
- Agent / model: Antigravity (Gemini)
- Prompt: `docs/antigravity/prompts/MS03-base-scheduling-planner.md`

## 1. Summary

Implemented Module M4 (`warehouse/scheduling.py`), the Base portion of Module M6 (`warehouse/planner.py`), and the Base demo scenarios (`warehouse/demo.py`). `build_base_csp` formulates the Base scheduling problem strictly from the `LegTable` produced by M1 with unary U1/U2 domain filtering, overlap-only C1 conflict constraints, and C2 precedence constraints. `plan_base` integrates M1, M4, and M3, decodes a complete `(slot, robot)` timetable including idle rows and concatenated round-trip `Route` paths, explains Base infeasibility with structured `Diagnosis` objects (listing every empty-domain task with specific Vietnamese reasons, or reporting `pairwise_conflict`), distinguishes `timeout` as `inconclusive`, provides `feasible_slots` and `round_trip_table`, and exposes pure re-validated `with_*` instance-edit helpers. `warehouse/demo.py` encodes `base_default()` and the five-step `BASE_STEPS` sequence (`base-1`, `base-2`, `base-3`, `base-4a`, `base-4b`). Added an independent Base plan validator (`tests/base_checks.py`) and 42 new tests across scheduling, planner, and demo suites (204 total passing).

## 2. Files

| File | Created / Modified | Purpose |
|---|---|---|
| `warehouse/scheduling.py` | Created | M4 Base CSP formulation: `round_trip`, `build_base_csp` |
| `warehouse/planner.py` | Created | M6 Base planner: `plan_base`, `explain_base_infeasibility`, `feasible_slots`, `round_trip_table`, and pure re-validated edits (`with_slot_length`, `with_cell`, `with_robot_availability`, `with_task`) |
| `warehouse/demo.py` | Created | `DemoStep`, `base_default`, and `BASE_STEPS` (`base-1`..`base-4b`) |
| `tests/base_checks.py` | Created | Independent Base plan oracle `assert_valid_base_plan(instance, plan)` recomputing round trips directly via `Grid.tau` |
| `tests/conftest.py` | Modified | Added shared `base_legs` fixture (`build_leg_table(base_instance, "astar")`) |
| `tests/test_scheduling_base.py` | Created | 8 unit tests for `round_trip` and `build_base_csp` (demo domains, C1 overlap filter, C2 precedence, unreachable task, BFS legs, duplicate `after`) |
| `tests/test_planner_base.py` | Created | 14 unit tests for `plan_base`, `round_trip_table`, `feasible_slots`, `explain_base_infeasibility`, timeout vs infeasible, figure2/legacy instances, and pure `with_*` edits |
| `tests/test_demo_base.py` | Created | 20 unit tests verifying `base_default` and every `BASE_STEPS` entry across `bt`, `bt_mrv`, and `bt_mrv_fc` |
| `docs/milestones/MS03-handoff.md` | Created | This hand-off note |

## 3. Public API added or changed

```python
# warehouse/scheduling.py
def round_trip(legs: LegTable, task_id: str) -> int | None: ...
def build_base_csp(instance: Instance, legs: LegTable) -> CSP: ...

# warehouse/planner.py
def plan_base(
    instance: Instance,
    algo: str = "astar",
    method: str = "bt_mrv_fc",
    time_limit_s: float | None = 10,
) -> Plan: ...
def explain_base_infeasibility(instance: Instance, legs: LegTable, csp: CSP) -> Diagnosis: ...
def feasible_slots(instance: Instance, legs: LegTable) -> dict[str, list[int]]: ...
def round_trip_table(instance: Instance, legs: LegTable) -> list[dict[str, Any]]: ...
def with_slot_length(instance: Instance, slot: int, minutes: int) -> Instance: ...
def with_cell(instance: Instance, cell: Cell, char: str) -> Instance: ...
def with_robot_availability(instance: Instance, robot_id: str, slots: Iterable[int]) -> Instance: ...
def with_task(instance: Instance, task_id: str, **changes: Any) -> Instance: ...

# warehouse/demo.py
@dataclass(frozen=True)
class DemoStep:
    id: str
    title: str
    apply: Callable[[Instance], Instance]
    expect_status: str
    expect_code: str | None = None
    expect_tasks: tuple[str, ...] = ()
    note: str = ""

def base_default() -> Instance: ...
BASE_STEPS: tuple[DemoStep, ...]
```

## 4. Acceptance criteria

| Criterion (prompt §4–§5) | Evidence (test node id / command output) | Status |
|---|---|---|
| `round_trip` & `build_base_csp` demo domains (A 2, B 6, C 3, D 2), C2 A→B, C1 only on overlapping domains, unreachable empty domain, BFS empties A & D | `tests/test_scheduling_base.py` (8 passed: `test_round_trip_demo_astar`, `test_round_trip_returns_none_if_either_leg_unreachable`, `test_build_base_csp_demo_domains`, `test_build_base_csp_c2_links_a_to_b`, `test_build_base_csp_c1_only_between_overlapping_domains`, `test_build_base_csp_unreachable_task_has_empty_domain`, `test_build_base_csp_bfs_legs_empties_a_and_d_domains`, `test_build_base_csp_deduplicates_after_entries`) | ✅ |
| Independent oracle `assert_valid_base_plan` checking all Base invariants and recomputing round trips from leg paths via `Grid.tau` | `tests/base_checks.py::assert_valid_base_plan` invoked across `test_planner_base.py` and `test_demo_base.py` | ✅ |
| Demo solved with `bt`, `bt_mrv`, `bt_mrv_fc`; 2×3 rows; all `stats` keys present | `tests/test_planner_base.py::test_plan_base_demo_solved_all_methods` (3 parametrized cases) | ✅ |
| `round_trip_table(demo)` = A (8,8,16,[1]), B (6,6,12,[2,3]), C (4,4,8,[1,2,3]), D (8,8,16,[1]); unreachable `None`; cycle-safe `feasible_slots` | `tests/test_planner_base.py::test_round_trip_table_demo`, `test_round_trip_table_unreachable_and_feasible_slots_cycle` | ✅ |
| Slot 1 = 15 ⇒ infeasible for all 3 methods, `task_domain_empty`, `tasks=("A", "D")`, message contains `16`, `15`, `12` | `tests/test_planner_base.py::test_slot_1_15_infeasible_all_methods` (3 parametrized cases) | ✅ |
| Durations come from legs (`with_cell((6, 6), "#")` + `with_slot_length(1, 20)` ⇒ solved, A duration == 20) | `tests/test_planner_base.py::test_durations_come_from_legs_not_hardcoded` | ✅ |
| Figure-2 solved; legacy solved; legacy + shelf at `(9, 3)` ⇒ infeasible with `tasks=("C",)` (round trip 22 > 20) | `tests/test_planner_base.py::test_figure2_and_legacy_instances_and_legacy_shelf_9_3` | ✅ |
| `plan_base(demo, algo="bfs")` ⇒ infeasible, `tasks=("A", "D")` (both round trips 24) | `tests/test_planner_base.py::test_plan_base_with_bfs_is_infeasible_on_demo` | ✅ |
| `time_limit_s=0` ⇒ `status="timeout"`, `diagnosis.code="inconclusive"` | `tests/test_planner_base.py::test_plan_base_time_limit_zero_returns_timeout` | ✅ |
| Infeasibility diagnosis covers unreachable, no available eligible robot, slot-length overflow, and `pairwise_conflict` | `tests/test_planner_base.py::test_explain_base_infeasibility_unreachable_availability_and_pairwise` | ✅ |
| Pure re-validated edits (`with_slot_length`, `with_cell`, `with_robot_availability`, `with_task`): `InstanceError` on depot shelf/invalid edits, `ValueError` on unknown keys, original unchanged | `tests/test_planner_base.py::test_edits_are_pure_and_validate_rules` | ✅ |
| `BASE_STEPS` match expected status/code/tasks for all 3 methods; `base-4a` leaves R1 idle in slot 2 | `tests/test_demo_base.py` (20 passed) | ✅ |
| Layer isolation: stdlib-only `warehouse/`, `planner.py` does not import `search_energy`, no forbidden libraries | `tests/test_architecture.py` (4 passed) | ✅ |

## 5. Definition of Done output

```text
$ uv run ruff format . && uv run ruff check . && uv run pytest
22 files left unchanged
All checks passed!
........................................................................ [ 35%]
........................................................................ [ 70%]
............................................................             [100%]
204 passed in 0.49s

$ uv run python -c "
from warehouse.demo import base_default
from warehouse.planner import plan_base
p = plan_base(base_default()); print(p.status, p.stats['calls'], p.stats['backtracks'])
for r in p.timetable: print(r.slot, r.robot, r.activity, r.task_id, r.start, r.end)"
solved 5 0
1 R1 task A 0 16
1 R2 task D 0 16
2 R1 task B 16 28
2 R2 task C 16 24
3 R1 idle None 28 28
3 R2 idle None 28 28
```

## 6. Deviations from spec / ARCHITECTURE / prompt

None. (Both pre-implementation questions—`("A", "D")` for Slot 1 = 15 and `"round_trip"` as the `round_trip_table` key—were confirmed by the architect and aligned in `docs/ARCHITECTURE.md`, `docs/CODEBASE.md`, and `docs/antigravity/prompts/MS03-base-scheduling-planner.md`.)

## 7. Known issues / limitations

- None.

## 8. Questions for the architect

- None.

## Fix round 1

- Prompt: `docs/antigravity/fixes/MS03-fix-1.md`
- Changes:
  - `warehouse/planner.py` (`explain_base_infeasibility`, `task_domain_empty` branch): replaced the single-line `"; "`-joined message (which produced `)).; Task D:`) with a multi-line message consisting of the header line `Không thể xếp lịch: có task không còn cặp (robot, slot) hợp lệ.` followed by one `- Task <id>: ...` line per empty-domain task joined by `"\n"`, with no `.;` or `..` anywhere. Left `code`, `step`, `tasks`, `pairwise_conflict`, and timeout messages unchanged.
  - `tests/test_planner_base.py`: added exact three-line message assertion for `base-3` (Slot 1 = 15) across all three CSP methods, plus multi-line header/bullet/`.;`/`..` format checks in `test_figure2_and_legacy_instances_and_legacy_shelf_9_3` and `test_explain_base_infeasibility_unreachable_availability_and_pairwise`, keeping all existing assertions.
- Definition of Done output:

```text
$ uv run ruff format . && uv run ruff check . && uv run pytest
22 files left unchanged
All checks passed!
........................................................................ [ 35%]
........................................................................ [ 70%]
............................................................             [100%]
204 passed in 0.47s

$ uv run python -c "from warehouse.demo import BASE_STEPS, base_default; from warehouse.planner import plan_base; print(plan_base(BASE_STEPS[2].apply(base_default())).diagnosis.message)"
Không thể xếp lịch: có task không còn cặp (robot, slot) hợp lệ.
- Task A: cần 16 phút đi-về, dài hơn mọi slot dùng được trong cửa sổ [1, 1]: Slot 1 (15 phút).
- Task D: cần 16 phút đi-về, dài hơn mọi slot dùng được trong cửa sổ [1, 2]: Slot 1 (15 phút), Slot 2 (12 phút).
```
