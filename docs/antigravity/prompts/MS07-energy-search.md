# MS07 — Search on (cell, battery) with charging and pruning (module M2)

> New Antigravity conversation (Planning mode): `Execute @docs/antigravity/prompts/MS07-energy-search.md`

## 0. Read first

- `AGENTS.md`.
- `docs/ARCHITECTURE.md` §4 (`EnergySearchResult`), §5.11, §6 (C1, C5), §11 (energy-search numbers).
- `docs/spec/SPEC-base-pin.md` §7 (whole section), §10 (`ENERGY_SEARCH` pseudocode), §14.2–§14.4,
  §15 (Tab 2 box "Tìm đường có pin").
- Code to reuse: `warehouse/grid.py`, `warehouse/search.py` (`search`, `manhattan`), `warehouse/energy.py`.

## 1. Preconditions

MS06 approved (tag `ms06`); `uv run pytest` is green.

## 2. Goal

Sub-problem 1b: can a robot at `s` with battery `b_s` reach `g` keeping battery ≥ μ, charging at
active stations on the way (no limit on stations or time), and what is the minimum number of minutes?
All five algorithms on the same state space, with two optional pruning rules, plus an outcome label.

## 3. Files you may create/modify

`warehouse/search_energy.py`, `tests/test_search_energy.py`, `docs/milestones/MS07-handoff.md`.

## 4. Specification

```python
def energy_search(instance, start, b_start, goal, algo,
                  prune_energy_map=True, prune_dominance=True, *, b_max=None) -> EnergySearchResult
```

- Parameters: `rho`, `mu`, active stations from `instance.energy` (`ValueError` if `instance.energy is
  None`); `B = b_max if b_max is not None else instance.robots[0].B_max` (`ValueError` if `None`);
  `ValueError` unless `mu ≤ b_start ≤ B`.
- State `(cell, b)`. Successors in this order: moves to `grid.neighbors(c)` (cost `τ(n)`, new battery
  `b − e(n)`, allowed only if `≥ mu`), then the charge action if `c` is an active station and `b < B`
  (cost 1, battery `min(B, b + rho)`).
- Energy-map pruning (`prune_energy_map=True`): precompute `e_g = energy_to_goal(grid, goal)` and
  `e_K = energy_to_stations(grid, active station cells)`; discard a generated successor `(n, b2)` when
  `b2 − mu < min(e_g.get(n, ∞), e_K.get(n, ∞))`. Without it, only `b2 ≥ mu` is required.
- Frontier/priority: BFS FIFO; DFS LIFO (push successors in reverse so the first successor is
  explored first); UCS `g`; Greedy `h`; A* `g + h`, with `h = manhattan(c, goal) × grid.min_tau`;
  ties by insertion counter.
- Use a **node list** (each pushed node = `(cell, b, g, parent_index, action)`) so paths are rebuilt by
  following parent indices; this is robust with dominance pruning.
- Goal test when popped; `expanded` counts popped nodes not discarded (goal included);
  `states_generated` counts pushed nodes (start included).
- Discarding popped nodes:
  - dominance on, UCS/A*: discard if an expanded node at the same cell has `b′ ≥ b` and `g′ ≤ g`;
  - dominance on, BFS/DFS/Greedy: discard if an expanded node at the same cell has `b′ ≥ b`;
  - dominance off (all): discard if the exact state `(cell, b)` was already expanded
    (UCS/A* may additionally skip pushing a state whose best known `g` is not improved).
- Found ⇒ `path` = cells along the node chain with consecutive duplicates (charging) removed;
  `states` = full `(cell, b)` chain; `moves` = number of move actions; `charge_minutes` = number of
  charge actions; `cost` = Σ τ(moves) + charge minutes; `outcome = "with_charge"` if
  `charge_minutes > 0` else `"no_charge"`.
- Not found ⇒ `found=False`, `path=()`, `moves=None`, `cost=None`, `charge_minutes=0`, `states=()`;
  outcome `"insufficient_battery"` if `search(grid, start, goal, "bfs").found` else `"no_path"`.
  This classification check is **not** included in `time_ms`.
- Start or goal impassable ⇒ `no_path`, `expanded = 0`. Start == goal ⇒ found, `cost = 0`,
  `no_charge`, `expanded = 1`.
- Must not be imported by `warehouse/planner.py` (architecture test).

## 5. Required tests (`tests/test_search_energy.py`)

Demo energy instance (B = 26, ρ = 1, μ = 0; K active, L inactive by default):
- depot, b = 5 → A, UCS and A*: found, `with_charge`, `cost == 19`, `charge_minutes == 7`, `moves == 12`;
- same with K deactivated (no active station): not found, `insufficient_battery`;
- b = 26 → A: `no_charge`, `cost == 8`, `moves == 8`;
- b = 7 → A with K: `cost == 17`, `charge_minutes == 5`;
- goal walled in by shelves ⇒ `no_path`;
- for **all five** algorithms on the b = 5 case: found; consecutive `states` cells are 4-adjacent or
  equal (equal only at an active station with battery +ρ capped at B); battery ≥ μ along `states`;
  `cost` recomputed from `states` equals `cost`;
- start == goal; invalid `b_start` (> B, < μ) and `instance.energy is None` raise `ValueError`.

Random (≥ 30 seeded cases from `generator.random_grid`, 8×8–12×12, 1–2 random stations on normal
cells, B ∈ [5, 30], μ ∈ {0, 1}, random `b_start ∈ [μ, B]`, ρ ∈ {1, 2}): build the `Instance` with
`dataclasses.replace` on a demo-like base or `instance_io.from_dict`.
- UCS and A* agree on `found` and `cost`; `astar.expanded <= ucs.expanded`;
- for UCS and A*, `(found, cost)` identical across all four `(prune_energy_map, prune_dominance)`
  combinations; for BFS, DFS, Greedy, `found` identical across the four combinations;
- `states_generated` with both prunings ≤ without any pruning, per case, for BFS, UCS, Greedy and A*.
  Not for DFS: dominance pruning changes DFS's trajectory, and on some cases DFS then generates more
  states (architect checked 200 seeds: DFS only, 8 cases, e.g. seed 15). Document such a case in the
  hand-off;
- BFS uses no more actions (moves + charges) than UCS;
- `outcome` is `no_path` exactly when plain BFS finds no grid path.

## 6. Out of scope

CSP, planner, UI. No edits to frozen files or to `energy.py`/`battery.py` (ask if a change is needed).

## 7. Definition of Done

```bash
uv run ruff format . && uv run ruff check . && uv run pytest
uv run python -c "
from warehouse.instance_io import load
from warehouse.search_energy import energy_search
i = load('data/assignment_energy.json')
for a in ('bfs','dfs','ucs','greedy','astar'):
    r = energy_search(i, i.depot, 5, i.task('A').pickup, a)
    print(a, r.outcome, r.cost, r.charge_minutes, r.expanded, r.states_generated)"
# UCS and A* must print: with_charge 19 7 ...
```

## 8. Hand-off

Write `docs/milestones/MS07-handoff.md` (include the output above and a small table of expanded /
generated states with and without pruning on the demo), then stop.
