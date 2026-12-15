# MS08 — Battery CSP, independent brute force, agreement test (module M5)

> New Antigravity conversation (Planning mode): `Execute @docs/antigravity/prompts/MS08-energy-csp-brute-force.md`

## 0. Read first

- `AGENTS.md`.
- `docs/ARCHITECTURE.md` §5.10, §5.12, §6 (C2, C14), §7 (independent oracles), §11 (regression instance).
- `docs/spec/SPEC-base-pin.md` §3 (Base is a special case), **§8 entirely**, §10 (`BATTERY_OK`,
  `ACTIVITY`), §14.3.
- Code to reuse: `warehouse/csp.py` (global checks), `warehouse/battery.py`, `warehouse/scheduling.py`.

## 1. Preconditions

MS07 approved (tag `ms07`); `uv run pytest` is green.

## 2. Goal

Model "Base + battery" as a CSP: task variables with modes, charging variables per (robot, slot),
unary filters U1–U4, binary constraints C1–C4 and the chain-battery constraint C5 as a global check
that is sound on **partial** assignments (the corrected v1 rule). Prove agreement with an independent
brute-force enumerator on ≥ 300 small instances.

## 3. Files you may create/modify

`warehouse/scheduling_energy.py`, `warehouse/generator.py` (add `small_energy_instance` only),
`tests/brute_force.py`, `tests/test_scheduling_energy.py`, `tests/test_brute_force_agreement.py`,
`tests/test_architecture.py` (add the oracle-independence assertion only), `tests/conftest.py`
(fixtures only), `docs/milestones/MS08-handoff.md`.

## 4. Specification

### 4.1 `warehouse/scheduling_energy.py` (ARCHITECTURE §5.12)

```python
def xvar(task_id): return ("X", task_id)
def yvar(robot_id, slot): return ("Y", robot_id, slot)
def build_energy_csp(instance, legs, drop_battery=False, drop_station=False, *,
                     modes=("direct", "pre", "post"), partial_check=True) -> CSP
def activity_of(instance, robot_id, slot, assignment, domains) -> Activity | None   # None = UNKNOWN
def battery_ok(instance, legs, robot_id, assignment, domains) -> bool
def task_domains(instance, legs, *, battery_filter, modes=("direct", "pre", "post")) -> dict[str, list]
```

- Requires `instance.energy` (raise `ValueError` otherwise). `drop_battery=True` ⇒ return
  `build_base_csp(instance, legs)` (C2).
- Variables: all X (instance task order) then all Y (robot order, slot ascending).
- X domain values `(robot_id, slot, Activity)`, robot-major, slots ascending, activities in
  `battery.task_activities` order filtered by `modes` (`"direct"` is always included):
  U1 eligible/available/window; U2 `cost.tau ≤ L_j` (`activity_cost` not `None`);
  U3 `transition(...)` feasible at `b = start_upper_bound(b0, B_max, rho, T_j, refill)`.
- Y domain: `[None]` followed by station ids `k` (active, instance order — the order of
  `battery.charge_activities`) such that the robot is available in slot j and `charge(k)` passes U2
  and U3 at b̄_j(r) (U4).
- Binary constraints (only between variable pairs whose domains can actually conflict):
  - C1 (X–X): not the same `(robot, slot)`;
  - C2 (X–X): for `u ∈ t.after`, `slot(u) < slot(t)`;
  - C3 (Y–X): if `Y(r, j)` is a station, no task value on `(r, j)`;
  - C4 (unless `drop_station`): two activities of **different robots in the same slot** never use the
    same station — X–X (pre/post), X–Y, and Y–Y pairs.
- Global checks: for every robot r, scope = `{yvar(r, j) for all j} ∪ {xvar(t) | some value of X_t
  has robot r}`, fn = `battery_ok(instance, legs, r, assignment, domains)`. With
  `partial_check=False`, fn returns True until every variable in its scope is assigned.
- `activity_of` (spec §10 ACTIVITY, corrected rule of §8.6):
  1. an assigned X with value `(r, j, a)` ⇒ `a`;
  2. `Y(r, j)` assigned to a station `k` ⇒ `charge(k)`;
  3. `Y(r, j)` assigned `None` **and** no unassigned X variable still has a value `(r, j, ·)` in
     `domains` ⇒ `idle`;
  4. otherwise ⇒ `None` (UNKNOWN).
- `battery_ok` (spec §10 BATTERY_OK): `b = b0(r)`; for each slot j: if refill `b = B_max`;
  `a = activity_of(...)`; UNKNOWN ⇒ `b = one_slot_upper_bound(b, L_j, B_max, rho)`; else if not
  feasible return False, else `b = F_a(b)`. Return True. Precompute `ActivityCost` per activity once
  per build (closure/cache), not per call.
- `task_domains(..., battery_filter=False)` = X domains after U1–U2 only (no U3), keyed by task id;
  `battery_filter=True` = after U1–U3 (used by the diagnosis in MS09).
- Docstrings (Vietnamese) explain why the UNKNOWN bound keeps the solver complete (Properties 1 and 3)
  and why `Y = None` is not "idle" while unassigned tasks can still land on `(r, j)` (§8.6 note).

