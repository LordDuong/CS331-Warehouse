# MS06 — Energy maps and the battery model (modules M2 part, M5 helper)

> New Antigravity conversation (Planning mode): `Execute @docs/antigravity/prompts/MS06-energy-maps-battery-model.md`

## 0. Read first

- `AGENTS.md` (note R11: the Base is frozen from now on).
- `docs/ARCHITECTURE.md` §4 (`Activity`), §5.9, §5.10, §11.
- `docs/spec/SPEC-base-pin.md` §4, §5 (A1–A7), §7 (energy-map pruning paragraph), §8.1, §8.2 (all
  formulas and Properties 1–3), §8.4 (definition of b̄_j(r)).
- Reference only: `legacy/robot-warehouse-simulator/warehouse/sim/energy.py` and `dijkstra_to` in
  `legacy/.../warehouse/search.py` (reverse multi-source Dijkstra; `(x, y)` coordinates).

## 1. Preconditions

MS05 approved, tags `ms05` and `base-freeze`; `uv run pytest` is green.

## 2. Goal

Two pure building blocks for the battery extension: energy maps (minimum energy from every cell to a
goal / to the nearest station) and the exact one-slot battery transition `F_a` of spec §8.2.

## 3. Files you may create/modify

`warehouse/energy.py`, `warehouse/battery.py`, `tests/test_energy_map.py`, `tests/test_battery.py`,
`tests/conftest.py` (fixtures only), `docs/milestones/MS06-handoff.md`.

## 4. Specification

### 4.1 `warehouse/energy.py` (ARCHITECTURE §5.9)

- `reverse_dijkstra(grid, targets) -> dict[Cell, int]`: multi-source Dijkstra on the reversed graph in
  the entering-cost model: initialise every passable target with 0; popping `v` with distance `d`
  relaxes each passable neighbour `u` with `d + grid.energy(v)`. Cells that cannot reach any target are
  absent. Ties broken with an insertion counter.
- `energy_to_goal(grid, goal)` = `reverse_dijkstra(grid, [goal])` (e_g of spec §7).
- `energy_to_stations(grid, cells)` = `reverse_dijkstra(grid, cells)`; `{}` for no stations (e_K).
- `energy_map_matrix(grid, cells) -> list[list[int | None]]`: e_K per cell, `None` for shelves and
  unreachable cells (UI layer "pin cần để tới trạm gần nhất").

### 4.2 `warehouse/battery.py` (ARCHITECTURE §5.10; formulas exactly spec §8.1–§8.2)

`ActivityCost(tau, e1, e2)` and `Transition(feasible, b_end, b_station, charge_minutes,
b_after_charge, duration)` frozen dataclasses.

`activity_cost(activity, legs)` with `d = "depot"`, `p` = task id, `k` = station id (`T` = leg time,
`E` = leg energy); returns `None` if any leg involved is unreachable:

| kind | tau | e1 | e2 |
|---|---|---|---|
| direct(t) | T(d,p) + T(p,d) | None | E(d,p) + E(p,d) |
| pre(t, k) | T(d,k) + T(k,p) + T(p,d) | E(d,k) | E(k,p) + E(p,d) |
| post(t, k) | T(d,p) + T(p,k) + T(k,d) | E(d,p) + E(p,k) | E(k,d) |
| charge(k) | T(d,k) + T(k,d) | E(d,k) | E(k,d) |
| idle | 0 | None | 0 |

`transition(activity, cost, b, L, B, rho, mu)`:
- `tau > L` ⇒ infeasible.
- idle ⇒ feasible, `b_end = b`, `duration = 0`.
- direct ⇒ `b_end = b − e2`, feasible iff `b_end ≥ mu`; `duration = tau`.
- with a station: `b1 = b − e1` (need `b1 ≥ mu`); `Δ = min(ceil((B − b1) / rho), L − tau)` using
  integer arithmetic `(B − b1 + rho − 1) // rho`; `b2 = min(B, b1 + rho·Δ)`; `b_end = b2 − e2`
  (need `≥ mu`); `duration = tau + Δ`.
