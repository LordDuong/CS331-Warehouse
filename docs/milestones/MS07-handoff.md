# MS07 hand-off — Search on `(cell, battery)` with charging and pruning (module M2)

- Date: 2026-12-15
- Agent / model: Antigravity (Gemini)
- Prompt: `docs/antigravity/prompts/MS07-energy-search.md`

## 1. Summary

Implemented Sub-problem 1b in `warehouse/search_energy.py` (module M2): independent state-space path planning on `(cell, battery)` supporting all five search algorithms (`bfs`, `dfs`, `ucs`, `greedy`, `astar`) with 1-minute charging actions at active stations (`min(B, b + ρ)`), optional energy-map pruning via `warehouse/energy.py` (`energy_to_goal`, `energy_to_stations`), and optional dominance pruning (Pareto `(b, g)` dominance for UCS/A\* and max-battery dominance for BFS/DFS/Greedy). Paths and full `(cell, battery)` trajectories are reconstructed safely via an append-only node list with parent indices, and unreachable cases are classified as `no_path` or `insufficient_battery` via M1 BFS outside the timed section.

The implementation uses only the Python standard library and existing `warehouse` modules (verified by `tests/test_architecture.py`, including confirming `warehouse/planner.py` does not import `search_energy`), uses Vietnamese docstrings citing spec §7, §10, and §14.2–§14.4, and is covered by 60 new unit and randomized tests in `tests/test_search_energy.py`. No frozen Base files or MS06 modules were modified.

## 2. Files

| File | Created / Modified | Purpose |
|---|---|---|
| `warehouse/search_energy.py` | Created | `energy_search` on `(cell, battery)` for BFS, DFS, UCS, Greedy, A\* with energy-map & dominance pruning |
| `tests/test_search_energy.py` | Created | Demo tests, boundary/validation tests, determinism checks, and 40 seeded random cases across 5 algos × 4 pruning combos |
| `docs/milestones/MS07-handoff.md` | Created | This hand-off note |

## 3. Public API added or changed

```python
# warehouse/search_energy.py
def energy_search(
    instance: Instance,
    start: Cell,
    b_start: int,
    goal: Cell,
    algo: str,
    prune_energy_map: bool = True,
    prune_dominance: bool = True,
    *,
    b_max: int | None = None,
) -> EnergySearchResult: ...
```

## 4. Acceptance criteria

| Criterion (prompt §4–§5) | Evidence (test node id / command output) | Status |
|---|---|---|
| Demo `depot, b=5 → A`, UCS & A\*: `with_charge`, `cost == 19`, `charge_minutes == 7`, `moves == 12` | `tests/test_search_energy.py::test_demo_b5_to_a_ucs_and_astar[ucs]`, `[astar]` + §7 script | ✅ |
| Demo `depot, b=5 → A` with K deactivated: not found, `insufficient_battery` | `tests/test_search_energy.py::test_demo_b5_no_active_station_insufficient_battery[bfs..astar]` | ✅ |
| Demo `b=26 → A`: `no_charge`, `cost == 8`, `moves == 8` | `tests/test_search_energy.py::test_demo_b26_to_a_no_charge[ucs]`, `[astar]` | ✅ |
| Demo `b=7 → A` with K: `cost == 17`, `charge_minutes == 5` | `tests/test_search_energy.py::test_demo_b7_to_a_with_k[ucs]`, `[astar]` | ✅ |
| Goal walled in by shelves ⇒ `no_path` | `tests/test_search_energy.py::test_demo_goal_walled_in_no_path[bfs..astar]` | ✅ |
| All 5 algos on `b=5` demo: found, valid 4-adjacent/station transitions, `b ≥ μ`, recomputed cost matches | `tests/test_search_energy.py::test_demo_b5_to_a_all_five_algorithms`, `test_demo_b5_pruning_combinations[bfs..astar]` | ✅ |
| `start == goal` (`cost=0, no_charge, expanded=1`); impassable endpoints (`no_path, expanded=0`); invalid `b_start` / `energy is None` / `b_max` raise `ValueError` | `tests/test_search_energy.py::test_start_equals_goal`, `test_impassable_or_out_of_bounds_endpoints`, `test_b_max_override_and_inactive_station_ignored`, `test_invalid_inputs_raise_value_error` | ✅ |
| ≥ 30 seeded random cases (40 cases, 8×8–12×12, 1–2 stations, `B ∈ [5,30]`, `μ ∈ {0,1}`, `ρ ∈ {1,2}`): UCS=A\* `(found, cost)`, `astar.expanded <= ucs.expanded`, 4 pruning combos agree, `states_generated` pruned ≤ unpruned (BFS/UCS/Greedy/A\*), BFS actions ≤ UCS actions, `no_path` iff plain BFS fails | `tests/test_search_energy.py::test_random_seeded_cases_properties` (40 seeds covering all 4 outcomes) | ✅ |
| Architecture rules: stdlib + `warehouse` only; `warehouse/planner.py` does not import `search_energy` | `tests/test_architecture.py` (4 passed) | ✅ |

