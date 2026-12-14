# MS01 — Grid, five search algorithms, leg table (module M1)

> New Antigravity conversation (Planning mode): `Execute @docs/antigravity/prompts/MS01-grid-search-legs.md`

## 0. Read first

- `AGENTS.md`.
- `docs/ARCHITECTURE.md` §3, §4 (`SearchResult`, `Leg`, `LegTable`), §5.2, §5.3, §6 (C6, C9), §11.
- `docs/spec/SPEC-base-pin.md` §6, §12.1, §14.3, §14.4.
- `docs/spec/ASSIGNMENT.md` — Module 1 (incl. Figure 2 and its numbers).
- Reference only: `legacy/robot-warehouse-simulator/warehouse/search.py`, `grid.py` — they use
  `(x, y)` coordinates, a different neighbour order and a special case for start = goal. **Do not copy**;
  follow ARCHITECTURE.

## 1. Preconditions

MS00 approved (tag `ms00`); `uv run pytest` is green.

## 2. Goal

Implement the state-space search problem of spec §6 on the grid and the five algorithms with exact
counting conventions, then the leg table used by every scheduler.

## 3. Files you may create/modify

`warehouse/grid.py`, `warehouse/search.py`, `tests/test_grid.py`, `tests/test_search.py`,
`tests/test_leg_table.py`, `tests/conftest.py` (add fixtures only), `docs/milestones/MS01-handoff.md`.

## 4. Specification

### 4.1 `warehouse/grid.py`

As ARCHITECTURE §5.2. `Grid(rows, terrain, cost)`; `Grid.from_instance(inst)`.
`kind(c)` maps the grid char through `terrain`. `tau(c) = cost[kind]` for passable cells (shelves are
never entered). `energy(c)` returns `tau(c)` but is a separate method (spec §4: e = τ, kept separate).
`neighbors(c)` yields passable in-bounds cells in `NEIGHBOR_ORDER = ((-1,0), (1,0), (0,-1), (0,1))`.
`min_tau` = minimum cost among passable kinds in the cost map (1 for the default map).

### 4.2 `warehouse/search.py`

As ARCHITECTURE §5.3. Problem formulation (spec §6): state = cell; actions = move to a passable
4-neighbour; step cost = τ(entered cell); goal test = cell == goal;
h(c) = manhattan(c, goal) × `grid.min_tau` (admissible and consistent).

| Algorithm | Frontier | Duplicate handling | Priority |
|---|---|---|---|
| BFS | FIFO `deque` | mark *reached* when pushed | — |
| DFS | LIFO list of `(cell, parent)` | skip if visited when popped; push neighbours in reverse order | — |
| UCS | heap `(g, counter, cell)` | best-g map; closed set; skip closed pops | g |
| Greedy | heap `(h, counter, cell)` | closed set; parent fixed at first discovery | h |
| A* | heap `(g + h, counter, cell)` | best-g map; closed set; skip closed pops | g + h |

Common rules (C6, C9):
- Goal test **when a state is popped**, for all five. `expanded` += 1 for every popped state that is not
  skipped, goal included. No special case for start == goal (result: found, `path=(start,)`,
  `moves=0`, `cost=0`, `expanded=1`).
- Start or goal out of bounds or impassable ⇒ `found=False`, `path=()`, `moves=None`, `cost=None`,
  `expanded=0`.
- Not found after exhausting the frontier ⇒ same fields as above but with the real `expanded`.
- `time_ms` = `(perf_counter() - t0) * 1000` around the algorithm call only.
- `search(grid, start, goal, algo)` dispatches on `ALGORITHMS`; unknown algo ⇒ `ValueError` listing
  the valid names. Accepts tuples; do not mutate inputs.
- `path_cost(grid, path)` = Σ τ over `path[1:]`; the result's `cost` must equal it.

`leg_points(instance)` returns an ordered dict `{"depot": depot, <task ids>: pickups, <station ids>:
cells}` (all stations, active or not, when `instance.energy` is not None).

`build_leg_table(instance, algo="astar")` returns a `LegTable` for **every ordered pair** of points
(diagonal included). Same cell ⇒ `Leg(0, 0, (cell,))`. Otherwise run `search` once per distinct
`(cell_u, cell_v)` pair (memoise) and build `Leg(time=result.cost, energy=Σ grid.energy(c) for c in
path[1:], path=result.path)`; unreachable ⇒ `Leg(None, None, ())`. Compute both directions; never
assume symmetry (spec §6).

