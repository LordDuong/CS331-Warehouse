# Architecture — Smart Warehouse Robot Simulator (Base + battery)

Owner: architect (Claude). Audience: the coding agent (Antigravity) and the team.
Language: English for agents; code docstrings/comments/UI are Vietnamese (see `AGENTS.md`).

**Precedence of sources** (highest first):
1. `docs/spec/SPEC-base-pin.md` — the team's merged spec (Vietnamese). **§14 is the binding interface contract.**
2. `docs/spec/ASSIGNMENT.md` — the lecturer's brief (Base requirements, grading).
3. This document — design decisions and the *Contract clarifications* (§6) that refine §14.
4. The current milestone prompt in `docs/antigravity/prompts/`.

If two sources conflict, stop and ask — never resolve a conflict silently.

---

## 1. System overview

Two AI modules (path planning, CSP scheduling) integrated into one planner, plus a battery
extension ("Base + pin") and a 2-tab Streamlit UI. There is **no tick-based simulation layer**.

```text
data/*.json ──instance_io──▶ Instance ──grid/search (M1)──▶ LegTable ─┐
                                                                     ├─▶ scheduling (M4, Base)        ─┐
                                                                     └─▶ scheduling_energy (M5, battery)┤  CSP
                                                                          uses battery.py (pure model) │
                                                                                                       ▼
                                                     csp.solve (M3: bt | bt_mrv | bt_mrv_fc | mac) ─▶ SolveResult
                                                                                                       │
                                planner (M6): plan_base / plan_energy / diagnose ◀────────────────────┘
                                         │  Plan(status, timetable, routes, legs, diagnosis, stats)
                                         ▼
                                 ui/ + app.py (M8)          experiments/ (M7) ─▶ results/*.csv, *.png

Side branch (NOT on the scheduling path):
   energy.py (energy maps e_g, e_K)  +  search_energy.py (search on (cell, battery))  ─▶ UI query box (tab 2)
```

Layer rules (enforced by `tests/test_architecture.py`):
- `warehouse/**` imports **only the Python standard library** and other `warehouse` modules.
- `warehouse/planner.py` must **not** import `warehouse.search_energy` (spec §9, Appendix B).
- `ui/`, `experiments/`, `app.py` may import `warehouse`, `streamlit`, `pandas`, `matplotlib`.
- Nothing imports from `legacy/`.

## 2. Repository layout

| Path | Module (spec §13) | Created in | Notes |
|---|---|---|---|
| `warehouse/models.py` | M0 | MS00 | all shared dataclasses (§4 below) |
| `warehouse/instance_io.py` | M0 | MS00 | JSON load/save/validate (§14.1) |
| `warehouse/grid.py` | M1 | MS01 | terrain, τ, e, neighbours |
| `warehouse/search.py` | M1 | MS01 | BFS, DFS, UCS, Greedy, A*, `build_leg_table` |
| `warehouse/csp.py` | M3 | MS02 (+MAC in MS13) | generic solver with binary constraints + global checks |
| `warehouse/scheduling.py` | M4 | MS03 | `build_base_csp` |
| `warehouse/planner.py` | M6 | MS03 (Base), MS09 (battery) | plans, timetable decoding, diagnosis, instance edits |
| `warehouse/demo.py` | M6/M8 helper | MS03, MS09 | demo scenarios + expected outcomes (shared by tests and UI) |
| `warehouse/generator.py` | M7 | MS05, MS11 | seeded random maps/instances |
| `warehouse/energy.py` | M2 | MS06 | reverse-Dijkstra energy maps |
| `warehouse/battery.py` | M5 helper | MS06 | activities, transition `F_a`, feasibility, upper bounds |
| `warehouse/search_energy.py` | M2 | MS07 | search on (cell, battery) |
| `warehouse/scheduling_energy.py` | M5 | MS08 | `build_energy_csp`, `battery_ok` (BATTERY_OK/ACTIVITY) |
| `ui/` | M8 | MS04, MS10 | `state.py`, `draw.py`, `tab_base.py`, `tab_energy.py`, `experiments_view.py` |
| `app.py` | M8 | MS04 | Streamlit entry: sidebar + 2 tabs |
| `experiments/` | M7 | MS05, MS11 | `common.py`, `exp1_search.py`, `exp2_csp.py`, `exp2p_energy_csp.py`, `exp3p_battery.py` (old Exp 4 and Exp 5+ merged), `run_all.py` |
| `data/` | M7 | MS00 | `assignment_instance.json`, `assignment_energy.json`, `figure2_instance.json`, `legacy_10x10.json` |
| `results/` | M7 | MS05+ | full-run CSV/PNG (committed); `results/quick/` is git-ignored |
| `tests/` | all | every MS | see §7; `tests/brute_force.py` and `tests/schedule_validator.py` are independent oracles |
| `legacy/robot-warehouse-simulator/` | — | architect | old Base code, **reference only** (uses (x, y) coordinates and old names) |
| `docs/` | — | architect + MS12 | spec, architecture, prompts, milestone hand-offs and write-ups, report skeleton |

## 3. Global conventions

| Topic | Rule |
|---|---|
| Coordinates | `Cell = (row, col)`, 0-based, row 0 at the top (spec §14.1). JSON uses `[row, col]`. |
| Slots | 1-based. `L_j` = length of slot j; `T_j = L_1 + … + L_{j-1}` = start time (minutes from 0). |
| Terrain | `#` shelf (impassable), `.` normal (τ = 1), `~` slow (τ = 5). Depot, pickups and stations are declared by coordinates and must sit on normal cells. |
| Costs | Entering cell c costs τ(c) minutes and e(c) = τ(c) energy. The start cell costs 0. Keep time and energy as separate fields everywhere. |
| Neighbour order | **up, down, left, right** = `((-1,0), (1,0), (0,-1), (0,1))`, filtered to passable in-bounds cells. |
| Tie-breaking | Priority queues order by `(priority, insertion_counter)` → FIFO among equal priorities. Never rely on set/dict iteration order of cells for results. |
| Determinism | All randomness from an explicit `random.Random(seed)`. No global `random`, no time-based seeds. Same seed ⇒ identical outputs (except `time_ms`). |
| Timing | `time.perf_counter()` around the algorithm only — not CSP construction, file I/O, drawing (§14.4). |
| Search counting | `expanded` += 1 each time a state is popped from the frontier and **not** discarded (visited/closed/dominated), **including the goal** (§14.4). |
| CSP counting | `calls` += 1 on every entry into the recursive function. `backtracks` += 1 each time a **non-root** recursive call returns failure to its parent (§14.4, C7). |
| Status vocab | `SolveResult.status`, `Plan.status` ∈ `{"solved", "infeasible", "timeout"}`. Energy-search outcome ∈ `{"no_charge", "with_charge", "no_path", "insufficient_battery"}`. Activity kinds ∈ `{"direct", "pre", "post", "charge", "idle"}`. `TimetableRow.activity` ∈ `{"task", "charge", "idle"}`; `mode` ∈ `{"direct", "pre", "post", "none"}`. |
| Algorithms / methods | `algo` ∈ `{"bfs", "dfs", "ucs", "greedy", "astar"}`; `method` ∈ `{"bt", "bt_mrv", "bt_mrv_fc", "mac"}` (`mac` only after MS13). |
| Language | Identifiers, file names, status strings: English. Docstrings, comments, UI text, error messages: Vietnamese. |