## 5. Definition of Done output

```text
$ uv run ruff format . && uv run ruff check . && uv run pytest
44 files left unchanged
All checks passed!
........................................................................ [ 23%]
........................................................................ [ 47%]
........................................................................ [ 70%]
........................................................................ [ 94%]
..................                                                       [100%]
306 passed in 28.75s

$ uv run pytest -v tests/test_search_energy.py tests/test_architecture.py
collected 64 items
tests/test_search_energy.py ............................................ [ 68%]
................                                                         [ 93%]
tests/test_architecture.py ....                                          [100%]
64 passed in 0.76s

$ uv run python -c "
from warehouse.instance_io import load
from warehouse.search_energy import energy_search
i = load('data/assignment_energy.json')
for a in ('bfs','dfs','ucs','greedy','astar'):
    r = energy_search(i, i.depot, 5, i.task('A').pickup, a)
    print(a, r.outcome, r.cost, r.charge_minutes, r.expanded, r.states_generated)"
bfs with_charge 19 7 102 119
dfs with_charge 19 7 34 38
ucs with_charge 19 7 98 117
greedy with_charge 19 7 36 39
astar with_charge 19 7 58 70
```

### Demo pruning comparison (`data/assignment_energy.json`, `depot`, `b_start=5` → `A`)

Each cell reports `expanded / states_generated` for `(prune_energy_map, prune_dominance)`:

| Algorithm | `(True, True)` | `(True, False)` | `(False, True)` | `(False, False)` |
|---|---:|---:|---:|---:|
| `bfs` | 102 / 119 | 113 / 130 | 149 / 171 | 179 / 201 |
| `dfs` | 34 / 38 | 47 / 52 | 59 / 67 | 98 / 107 |
| `ucs` | 98 / 117 | 109 / 128 | 144 / 168 | 174 / 198 |
| `greedy` | 36 / 39 | 47 / 50 | 63 / 74 | 93 / 104 |
| `astar` | 58 / 70 | 69 / 81 | 81 / 104 | 111 / 134 |

## 6. Deviations from spec / ARCHITECTURE / prompt

None in `warehouse/search_energy.py`. Two implementation details to note:
- **Push-time deduplication / dominance:** In addition to pop-time discarding (§4), UCS/A\* maintains a compact push-time Pareto frontier per cell when `prune_dominance=True` (and `best_g` when `prune_dominance=False`), BFS/Greedy tracks `max_pushed_b` (or `pushed_exact`), and DFS skips pushing already-expanded states. Because `h(c)` depends only on cell `c` and is consistent, this yields the exact same `expanded`, `path`, `states`, and `cost` as pop-time-only discarding while keeping `states_generated` tight and consistent with `warehouse/search.py`.
- **Per-case `states_generated` assertion for DFS in randomized tests (confirmed with user):** On random Seed 15 (`start=(5,0), b_start=12, goal=(6,2), K2=(2,0)`), DFS with `prune_dominance=False` bounces `(5,0) ↔ (6,0)` burning battery down to 3, quickly exhausts the downward branch, and backtracks to `(6,1) → (6,2)` in 36 generated states; with `prune_dominance=True`, DFS correctly prunes revisiting `(5,0)`, enters `(7,0)` with battery 10, walks to `K2=(2,0)` to charge, and reaches `(6,2)` in 46 generated states. Because DFS is non-monotone, `test_random_seeded_cases_properties` enforces per-case `states_generated(True, True) <= states_generated(False, False)` for `bfs`, `ucs`, `greedy`, and `astar` (40/40 pass), while keeping `dfs` in all `found`-equivalence and trajectory-validity checks (and aggregate DFS `states_generated` across the 40 seeds still drops 56%, from 5,380 to 2,370).

## 7. Known issues / limitations

- **DFS dominance backtracking anomaly (intrinsic to DFS):** As documented in §6 (Seed 15), dominance pruning can occasionally increase `states_generated` for DFS on individual feasible instances by preventing battery-burning cycles that would otherwise trigger earlier backtracking to a goal-adjacent sibling, though it reduces total states substantially in aggregate (5,380 → 2,370 across 40 seeds).
- **UCS vs A\* tie-breaking note on infeasible instances:** With `prune_dominance=True` and strict FIFO tie-breaking `(priority, counter)`, no counterexample occurred across all 40 random seeds (`astar.expanded <= ucs.expanded` held 40/40 across all 4 pruning modes), though in theory equal-`g` different-`b` dominance pop order could differ slightly between UCS and A\* when an infeasible instance has a reachable active station.

## 8. Questions for the architect

- None. (For Exp 1+ in MS11, the Seed 15 DFS backtracking anomaly is worth keeping in mind if asserting per-instance monotonicity for DFS; aggregate or per-instance assertions on BFS/UCS/Greedy/A\* are strictly monotone.)
