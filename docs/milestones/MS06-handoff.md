# MS06 hand-off — Energy maps and the battery model (modules M2 part, M5 helper)

- Date: 2026-12-15
- Agent / model: Antigravity (Gemini)
- Prompt: `docs/antigravity/prompts/MS06-energy-maps-battery-model.md`

## 1. Summary

Implemented the two pure building blocks for the Base + battery extension without modifying any frozen Base files:
1. `warehouse/energy.py` (M2 part): multi-source reverse Dijkstra in the entering-cost model (`reverse_dijkstra`), plus `energy_to_goal` (`e_g`), `energy_to_stations` (`e_K`), and the 2D `energy_map_matrix` view for the UI energy-map layer.
2. `warehouse/battery.py` (M5 helper): frozen dataclasses `ActivityCost` and `Transition`, exact directed leg aggregation (`activity_cost`), the exact one-slot battery transition `F_a` (`transition`, `is_feasible`) using integer ceiling arithmetic for maximal charging (Property 2), upper bounds (`one_slot_upper_bound` for Property 3 and `start_upper_bound` for `b̄_j`), and active-station activity generators (`task_activities`, `charge_activities`).

Both modules use only the Python standard library and existing `warehouse` modules (verified by `tests/test_architecture.py`), include Vietnamese docstrings citing spec §7, §8.1–§8.2, and §8.4, and are backed by 17 new unit/property tests in `tests/test_energy_map.py` and `tests/test_battery.py` plus two reusable fixtures (`energy_legs`, `v1_regression_instance`) in `tests/conftest.py`.

## 2. Files

| File | Created / Modified | Purpose |
|---|---|---|
| `warehouse/energy.py` | Created | `reverse_dijkstra`, `energy_to_goal`, `energy_to_stations`, `energy_map_matrix` |
| `warehouse/battery.py` | Created | `ActivityCost`, `Transition`, `activity_cost`, `transition`, `is_feasible`, `one_slot_upper_bound`, `start_upper_bound`, `task_activities`, `charge_activities` |
| `tests/conftest.py` | Modified | Added `energy_legs` and `v1_regression_instance` (ARCHITECTURE §11) fixtures |
| `tests/test_energy_map.py` | Created | Unit tests comparing reverse Dijkstra to UCS on demo grid, multi-station/empty maps, matrix shape/shelves, walled-off regions, weighted entering cost |
| `tests/test_battery.py` | Created | Unit tests for demo scenarios, ARCHITECTURE §11 regression instance, integer ceiling (`ρ = 4`), reserve `μ = 2`, `idle`/unreachable legs, asymmetric directed legs, upper bounds, active-station ordering, validation, and P1/P2/P3/duration property tests |
| `docs/milestones/MS06-handoff.md` | Created | This hand-off note |

## 3. Public API added or changed

```python
# warehouse/energy.py
def reverse_dijkstra(grid: Grid, targets: Iterable[Cell]) -> dict[Cell, int]: ...
def energy_to_goal(grid: Grid, goal: Cell) -> dict[Cell, int]: ...
def energy_to_stations(grid: Grid, cells: Iterable[Cell]) -> dict[Cell, int]: ...
def energy_map_matrix(grid: Grid, cells: Iterable[Cell]) -> list[list[int | None]]: ...

# warehouse/battery.py
@dataclass(frozen=True)
class ActivityCost:
    tau: int
    e1: int | None
    e2: int

@dataclass(frozen=True)
class Transition:
    feasible: bool
    b_end: int | None
    b_station: int | None
    charge_minutes: int
    b_after_charge: int | None
    duration: int

def activity_cost(activity: Activity, legs: LegTable) -> ActivityCost | None: ...
def transition(
    activity: Activity,
    cost: ActivityCost,
    b: int,
    L: int,
    B: int,
    rho: int,
    mu: int,
) -> Transition: ...
def is_feasible(
    activity: Activity,
    cost: ActivityCost,
    b: int,
    L: int,
    B: int,
    rho: int,
    mu: int,
) -> bool: ...
def one_slot_upper_bound(b: int, L: int, B: int, rho: int) -> int: ...
def start_upper_bound(b0: int, B: int, rho: int, T_j: int, refill: bool) -> int: ...
def task_activities(instance: Instance, task_id: str) -> list[Activity]: ...
def charge_activities(instance: Instance) -> list[Activity]: ...
```

## 4. Acceptance criteria

