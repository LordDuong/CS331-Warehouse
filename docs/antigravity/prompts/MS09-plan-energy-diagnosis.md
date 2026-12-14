# MS09 — plan_energy, timetable with charging, 5-step diagnosis, independent validator (module M6)

> New Antigravity conversation (Planning mode): `Execute @docs/antigravity/prompts/MS09-plan-energy-diagnosis.md`

## 0. Read first

- `AGENTS.md`.
- `docs/ARCHITECTURE.md` §4 (`Plan`, `TimetableRow`, `Route`, `Diagnosis`), §5.6 (MS09 part), §5.7,
  §6 (C3, C4, C11, C12), §7 (validator), §11 (scenario table, thresholds, station-distance checkpoints).
- `docs/spec/SPEC-base-pin.md` §9 (outputs and diagnosis), §12 (demo instance and 7 situations),
  §14.3, §15 (Tab 2 six-step script).

## 1. Preconditions

MS08 approved (tag `ms08`); `uv run pytest` and `uv run pytest -m slow` are green.

## 2. Goal

Turn battery-CSP solutions into timetables (charging minutes, battery at start/end of each slot,
routes with the charging point), explain infeasibility with the 5 relaxation steps, provide the battery
edit helpers and the Tab-2 demo scenarios, and prove every returned plan correct with a validator that
replays routes cell by cell.

## 3. Files you may create/modify

`warehouse/planner.py` (**add** battery functions; Base functions are frozen), `warehouse/demo.py`
(**add** `energy_default`, `ENERGY_STEPS`, `ENERGY_CHECKPOINTS`), `tests/schedule_validator.py`,
`tests/test_schedule_validator.py`, `tests/test_planner_energy.py`, `tests/test_demo_energy.py`,
`tests/test_architecture.py` (validator-independence assertion only), `tests/conftest.py` (fixtures only),
`docs/milestones/MS09-handoff.md`.

## 4. Specification

### 4.1 `plan_energy(instance, algo="astar", method="bt_mrv_fc", time_limit_s=10) -> Plan`

1. `ValueError` if `algo ∉ {"ucs", "astar"}` (C12) or `not instance.energy_enabled`.
2. Legs (timed separately), `build_energy_csp(instance, legs)`, `solve(...)`.
3. Solved ⇒ for each slot j (ascending) and robot r (instance order) determine the activity: the X
   value on `(r, j)`, else `charge(Y(r, j))`, else idle. Replay batteries per robot with
   `battery.transition` (b starts at `b0`; `refill` resets to `B_max` at each slot start):

   | activity | `activity` | `mode` | `station` |
   |---|---|---|---|
   | direct/pre/post(t[, k]) | `"task"` | kind | k or None |
   | charge(k) | `"charge"` | `"none"` | k |
   | idle | `"idle"` | `"none"` | None |

   `start = T_j`, `end = T_j + duration`, `charge_minutes = Δ`, `battery_start = b`,
   `battery_end = F_a(b)`. Routes `(r, j) -> Route(cells, charge_at)` built from leg paths
   (`P(u, v)` = `legs[u, v].path`):
   direct `P(d,p) + P(p,d)[1:]`; pre `P(d,k) + P(k,p)[1:] + P(p,d)[1:]`, `charge_at = len(P(d,k)) − 1`;
   post `P(d,p) + P(p,k)[1:] + P(k,d)[1:]`, `charge_at = len(P(d,p)) + len(P(p,k)) − 2`;
   charge `P(d,k) + P(k,d)[1:]`, `charge_at = len(P(d,k)) − 1`; idle `()`.
4. Infeasible ⇒ `diagnosis = diagnose_detail(instance, legs, method, time_limit_s)`; timeout ⇒
   `Diagnosis("inconclusive", None, (), message)`.
5. `stats` as Base plus `n_x_vars`, `n_y_vars`.

### 4.2 Diagnosis (spec §9) — never calls `search_energy`

`diagnose_detail(instance, legs, method, time_limit_s) -> Diagnosis`, stop at the first match:

| step | test | `code` | `tasks` |
|---|---|---|---|
| 1 | `task_domains(battery_filter=False)` has empty domains | `task_time_or_base` | all such tasks |
| 2 | `task_domains(battery_filter=True)` has domains that are empty only now | `task_battery` | all such tasks |
| 3 | `solve(build_base_csp(...))` infeasible | `base_infeasible` | () |
| 4 | `solve(build_energy_csp(..., drop_station=True))` solved | `station_shortage` | () |
| 5 | otherwise | `chain_battery`, `no_stations = not instance.active_stations()` | () |

A timeout in step 3 or 4 ⇒ `inconclusive`. Vietnamese messages paraphrasing §9 ("thiếu thời gian…",
"task … cần nhiều pin hơn khả năng dù có sạc", "nguyên nhân thuộc Base…", "thiếu trạm sạc…",
"thiếu pin theo chuỗi slot", plus "không có trạm sạc nào" when `no_stations`).
`diagnose(...)` returns `diagnose_detail(...).message`.

### 4.3 Other planner additions

- `mode_table(instance, legs) -> list[dict]`: for each task and each activity of
  `battery.task_activities`: `task, mode, station, tau, E1, E2, fits_slots` (slots j in the window with
  `tau ≤ L_j`).
- `activity_segments(instance, legs, row) -> list[dict]` with keys `kind ∈ {"travel", "charge"}`,
  `start`, `end`: direct `[travel start→end]`; pre: travel `T(d,k)`, charge `Δ`, travel rest; post:
  travel `T(d,p)+T(p,k)`, charge `Δ`, travel `T(k,d)`; charge: travel `T(d,k)`, charge `Δ`, travel
  `T(k,d)`; idle `[]`. Zero-length charge segments are omitted.
