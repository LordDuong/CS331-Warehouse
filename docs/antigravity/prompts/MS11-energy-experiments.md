# MS11 — Experiments 1+, 2+, 3+, 4+ (module M7, part 2)

> New Antigravity conversation (Planning mode): `Execute @docs/antigravity/prompts/MS11-energy-experiments.md`

## 0. Read first

- `AGENTS.md`.
- `docs/ARCHITECTURE.md` §5.8, §8, §11 (thresholds and checkpoints).
- `docs/spec/SPEC-base-pin.md` §7 (state-space size), §8.7, §12.2 (thresholds), §16.2 (Exp 1+ … 4+),
  §17 (cut order).
- Existing harness: `experiments/common.py`, `experiments/exp1_search.py`, `experiments/exp2_csp.py`,
  `ui/experiments_view.py`.

## 1. Preconditions

MS10 approved (tag `ms10`); `uv run pytest` is green.

## 2. Goal

The four battery experiments with reproducible CSV/PNG outputs, an `run_all` driver, and the
experiments section of tab 2. Items marked **[CUT]** may be dropped only if the architect agrees
(spec §17 order).

## 3. Files you may create/modify

`warehouse/generator.py` (add battery generators only), `experiments/exp1p_energy_search.py`,
`experiments/exp2p_energy_csp.py`, `experiments/exp3p_threshold.py`, `experiments/exp4p_ablation.py`,
`experiments/run_all.py`, `ui/experiments_view.py` (add `render_energy_experiments`),
`ui/tab_energy.py` (experiments expander only), `tests/test_experiments.py` (extend),
`tests/test_generator.py` (extend), `tests/test_ui_smoke.py` (only if a dataframe count must change),
`results/exp1p_*`, `results/exp2p_*`, `results/exp3p_*`, `results/exp4p_*`, `results/README.md`,
`README.md` (experiments section), `docs/milestones/MS11-handoff.md`.

## 4. Specification

Follow the module pattern of `experiments/exp2_csp.py`: `NAME`, `EXTRA_COLUMNS`, `CHART_NAMES`,
`run(quick, seed)`, `summarize(df)` with scalar checks in `summary.attrs`, `plot(df)`, `main(argv)`, and a
documented per-instance seed formula. Reuse `experiments.common` (`ordered`, `write_csv`, `save_fig`,
`parse_args`, `new_figure`, `style_axes`, `PALETTE`, `STATUS_COLORS`); do not duplicate it.

### 4.1 Generators (`warehouse/generator.py`)

- `energy_search_case(seed, size, n_stations) -> (Instance, start, goal)`: weighted grid (density 0.2,
  slow 0.15), start/goal as in `search_case`, `n_stations` stations on distinct normal cells of the
  largest component, one robot whose `B_max` is set by the caller.
- `energy_instance(seed, *, size=10, n_tasks=4, n_robots=2, n_slots=3, n_stations=1, b_max_factor=1.0,
  rho=1, mu=0, refill=False, precedence_p=0.2, window_p=0.2, eligibility_p=0.2) -> Instance`:
  - Base part: call `base_instance(seed, size=…, n_tasks=…, n_robots=…, n_slots=…, precedence_p=…,
    window_p=…, eligibility_p=…)`. This fixes the grid, depot, tasks, robots and the slot rule of
    ARCHITECTURE §5.8: every slot is `max round trip + rng.randint(0, 4)` (MS05 fix round 1), so every
    task fits every slot by its direct round trip.
  - Stations: `n_stations` active stations on distinct normal cells of the largest component that are
    neither the depot nor a pickup. Draw them from a second generator seeded deterministically from
    `seed` (document it), so the Base part stays equal to `base_instance(seed, …)`. Raise `ValueError`
    if there are not enough free normal cells.
  - Battery: `B_max = b0 = max(1, round(b_max_factor × mean round trip × ceil(n_tasks / n_robots)))`.
    Factor 1.0 is roughly just enough battery for a robot's share of tasks without charging; document
    the formula.
  - Validated; deterministic.