| Criterion (prompt §4–§5) | Evidence (test node id / command output) | Status |
|---|---|---|
| `energy_to_goal(grid, A)[c] == search(grid, c, A, "ucs").cost` for every passable cell | `tests/test_energy_map.py::test_energy_to_goal_matches_ucs_for_every_passable_cell` | ✅ |
| `energy_to_stations(grid, [K, L])[c] == min(UCS c→K, UCS c→L)` for every passable cell; `[depot] == 2`; `[K]` only ⇒ `[depot] == 2`, `[K] == 0` | `tests/test_energy_map.py::test_energy_to_stations_matches_min_ucs_and_reference_values` | ✅ |
| `energy_to_stations(grid, []) == {}`; matrix shape equals grid; shelves are `None` | `tests/test_energy_map.py::test_energy_to_stations_empty_returns_empty_dict_and_all_none_matrix`, `test_energy_map_matrix_shape_shelves_and_values` | ✅ |
| Walled-off region absent from energy maps and `None` in matrix; weighted entering cost | `tests/test_energy_map.py::test_walled_off_region_absent_from_maps_and_none_in_matrix`, `test_weighted_entering_cost_and_special_targets` | ✅ |
| Demo `charge(K)` at `b=10, L=12`: `tau=4, b_station=8, Δ=8, b_after=16, b_end=14, duration=12` | `tests/test_battery.py::test_demo_charge_k_slot2` | ✅ |
| Demo `direct(B)` at `(10, 12)` infeasible & `(14, 16)` `b_end=2`; `direct(A)` at `(15, 16)` infeasible; `pre/post(A, K)` at `L=16` infeasible (`tau=20`); `post(B, K)` at `(26, 16)`: `tau=16, Δ=0, b_station=12, b_end=10` | `tests/test_battery.py::test_demo_direct_and_station_modes` | ✅ |
| ARCHITECTURE §11 regression instance fixture: `post(t, k)` & `pre(t, k)` at `b=5, L=20, B=20` (`tau=4, b_station=3, Δ=16, b_after=19, b_end=17`); `direct(t)` gives `3` | `tests/test_battery.py::test_v1_regression_instance_transitions` | ✅ |
| Integer ceiling with `ρ=4`: `b1=3, B=20`, slack 10 ⇒ `Δ=5, b2=20`; slack 2 ⇒ `Δ=2, b2=11` | `tests/test_battery.py::test_integer_ceiling_with_rho_4` | ✅ |
| Reserve `μ=2`: `direct` with `b - e2 == 1` infeasible, `== 2` feasible; station infeasible intermediates | `tests/test_battery.py::test_reserve_mu_2_and_infeasible_intermediate_fields` | ✅ |
| `idle` always feasible and keeps `b`; unreachable leg ⇒ `activity_cost` is `None`; directed asymmetric legs | `tests/test_battery.py::test_idle_always_feasible_and_unreachable_legs`, `test_activity_cost_respects_directed_asymmetric_legs` | ✅ |
| `start_upper_bound(10, 26, 1, 16, False) == 26`, `(10, 26, 1, 0, False) == 10`, refill ⇒ `26`; `one_slot_upper_bound`; active-station order for `task_activities`/`charge_activities` | `tests/test_battery.py::test_upper_bounds`, `test_task_and_charge_activities_use_active_stations_in_order` | ✅ |
| Properties P1 (monotonicity), P2 (maximal charging), P3 (`F(b) ≤ min(B, b + ρ·L)`), and `duration ≤ L` over `B ∈ {10, 20}`, `ρ ∈ {1, 2, 3}`, `μ ∈ {0, 2}`, `L ∈ [1, 20]`, `b ∈ [μ, B]` and costs in `[0, 20] × [0, 15]²` (< 1 s) | `tests/test_battery.py::test_transition_properties_p1_p2_p3_and_duration` (~0.90 s) | ✅ |
| Stdlib-only `warehouse/` and layer isolation; Base freeze respected | `tests/test_architecture.py` (4 passed); `git status --short` confirms only allowed MS06 files touched | ✅ |

## 5. Definition of Done output

```text
$ uv run ruff format . && uv run ruff check . && uv run pytest
42 files left unchanged
All checks passed!
........................................................................ [ 29%]
........................................................................ [ 58%]
........................................................................ [ 87%]
..............................                                           [100%]
246 passed in 25.44s

$ uv run pytest -v tests/test_energy_map.py tests/test_battery.py tests/test_architecture.py
collected 21 items
tests/test_energy_map.py ......                                          [ 28%]
tests/test_battery.py ...........                                        [ 80%]
tests/test_architecture.py ....                                          [100%]
21 passed in 1.42s
```

## 6. Deviations from spec / ARCHITECTURE / prompt

None. Notes on two minor details explicitly verified against the prompt:
- `charge_activities(instance)` is implemented as required by prompt §4.2 (alongside the functions listed in `docs/ARCHITECTURE.md` §5.10).
- In `transition`, when a station activity reaches the station (`b1 ≥ μ`) and computes `b2` and `b_end` but fails the return check (`b_end < μ`), it follows prompt §4.2 literally by returning `feasible=False`, `b_station=b1`, `b_after_charge=b2`, `b_end=b_end`, `charge_minutes=0`, and `duration=cost.tau`.

## 7. Known issues / limitations

- None.

## 8. Questions for the architect

- None.