- Pure, re-validated edits: `with_battery(instance, *, B_max=None, b0=None, robot_id=None)` (all robots
  when `robot_id is None`; setting `B_max` without `b0` sets `b0 = B_max`, per spec §12.2 "b0 = B_max
  trừ khi ghi khác"), `with_station_active(instance, station_id, active)`,
  `with_station_cell(instance, station_id, cell)`, `with_refill(instance, on)`,
  `with_charge_params(instance, *, rho=None, mu=None)`.

### 4.4 `warehouse/demo.py` additions

`energy_default()` loads `data/assignment_energy.json`. `ENERGY_STEPS` (applied to the default; titles
and notes in Vietnamese from spec §12.2):

| id | apply | expect |
|---|---|---|
| `energy-1` | `with_battery(B_max=30)` | solved |
| `energy-2` | identity (B_max 26) | solved |
| `energy-3` | `with_battery(B_max=15)` | infeasible, `task_battery`, tasks `("A", "D")` |
| `energy-4` | `with_station_active("K", False)` | infeasible, `chain_battery` (no stations) |
| `energy-5` | energy-4 + `with_refill(True)` | solved |
| `energy-6a` | `with_battery(b0=22, robot_id="R2")` | infeasible, `station_shortage` |
| `energy-6b` | energy-6a + `with_station_active("L", True)` | solved |

`ENERGY_CHECKPOINTS` (tests and Exp 3+, not UI buttons): `no-station-27` (K off, B_max 27) infeasible;
`no-station-28` (K off, B_max 28) solved; `station-x1` (`with_station_cell("K", (2, 4))`) solved;
`station-x2` (default) solved; `station-x3` (`with_cell((0, 4), ".")` then
`with_station_cell("K", (0, 4))`) infeasible — all with B_max 26.

### 4.5 `tests/schedule_validator.py` — independent oracle

`validate_plan(instance, plan) -> list[str]` (empty = valid) for Base **and** battery plans. It may
import `warehouse.models`, `warehouse.grid`, `warehouse.instance_io`; it must **not** import
`warehouse.battery`, `warehouse.scheduling_energy`, `warehouse.planner`. Checks:
1. exactly one row per (robot, slot); each task exactly once; eligibility, availability, window,
   precedence (strictly earlier slot);
2. each non-idle route starts and ends at the depot, steps are 4-adjacent and passable; travel time
   `Σ τ(cells[1:]) + charge_minutes == end − start`; `end ≤ slot end`; task rows visit the pickup
   (after `charge_at` for pre, before it for post);
3. battery plans: slot-1 `battery_start == b0` (or `B_max` with refill); later slots start with the
   previous `battery_end` (or `B_max` with refill); walking the route, subtract `e(cell)` per entered
   cell, at `charge_at` add `min(B_max − b, ρ·charge_minutes)` — the cell there must be the row's
   station and that station must be active; battery ≥ μ after every step; final battery ==
   `battery_end`; charge rows visit their station;
4. no two robots use the same station in the same slot;
5. Base plans: battery fields `None`, `charge_minutes == 0`.

## 5. Required tests

- `tests/test_schedule_validator.py`: a valid demo plan passes; each corruption is caught (wrong
  `battery_end`; route through a shelf; two robots on one station in one slot; missing task; precedence
  violated; charging at a non-station cell).
- `tests/test_planner_energy.py`:
  - every solved plan passes `validate_plan`: demo steps 1, 2, 5, 6b; the regression instance; 50
    `small_energy_instance` seeds; Base-equivalent instances;
  - step 2: B's row is in slot 3; the robot doing B has a `charge` row in slot 2 at station K with
    `battery_start 10`, `battery_end 14`, `charge_minutes 8`, `end − start == 12`; B's row goes 14 → 2;
  - `activity_segments` of that charge row: travel [16, 18], charge [18, 26], travel [26, 28];
  - Base equivalence at plan level (`B_max = b0 = 10**6`, no active station) vs `plan_base` on demo,
    figure-2, legacy;
  - `plan_energy(algo="bfs")` and energy-disabled instances raise `ValueError`; `time_limit_s=0` ⇒
    `timeout` + `inconclusive`;
  - `mode_table` on the demo: (A, direct) τ 16 fits [1]; (A, pre K) τ 20 fits []; (B, pre K) τ 16
    fits [1, 3]; (C, post K) τ 12 fits [1, 2, 3].
- `tests/test_demo_energy.py`: every `ENERGY_STEPS` item matches status/code/tasks/no_stations for all
  three methods; every `ENERGY_CHECKPOINTS` item matches with `bt_mrv_fc`; `diagnose()` equals
  `diagnose_detail().message`.

## 6. Out of scope

UI (MS10), experiments (MS11). Do not change frozen Base functions or MS06–MS08 modules (ask first).

## 7. Definition of Done

```bash
uv run ruff format . && uv run ruff check . && uv run pytest
uv run pytest -m slow
uv run python -c "
from warehouse.demo import ENERGY_STEPS, energy_default
from warehouse.planner import plan_energy
for s in ENERGY_STEPS:
    p = plan_energy(s.apply(energy_default()))
    print(s.id, p.status, p.diagnosis.code if p.diagnosis else '-', p.diagnosis.tasks if p.diagnosis else '')"
```

## 8. Hand-off

Write `docs/milestones/MS09-handoff.md` (include the output above and the step-2 timetable), then stop.