- Infeasible transitions return `feasible=False` with the intermediate values that were computed
  (others `None`) and `charge_minutes = 0`.

Also: `is_feasible(...)`, `one_slot_upper_bound(b, L, B, rho) = min(B, b + rho·L)` (Property 3),
`start_upper_bound(b0, B, rho, T_j, refill) = B if refill else min(B, b0 + rho·T_j)` (b̄_j, §8.4),
`task_activities(instance, task_id)` = `[direct(t)] + [pre(t,k), post(t,k) for each ACTIVE station k in
instance order]`, `charge_activities(instance)` = `[charge(k) for each active station]`.

Docstrings (Vietnamese) state each formula and cite §8.2; explain Property 2 (why maximal charging is
enough, so no "how much to charge" variable exists).

## 5. Required tests

`tests/test_energy_map.py` (demo energy instance with K and L as targets where relevant)
- for every passable cell c: `energy_to_goal(grid, A)[c] == search(grid, c, A, "ucs").cost`;
- `energy_to_stations(grid, [K, L])[c] == min(UCS cost c→K, UCS cost c→L)` for every passable cell;
  `[depot] == 2`; with only K: `[depot] == 2`, `[K] == 0`;
- `energy_to_stations(grid, []) == {}`; matrix shape equals the grid; shelves are `None`;
- a walled-off region is absent from the maps.

`tests/test_battery.py` (demo legs from `build_leg_table(demo, "astar")`, B = 26, ρ = 1, μ = 0 unless stated)
- `charge(K)` at b = 10, L = 12: tau 4, b_station 8, Δ 8, b_after 16, b_end 14, duration 12;
- `direct(B)` at b = 10, L = 12 ⇒ infeasible; at b = 14, L = 16 ⇒ b_end 2;
- `direct(A)` at b = 15, L = 16 ⇒ infeasible; `pre(A, K)` and `post(A, K)` at L = 16 ⇒ infeasible
  (tau 20); `post(B, K)` at b = 26, L = 16: tau 16, Δ 0, b_station 12, b_end 10;
- regression instance of ARCHITECTURE §11 (build it in a fixture: grid `["........."]`, depot
  `(0, 0)`, t `(0, 1)`, k `(0, 2)`, u `(0, 7)`): `post(t, k)` at b = 5, L = 20, B = 20: tau 4,
  b_station 3, Δ 16, b_after 19, b_end 17; `pre(t, k)` gives b_end 17 too; `direct(t)` gives 3;
- integer ceiling with ρ = 4: b1 = 3, B = 20, slack L − tau = 10 ⇒ Δ = 5, b2 = 20; slack 2 ⇒ Δ = 2, b2 = 11
  (use a hand-made `ActivityCost`);
- reserve μ = 2: direct with `b − e2 == 1` infeasible, `== 2` feasible;
- idle is always feasible and keeps b; an unreachable leg ⇒ `activity_cost` is `None`;
- `start_upper_bound(10, 26, 1, 16, False) == 26`, `(10, 26, 1, 0, False) == 10`, refill ⇒ 26;
- **Properties, exhaustively** over B ∈ {10, 20}, ρ ∈ {1, 2, 3}, μ ∈ {0, 2}, L ∈ [1, 20], b ∈ [μ, B]
  and hand-made costs (tau ∈ [0, 20], e1, e2 ∈ [0, 15]) for each kind: (P1) feasible at b ⇒ feasible
  at b + 1 and `F(b + 1) ≥ F(b)`; (P3) `F(b) ≤ min(B, b + ρ·L)`; and `duration ≤ L` when feasible.
  Keep this test under a few seconds (sample deterministically if needed).

## 6. Out of scope

Search on (cell, battery) (MS07), the battery CSP (MS08). No edits to frozen Base files.

## 7. Definition of Done

```bash
uv run ruff format . && uv run ruff check . && uv run pytest
```

## 8. Hand-off

Write `docs/milestones/MS06-handoff.md`, then stop.
