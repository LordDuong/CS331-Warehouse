# MS03 — Base scheduling CSP, plan_base, demo steps (modules M4, M6-Base)

> New Antigravity conversation (Planning mode): `Execute @docs/antigravity/prompts/MS03-base-scheduling-planner.md`

## 0. Read first

- `AGENTS.md`.
- `docs/ARCHITECTURE.md` §4 (`Plan`, `TimetableRow`, `Route`, `Diagnosis`, `DIAGNOSIS_CODES`),
  §5.5, §5.6 (Base part), §5.7, §6 (C3, C4, C11, C12, C14), §11.
- `docs/spec/SPEC-base-pin.md` §2 (B2–B4), §4 (window mapping), §9 ("Trạng thái"), §12.1, §14.3, §15
  (Tab 1 four-step script).
- `docs/spec/ASSIGNMENT.md` — Module 2, Integration, Worked demonstration, Live demonstration sequence.
- Reference only: `legacy/robot-warehouse-simulator/warehouse/scheduling.py`, `planner.py`.

## 1. Preconditions

MS02 approved (tag `ms02`); `uv run pytest` is green.

## 2. Goal

Formulate the Base scheduling problem as a CSP over legs computed by M1, solve it with M3, decode a
timetable, explain infeasibility, provide pure instance-edit helpers, and encode the brief's live demo.

## 3. Files you may create/modify

`warehouse/scheduling.py`, `warehouse/planner.py` (Base functions only), `warehouse/demo.py` (Base part
only), `tests/test_scheduling_base.py`, `tests/test_planner_base.py`, `tests/test_demo_base.py`,
`tests/base_checks.py` (shared test helper), `tests/conftest.py` (fixtures only),
`docs/milestones/MS03-handoff.md`.

## 4. Specification

### 4.1 `warehouse/scheduling.py` (ARCHITECTURE §5.5)

- `round_trip(legs, task_id) -> int | None` = `legs["depot", t].time + legs[t, "depot"].time`
  (`None` if either leg is unreachable).
- `build_base_csp(instance, legs) -> CSP`:
  - variables: task ids in instance order;
  - values `(robot_id, slot)`: robots in instance order, slots ascending;
  - unary U1/U2: robot eligible, robot available in the slot, `e_t ≤ j ≤ l_t`, `round_trip ≤ L_j`;
  - C1 `(r, j)` differ — only for task pairs whose domains share at least one `(r, j)`;
  - C2 for every `u` in `t.after`: `slot(u) < slot(t)` (constraint on `(u, t)`).

### 4.2 `warehouse/planner.py` — Base part (ARCHITECTURE §5.6)

`plan_base(instance, algo="astar", method="bt_mrv_fc", time_limit_s=10) -> Plan`:
1. `legs = build_leg_table(instance, algo)`, timed separately → `stats["legs_time_ms"]`.
2. `csp = build_base_csp(instance, legs)`; `res = solve(csp, method, time_limit_s)`.
3. Solved ⇒ timetable: one `TimetableRow` per (slot, robot) — slots ascending, robots in instance
   order. Task rows: `activity="task"`, `mode="direct"`, `station=None`, `start=T_j`,
   `end=T_j + round_trip`, `charge_minutes=0`, batteries `None`. Idle rows: `activity="idle"`,
   `task_id=None`, `mode="none"`, `end=start`. Routes: `(robot, slot) -> Route(cells, None)` with
   `cells = legs["depot", t].path + legs[t, "depot"].path[1:]`; idle ⇒ `Route(())`.
4. Infeasible ⇒ `timetable=()`, `routes={}`, `diagnosis = explain_base_infeasibility(...)`.
   Timeout ⇒ `diagnosis = Diagnosis("inconclusive", None, (), "<Vietnamese message>")`.
5. `stats`: `algo, method, calls, backtracks, time_ms, legs_time_ms, n_variables, n_values`
   (sum of domain sizes).

`explain_base_infeasibility(instance, legs, csp) -> Diagnosis`:
- **every** task with an empty domain, in instance order (never only the first one) ⇒
  `code="task_domain_empty"`, `tasks=(...)`, message in Vietnamese with one reason per task: no path to
  the pickup; or the round trip (minutes) exceeds every allowed slot in its window (name the slots and
  lengths); or no eligible robot is available in the window. Example for Slot 1 = 15: `tasks == ("A",
  "D")`; A's reason contains `16` and `15` (window [1, 1]); D's reason contains `16`, `15` and `12`
  (window [1, 2], slots of 15 and 12 minutes). This mirrors battery step 2, which lists A and D for
  B_max = 15 (spec §12.2, Appendix B item 9).
- otherwise ⇒ `code="pairwise_conflict"`, message explaining that every task has candidate values but
  C1 (one task per robot per slot) and C2 (precedence) cannot hold together.