### 4.2 `generator.small_energy_instance(seed) -> Instance`

Deterministic from `seed`: 6×6 grid (density 0.15, slow 0.1), depot and pickups/stations on distinct
normal cells of the largest component; 2 robots; 2–3 slots; 2–3 tasks; 1–2 **active** stations;
`rho ∈ {1, 2}`, `mu ∈ {0, 0, 1}` (choice), refill False. Calibrate from UCS legs: slot lengths
`L_j ∈ [min round trip, max round trip + 6]`; `B_max ∈ [max(1, max_rt // 2), Σ round trips + 4]`;
`b0 ∈ [mu, B_max]`; windows/precedence/eligibility each with probability 0.2. Must validate.

### 4.3 `tests/brute_force.py` — independent oracle

```python
def brute_force(instance, legs, *, drop_station=False) -> tuple[str, dict | None]
def check_schedule(instance, legs, schedule) -> list[str]
```

- Must **not** import `warehouse.battery`, `warehouse.scheduling_energy`, `warehouse.planner`
  (enforce in `tests/test_architecture.py`). It may import `warehouse.models` and use the given legs.
- Re-implement the activity costs and the transition of spec §8.1–§8.2 locally (copy the formulas
  from the spec, not from `battery.py`).
- For each robot enumerate every sequence over the slots of: idle; `charge(k)`; `direct(t)`,
  `pre(t, k)`, `post(t, k)` for eligible tasks (unavailable slot ⇒ idle only; window respected; a
  task at most once per sequence; battery feasible along the sequence; refill honoured).
- Combine robots so that every task appears exactly once, precedence holds, and (unless
  `drop_station`) no two robots use the same station in the same slot.
- Return `("solved", schedule)` with `schedule[(robot, slot)] = (kind, task, station)` for the first
  valid combination, or `("infeasible", None)`. Assert the instance is small (≤ 2 robots, ≤ 3 slots,
  ≤ 3 tasks, ≤ 2 stations).
- `check_schedule` validates a schedule with the same local arithmetic.

## 5. Required tests

`tests/test_scheduling_energy.py`
- Demo shape (`assignment_energy`, K active, B_max 26): 4 X + 6 Y variables; |X_A| = 2
  (`(R1,1,direct)`, `(R2,1,direct)`), |X_B| = 14, |X_C| = 9, |X_D| = 2; every Y domain is `[None, "K"]`.
- B_max 15: X_A and X_D domains are empty (U3), |X_B| = 6, |X_C| = 9.
- **v1-bug regression** (ARCHITECTURE §11 instance, built in a fixture): with
  `assignment = {yvar(r, 1): None, xvar("u"): (r, 2, direct(u))}` and X_t unassigned with its full
  domain, `battery_ok` is **True**; with X_t's domain restricted to values not on `(r, 1)` it is False;
  complete assignment with `post(t, k)` in slot 1 ⇒ True; with `direct(t)` ⇒ False.
- Regression end-to-end: all three methods solve it and X_t uses mode `pre` or `post`;
  `modes=("direct",)` ⇒ infeasible.
- **Base equivalence**: for the demo (+ Slot 1 = 15), figure-2, legacy (+ shelf at `(9, 3)`) and 50
  `generator.base_instance` seeds, convert to battery form with `B_max = b0 = 10**6`, no active
  stations, ρ 1, μ 0 (enabled); every Y domain is `[None]`, every X value is `direct`, and
  `solve(build_energy_csp)` has the same status as `solve(build_base_csp)` for each method.
- Demo statuses (each method): step 1 solved; 2 solved; 3 infeasible; 4 infeasible; 5 solved;
  6a infeasible; 6b solved (settings in ARCHITECTURE §11; build them with `dataclasses.replace` /
  `instance_io` — the planner edit helpers for battery come in MS09).
- `drop_station=True` makes 6a solved; `partial_check=False` gives the same statuses on the 7 demo
  cases and ≥ 50 small instances.

`tests/test_brute_force_agreement.py` (mark `@pytest.mark.slow`)
- For seeds 0..319: `small_energy_instance(seed)`, legs with UCS; `brute_force` vs `solve(build_energy_csp
  (...), m, 10)` for `m` in `bt`, `bt_mrv`, `bt_mrv_fc`: no timeout and same solved/infeasible verdict;
  every CSP solution passes `check_schedule`.
- Coverage: brute-force solutions across all seeds use every kind (direct, pre, post, charge, idle) at
  least once — if not, adjust the generator's calibration (not the assertion).
- Seeds 0..99 also with `partial_check=False` and with `drop_station=True` vs
  `brute_force(drop_station=True)`.

## 6. Out of scope

Timetable decoding, diagnosis, plan_energy (MS09), UI. No edits to frozen Base files, `battery.py`,
`energy.py`, `search_energy.py`.

## 7. Definition of Done

```bash
uv run ruff format . && uv run ruff check . && uv run pytest
uv run pytest -m slow
```

## 8. Hand-off

Write `docs/milestones/MS08-handoff.md` with: the agreement numbers (instances, solved/infeasible
counts, per-kind coverage counts), slow-suite runtime, and calls/backtracks of the three methods on the
seven demo cases. Then stop.