## 4. Data model (`warehouse/models.py`)

Exact definitions to implement (frozen dataclasses unless noted). Field names are part of the contract.

```python
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Hashable, Literal, Mapping

Cell = tuple[int, int]  # (row, col)
Algo = Literal["bfs", "dfs", "ucs", "greedy", "astar"]
Method = Literal["bt", "bt_mrv", "bt_mrv_fc", "mac"]
Status = Literal["solved", "infeasible", "timeout"]
Outcome = Literal["no_charge", "with_charge", "no_path", "insufficient_battery"]
ActivityKind = Literal["direct", "pre", "post", "charge", "idle"]


@dataclass(frozen=True)
class Robot:
    id: str
    available: frozenset[int]          # 1-based slots where the robot can work
    B_max: int | None = None           # None when energy is disabled
    b0: int | None = None


@dataclass(frozen=True)
class Task:
    id: str
    pickup: Cell
    eligible: frozenset[str]           # robot ids
    window: tuple[int, int]            # (e_t, l_t), inclusive, 1-based
    after: tuple[str, ...] = ()        # tasks that must be in a strictly EARLIER slot


@dataclass(frozen=True)
class Station:
    id: str
    cell: Cell
    active: bool = True


@dataclass(frozen=True)
class EnergyConfig:
    enabled: bool
    rho: int = 1                       # ρ, battery units per charging minute (int > 0)
    mu: int = 0                        # μ, reserve (int ≥ 0)
    refill: bool = False
    stations: tuple[Station, ...] = ()


@dataclass(frozen=True)
class Instance:
    name: str
    grid: tuple[str, ...]
    terrain: Mapping[str, str] = field(hash=False)   # char -> "shelf" | "normal" | "slow"
    cost: Mapping[str, int] = field(hash=False)      # "normal"/"slow" -> minutes to enter
    depot: Cell = (0, 0)
    slots: tuple[int, ...] = ()                      # L_1..L_m
    robots: tuple[Robot, ...] = ()
    tasks: tuple[Task, ...] = ()
    energy: EnergyConfig | None = None
    # Methods (no extra stored state):
    #   m -> int (property), slot_start(j) -> int (T_j), slot_end(j) -> int,
    #   robot(id) -> Robot, task(id) -> Task, energy_enabled -> bool (property),
    #   active_stations() -> tuple[Station, ...]  (empty if energy is None),
    #   point_cell(point_id) -> Cell  for "depot", task ids and station ids.


@dataclass(frozen=True)
class SearchResult:
    algo: str
    found: bool
    path: tuple[Cell, ...]             # () when not found; (start,) when start == goal
    moves: int | None                  # len(path) - 1; None when not found
    cost: int | None                   # Σ τ(entered cells); None when not found
    expanded: int
    time_ms: float


@dataclass(frozen=True)
class Leg:
    time: int | None                   # None = unreachable
    energy: int | None
    path: tuple[Cell, ...]

    @property
    def found(self) -> bool: ...       # time is not None


LegTable = dict[tuple[str, str], Leg]  # keys: ("depot"|task_id|station_id, same)


@dataclass(frozen=True)
class EnergySearchResult:
    algo: str
    found: bool
    path: tuple[Cell, ...]             # visited cells, consecutive repeats from charging removed
    moves: int | None                  # number of MOVE actions
    cost: int | None                   # minutes = Σ τ(entered cells) + charge minutes
    expanded: int
    time_ms: float
    outcome: Outcome
    charge_minutes: int                # number of charge actions on the returned path
    states_generated: int              # states pushed to the frontier (start included)
    states: tuple[tuple[Cell, int], ...] = ()   # full (cell, battery) trajectory, start..goal


@dataclass(frozen=True)
class Activity:
    kind: ActivityKind
    task: str | None = None            # direct / pre / post
    station: str | None = None         # pre / post / charge


Var = Hashable
BinaryConstraint = tuple[Var, Var, Callable[[Any, Any], bool]]               # fn(val_x, val_y)
GlobalCheck = tuple[frozenset, Callable[[dict, dict], bool]]                 # (scope, fn(assignment, domains))


@dataclass                                   # NOT frozen: a build artefact; the solver must not mutate it
class CSP:
    variables: list[Var]
    domains: dict[Var, list[Any]]
    binary_constraints: list[BinaryConstraint] = field(default_factory=list)
    global_checks: list[GlobalCheck] = field(default_factory=list)


@dataclass(frozen=True)
class SolveResult:
    method: str
    status: Status
    assignment: dict                   # {} unless solved
    calls: int
    backtracks: int
    time_ms: float


@dataclass(frozen=True)
class TimetableRow:
    slot: int
    robot: str
    activity: Literal["task", "charge", "idle"]
    task_id: str | None
    mode: Literal["direct", "pre", "post", "none"]
    station: str | None
    start: int                         # T_j
    end: int                           # T_j + τ_a + Δ  (== start for idle)
    charge_minutes: int
    battery_start: int | None          # None in Base plans
    battery_end: int | None


@dataclass(frozen=True)
class Route:
    cells: tuple[Cell, ...]            # depot … depot; () for idle
    charge_at: int | None = None       # index in `cells` where charging happens


@dataclass(frozen=True)
class Diagnosis:
    code: str                          # see DIAGNOSIS_CODES
    step: int | None                   # 1..5 for battery diagnosis (§9); None for Base
    tasks: tuple[str, ...] = ()
    message: str = ""                  # Vietnamese, shown in the UI
    no_stations: bool = False


DIAGNOSIS_CODES = (
    "task_domain_empty",   # Base: some task has no (robot, slot) after unary filtering
    "pairwise_conflict",   # Base: domains non-empty but C1/C2 cannot all hold
    "task_time_or_base",   # battery step 1
    "task_battery",        # battery step 2
    "base_infeasible",     # battery step 3
    "station_shortage",    # battery step 4
    "chain_battery",       # battery step 5 (no_stations=True when K = ∅)
    "inconclusive",        # a solve / relaxation timed out
)


@dataclass(frozen=True)
class Plan:
    status: Status
    timetable: tuple[TimetableRow, ...]
    routes: dict                       # (robot_id, slot) -> Route
    legs: LegTable
    diagnosis: Diagnosis | None
    stats: dict                        # calls, backtracks, time_ms, legs_time_ms, algo, method, n_variables, ...
```

## 5. Module APIs

### 5.1 `instance_io` (M0)

```python
class InstanceError(ValueError): ...            # message lists ALL problems (Vietnamese), one per line
def validate(data: dict) -> list[str]           # [] when valid
def from_dict(data: dict) -> Instance           # applies defaults, then validates; raises InstanceError
def to_dict(instance: Instance) -> dict         # canonical form, defaults written explicitly
def load(path) -> Instance                      # UTF-8 JSON
def loads(text: str) -> Instance
def dumps(instance: Instance) -> str            # canonical JSON (sorted lists as stored; stable) — used as cache key
def save(instance: Instance, path) -> None      # indent=2, ensure_ascii=False
```