`feasible_slots(instance, legs)` and `round_trip_table(instance, legs)` exactly as ARCHITECTURE §5.6
(rows `{"task", "outward", "return", "round_trip", "feasible_slots"}`; `None` for unreachable legs).

Edits — pure functions returning a **new, re-validated** `Instance` (`dataclasses.replace`, then
`instance_io.from_dict(instance_io.to_dict(new))` so every loader rule applies; invalid edits raise
`InstanceError`; the input instance is never modified):
`with_slot_length(instance, slot, minutes)`, `with_cell(instance, cell, char)`,
`with_robot_availability(instance, robot_id, slots)`, `with_task(instance, task_id, **changes)`
(allowed keys: `pickup`, `eligible`, `window`, `after`).

### 4.3 `warehouse/demo.py` — Base part (ARCHITECTURE §5.7)

`DemoStep` dataclass, `base_default()` (loads `data/assignment_instance.json`, path resolved from the
module file), and `BASE_STEPS` (Vietnamese titles/notes; each `apply` starts from the **default**
instance):

| id | title (VI) | apply | expect |
|---|---|---|---|
| `base-1` | Nạp kho mẫu, tính đường cho mọi task | identity | solved |
| `base-2` | Xếp lịch khả thi, vẽ từng chuyến trong slot | identity | solved |
| `base-3` | Đổi Slot 1 từ 16 xuống 15 phút | `with_slot_length(1, 15)` | infeasible, `task_domain_empty`, tasks `("A", "D")` |
| `base-4a` | Khôi phục Slot 1; R1 nghỉ Slot 2 | `with_robot_availability("R1", [1, 3])` | solved |
| `base-4b` | Khôi phục Slot 1; đặt kệ tại (6, 6) | `with_cell((6, 6), "#")` | infeasible, `task_domain_empty`, tasks `("A",)` |

No expected numbers inside algorithm code; expectations live only in `DemoStep` fields and tests.

## 5. Required tests

`tests/base_checks.py`: `assert_valid_base_plan(instance, plan)` — independent checks: each task
exactly once; `(robot, slot)` unique; eligibility; availability; window; precedence (strictly earlier
slot); `end - start == round trip` recomputed from the leg paths with `Grid.tau`; `end ≤ slot end`;
exactly one row per (robot, slot); idle rows have `mode == "none"`.

`tests/test_scheduling_base.py`
- demo domains (A* legs): A `[(R1,1), (R2,1)]`; B 6 values (both robots × slots 1–3); C
  `[(R2,1), (R2,2), (R2,3)]`; D `[(R1,1), (R2,1)]`;
- a C2 constraint links A → B; C1 constraints only between overlapping domains;
- an unreachable task has an empty domain; with BFS legs (A and D round trips 24) the domains of A and
  D are empty.

`tests/test_planner_base.py`
- demo solved with each method; `assert_valid_base_plan` passes; row count = 2 robots × 3 slots;
- `round_trip_table(demo)` = A (8, 8, 16, [1]), B (6, 6, 12, [2, 3]), C (4, 4, 8, [1, 2, 3]),
  D (8, 8, 16, [1]);
- Slot 1 = 15 ⇒ infeasible for every method; diagnosis `task_domain_empty`, tasks `("A", "D")`, message
  contains `16`, `15` and `12`;
- durations come from legs: `with_cell((6, 6), "#")` + `with_slot_length(1, 20)` ⇒ solved and A's row
  has `end - start == 20`;
- figure-2 instance solved; legacy instance solved; legacy + shelf at `(9, 3)` ⇒ infeasible with
  tasks `("C",)` (C round trip 22 > 20);
- `plan_base(demo, algo="bfs")` ⇒ infeasible, tasks `("A", "D")` (both round trips 24) — documents why
  the UI warns;
- `time_limit_s=0` ⇒ status `timeout`, diagnosis code `inconclusive`;
- edits: `with_cell(demo, depot, "#")` raises `InstanceError`; the original instance is unchanged;
  `with_task(..., window=(1, 2))` works; unknown keys raise `ValueError`.

`tests/test_demo_base.py`: every `BASE_STEPS` item produces its expected status/code/tasks for all
three methods; in `base-4a` R1 has no task in slot 2.

## 6. Out of scope

Battery, stations, energy plans, UI. Do not modify `csp.py`, `search.py`, `grid.py`.

## 7. Definition of Done

```bash
uv run ruff format . && uv run ruff check . && uv run pytest
uv run python -c "
from warehouse.demo import base_default
from warehouse.planner import plan_base
p = plan_base(base_default()); print(p.status, p.stats['calls'], p.stats['backtracks'])
for r in p.timetable: print(r.slot, r.robot, r.activity, r.task_id, r.start, r.end)"
```

## 8. Hand-off

Write `docs/milestones/MS03-handoff.md` (include the timetable printed above), then stop.
