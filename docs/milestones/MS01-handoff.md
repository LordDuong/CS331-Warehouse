# MS01 hand-off — Grid, five search algorithms, leg table (module M1)

- Date: 2026-12-15
- Agent / model: Antigravity (Gemini)
- Prompt: `docs/antigravity/prompts/MS01-grid-search-legs.md`

## 1. Summary

Implemented Module M1 of the *Smart Warehouse Robot Simulator (Base + pin)*: the immutable 2D `Grid` abstraction in `warehouse/grid.py` and the five hand-written path-planning algorithms (BFS, DFS, UCS, Greedy Best-First, A\*) plus `leg_points` and `build_leg_table` in `warehouse/search.py`. Every search algorithm uses Python standard-library structures only, enforces late goal testing on pop without a `start == goal` shortcut (C9), counts `expanded` per spec §14.4, breaks priority-queue ties FIFO with `itertools.count()`, and reports not-found outcomes per C6. Added unit tests in `tests/test_grid.py`, `tests/test_search.py`, and `tests/test_leg_table.py` (alongside the `demo_grid` fixture in `tests/conftest.py`), verifying all reference distances in `docs/ARCHITECTURE.md` §11 and UCS/A\* optimality across 60 seeded random maps.

## 2. Files

| File | Created / Modified | Purpose |
|---|---|---|
| `warehouse/grid.py` | Created | `NEIGHBOR_ORDER` and immutable `Grid` (`from_instance`, `in_bounds`, `kind`, `passable`, `tau`, `energy`, `neighbors`, `min_tau`) |
| `warehouse/search.py` | Created | `manhattan`, `heuristic`, `path_cost`, `bfs`, `dfs`, `ucs`, `greedy`, `astar`, `ALGORITHMS`, `search`, `leg_points`, `build_leg_table` |
| `tests/conftest.py` | Modified | Added `demo_grid` fixture (`Grid.from_instance(energy_instance)`) |
| `tests/test_grid.py` | Created | Unit tests for terrain kinds, passability, `tau`/`energy`, out-of-bounds guards, neighbour ordering, `min_tau`, input isolation, validation |
| `tests/test_search.py` | Created | Parametrised tests for all 5 algorithms: `start == goal`, unreachable/impassable/OOB, corridor expansions, weighted terrain, 60 seeded random maps, demo & Figure-2 maps, determinism, invalid algo |
| `tests/test_leg_table.py` | Created | Unit tests for `leg_points` and `build_leg_table`: 49-key energy demo vs ARCHITECTURE §11, 25-key Base demo, round trips on demo/Figure-2/legacy, `algo` dispatch, shelf edits `(6,6)` and `(9,3)`, walled-in pickup, asymmetric direction check |
| `docs/milestones/MS01-handoff.md` | Created | This hand-off note |

## 3. Public API added or changed

```python
# warehouse/grid.py
NEIGHBOR_ORDER: tuple[tuple[int, int], ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))

class Grid:
    rows: tuple[str, ...]
    height: int
    width: int
    terrain: Mapping[str, str]
    cost: Mapping[str, int]

    def __init__(
        self,
        rows: Sequence[str],
        terrain: Mapping[str, str],
        cost: Mapping[str, int],
    ) -> None: ...
    @classmethod
    def from_instance(cls, instance: Instance) -> Grid: ...
    def in_bounds(self, c: Cell) -> bool: ...
    def kind(self, c: Cell) -> str: ...
    def passable(self, c: Cell) -> bool: ...
    def tau(self, c: Cell) -> int: ...
    def energy(self, c: Cell) -> int: ...
    def neighbors(self, c: Cell) -> Iterator[Cell]: ...
    @property
    def min_tau(self) -> int: ...

# warehouse/search.py
def manhattan(a: Cell, b: Cell) -> int: ...
def heuristic(grid: Grid, cell: Cell, goal: Cell) -> int: ...
def path_cost(grid: Grid, path: Sequence[Cell]) -> int: ...
def bfs(grid: Grid, start: Cell, goal: Cell) -> SearchResult: ...
def dfs(grid: Grid, start: Cell, goal: Cell) -> SearchResult: ...
def ucs(grid: Grid, start: Cell, goal: Cell) -> SearchResult: ...
def greedy(grid: Grid, start: Cell, goal: Cell) -> SearchResult: ...
def astar(grid: Grid, start: Cell, goal: Cell) -> SearchResult: ...
ALGORITHMS: dict[str, Callable[[Grid, Cell, Cell], SearchResult]]
def search(grid: Grid, start: Cell, goal: Cell, algo: str) -> SearchResult: ...
def leg_points(instance: Instance) -> dict[str, Cell]: ...
def build_leg_table(instance: Instance, algo: str = "astar") -> LegTable: ...
```