Defaults (§14.1): `terrain = {"#": "shelf", ".": "normal", "~": "slow"}`, `cost = {"normal": 1, "slow": 5}`,
`window = [1, m]`, `available = all slots`, `after = []`, `eligible = all robots` (architect default),
`energy` absent or `enabled: false` ⇒ Base (B_max/b0 ignored). When `energy` is present, `rho` and `mu`
default to 1 and 0.

Validation (§14.1 + C10): rectangular non-empty grid; every char in `terrain`; depot/pickups/stations in
bounds and on a `normal` cell; positive integer slot lengths; unique ids across `{"depot"} ∪ tasks ∪
stations` and unique robot ids; `eligible ⊆ robots` and non-empty; `available ⊆ [1, m]`;
`1 ≤ e_t ≤ l_t ≤ m`; `after ⊆ tasks` without self-reference. Whenever `energy` is present (enabled or
not): integer `rho ≥ 1` and integer `mu ≥ 0` (spec §4), stations not on the depot; a value given in the
file is never replaced silently. Only when energy is enabled: integer `B_max ≥ 1` and
`mu ≤ b0 ≤ B_max` for every robot. Precedence cycles are **not** a loader error (the CSP proves
infeasibility).

### 5.2 `grid` (M1)

```python
NEIGHBOR_ORDER = ((-1, 0), (1, 0), (0, -1), (0, 1))     # up, down, left, right
class Grid:
    def __init__(self, rows, terrain, cost): ...
    @classmethod
    def from_instance(cls, instance) -> "Grid": ...
    height: int; width: int; rows: tuple[str, ...]
    def in_bounds(self, c) -> bool: ...
    def kind(self, c) -> str: ...            # "shelf" | "normal" | "slow"
    def passable(self, c) -> bool: ...
    def tau(self, c) -> int: ...             # minutes to ENTER c
    def energy(self, c) -> int: ...          # e(c) = tau(c), separate method on purpose
    def neighbors(self, c) -> Iterator[Cell]: ...
    @property
    def min_tau(self) -> int: ...            # min cost over passable kinds in the cost map
```

### 5.3 `search` (M1)

```python
def search(grid, start, goal, algo, *, trace=None) -> SearchResult   # dispatch on ALGORITHMS; trace: C16 (MS15)
def bfs(grid, start, goal) -> SearchResult                   # likewise dfs, ucs, greedy, astar
ALGORITHMS: dict[str, Callable]
def manhattan(a, b) -> int
def heuristic(grid, cell, goal) -> int                       # manhattan(cell, goal) * grid.min_tau
def path_cost(grid, path) -> int                             # Σ τ over path[1:]
def leg_points(instance) -> dict[str, Cell]                  # "depot", task ids, ALL station ids
def build_leg_table(instance, algo="astar") -> LegTable
```

Rules: start/goal impassable ⇒ not found with `expanded = 0`. **Goal test when popped, for all five
algorithms** (no special case for start = goal: it yields `path=(start,)`, `moves=0`, `cost=0`,
`expanded=1`). BFS: FIFO, mark reached on push. DFS: LIFO stack of `(cell, parent)`, mark visited
when popped, push neighbours in **reverse** order so "up" is explored first. UCS/A*: heap
`(priority, counter, cell)`, best-g map, closed set, skip closed pops. Greedy: heap `(h, counter, cell)`,
closed set, parent fixed at first discovery. `build_leg_table` runs one search per ordered pair of
distinct point cells (memoised by cell pair); `(u, u)` and same-cell pairs → `Leg(0, 0, (cell,))`;
unreachable → `Leg(None, None, ())`; `Leg.energy = Σ grid.energy(c)` over `path[1:]`.

### 5.4 `csp` (M3)

```python
METHODS = ("bt", "bt_mrv", "bt_mrv_fc")                      # MS13 appends "mac"
def solve(csp, method, time_limit_s: float | None = 10) -> SolveResult
```

- Empty domain before search ⇒ `infeasible`, `calls = 0`, `backtracks = 0` (C7).
- Variable selection: `bt` = first unassigned in declaration order. `bt_mrv` = fewest **legal** values
  w.r.t. the current assignment, i.e. values passing `consistent(...)` incl. global checks (C8).
  `bt_mrv_fc` = smallest current (pruned) domain. Ties: larger degree (binary constraints to
  unassigned variables), then declaration order.
- Value order: current domain order (domains are built in a deterministic order).
- `consistent(var, val, assignment, domains)`: all binary constraints with assigned neighbours hold,
  then every global check whose scope contains `var` returns True on `assignment ∪ {var: val}`.
- Forward checking: after `var = val`, (1) filter each unassigned binary neighbour; (2) for each global
  check whose scope contains `var`, for each unassigned `Z` in that scope (declaration order), keep only
  values `w` with `fn(assignment ∪ {var: val, Z: w}, current_domains)`; any wipe-out ⇒ try next value.
  Domains are copied on write; the input CSP is never mutated.
- Timeout: checked on every call; raises internally ⇒ `status="timeout"`, `assignment={}`.
- MAC (MS13): AC-3 over binary constraints only; global checks still evaluated at each node (§8.6).

### 5.5 `scheduling` (M4)

```python
def round_trip(legs, task_id) -> int | None                  # T(depot,p) + T(p,depot)
def build_base_csp(instance, legs) -> CSP
```

Variables: task ids (instance order). Values `(robot_id, slot)`, robot-major then slot ascending.
Unary (U1, U2): eligible, available, `e_t ≤ j ≤ l_t`, `round_trip ≤ L_j` (unreachable ⇒ no value).
Binary: C1 `(r, j)` differ — only between tasks whose domains share some `(r, j)`; C2 for every
`u ∈ t.after`: `slot(u) < slot(t)`.

### 5.6 `planner` (M6)

```python
# MS03 (Base)
def plan_base(instance, algo="astar", method="bt_mrv_fc", time_limit_s=10) -> Plan
def round_trip_table(instance, legs) -> list[dict]           # task, outward, return, round_trip, feasible_slots
def feasible_slots(instance, legs) -> dict[str, list[int]]
def explain_base_infeasibility(instance, legs, csp) -> Diagnosis
def with_slot_length(instance, slot, minutes) -> Instance    # all edits are pure and re-validated
def with_cell(instance, cell, char) -> Instance
def with_robot_availability(instance, robot_id, slots) -> Instance
def with_task(instance, task_id, **changes) -> Instance
# MS09 (battery)
def plan_energy(instance, algo="astar", method="bt_mrv_fc", time_limit_s=10) -> Plan
def diagnose(instance, legs, method, time_limit_s) -> str    # == diagnose_detail(...).message
def diagnose_detail(instance, legs, method, time_limit_s) -> Diagnosis
def with_battery(instance, *, B_max=None, b0=None, robot_id=None) -> Instance
def with_station_active(instance, station_id, active) -> Instance
def with_station_cell(instance, station_id, cell) -> Instance
def with_refill(instance, on) -> Instance
def with_charge_params(instance, *, rho=None, mu=None) -> Instance
def mode_table(instance, legs) -> list[dict]                 # per task × mode × station: τ_a, E1, E2, slots with τ_a ≤ L_j
def activity_segments(instance, legs, row) -> list[dict]     # travel / charge pieces of one row for the Gantt chart
```