Docstrings in Vietnamese, citing spec §6 / §14.3 / §14.4.

## 5. Required tests

`tests/test_grid.py`
- kinds, `passable`, `tau`/`energy` (normal 1, slow 5), shelves impassable, out-of-bounds handling;
- `neighbors((1, 1))` on an open 3×3 grid is exactly `[(0, 1), (2, 1), (1, 0), (1, 2)]`;
- `min_tau == 1` for the demo grid.

`tests/test_search.py` (parametrise over all five algorithms where it applies)
- start == goal ⇒ found, `path == (s,)`, `moves == 0`, `cost == 0`, `expanded == 1`;
- unreachable goal (walled in) ⇒ not found, `path == ()`, `moves is None`, `cost is None`;
- goal on a shelf / out of bounds ⇒ not found, `expanded == 0`;
- corridor `["...."]` from `(0, 0)` to `(0, 3)` ⇒ `expanded == 4` for every algorithm;
- path validity on several maps: endpoints, 4-adjacent steps, passable cells, `moves == len(path) - 1`,
  `cost == path_cost(...)`;
- weighted terrain: grid `[".~~~.", ".....", "....."]`, `(0, 0)` → `(0, 4)`: BFS `moves == 4`,
  `cost == 16`; UCS and A* `cost == 6`, `moves == 6`;
- **UCS and A\* return the same cost on ≥ 50 seeded random maps** (sizes 8/12/20, shelf density
  0.1–0.3, slow ratio 0.1–0.2, random start/goal, `random.Random(seed)`), found flags equal for all
  five algorithms, and `astar.expanded <= ucs.expanded`;
- demo map (`energy_instance` grid), depot `(3, 4)` → A `(7, 4)`: BFS `moves == 4`, `cost == 12`,
  path `((3,4), (4,4), (5,4), (6,4), (7,4))`; UCS and A* `moves == 8`, `cost == 8`; DFS and Greedy found;
- Figure-2 map (`figure2_instance`), depot → A `(0, 4)`: BFS 4 moves / 12; UCS and A* 8 moves / 8;
- determinism: running each algorithm twice gives identical `path` and `expanded`;
- `search(..., "foo")` raises `ValueError`.

`tests/test_leg_table.py`
- energy demo: 49 keys (7 points × 7); rows `depot`, `K`, `L` exactly as ARCHITECTURE §11; every leg
  symmetric in time; `energy == time`; path endpoints match `point_cell`; diagonal `Leg(0, 0, (cell,))`;
- Base demo (no energy): 25 keys (depot + 4 tasks);
- round trips (`T(depot,t) + T(t,depot)`): demo 16/12/8/16; figure-2 16/12/8/16; legacy 16/12/18/14;
- `build_leg_table(demo, "bfs")["depot", "A"].time == 12` (algorithm choice is honoured);
- demo grid with a shelf at `(6, 6)` (build it with `dataclasses.replace` on `grid`) ⇒
  depot→A `time == 10`, depot→B/C/D unchanged;
- legacy grid with a shelf at `(9, 3)` ⇒ round trip C == 22;
- a pickup walled in by shelves ⇒ `Leg(None, None, ())`, `found` is False.

## 6. Out of scope

CSP, scheduling, energy, UI. No changes to `models.py`/`instance_io.py` (ask if you think one is needed).

## 7. Definition of Done

```bash
uv run ruff format . && uv run ruff check . && uv run pytest
uv run python -c "
from warehouse.instance_io import load
from warehouse.grid import Grid
from warehouse.search import search
i = load('data/assignment_energy.json'); g = Grid.from_instance(i)
for a in ('bfs','dfs','ucs','greedy','astar'):
    r = search(g, i.depot, i.task('A').pickup, a); print(a, r.found, r.moves, r.cost, r.expanded)"
# BFS must print 4 12; UCS and A* must print 8 8.
```

## 8. Hand-off

Write `docs/milestones/MS01-handoff.md` (template `_HANDOFF_TEMPLATE.md`), include the output of the
command above, then stop.