### 4.2 Exp 1+ — search on (cell, battery) (`NAME = "exp1p_energy_search"`)

Sizes 10 and 20 (50 optional if total time allows); stations 1, 2, 4; `B_max` levels
`{0.5, 0.75, 1.0, 1.5} × E*` where `E*` = plain UCS energy start→goal (rounded, ≥ 1); `b_start = B_max`;
pruning combinations none / energy_map / dominance / both; all five algorithms **[CUT: UCS and A* only]**;
30 seeds per configuration (quick: size 10, 1 station, levels 0.75 and 1.0, 2 seeds).
Rows: common columns + `B_max`, `stations`, `pruning`, `outcome` (also used as `status`),
`charge_minutes`, `states_generated`, `expanded_plain` (plain M1 search on the same start/goal),
`state_ratio = expanded / expanded_plain`. Summary: mean expanded/time per algorithm × pruning ×
level; outcome shares per level; `ucs_astar_mismatches` (must be 0). Plots: expanded by pruning per
algorithm; state ratio vs plain search; outcome shares by level.

Notes from MS07 (ARCHITECTURE §5.11):
- `states_generated` counts pushed nodes after the push-time filter.
- Pruning can increase it for DFS on single instances, so report DFS in aggregate and do not assert
  per-instance monotonicity for DFS.
- Report `astar.expanded` vs `ucs.expanded` as numbers rather than asserting it per instance.
- The state space grows with `(cells) × (B + 1)`. Time a 50 × 50 configuration before including it.

### 4.3 Exp 2+ — battery CSP (`NAME = "exp2p_energy_csp"`)

Families (30 seeds each; 2 robots and 1 station unless stated; `b_max_factor = 1.0`):

| Family | Values | Other parameters |
|---|---|---|
| tasks | 3, 4, 5, 6, 8 | `n_slots = ceil(n_tasks / 2) + 1` |
| robots | 2, 3 | 5 tasks, `n_slots = ceil(5 / n_robots) + 1` |
| slots | 3, 4, 5 | 5 tasks |
| stations | 1, 2 | 5 tasks, 4 slots |

Do not fix the slot count at 3. With 3 slots and 2 robots there are only 6 (robot, slot) pairs, so
8 tasks would be infeasible by capacity alone, before any battery reasoning. Exp 2 had this kind of
trivial infeasibility before MS05 fix round 1.

Methods `bt`, `bt_mrv`, `bt_mrv_fc` (+ `mac` if MS13 is done); time limit 10 s (quick 2 s; quick =
tasks 3 and 4, 2 seeds). Legs once per instance outside timing.

Rows: common columns + `family`, `n_tasks`, `n_robots`, `n_slots`, `n_stations`, `B_max`,
`empty_domains` and `diagnosis`.
- `empty_domains`: number of CSP variables whose domain is empty before search (only X variables can
  be empty).
- `diagnosis`: for infeasible instances, `diagnose_detail(...).code`, computed once per instance with
  `bt_mrv_fc` outside timing.

Summary per family value × method, as in Exp 2 after MS05 fix round 1:
- status shares;
- `share_trivial` (instances with `empty_domains > 0`);
- median, mean and max calls; median backtracks; median time;
- `status_disagreements` (must be 0);
- diagnosis-code distribution.

In the full run every family value must have some solved and some infeasible instances. If one does
not, report it in the hand-off and ask the architect before changing parameters.

### 4.4 Exp 3+ — battery threshold (`NAME = "exp3p_threshold"`)

