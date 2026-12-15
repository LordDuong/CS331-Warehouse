# MS05 — Generator, Experiment 1, Experiment 2, tab-1 experiments → Base freeze (module M7, part 1)

> New Antigravity conversation (Planning mode): `Execute @docs/antigravity/prompts/MS05-generator-exp1-exp2.md`

## 0. Read first

- `AGENTS.md`.
- `docs/ARCHITECTURE.md` §5.8 (generator), §8 (experiment harness), §10 (Base freeze).
- `docs/spec/SPEC-base-pin.md` §14.4 (CSV columns), §16.2 (Exp 1, Exp 2), §21 (Base checklist).
- `docs/spec/ASSIGNMENT.md` — "Experiment 1 — General search", "Experiment 2 — CSP solving".
- Reference only: `legacy/robot-warehouse-simulator/experiments/common.py`, `exp1_search.py`,
  `exp2_csp.py`.

## 1. Preconditions

MS04 approved (tag `ms04`); `uv run pytest` is green.

## 2. Goal

Seeded instance generation, the two Base experiments with CSV/PNG outputs and summaries, and an
experiments section in tab 1. After approval the Base is frozen (tag `base-freeze`).

## 3. Files you may create/modify

`warehouse/generator.py`, `experiments/__init__.py`, `experiments/common.py`,
`experiments/exp1_search.py`, `experiments/exp2_csp.py`, `ui/experiments_view.py`, `ui/tab_base.py`
(add the experiments expander only), `tests/test_generator.py`, `tests/test_experiments.py`,
`results/exp1_search_*.csv|png`, `results/exp2_csp_*.csv|png`, `README.md` (section "Thí nghiệm"),
`docs/milestones/MS05-handoff.md`.

## 4. Specification

### 4.1 `warehouse/generator.py` (stdlib only; every function takes `seed` or an `rng`)

- `random_grid(rng, rows, cols, density, slow_ratio) -> tuple[str, ...]`: each cell is `#` with
  probability `density`, else `~` with probability `slow_ratio`, else `.`.
- `largest_component(grid_rows) -> list[Cell]` (normal and slow cells, 4-connectivity; deterministic order).
- `search_case(seed, size, density, weighted) -> tuple[tuple[str, ...], Cell, Cell]`: grid
  (`slow_ratio = 0.15` if weighted else `0.0`), start and goal = distinct **normal** cells of the
  largest component with Manhattan distance ≥ `size // 2` (retry deterministically).
- `walled_case(seed, size) -> same`: a weighted case whose goal's 4 neighbours are turned into shelves
  (goal unreachable, start unchanged).
- `base_instance(seed, *, size=10, n_tasks=6, n_robots=2, n_slots=3, density=0.2, slow_ratio=0.1,
  precedence_p=0.2, window_p=0.3, eligibility_p=0.2, unavailable_p=0.1) -> Instance`:
  depot and distinct pickups on normal cells of the largest component; legs with UCS
  (`build_leg_table(inst, "ucs")`) to calibrate slot lengths: each `L_j = max_rt + rng.randint(0, 4)`
  where `max_rt` is the largest task round trip, so every task fits every slot by length (changed in
  fix round 1; the first rule used the round trip of a random task); windows:
  with probability `window_p` a random sub-interval of `[1, m]`; precedence: for `i < k`, with
  probability `precedence_p` task k gets task i in `after` (acyclic); eligibility: with probability
  `eligibility_p` a random non-empty robot subset; availability: each (robot, slot) unavailable with
  probability `unavailable_p`, but each robot keeps ≥ 1 slot. Returns a validated instance (name
  `f"base-s{seed}"`).
- Same seed ⇒ identical `instance_io.dumps(...)`.

### 4.2 `experiments/common.py`

`COMMON_COLUMNS = ["exp", "instance_id", "seed", "size", "algo_or_method", "status", "moves", "cost",
"expanded", "calls", "backtracks", "time_ms"]`; `results_dir(quick) -> Path` (`results/` or
`results/quick/`, created on demand); `write_csv(df, name, quick)`; `save_fig(fig, name, quick)`;
`ordered(df, extra_columns)` (common columns first, empty for not-applicable values); a small
`argparse` helper for `--quick` and `--seed`; matplotlib style helper (Agg backend).

### 4.3 `experiments/exp1_search.py` (`NAME = "exp1_search"`)

- Full grid: sizes 10, 20, 50 × cost uniform/non-uniform × density 0.1/0.2/0.3 × 30 seeds, plus 30
  `walled_case` per size; all five algorithms on the **same** map/start/goal.