## 4. Acceptance criteria

| Criterion (prompt §4–§5) | Evidence (test node id / command output) | Status |
|---|---|---|
| `Grid` kinds, `passable`, `tau`/`energy` (normal 1, slow 5), shelves impassable, OOB handling | `tests/test_grid.py::test_demo_grid_kinds_passable_and_costs`, `test_out_of_bounds_handling` | ✅ |
| `neighbors((1, 1))` on open 3×3 == `[(0, 1), (2, 1), (1, 0), (1, 2)]`; `min_tau == 1` on demo | `tests/test_grid.py::test_neighbors_exact_order_on_open_3x3`, `test_demo_grid_kinds_passable_and_costs` | ✅ |
| `start == goal` ⇒ found, `path=(s,)`, `moves=0`, `cost=0`, `expanded=1` (all 5 algos) | `tests/test_search.py::test_start_equals_goal_expands_once` (5 parametrised cases) | ✅ |
| Unreachable goal (walled in) & shelf/OOB endpoints (`expanded=0`) | `tests/test_search.py::test_unreachable_goal_walled_in`, `test_impassable_or_out_of_bounds_endpoints_expand_zero` | ✅ |
| Corridor `["...."]` `(0,0) -> (0,3)` ⇒ `expanded == 4` for every algorithm | `tests/test_search.py::test_corridor_expands_all_four_cells` (5 parametrised cases) | ✅ |
| Path validity + weighted terrain `[".~~~.", ".....", "....."]` (BFS 4/16, UCS & A\* 6/6) | `tests/test_search.py::test_weighted_terrain_bfs_vs_ucs_astar` | ✅ |
| UCS == A\* cost on ≥ 50 seeded random maps (sizes 8/12/20), equal `found` across 5 algos, `astar.expanded <= ucs.expanded` | `tests/test_search.py::test_ucs_and_astar_same_cost_on_random_maps` (60 seeded random maps) | ✅ |
| Demo map depot `(3,4)` → A `(7,4)` & Figure-2 depot `(0,0)` → A `(0,4)` exact numbers | `tests/test_search.py::test_demo_map_depot_to_task_a`, `test_figure2_map_depot_to_task_a` | ✅ |
| Determinism across repeated runs & `search(..., "foo")` raises `ValueError` | `tests/test_search.py::test_determinism_repeated_runs`, `test_unknown_algorithm_raises_value_error` | ✅ |
| Energy demo leg table: 49 keys, rows `depot`/`K`/`L` match ARCHITECTURE §11, symmetry, `energy == time`, diagonal | `tests/test_leg_table.py::test_energy_demo_leg_table_matches_architecture_reference` | ✅ |
| Base demo 25 keys; round trips demo 16/12/8/16, figure-2 16/12/8/16, legacy 16/12/18/14 | `tests/test_leg_table.py::test_base_demo_leg_table_has_25_keys`, `test_round_trips_across_reference_instances` | ✅ |
| `build_leg_table` honours `algo="bfs"` (`depot->A == 12`), shelf edits `(6,6)` → 10 and `(9,3)` → 22, walled-in pickup, non-symmetric direction calculation | `tests/test_leg_table.py::test_build_leg_table_honours_algorithm_choice`, `test_demo_with_shelf_at_6_6_changes_only_task_a`, `test_legacy_with_shelf_at_9_3_increases_task_c_round_trip`, `test_walled_in_pickup_yields_unreachable_leg`, `test_build_leg_table_computes_both_directions_without_assuming_symmetry` | ✅ |
| Stdlib-only `warehouse/` and layer isolation | `tests/test_architecture.py` (4 passed) | ✅ |
| Out-of-scope & allowed file list respected | Verified via `git status --short` (no edits to `models.py`/`instance_io.py`/architect files) | ✅ |

## 5. Definition of Done output

```text
$ uv run ruff format . && uv run ruff check . && uv run pytest
13 files left unchanged
All checks passed!
........................................................................ [ 62%]
...........................................                              [100%]
115 passed in 0.39s

$ uv run python -c "
from warehouse.instance_io import load
from warehouse.grid import Grid
from warehouse.search import search
i = load('data/assignment_energy.json'); g = Grid.from_instance(i)
for a in ('bfs','dfs','ucs','greedy','astar'):
    r = search(g, i.depot, i.task('A').pickup, a); print(a, r.found, r.moves, r.cost, r.expanded)"
bfs True 4 12 11
dfs True 4 12 7
ucs True 8 8 21
greedy True 4 12 5
astar True 8 8 14
```

## 6. Deviations from spec / ARCHITECTURE / prompt

None.

## 7. Known issues / limitations

- None.

## 8. Questions for the architect

- None.