- `feasible_slots` (display only, matches the brief's table): `fits_t = {j ∈ window : round_trip ≤ L_j}`;
  start from `[min fits, max fits]`, propagate precedence to a fix-point (`e_u ≥ e_t + 1`,
  `l_t ≤ l_u − 1` for `t ∈ u.after`), return `fits_t ∩ [e_t, l_t]`. Demo: A [1], B [2, 3], C [1, 2, 3], D [1].
- Timetable: exactly one row per (robot, slot) for **all** robots and slots, sorted by (slot, robot order).
  Base rows: `mode="direct"`, `station=None`, `charge_minutes=0`, batteries `None`, `end = T_j + round trip`.
  Idle rows: `mode="none"`, `end = start`.
- `plan_energy` accepts all five algorithms (C12, revised for MS16) and requires an enabled energy
  config (else `ValueError`). With `bfs`/`dfs`/`greedy` the leg table holds the paths those algorithms
  find, so legs can be longer than the fastest ones (more minutes and, since e = τ, more battery) and the
  triangle inequality of spec §6 may fail (a station detour can beat the "direct" leg). The plan is still
  exact **for that leg table**; an `infeasible` verdict does not prove the instance infeasible.
  Battery columns are replayed slot by slot with `battery.transition` (refill resets to `B_max`).
  Routes concatenate leg paths (`d→k→p→d` etc.); `charge_at` = index of the station visit where
  charging happens (end of the first leg for pre/charge, end of the second leg for post).
- Diagnosis order (spec §9), stop at the first match: 1 empty after U1–U2 → `task_time_or_base`
  (list all such tasks); 2 empty only after U3 → `task_battery` (list all); 3 Base CSP infeasible →
  `base_infeasible`; 4 energy CSP with `drop_station=True` solved → `station_shortage`; 5 otherwise
  `chain_battery` with `no_stations = (no active station)`. Any timeout in 3–4 → `inconclusive`.
  The diagnosis never calls `search_energy`.

As built in MS09:
- Step 4 is skipped when no station is active (C4 is empty, so `drop_station=True` gives the same
  CSP); the result is the same.
- `time_limit_s` applies to each solve, so an infeasible `plan_energy` may solve up to three times
  (main CSP, step 3, step 4).
- `stats` = Base keys + `n_x_vars` (tasks) + `n_y_vars` (robots × slots).
- `mode_table` rows: `direct` has `E1 = None`; a mode with an unreachable leg has `tau`, `E1`, `E2`
  `None` and `fits_slots = []`.
- Charging minutes are the maximal `Δ` of `battery.transition` (Property 2), so a timetable may charge
  more than strictly needed.

### 5.7 `demo`

```python
@dataclass(frozen=True)
class DemoStep:
    id: str                         # "base-1" … "base-4b", "energy-1" … "energy-6b"
    title: str                      # Vietnamese
    apply: Callable[[Instance], Instance]   # applied to the tab's DEFAULT instance
    expect_status: str
    expect_code: str | None = None  # Diagnosis.code
    expect_tasks: tuple[str, ...] = ()
    note: str = ""                  # Vietnamese explanation (spec §12.2)
    expect_no_stations: bool = False  # Diagnosis.no_stations (added in MS09)
def base_default() -> Instance      # data/assignment_instance.json
def energy_default() -> Instance    # data/assignment_energy.json
BASE_STEPS: tuple[DemoStep, ...]    # MS03
ENERGY_STEPS: tuple[DemoStep, ...]  # MS09
ENERGY_CHECKPOINTS: tuple[DemoStep, ...]  # MS09: no-station-27/28, station-x1/x2/x3 (tests, Exp 4 Part A)
```

### 5.8 `generator` (M7)

Seeded generators only (`random.Random(seed)` created inside from the `seed` argument):
`random_grid(rng, rows, cols, density, slow_ratio)`, `base_instance(seed, *, size, n_tasks, n_robots,
n_slots, density, slow_ratio, precedence_p, window_p, eligibility_p, ...)`, `energy_instance(seed, *,
..., n_stations, b_max_factor, rho=1, mu=0)`, `small_energy_instance(seed)` (2 robots, 2–3 slots,
2–3 tasks, 1–2 stations; used by the brute-force agreement test). Pickups/depot/stations on distinct
normal cells. Slot lengths are calibrated from UCS round trips: every slot is
`max round trip + rng.randint(0, 4)`, so every task fits every slot by length and feasibility is
decided by windows, eligibility, availability, precedence and capacity (C1). (MS05 fix round 1: the
first rule, "round trip of a random task + randint(0, 4)", left 58.5% of Exp 2 instances infeasible
before any search.) Same seed ⇒ identical `instance_io.dumps(...)`.

### 5.9 `energy` (M2)

```python
def reverse_dijkstra(grid, targets) -> dict[Cell, int]       # min energy from each cell to the nearest target
def energy_to_goal(grid, goal) -> dict[Cell, int]            # e_g
def energy_to_stations(grid, cells) -> dict[Cell, int]       # e_K; {} when no stations
def energy_map_matrix(grid, cells) -> list[list[int | None]] # UI layer: energy to nearest active station
```

Entering-cost model: popping `v` with distance `d` relaxes each passable neighbour `u` with `d + e(v)`.

### 5.10 `battery` (M5 helper, pure)

```python
@dataclass(frozen=True)
class ActivityCost:
    tau: int                 # τ_a
    e1: int | None           # energy before the station (None: no station)
    e2: int                  # energy after the station; total for direct; 0 for idle

@dataclass(frozen=True)
class Transition:
    feasible: bool
    b_end: int | None        # F_a(b)
    b_station: int | None    # b1
    charge_minutes: int      # Δ
    b_after_charge: int | None   # b2
    duration: int            # τ_a + Δ

def activity_cost(activity, legs) -> ActivityCost | None   # None if any leg is unreachable
def transition(activity, cost, b, L, B, rho, mu) -> Transition
def is_feasible(activity, cost, b, L, B, rho, mu) -> bool
def one_slot_upper_bound(b, L, B, rho) -> int              # min(B, b + ρ·L)       (Property 3)
def start_upper_bound(b0, B, rho, T_j, refill) -> int      # b̄_j(r) = min(B, b0 + ρ·T_j), or B if refill
def task_activities(instance, task_id) -> list[Activity]   # direct + pre/post per ACTIVE station
def charge_activities(instance) -> list[Activity]          # charge(k) per ACTIVE station (MS06)
```

Formulas are exactly spec §8.1–§8.2 (Δ uses integer ceiling `(B - b1 + ρ - 1) // ρ`).

### 5.11 `search_energy` (M2)

```python
def energy_search(instance, start, b_start, goal, algo,
                  prune_energy_map=True, prune_dominance=True, *, b_max=None) -> EnergySearchResult
```

State `(cell, battery)`; move to neighbour n if `b − e(n) ≥ μ` (cost τ(n)); charge 1 minute at an
**active** station if `b < B` (→ `min(B, b + ρ)`). Heuristic `manhattan × min_tau`. Energy-map pruning
(§7): drop a generated state when `b − μ < min(e_g(n), e_K(n))`. Dominance (§7): UCS/A* skip a popped
state if some expanded `(c, b′, cost′)` has `b′ ≥ b` and `cost′ ≤ cost`; BFS/DFS/Greedy skip if some
expanded `(c, b′)` has `b′ ≥ b`. With dominance off: exact-state closed set. Not found ⇒ run M1 BFS on
the grid: no grid path ⇒ `no_path`, else `insufficient_battery`. `time_ms` covers the state-space
search only. `b_max` defaults to `instance.robots[0].B_max` (C1); invalid `b_start` ⇒ `ValueError`.

As built in MS07:
- Nodes live in an append-only list with parent indices.
- Besides the pop-time discards above, a node that would certainly be discarded when popped is not
  pushed at all. The expansion order and every result field are unchanged; the architect checked this
  on 7,980 runs against a pop-time-only reference.
- `states_generated` counts pushed nodes after this push-time filter, start included.
- Pruning never increases `states_generated` for BFS, UCS, Greedy and A* on the tested cases. It can
  for DFS (dominance changes DFS's trajectory), so never assert per-case monotonicity for DFS.

### 5.12 `scheduling_energy` (M5)

```python
def build_energy_csp(instance, legs, drop_battery=False, drop_station=False, *,
                     modes=("direct", "pre", "post"), partial_check=True) -> CSP
def activity_of(instance, robot_id, slot, assignment, domains) -> Activity | None   # ACTIVITY; None = UNKNOWN
def battery_ok(instance, legs, robot_id, assignment, domains) -> bool               # BATTERY_OK (§10)
def task_domains(instance, legs, *, battery_filter: bool, modes=...) -> dict[str, list]   # for diagnosis steps 1–2
```

- Variables: `("X", t)` per task (instance order), then `("Y", r, j)` for every robot and slot.
- X values `(robot_id, slot, Activity)`: robot-major, slot ascending, activity order
  `direct, pre(k1), post(k1), pre(k2), post(k2), …` over **active** stations in instance order, filtered
  by `modes`. Unary U1, U2, U3 (U3 at `b̄_j(r)`). Y values: `None` first, then station ids (charge(k))
  passing U4; unavailable robot ⇒ `[None]`.
- Binary: C1, C2, C3 (Y vs X on the same (r, j)), C4 for X–X, X–Y, Y–Y on different robots, same slot,
  same station (omitted when `drop_station=True`). Add a binary constraint only when the two domains
  can actually conflict.
- Global checks: one per robot, scope = Y vars of r ∪ X vars whose domain contains r; fn = `battery_ok`.
  With `partial_check=False` the fn returns True until every variable in its scope is assigned.
- `drop_battery=True` returns `build_base_csp(instance, legs)` (C2).

### 5.13 UI and 5.14 experiments — see §9 and §8.

## 6. Contract clarifications (refinements of spec §14 — announce to the team)

| # | Clarification |
|---|---|
| C1 | `energy_search(..., *, b_max=None)`; default `instance.robots[0].B_max`. |
| C2 | `build_energy_csp(..., *, modes=("direct","pre","post"), partial_check=True)`; `drop_battery=True` ⇒ Base CSP. |
| C3 | `diagnose()` keeps `-> str`; new `diagnose_detail() -> Diagnosis`; `Plan.diagnosis: Diagnosis | None`. |
| C4 | `Plan.routes: dict[(robot_id, slot), Route(cells, charge_at)]`. |
| C5 | `EnergySearchResult.states` added; `path` drops charging repeats; `moves` = number of move actions. |
| C6 | Not found ⇒ `found=False`, `path=()`, `moves=None`, `cost=None`; unreachable `Leg(None, None, ())`. |
| C7 | Root failure is not a backtrack; empty domain before search ⇒ `infeasible` with `calls=0`. |
| C8 | `bt_mrv` counts legal values against the current assignment (AIMA); ties → degree → declaration order. |
| C9 | Late goal test for all 5 algorithms; neighbour order up, down, left, right; start = goal ⇒ `expanded=1`. |
| C10 | Loader also checks `mu ≤ b0 ≤ B_max`, stations not on the depot, unique ids across depot/tasks/stations. |
| C11 | One `TimetableRow` per (robot, slot) incl. idle; Base rows: batteries `None`, `mode="direct"`, `charge_minutes=0`. |
| C12 | (revised for MS16, 19/12/2026) `plan_base` and `plan_energy` accept all 5 algorithms. Only `ucs`/`astar` give the fastest legs; with `bfs`/`dfs`/`greedy` the result is exact for that algorithm's leg table, not for the warehouse, and the triangle inequality (spec §6) may fail. UIs never substitute another algorithm: they show the chosen one and label non-optimal legs (`leg_quality`, C17). Before MS16: `plan_energy` raised `ValueError` and the UIs fell back to A*. |
| C17 | (MS16) `web/bridge.py` adds `leg_quality` to every `plan` response and two functions, `compare_plan_algorithms` and `compare_energy_paths` (§9). The computation lives in `ui/leg_quality.py` (standard library + `warehouse` only), shared by the bridge and the Streamlit tab 2. `leg_quality` = `{algo, optimal, round_trips: [{task, algo_minutes, optimal_minutes}], extra_minutes, n_triangle_violations, triangle_violations}`; the optimal reference is `build_leg_table(instance, "astar")`; a violation is a triple (u, k, v) with u ≠ v in {depot} ∪ tasks, k a station (active or not), all three legs reachable, with T(u, k) + T(k, v) < T(u, v); at most 20 are listed, sorted by (u, k, v) in leg-point order. |
| C13 | Extra modules `battery.py` (pure battery model, shared by M5/M6) and `demo.py` (scenarios). |
| C14 | CSP variable names: Base = task id; battery = `("X", t)`, `("Y", r, j)`. |
| C15 | Extra data file `data/figure2_instance.json` (the 5×5 map of the brief's Figure 2). |
| C16 | (MS15, R11 exception) `bfs`/`dfs`/`ucs`/`greedy`/`astar`/`search` take a keyword-only `trace: Callable[[str, Cell], None] \| None = None`. Events: `("push", start)` once after `expanded = 0`; `("push", cell)` after every frontier insertion (DFS duplicates included); `("expand", cell)` after every `expanded += 1`, before the goal test; `("skip", cell)` right before every discarded pop's `continue` (DFS/UCS/Greedy/A*: a cell already visited/closed; BFS never discards; added in MS15 fix 2). So #expand = `expanded`, the frontier size at any point is #push − #expand − #skip, an exhausted search ends with #push = #expand + #skip, and the last event of a found search is `("expand", goal)`. With `trace=None` results are unchanged. Used only by the web page's search replay. |

## 7. Testing strategy

- **Default run** `uv run pytest` must stay under ~60 s; heavier suites use `@pytest.mark.slow` and are
  run with `uv run pytest -m slow` when a milestone says so. CI runs `-m "not slow"`.
- **Acceptance tests are never weakened.** A failing acceptance test means the code is wrong unless the
  architect says otherwise.
- **Independent oracles** (must not import the module they check):
  - `tests/brute_force.py` — enumerates every activity sequence per robot (idle, charge, direct, pre,
    post) with its own transition arithmetic; does **not** import `warehouse.battery` or
    `warehouse.scheduling_energy`. May use `build_leg_table` (legs are a shared input).
  - `tests/schedule_validator.py` — replays each returned plan **cell by cell** along `Plan.routes`
    (battery ≥ μ at every cell, charging only at `charge_at`, return time ≤ slot end, one activity per
    (robot, slot), each task once, eligibility, availability, windows, precedence, one robot per
    station per slot, battery continuity across slots / refill).
- **Architecture test** (`tests/test_architecture.py`): AST-scan imports; `warehouse/` only stdlib
  (+ `warehouse`); forbidden everywhere: `networkx`, `constraint`/`python-constraint`, `ortools`,
  `simpleai`, `aima*`, `pyswip`, `scipy.sparse.csgraph`, `igraph`, `legacy`; `planner` ∌ `search_energy`.
- **Determinism tests**: generators and quick experiments produce identical outputs for the same seed.
- **UI smoke tests**: `streamlit.testing.v1.AppTest` — app loads with no exception, demo buttons work.
- Mapping of the spec §21 checklists to tests is produced in MS12 (`docs/CHECKLIST.md`).

## 8. Experiment harness (`experiments/`)

- Every module exposes `NAME`, `run(quick: bool = False, seed: int = 0) -> pd.DataFrame`,
  `summarize(df) -> pd.DataFrame`, `plot(df) -> list[Figure]`, and `main(argv=None)` with
  `--quick`, `--seed`. Run as `uv run python -m experiments.<module> [--quick]`.
- Conventions as built in MS05:
  - modules also expose `EXTRA_COLUMNS` and `CHART_NAMES`;
  - scalar checks (`ucs_astar_mismatches`, `status_disagreements`, …) live in `summary.attrs`;
  - each instance's seed is a documented formula of its configuration and is recorded in the `seed`
    column;
  - shared helpers are in `experiments/common.py` (`COMMON_COLUMNS`, `ordered`, `write_csv`,
    `save_fig`, `parse_args`, `new_figure`, `style_axes`, `PALETTE`, `STATUS_COLORS`).
- CSP experiments:
  - record `empty_domains` per instance (variables with an empty domain before search);
  - report `share_trivial`, `mean_calls` and `max_calls` next to the medians, because call counts
    have heavy tails;
  - every data point of a full run must contain solved instances (brief: "use enough slots to permit
    some feasible instances").
- Battery-effect experiments (Exp 4, all parts; MS11 fix round 1): keep only instances whose Base
  CSP is solvable, so every infeasible result is caused by battery or stations. Draw
  `idx = 0, 1, 2, …`, skip Base-infeasible draws (checked with `bt_mrv_fc` outside timing) until
  the target count is reached, and report how many draws were skipped. Exp 3 keeps all instances,
  because it compares solver effort on any workload.
- Output: `results/<NAME>_raw.csv`, `results/<NAME>_summary.csv`, `results/<NAME>_<chart>.png`;
  quick runs write to `results/quick/` (git-ignored).
- CSV (§14.4): one row per run; common columns
  `exp, instance_id, seed, size, algo_or_method, status, moves, cost, expanded, calls, backtracks, time_ms`
  + experiment-specific columns (e.g. `density, weighted, B_max, stations, pruning, outcome,
  charge_minutes, states_generated, diagnosis, toggle`). Not-applicable cells are empty.
  Search `status` ∈ `{"found", "no_path"}`; energy search `status` = outcome; CSP `status` = solve status.
- Default 30 instances per data point (§16.2); quick mode uses small sizes/counts (≤ ~20 s per module).
- **Experiment set (revised 22/12/2026):** Exp 1, Exp 2, Exp 3 (module `exp2p_energy_csp`, spec
  "Exp 2+"), Exp 4 (module `exp3p_battery`, spec "Exp 3+"). Parts D (station placement) and E (leg
  algorithm) of Exp 4 were dropped on 22/12/2026 with their data and charts. Exp 1+ (energy search) and
  Exp 4+ (toggles) were dropped; energy search stays a stand-alone tab-2 query and is covered by tests.
- **Exp 4 (`exp3p_battery`): battery, fleet and stations.** Three parts, one CSV (column `part` ∈
  `A|B|C`, charts `threshold, hardness, fleet, sharing`). Seeds
  `base*1_000_000 + offset + idx` with offsets A 300_000, B 500_000, C 510_000
  (the offsets of the old `exp3p_threshold` and `exp5p_fleet`, so numbers are unchanged).
  `summary.attrs["skipped_base_infeasible"]` is a dict per part.
  - A *threshold* (old Exp 3+): sweep `α` (B_max as a multiple of the mean round trip) with every CSP
    method, plus the demo checkpoints (no-station 24–30, station-x1..x3, empty `seed`); reports
    `status_disagreements`, `hardest_alpha`, `hardest_alpha_by_method`, `demo_checkpoints`.
  - B *fleet sizing*: for each (robots k, stations s) the smallest `α` on a fixed grid such that
    `B_max = b0 = max(1, round(α × mean_rt))` is solved. Feasibility is monotone in `B_max` when
    `b0 = B_max` (Property 1 of spec §8.2), so the scan goes upward and stops at the first `solved`;
    a `timeout` is recorded and the scan continues (the answer is then an upper bound, flagged).
  - C *station sharing*: 2 robots, fixed α, workload N grows (first N tasks of one draw); status and
    diagnosis shares per charging set-up (0 stations; 1 station; 2 stations; 1 station with ρ = 2, a
    faster charger) and utilisation `N / (k × m)`.
  - Instances keep `eligibility_p = window_p = precedence_p = unavailable_p = 0`, so only robots,
    stations and battery decide feasibility. Variants are built with `instance_io.to_dict`/`from_dict`
    (keep the first k robots and s stations of one draw), so all configurations share one map and task
    set. Parts B, C keep only draws whose Base CSP with the largest fleet is solvable (as Part A).
  - Part A uses 30 instances per data point; Parts B, C use 20 (Part B is a scan per instance).
- Timing excludes instance generation, CSP construction and plotting.

## 9. UI architecture (`app.py`, `ui/`)

- `app.py`: `st.set_page_config(layout="wide")`; sidebar (search algorithm, CSP method, time limit);
  two tabs "Base — đề bài" and "Base + pin"; delegates to `ui.tab_base.render(ctx)` /
  `ui.tab_energy.render(ctx)`.
- `ui/state.py`: `Context(algo, method, time_limit_s)`; per-tab instance kept in `st.session_state`
  (`"base_instance"`, `"energy_instance"`); cached computations keyed by
  `(instance_io.dumps(inst), algo, method, time_limit_s)` via `st.cache_data`.
- `ui/draw.py`: **pure matplotlib** (no streamlit import) — `draw_map`, `draw_gantt`, `draw_battery`,
  `draw_energy_path`; testable without a browser.
- Edits go through `planner.with_*`; an `InstanceError` is shown with `st.error` and the previous
  instance is kept. Status badges: solved (green), infeasible (red), timeout (amber).
- Demo steps come from `warehouse.demo` and show expected vs actual result.
- MS14 additions (UI only, `warehouse/` untouched; as built and approved):
  - `ui/route_panel.py`: the Module 1 output for all five algorithms, on the tab-1 warehouse or on a
    random Exp 1 case built with `generator.search_case` / `walled_case` (same seed ⇒ same case as
    `results/exp1_search_raw.csv`).
  - `ui/task_editor.py`: add, edit and delete tasks through `instance_io.to_dict` / `from_dict`,
    because `with_task` cannot add or delete.
  - `ui/validation.py`: the six timetable checks of Figure 1, computed without the CSP.
  - Optional `ui/timeline.py`: robot positions at minute *t*.
  - `draw.draw_search_case`, and an optional `robot_positions` keyword on `draw_map`.
  - As built: every matplotlib figure in both tabs is rendered once per input set and cached as a PNG
    data URI (`state.figure_to_png_uri` + `st.cache_data(max_entries=64)`, shown with `st.image`);
    search results themselves are not cached. `ui/timeline.py` (Part E) was implemented.

### Web demo (`web/`, MS15, approved)

- A second, static front end: `web/index.html` + ES modules in `web/js/`, no framework, no npm.
- **Computation:** runs in the browser on the project's own Python via Pyodide 314.0.8 (CPython 3.14),
  loaded in a **module** Web Worker (Pyodide 314 rejects classic workers) via `import(".../pyodide.mjs")`.
  JS never re-implements algorithms (R1).
- **`web/bridge.py`:** a JSON-in/JSON-out API over `warehouse` (and `ui.validation`, `ui.timeline`):
  - `demo_catalog`, `check_instance`, `plan` (with `events` for animation and `explain` sentences);
  - `compare_search` (with optional `trace`), `random_search_case`, `random_instance`;
  - `energy_path`, `energy_layer`;
  - MS16 (C17): `leg_quality` in `plan` (computed by `ui/leg_quality.py`, which the bridge may import); `compare_plan_algorithms` (plan with all 5 algorithms, one
    row each, routes included so the page draws the selected algorithm without re-solving);
    `compare_energy_paths` (the 1b query with all 5 algorithms).
- **`web/build.py`:** writes `web/bundle/py.zip` (deterministic) + `manifest.json`. `web/bundle/` and
  `web/vendor/` are gitignored.
- **Serve:** `uv run python -m http.server 8600 --directory web`.
- **Explanations:** content lives in `web/content/` (glossary, algorithm matrix).
- As built: four views, *Standard*, *Extended*, *Step-by-Step Search*, *Experiments* (MS18: all text in
  English; narration tour, defence Q&A tab and introductory hints removed; the Q&A bank is kept in
  `docs/report/qa-bao-ve.json`); 53 glossary entries; the search replay counts
  frontier = push − expand − skip and plays at 0.5–2 steps/s (default 1);
  *Experiments* shows one sub-tab per experiment.
- Since 16/12/2026 (spec §1, §15 updated) the web page is the **main demo interface** for the defence;
  the Streamlit app is the fallback and the only place that re-runs quick experiments. Both call the
  same Python code.

## 10. Milestone map

| MS | Scope | Spec | Owner to study (§19) | Week |
|---|---|---|---|---|
| MS00 | bootstrap, models, instance_io, data files, architecture test, CI | §4, §14.1–14.2 | TV4 | 1 |
| MS01 | grid, 5 searches, leg table | §6, §12.1, §14.3–14.4 | TV1 | 1 |
| MS02 | CSP solver + global checks | §8.6, §10, §14.3–14.4 | TV2 | 1 |
| MS03 | Base CSP, plan_base, round-trip table, edits, Base demo steps | §2 (B2–B4), §15 | TV2, TV4 | 1 |
| MS04 | UI tab 1 | §15 | TV5 | 1 |
| MS05 | generator, Exp 1, Exp 2, tab-1 experiments → **base-freeze** | §16.2 | TV4, TV1, TV2 | 1–2 |
| MS06 | energy maps, battery model | §7, §8.1–8.2 | TV1, TV3 | 2 |
| MS07 | energy search | §7, §10 | TV1 | 2 |
| MS08 | battery CSP, brute force, agreement | §8.3–8.7, §10 | TV3, TV2 | 2 |
| MS09 | plan_energy, diagnosis, validator, 7 scenarios | §9, §12 | TV4, TV3 | 2 |
| MS10 | UI tab 2 | §15 | TV5 | 2 |
| MS11 | Exp 1+ … 4+ | §16.2 | TV1–TV4 | 3 |
| MS12 | packaging, final runs, checklist, report skeleton | §16.3–16.4, §21 | TV5, TV4 | 3 |
| MS13 | optional MAC/AC-3 (cut first) | §8.6, §17 | TV2 | 3 |
| MS14 | UI: route panel (5 algorithms, random Exp 1 warehouse), task editor, validation panel, tab-2 station move/JSON | §6, §12.1, §15; brief Module 1, Figure 1 | TV1, TV5 | 3 |
| MS15 | Web demo (HTML/JS + Pyodide): editor, planning, robot and search animations, explanations, defence Q&A; `trace` hook (R11 exception, C16) | §6–§9, §12, §15 | TV5, TV1 | 3 |
| MS16 | All 5 algorithms in Base + pin (C12 revised, C17): `plan_energy`, bridge, web tab 2 (applicability panel, 5-algorithm comparison drawn on the grid), Streamlit tab 2; per-algorithm test files for BFS and DFS | §6, §7, §9, §15 | TV4 (BFS), TV5 (DFS), TV1 (UCS/Greedy/A*) | 4 |
| MS17 | Exp 5+ fleet sizing (robots × stations × B_max, station sharing, station placement, leg algorithm); practical reading of Exp 3+/4+; web + Streamlit experiment views | §16.2 | TV4, TV3 (Part D: TV4 BFS, TV5 DFS) | 4 |
| MS18 | Web, Python messages and charts in English; display names Standard/Extended, Exp 3/Exp 4; Exp 4 Parts D–E, tour and Q&A tab removed; slower replay speeds (done by Claude Code at the user's request) | — | whole team | 4 |

**Base freeze** (after MS05 is approved, tag `base-freeze`): `grid.py`, `search.py`, `csp.py`
(except MS13 additions), `scheduling.py`, the Base parts of `planner.py`/`demo.py`, Exp 1/2 (except
adding the `mac` method to Exp 2 in MS13) — bug fixes only, each listed in the hand-off.

## 11. Verified reference numbers (independently checked by the architect)

Demo map (spec §12.1 / §14.1), depot `(3, 4)`, A `(7, 4)`, B `(5, 8)`, C `(4, 7)`, D `(7, 8)`,
K `(1, 4)`, L `(3, 2)`:

| from \ to | depot | A | B | C | D | K | L |
|---|---|---|---|---|---|---|---|
| depot | 0 | 8 | 6 | 4 | 8 | 2 | 2 |
| K | 2 | 10 | 8 | 6 | 10 | 0 | 4 |
| L | 2 | 10 | 8 | 6 | 10 | 4 | 0 |

All legs are symmetric. Round trips A/B/C/D = 16/12/8/16. BFS depot→A: 4 moves, 12 min (straight
through the two slow cells). UCS/A* depot→A: 8 moves, 8 min. Shelf at `(6, 6)` ⇒ depot→A = 10
(round trip 20 ⇒ Base infeasible); B, C, D unchanged. Feasible slots: A [1], B [2, 3], C [1, 2, 3], D [1].
Slot 1 = 15 ⇒ A **and** D have empty domains (A: window [1, 1]; D: window [1, 2], slots of 15 and 12
minutes < 16), so the Base diagnosis lists `("A", "D")`. BFS legs: A and D round trips 24 (both through
the slow cells) ⇒ both domains empty.

Figure-2 map (`data/figure2_instance.json`): rows `..~~.`, `.###.`, `.....`, `.###.`, `.....`;
depot `(0, 0)`, A `(0, 4)`, B `(2, 4)`, C `(4, 0)`, D `(4, 4)` ⇒ one-way 8/6/4/8; BFS→A 4 moves/12 min.

Legacy 10×10 (`data/legacy_10x10.json`): round trips A 16, B 12, C 18, D 14; shelf at `(9, 3)` ⇒ C = 22.

Battery scenarios (spec §12.2; μ = 0, ρ = 1, slots 16/12/16, b0 = B_max unless stated, only K unless stated):

| Step | Setting | Status | Diagnosis |
|---|---|---|---|
| 1 | B_max 30 | solved | — |
| 2 | B_max 26 | solved — B is never in slot 2; B's robot charges at K in slot 2 (10 → 8 → 16 → 14) then does B in slot 3 (→ 2) | — |
| 3 | B_max 15 | infeasible | step 2 `task_battery`, tasks A, D |
| 4 | B_max 26, no active station | infeasible | step 5 `chain_battery`, `no_stations=True` |
| 5 | step 4 + refill | solved | — |
| 6a | B_max 26, b0(R2) 22, K only | infeasible | step 4 `station_shortage` |
| 6b | 6a + L active | solved | — |

Thresholds: no station ⇒ B_max 27 infeasible, 28 feasible. Station in the dead end at distance x
(B_max 26): x = 1 (K at `(2, 4)`) and x = 2 feasible; x = 3 (open `(0, 4)`, K there) infeasible.

Energy search (B_max 26, ρ 1, μ 0): depot, b 5 → A with K: `with_charge`, 19 min, 7 charge min;
same with no active station: `insufficient_battery`; b 26 → A: `no_charge`, 8 min; b 7 → A with K:
17 min, 5 charge min.

Regression for the v1 bug (spec §8.6; the spec's numbers are illustrative): grid `["........."]`,
depot `(0, 0)`, task t at `(0, 1)` window [1, 1], station k at `(0, 2)`, task u at `(0, 7)` window
[2, 2]; one robot, B_max 20, b0 5, slots [20, 20], μ 0, ρ 1. `post(t, k)`: τ 4, b1 3, Δ 16, b2 19,
end 17; then `direct(u)` (14) ⇒ 3. With `Y(r,1) = None`, `X_u = (r, 2, direct)` and `X_t` unassigned,
`battery_ok` must return **True** (the v1 rule would prune here).

### 11.1 All five algorithms in Base + pin (MS16, checked 19/12/2026 by lifting the C12 guard locally)

Leg-table round trips on the demo map (A, B, C, D): BFS 24/12/8/24, DFS 24/36/28/36, Greedy
24/12/8/24, UCS = A* 16/12/8/16. No triangle violation on the demo map for any algorithm.

`plan_energy` on the seven battery steps (slots 16/12/16), method `bt_mrv_fc`:

| Step | BFS | DFS | Greedy | UCS = A* |
|---|---|---|---|---|
| every step 1 … 6b | infeasible, step 1 `task_time_or_base` (A, D) | infeasible, step 1 `task_time_or_base` (A, B, C, D) | as BFS | as in §11 (charge minutes: step 2 = 8, step 6b = 16, others solved = 0) |

All slots set to the same length L (otherwise the demo), B_max = b0 = B:

| L, B | BFS | DFS | Greedy | UCS = A* |
|---|---|---|---|---|
| 24, 26 | solved | infeasible, `task_time_or_base` (B, C, D) | solved | solved |
| 24, 40 | solved, 0 charge minutes | infeasible, `task_time_or_base` (B, C, D) | solved, 0 | solved, 8 |
| 36, 26 | solved | infeasible, `task_battery` (B, C, D) | solved | solved |
| 36, 40 | solved, 0 | infeasible, `station_shortage` | solved, 0 | solved, 20 |

(Charge minutes are the maximal Δ of the transition, not the minutes needed, so they are not a
battery-need metric; use travel minutes = energy instead.)

R9 per algorithm: unlimited battery and no active station ⇒ `plan_energy(algo=a)` has the same status as
`plan_base(algo=a)` for every a (demo: BFS/DFS/Greedy infeasible, UCS/A* solved).

Random `generator.energy_instance(seed, n_stations=2)`, seeds 0–39: instances with at least one triangle
violation among depot/pickups via a station: BFS 15, DFS 19, Greedy 20, UCS 0 (47/65/54/0 triples).
Seeds 0–59 with `n_stations = 1 + seed % 2`: solved UCS = A* 30, BFS 9, Greedy 8, DFS 0; every solved plan
passes `tests/schedule_validator.validate_plan`.

Energy search (1b) on the demo, depot → A, K active, B_max 26 (outcome, minutes, charge minutes):

| b0 | BFS | DFS | Greedy | UCS | A* |
|---|---|---|---|---|---|
| 5 | with_charge 19, 7 | with_charge 19, 7 | with_charge 19, 7 | with_charge 19, 7 | with_charge 19, 7 |
| 8, 10 | no_charge 8 | with_charge 17, 5 | no_charge 8 | no_charge 8 | no_charge 8 |
| 12 | no_charge 12 (4 moves, arrives with 0) | with_charge 21 | no_charge 12 | no_charge 8 | no_charge 8 |
| 26 | no_charge 12 | no_charge 12 | no_charge 12 | no_charge 8 | no_charge 8 |

With b0 8–11 the battery forbids BFS's slow 12-minute route, so BFS returns the 8-minute one. Expanded
states at b0 5: BFS 102, DFS 34, Greedy 36, UCS 98, A* 58.

### 11.2 Exp 4 Parts B–C (and the dropped Part D) prototype numbers (old Exp 5+; architect's scratch runs, indicative)

- Part B (N 6 tasks, m 4 slots, seeds 0–4, time limit 1.5 s, binary search on B): 1 robot is always
  `base_infeasible`; 2 robots need α ≈ 3.0 × mean round trip with 0–1 station and 1.7–3.0 with 2;
  3 robots need α ≈ 2.0–2.25. Some non-monotone cells came from timeouts, hence the upward scan in §8.
- Part C (2 robots, m 3, α 1.5, 10 seeds, time limit 2 s): solved out of 10 with 0/1/2 stations —
  N 2: 9/9/9; N 3: 0/1/4; N 4: 0/3/5; N 5: 0/0/0 (one `station_shortage` with 1 and 2 stations);
  N 6: 0/0/0. With every slot busy, charging time inside the slots, not the number of stations, is
  the bottleneck.
- Part D (`energy_instance` seed 1, N 4, m 3, 2 robots, α 1.5, time limit 2 s): 21 cells solved; they
  form a corridor from the depot `(1, 1)` towards the pickups; cells right next to the pickups give
  `station_shortage`, far corners `chain_battery`. Without a station: `chain_battery`. 4.3 s in total.