30 Base-feasible instances (`energy_instance`, 4 tasks, 2 robots, 3 slots, 1 station; draw
`idx = 0, 1, …` and skip draws whose Base CSP is infeasible, ARCHITECTURE §8); for α in 0.5, 0.75, …, 4.0
set `B_max = b0 = max(1, round(α × mean round trip))`; methods as Exp 2+. Rows: common + `alpha`,
`B_max`. Also add rows for the demo checkpoints (`instance_id = "demo-" + checkpoint id`, from
`demo.ENERGY_CHECKPOINTS` and a sweep of the demo with no station for B_max 24…30). Summary: % solved
per α; median calls/time per method per α; the α with the highest median time (hardest region).
Plots: % feasible vs α; median calls vs α (log) per method.

### 4.5 Exp 4+ — constraint ablation (`NAME = "exp4p_ablation"`)

30 Base-feasible instances (`energy_instance`, 5 tasks, 2 robots, 3 slots, 1–2 stations alternating by
draw index, `b_max_factor 0.7`; skip Base-infeasible draws as in Exp 3+). MS11 fix round 1: with
factor 1.0 the battery never binds (`ceil(5/2) = 3` = slots) and every infeasible instance was
Base-infeasible, so no toggle changed % solved. Toggles
(each compared with the default): `refill` on/off; C4 on/off (`drop_station`); modes full vs
charge-only (`modes=("direct",)`); partial check on/off — **[CUT: refill and partial check only]**.
Method `bt_mrv_fc` (all three if time allows). Rows: common + `toggle`, `toggle_value`. Summary per
toggle: % solved, median backtracks, median time, and the change vs default. State which constraint
makes the problem hardest, with numbers: the constraint whose removal (`refill` on, C4 off) raises
% solved the most; report `modes` and `partial_check` separately as model/solver-effort toggles.

### 4.6 `experiments/run_all.py`

`uv run python -m experiments.run_all [--quick]` runs exp1, exp2, exp1p, exp2p, exp3p, exp4p and writes
`results/README.md` (or `results/quick/README.md`): one section per experiment with the files produced,
the key summary numbers and runtime.

### 4.7 UI

Before adding the tab-2 view, cache the CSV reads in `ui/experiments_view.py` (for example
`st.cache_data` keyed by file path and modification time). They take about 0.7 s on every app
rerun today, and `AppTest` reruns the whole app, so the fast suite reached about 59 s after MS10.

`render_energy_experiments()` mirrors the Base view (tables + PNGs from `results/`, button
"Chạy bản nhanh" with `key="exp_energy_quick"` writing to `results/quick/`); tab 2 shows it in the
"Thí nghiệm (Exp 1+ … 4+)" expander.

### 4.8 Full runs

Run every module in full mode, keep outputs in `results/`, report runtimes. Target ≤ 60 minutes total;
if exceeded, propose reductions to the architect before finalising.

## 5. Required tests (`tests/test_experiments.py`)

`tests/test_experiments.py`:
- quick runs of the four modules complete;
- required columns present;
- two quick runs identical without `time_ms`;
- Exp 1+ quick `ucs_astar_mismatches == 0`;
- Exp 2+ quick `status_disagreements == 0`;
- Exp 3+ demo rows: `no-station-27` infeasible, `no-station-28` solved, `station-x1` and `station-x2`
  solved, `station-x3` infeasible.

`tests/test_generator.py`:
- generators deterministic;
- the Base part of `energy_instance(seed, …)` equals `base_instance(seed, …)`;
- stations sit on distinct free normal cells;
- every task's UCS round trip ≤ every slot length.

Suite budget: `uv run pytest` must stay under about 60 s (AGENTS.md §5). Report the time before
and after this milestone. Mark a new test `@pytest.mark.slow` only if it is not on the list
above, and say so in the hand-off.

## 6. Out of scope

Changes to algorithms. Packaging (MS12).

## 7. Definition of Done

```bash
uv run ruff format . && uv run ruff check . && uv run pytest
uv run python -m experiments.run_all --quick
```

## 8. Hand-off

Write `docs/milestones/MS11-handoff.md` with runtimes, key findings per experiment (numbers), anything
cut, then stop.