- Quick: sizes 10 and 20, density 0.2, 3 seeds, plus 2 walled cases per size.
- Rows: `exp="exp1"`, `instance_id`, `seed`, `size`, `algo_or_method=<algo>`, `status ∈ {"found",
  "no_path"}`, `moves`, `cost`, `expanded`, `time_ms`, extras `density`, `weighted`, `case`
  (`"random"`/`"unreachable"`); `calls`/`backtracks` empty.
- `summarize`: per (size, weighted, algo) on maps where all algorithms found a path: found rate, mean
  moves, mean cost, mean cost ratio vs UCS, mean expanded, mean time; plus a scalar
  `ucs_astar_mismatches` (must be 0) and the unreachable detection rate.
- Plots: expanded vs size per algorithm (log scale); cost ratio vs UCS on weighted maps; time per
  algorithm.

### 4.4 `experiments/exp2_csp.py` (`NAME = "exp2_csp"`)

- Families (30 seeds each): (a) tasks 4, 6, 8, 10, 12 with 2 robots, `n_slots = ceil(n_tasks / 2) + 1`;
  (b) robots 2, 3, 4 with 8 tasks, `n_slots = ceil(8 / n_robots) + 1`; each at constraint level
  `low` (precedence 0.1, window 0.2, eligibility 0.1) and `high` (0.25, 0.4, 0.3; was 0.4/0.5/0.4
  before fix round 1). Grid 10 × 10.
- Methods `bt`, `bt_mrv`, `bt_mrv_fc`; legs built once per instance (outside timing); time limit
  10 s (quick: 2 s). Quick: tasks 4 and 6 only, robots 2, both levels, 3 seeds.
- Rows: `exp="exp2"`, `instance_id`, `seed`, `size`, `algo_or_method=<method>`, `status`, `calls`,
  `backtracks`, `time_ms`, extras `family`, `n_tasks`, `n_robots`, `n_slots`, `level`,
  `n_constraints`, `empty_domains` (number of tasks whose CSP domain is empty before search).
- `summarize`: per (family value, level, method): share solved/infeasible/timeout, `share_trivial`
  (share of instances with `empty_domains > 0`), median, mean and max calls, median backtracks,
  median time; scalar `status_disagreements` = instances where non-timeout methods disagree (must be
  0). In the full run every (family value, level) point must have some solved instances (the brief:
  "use enough slots to permit some feasible instances").
- Plots: median calls vs n_tasks per method (log); median time vs n_tasks; stacked status shares.

### 4.5 UI

`ui/experiments_view.py`: `render_base_experiments()` shows, for Exp 1 and Exp 2, the summary tables
and PNGs from `results/` when present (else an info box with the command to run), and a button
"Chạy bản nhanh" (`key="exp_base_quick"`) that runs both modules with `quick=True` and displays their
summaries and plots (files go to `results/quick/`). `ui/tab_base.py` adds an expander
"Thí nghiệm (Exp 1, Exp 2)" calling it.

### 4.6 Full runs

Run `uv run python -m experiments.exp1_search` and `uv run python -m experiments.exp2_csp` and keep the
outputs in `results/`. Report wall-clock time in the hand-off. If a full run exceeds ~20 minutes,
reduce seeds/sizes, document the change, and ask the architect before finalising.

## 5. Required tests

- `tests/test_generator.py`: determinism (`dumps` equal for the same seed, different for another);
  generated instances validate; all pickups reachable; every task's UCS round trip ≤ every slot
  length; `search_case` start/goal are normal and far enough; `walled_case` goal unreachable; among 30
  default `base_instance` seeds, `plan_base` (method `bt_mrv_fc`, 2 s) yields at least one solved
  **and** one infeasible instance.
- `tests/test_experiments.py`: quick runs of both modules complete; columns ⊇ `COMMON_COLUMNS`;
  two quick runs give identical frames after dropping `time_ms`; Exp 1 quick has
  `ucs_astar_mismatches == 0`; Exp 2 quick has `status_disagreements == 0`.

## 6. Out of scope

Battery experiments (MS11). Changes to frozen-to-be modules except genuine bug fixes (list them).

## 7. Definition of Done

```bash
uv run ruff format . && uv run ruff check . && uv run pytest
uv run python -m experiments.exp1_search --quick && uv run python -m experiments.exp2_csp --quick
```

## 8. Hand-off

Write `docs/milestones/MS05-handoff.md`. Include: full-run times; the key summary numbers; and a
**Base checklist** table mapping every Base item of spec §21 to the test(s) or command(s) proving it.
Then stop. (After approval the architect tags `base-freeze`.)
