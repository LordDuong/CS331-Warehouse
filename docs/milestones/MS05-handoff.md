# MS05 hand-off — Generator, Experiment 1, Experiment 2, tab-1 experiments → Base freeze (module M7, part 1)

- Date: 2026-12-15
- Agent / model: Antigravity (Gemini)
- Prompt: `docs/antigravity/prompts/MS05-generator-exp1-exp2.md`

## 1. Summary

Implemented the stdlib-only seeded generator module (`warehouse/generator.py`), the reusable experiment harness (`experiments/common.py`), Experiment 1 (`experiments/exp1_search.py`), Experiment 2 (`experiments/exp2_csp.py`), and the Tab 1 experiments view (`ui/experiments_view.py`, wired into a collapsed `"Thí nghiệm (Exp 1, Exp 2)"` expander in `ui/tab_base.py`). Executed full runs of both Base experiments and stored their raw CSVs, summary CSVs, and 6 visually inspected PNG charts under `results/` (`exp1_search` in 3.01 s; `exp2_csp` in 9.72 s). Added unit and integration tests (`tests/test_generator.py`, `tests/test_experiments.py`), updated the `"Thí nghiệm"` section of `README.md`, and verified the full Definition of Done (225 tests passing, `ruff format` and `ruff check` clean). No frozen/Base algorithm modules (`grid.py`, `search.py`, `csp.py`, `scheduling.py`, `planner.py`, `demo.py`, `models.py`, `instance_io.py`) were modified.

## 2. Files

| File | Created / Modified | Purpose |
|---|---|---|
| `warehouse/generator.py` | Created | Stdlib-only seeded generators: `random_grid`, `largest_component`, `search_case`, `walled_case`, `base_instance` |
| `experiments/__init__.py` | Created | Experiments package marker (Module M7) |
| `experiments/common.py` | Created | `COMMON_COLUMNS`, `results_dir`, `ordered`, `write_csv`, `save_fig`, `parse_args`, Agg OO matplotlib helpers |
| `experiments/exp1_search.py` | Created | Exp 1 (`NAME = "exp1_search"`): 5 search algorithms across sizes/costs/densities + walled cases, `run`, `summarize`, `plot`, `main` |
| `experiments/exp2_csp.py` | Created | Exp 2 (`NAME = "exp2_csp"`): 3 CSP methods across `tasks` and `robots` families × `low`/`high` constraint levels, `run`, `summarize`, `plot`, `main` |
| `ui/experiments_view.py` | Created | `render_base_experiments()` displaying `results/` summaries & PNGs (or `st.info` CLI hint) plus `"Chạy bản nhanh"` (`key="exp_base_quick"`) writing to `results/quick/` |
| `ui/tab_base.py` | Modified | Added collapsed expander `"Thí nghiệm (Exp 1, Exp 2)"` calling `render_base_experiments()` at the bottom of `render(ctx)` only |
| `tests/test_generator.py` | Created | 7 unit tests covering determinism, validation, reachability, `search_case`, `walled_case`, and 30-seed solved + infeasible coverage |
| `tests/test_experiments.py` | Created | 5 tests covering `ordered`, quick Exp 1 & Exp 2 schema/determinism/invariants/plots, CLI `results/quick/` output, and Tab 1 quick-button `AppTest` smoke test |
| `tests/test_ui_smoke.py` | Modified | Adjusted `len(at.dataframe)` assertion to expect `2 + exp_tables` (where `exp_tables ∈ {0, 1, 2}` reflects Exp 1/2 summary CSVs in `results/`) while keeping all MS04 table assertions on `at.dataframe[0]` and `at.dataframe[1]` intact (approved in MS05 plan) |
| `results/exp1_search_raw.csv` | Created | Full Exp 1 raw output (3,150 search runs across 630 maps) |
| `results/exp1_search_summary.csv` | Created | Full Exp 1 summary table (30 rows: 3 sizes × 2 cost regimes × 5 algorithms) |
| `results/exp1_search_expanded.png` | Created | Mean expanded nodes vs grid size (log scale, uniform & weighted panels) |
| `results/exp1_search_cost_ratio.png` | Created | Mean cost ratio vs UCS on weighted maps |
| `results/exp1_search_time.png` | Created | Mean runtime (ms) vs grid size (log scale, uniform & weighted panels) |
| `results/exp2_csp_raw.csv` | Created | Full Exp 2 raw output (1,440 CSP solves across 480 instances) |
| `results/exp2_csp_summary.csv` | Created | Full Exp 2 summary table (48 rows: 8 configs × 2 levels × 3 methods) |
| `results/exp2_csp_calls.png` | Created | Median recursive calls vs `n_tasks` (`symlog`/`log` scale, low & high panels) |
| `results/exp2_csp_time.png` | Created | Median solve time (ms) vs `n_tasks` (log scale, low & high panels) |
| `results/exp2_csp_status.png` | Created | Stacked status shares (`solved` / `infeasible` / `timeout`) across `tasks` and `robots` families |
| `README.md` | Modified | Updated section `"Thí nghiệm"` only with Exp 1 & Exp 2 CLI commands and output paths |
| `docs/milestones/MS05-handoff.md` | Created | This hand-off note |

## 3. Public API added or changed

```python
# warehouse/generator.py (stdlib + warehouse only)
def random_grid(
    rng: random.Random,
    rows: int,
    cols: int,
    density: float,
    slow_ratio: float,
) -> tuple[str, ...]: ...
def largest_component(grid_rows: Sequence[str]) -> list[Cell]: ...
def search_case(
    seed: int, size: int, density: float, weighted: bool
) -> tuple[tuple[str, ...], Cell, Cell]: ...
def walled_case(seed: int, size: int) -> tuple[tuple[str, ...], Cell, Cell]: ...
def base_instance(
    seed: int,
    *,
    size: int = 10,
    n_tasks: int = 6,
    n_robots: int = 2,
    n_slots: int = 3,
    density: float = 0.2,
    slow_ratio: float = 0.1,
    precedence_p: float = 0.2,
    window_p: float = 0.3,
    eligibility_p: float = 0.2,
    unavailable_p: float = 0.1,
) -> Instance: ...

# experiments/common.py
REPO_ROOT: Path
COMMON_COLUMNS: list[str]
PALETTE: tuple[str, ...]
STATUS_COLORS: dict[str, str]
def results_dir(quick: bool = False) -> Path: ...
def ordered(df: pd.DataFrame, extra_columns: Sequence[str] = ()) -> pd.DataFrame: ...
def write_csv(df: pd.DataFrame, name: str, quick: bool = False) -> Path: ...
def save_fig(fig: Figure, name: str, quick: bool = False, *, dpi: int = 150) -> Path: ...
def parse_args(argv: Sequence[str] | None = None, *, description: str = "") -> argparse.Namespace: ...
def new_figure(nrows: int = 1, ncols: int = 1, *, figsize: tuple[float, float] = (10.5, 4.4), dpi: int = 150, **subplot_kw: Any) -> tuple[Figure, Any]: ...
def style_axes(ax: Axes, *, grid_axis: str = "y") -> None: ...

# experiments/exp1_search.py
NAME = "exp1_search"
EXTRA_COLUMNS = ("density", "weighted", "case")
CHART_NAMES = ("expanded", "cost_ratio", "time")
def run(quick: bool = False, seed: int = 0) -> pd.DataFrame: ...
def ucs_astar_mismatches(df: pd.DataFrame) -> int: ...
def unreachable_detection_rate(df: pd.DataFrame) -> float: ...
def summarize(df: pd.DataFrame) -> pd.DataFrame: ...  # attrs: ucs_astar_mismatches, unreachable_detection_rate
def plot(df: pd.DataFrame) -> list[Figure]: ...
def main(argv: Sequence[str] | None = None) -> tuple[pd.DataFrame, pd.DataFrame]: ...

# experiments/exp2_csp.py
NAME = "exp2_csp"
EXTRA_COLUMNS = ("family", "n_tasks", "n_robots", "n_slots", "level", "n_constraints")
CHART_NAMES = ("calls", "time", "status")
def run(quick: bool = False, seed: int = 0) -> pd.DataFrame: ...
def status_disagreements(df: pd.DataFrame) -> int: ...
def summarize(df: pd.DataFrame) -> pd.DataFrame: ...  # attrs: status_disagreements
def plot(df: pd.DataFrame) -> list[Figure]: ...
def main(argv: Sequence[str] | None = None) -> tuple[pd.DataFrame, pd.DataFrame]: ...

# ui/experiments_view.py
def render_base_experiments() -> None: ...
```

## 4. Full-run timing & key summary numbers

- **`uv run python -m experiments.exp1_search`** (seed `0`, 630 maps, 3,150 search runs): **3.01 s** wall-clock time.
  - `ucs_astar_mismatches = 0` (630/630 maps match on both status and optimal cost).
  - `unreachable_detection_rate = 100.0%` (450/450 runs across 90 walled maps).
  - Key weighted-grid numbers (90 maps per size across densities 0.1/0.2/0.3):

| Size | Algo | Mean moves | Mean cost | Cost ratio vs UCS | Mean expanded | Mean time (ms) |
|---|---|---:|---:|---:|---:|---:|
| 10×10 | BFS | 9.12 | 13.83 | 1.2303 | 50.80 | 0.0485 |
| 10×10 | DFS | 26.10 | 40.54 | 3.9839 | 40.07 | 0.0488 |
| 10×10 | UCS | 9.61 | 11.48 | 1.0000 | 47.77 | 0.0697 |
| 10×10 | Greedy | 9.32 | 14.12 | 1.2531 | 11.70 | 0.0188 |
| 10×10 | A* | 9.61 | 11.48 | 1.0000 | 23.58 | 0.0418 |
| 50×50 | BFS | 45.37 | 72.08 | 1.3817 | 1253.43 | 1.1783 |
| 50×50 | DFS | 484.01 | 775.34 | 17.2650 | 948.72 | 1.1749 |
| 50×50 | UCS | 48.41 | 53.21 | 1.0000 | 1234.74 | 1.8387 |
| 50×50 | Greedy | 50.72 | 80.14 | 1.5169 | 68.91 | 0.1124 |
| 50×50 | A* | 48.46 | 53.21 | 1.0000 | 333.64 | 0.5790 |

  - On 50×50 weighted maps, A* achieves the exact same optimal cost as UCS (`1.0000×`) while expanding **3.70× fewer nodes** (333.6 vs 1,234.7) and running **3.18× faster** (0.58 ms vs 1.84 ms). BFS minimizes moves (45.37) at 1.38× optimal time cost; Greedy expands the fewest nodes (68.9) at 1.52× cost; DFS blows up to 17.27× cost.

- **`uv run python -m experiments.exp2_csp`** (seed `0`, 480 instances, 1,440 CSP solves, 10 s time limit): **9.72 s** wall-clock time.
  - `status_disagreements = 0` (480/480 instances agree across all 3 methods); `0` timeouts.
  - Key `tasks` family (`n_robots = 2`, `level = low`) numbers (30 seeds per point):

| `n_tasks` | `n_slots` | Share solved | Method | Median calls | Median backtracks | Median time (ms) | Mean calls (raw) | Max calls (raw) |
|---:|---:|---:|---|---:|---:|---:|---:|---:|
| 4 | 3 | 0.4000 | `bt` | 2.5 | 0.0 | 0.0067 | 4.90 | 37 |
| 4 | 3 | 0.4000 | `bt_mrv` | 1.0 | 0.0 | 0.0095 | 2.50 | 7 |
| 4 | 3 | 0.4000 | `bt_mrv_fc` | 0.5 | 0.0 | 0.0047 | 2.23 | 5 |
| 6 | 4 | 0.5000 | `bt` | 7.0 | 0.5 | 0.0171 | 26.37 | 215 |
| 6 | 4 | 0.5000 | `bt_mrv` | 7.0 | 0.0 | 0.0583 | 4.60 | 12 |
| 6 | 4 | 0.5000 | `bt_mrv_fc` | 6.0 | 0.0 | 0.0294 | 4.03 | 9 |
| 10 | 6 | 0.2000 | `bt` | 50.5 | 39.5 | 0.1664 | 6784.83 | 150715 |
| 10 | 6 | 0.2000 | `bt_mrv` | 3.0 | 0.5 | 0.0866 | 4.53 | 22 |
| 10 | 6 | 0.2000 | `bt_mrv_fc` | 1.0 | 0.0 | 0.0346 | 3.43 | 15 |
| 12 | 7 | 0.1667 | `bt` | 10.5 | 2.5 | 0.0385 | 31974.07 | 651131 |
| 12 | 7 | 0.1667 | `bt_mrv` | 2.0 | 0.0 | 0.0761 | 22.73 | 457 |
| 12 | 7 | 0.1667 | `bt_mrv_fc` | 1.0 | 0.0 | 0.0295 | 10.57 | 158 |

  - Highlights two textbook observations: (1) on small instances (`n_tasks = 4, 6` low), `bt_mrv` is slower in median ms than plain `bt` due to per-node MRV legal-value counting overhead; (2) on larger instances (`n_tasks = 10, 12` low), plain `bt` explodes up to 651,131 calls while `bt_mrv_fc` cuts mean calls by > 3,000× (max 158 calls). At `high` constraint level (`n_tasks ≥ 8`), ≥ 18/30 instances fail unary filtering before search (`calls = 0`, `backtracks = 0` per C7), yielding median calls of `0.0` (while non-empty instances still show > 30× fewer calls for `bt_mrv_fc` vs `bt`).

## 5. Acceptance criteria & Base checklist (spec §21)

### MS05 criteria

| Criterion (prompt §4–§5) | Evidence (test node id / command output) | Status |
|---|---|---|
| `warehouse/generator.py` stdlib-only, seeded (`random_grid`, `largest_component`, `search_case`, `walled_case`, `base_instance`), deterministic `dumps`, validated, reachable pickups, 30 default seeds yield solved & infeasible | `tests/test_architecture.py` (4 passed), `tests/test_generator.py` (7 passed: `test_random_grid_determinism_and_terrain_chars`, `test_largest_component_connectivity_and_determinism`, `test_search_case_properties_and_determinism`, `test_walled_case_unreachable_and_start_unchanged`, `test_base_instance_determinism_validation_and_reachability`, `test_base_instance_30_seeds_yield_solved_and_infeasible`, `test_generator_invalid_inputs_raise_value_error`) | ✅ |
| `experiments/common.py`: `COMMON_COLUMNS`, `results_dir`, `ordered`, `write_csv`, `save_fig`, `parse_args`, Agg style helpers | `tests/test_experiments.py::test_common_ordered_places_common_columns_first_and_fills_missing`, `test_cli_quick_writes_csv_and_png_into_results_quick` | ✅ |
| `experiments/exp1_search.py` (`NAME = "exp1_search"`): full + quick grids, schema ⊇ `COMMON_COLUMNS`, determinism (dropping `time_ms`), `ucs_astar_mismatches == 0`, 100% unreachable detection, 3 PNG plots | `tests/test_experiments.py::test_exp1_quick_schema_determinism_optimality_and_plots`, full run (`results/exp1_search_*.csv\|png`, 3.01 s, 0 mismatches, 100.0% unreachable) | ✅ |
| `experiments/exp2_csp.py` (`NAME = "exp2_csp"`): full + quick grids, legs/CSP built outside timing, schema ⊇ `COMMON_COLUMNS`, determinism (dropping `time_ms`), `status_disagreements == 0`, 3 PNG plots | `tests/test_experiments.py::test_exp2_quick_schema_determinism_agreement_and_plots`, full run (`results/exp2_csp_*.csv\|png`, 9.72 s, 0 disagreements) | ✅ |
| `ui/experiments_view.py` (`render_base_experiments`, `key="exp_base_quick"` → `results/quick/`) + `ui/tab_base.py` expander `"Thí nghiệm (Exp 1, Exp 2)"` | `tests/test_experiments.py::test_tab1_experiments_quick_button_smoke`, `tests/test_ui_smoke.py` (4 passed with full `results/` populated) | ✅ |
| `README.md` `"Thí nghiệm"` updated; no changes to Base algorithm modules | `git status -s` confirms only permitted files (+ planned `tests/test_ui_smoke.py`) touched | ✅ |

### Base checklist (spec §21 — readiness for `base-freeze`)

| Spec §21 Base checklist item | Proving test(s) / command(s) | Status |
|---|---|---|
| 1. 5 thuật toán search qua hết acceptance test; UCS và A* cùng chi phí trên mọi bản đồ test | `tests/test_search.py` (46 tests, incl. `test_start_equals_goal_expands_once`, `test_unreachable_goal_walled_in`, `test_weighted_terrain_bfs_vs_ucs_astar`, `test_ucs_and_astar_same_cost_on_random_maps`, `test_demo_map_depot_to_task_a`, `test_figure2_map_depot_to_task_a`); `tests/test_grid.py` (10 tests); `tests/test_experiments.py::test_exp1_quick_schema_determinism_optimality_and_plots`; `uv run python -m experiments.exp1_search` (`ucs_astar_mismatches = 0` on 630 maps) | ✅ |
| 2. 3 phương pháp CSP ra cùng kết luận khả thi/vô nghiệm; phân biệt được timeout | `tests/test_csp.py` (47 tests, incl. `test_hand_traced_triangle_2_coloring`, `test_n_queens_1_to_8_all_methods_agree`, `test_pigeonhole_infeasible_vs_timeout`, `test_zero_time_limit_times_out_immediately`, `test_random_graph_coloring_agreement_across_methods`); `tests/test_planner_base.py::test_plan_base_time_limit_zero_returns_timeout`; `uv run python -m experiments.exp2_csp` (`status_disagreements = 0` on 480 instances) | ✅ |
| 3. Instance demo cho đúng round trip 16/12/8/16, BFS 4 bước/12 phút và A* 8 bước/8 phút tới A, và một lịch khả thi | `tests/test_search.py::test_demo_map_depot_to_task_a`, `tests/test_leg_table.py::test_energy_demo_leg_table_matches_architecture_reference`, `test_round_trips_across_reference_instances`, `tests/test_scheduling_base.py::test_round_trip_demo_astar`, `tests/test_planner_base.py::test_plan_base_demo_solved_all_methods`, `test_round_trip_table_demo` | ✅ |
| 4. Tab 1 chạy đủ 4 bước, kể cả ca Slot 1 = 15 phút báo vô nghiệm | `tests/test_demo_base.py::test_base_steps_match_expectations_all_methods` (15 parametrized cases covering `base-1`..`base-4b` across all 3 methods), `tests/test_planner_base.py::test_slot_1_15_infeasible_all_methods`, `tests/test_ui_smoke.py` (4 `AppTest` suites: load, `base-1`..`base-3` + reset, `base-4a`/`base-4b`, sidebar warnings & manual edits) | ✅ |
| 5. Exp 1 và Exp 2 đầy đủ, chạy lại bằng seed ra đúng số | `tests/test_generator.py` (7 tests), `tests/test_experiments.py` (5 tests incl. exact determinism after dropping `time_ms`), `uv run python -m experiments.exp1_search` & `uv run python -m experiments.exp2_csp` (outputs committed in `results/`) | ✅ |
| 6. Báo cáo có formulation, pseudocode, kết quả và phân tích | Out of MS05 scope — report skeleton and packaging are scheduled for **MS12** (`docs/antigravity/prompts/MS12-packaging-delivery.md`); Base data/tables/charts for Exp 1 & Exp 2 are now ready in `results/` | ⏳ (MS12) |

## 6. Definition of Done output

```text
$ uv run ruff format . && uv run ruff check . && uv run pytest
38 files left unchanged
All checks passed!
........................................................................ [ 32%]
........................................................................ [ 64%]
........................................................................ [ 96%]
.........                                                                [100%]
225 passed in 23.01s

$ uv run python -m experiments.exp1_search --quick && uv run python -m experiments.exp2_csp --quick
[Exp 1 — nhanh (quick)] Hoàn thành sau 0.60s (80 lượt chạy).
  CSV: exp1_search_raw.csv, exp1_search_summary.csv
  PNG: exp1_search_expanded.png, exp1_search_cost_ratio.png, exp1_search_time.png
  Kiểm tra UCS = A*: 0 sai lệch  |  Nhận diện ca không tới được: 100.0%

[Exp 2 — nhanh (quick)] Hoàn thành sau 0.62s (36 lượt giải).
  CSV: exp2_csp_raw.csv, exp2_csp_summary.csv
  PNG: exp2_csp_calls.png, exp2_csp_time.png, exp2_csp_status.png
  Kiểm tra nhất quán kết luận (status_disagreements): 0
```

## 7. Deviations from spec / ARCHITECTURE / prompt

- **`tests/test_ui_smoke.py` (outside MS05 §3 file list, pre-approved in MS05 plan):** Line 35 originally asserted `len(at.dataframe) == 2` from MS04 before Tab 1 had the experiments expander. Updated to assert `len(at.dataframe) == 2 + exp_tables` (where `exp_tables` counts `exp1_search_summary.csv` and `exp2_csp_summary.csv` in `results/`) while leaving every MS04 check on `at.dataframe[0]` and `at.dataframe[1]` unchanged, so `ui/experiments_view.py` renders interactive `st.dataframe` tables consistently with Tab 1.
- **`exp2_csp_calls.png` y-axis scale:** Uses `symlog(linthresh=1.0)` when any plotted `median_calls == 0` (and pure `log` otherwise) so `0`-call medians from unary empty-domain pruning remain visible alongside log-scale values rather than being dropped by matplotlib's `log` transform.
- **`n_constraints` definition in `exp2_csp`:** Counts active instance-level constraints (`precedence edges + non-full windows + restricted eligibilities + unavailable robot-slots`) so `"high"` reliably exceeds `"low"`, documented in `experiments/exp2_csp.py`.

## 8. Known issues / limitations

- In Exp 2, under the prompt's slot calibration rule (`L_j = rng.choice(round_trips) + rng.randint(0, 4)`), many `n_tasks ≥ 8` instances (especially at `high` constraint level) have at least one task whose domain empties during unary filtering (`calls = 0`), causing `median_calls = 0.0` at those points even though non-empty instances still exhibit strong exponential separation between `bt` (up to 651k calls) and `bt_mrv_fc` (max 158 calls).

## 9. Questions for the architect

- For the report / post-`base-freeze` reference: are you happy keeping the exact MS05 §4.1 slot-length formula `L_j = rt + rng.randint(0, 4)` as implemented (yielding `median_calls = 0` at `high`, `n_tasks ≥ 8` due to unary wipe-outs while preserving huge separation on `low` and on `mean_calls`/`p90_calls`), or would you like any note/extra summary column (e.g., `mean_calls` or `non_empty_share`) added in a later milestone?

---

## Fix round 1

- Date: 2026-12-15
- Prompt: `docs/antigravity/fixes/MS05-fix-1.md`

### What changed

1. **`warehouse/generator.py` (`base_instance`):** Changed slot-length calibration from `rng.choice(round_trips) + rng.randint(0, 4)` to `max_rt + rng.randint(0, 4)` (where `max_rt = max(round_trips)` from UCS legs) so every task fits every slot by length; updated the docstring (ARCHITECTURE §5.8). Same seed still yields identical `instance_io.dumps(...)`.
2. **`experiments/exp2_csp.py`:**
   - Updated `LEVEL_PARAMS["high"]` from `(0.4, 0.5, 0.4)` to `(0.25, 0.4, 0.3)` (`low` unchanged at `(0.1, 0.2, 0.1)`).
   - Added raw extra column `empty_domains` (count of tasks with empty CSP domain before search, computed outside `solve` timing) to `EXTRA_COLUMNS` and `run()`.
   - Added `share_trivial` (share of instances with `empty_domains > 0`), `mean_calls`, and `max_calls` to `summarize()` while keeping every existing column.
   - Updated `main()` to also print the smallest `share_solved` over all data points (`min share_solved`).
3. **Regression tests:**
   - `tests/test_generator.py::test_base_instance_every_task_round_trip_fits_every_slot`: parametrized across `(4, 2, 3)`, `(8, 2, 5)`, `(12, 2, 7)`, and `(8, 3, 4)` for seeds `(0, 7, 19, 42)` verifying every task's UCS round trip ≤ every slot length; all previous tests (including 30 default seeds yielding both solved and infeasible) kept intact.
   - `tests/test_experiments.py::test_exp2_quick_schema_determinism_agreement_and_plots`: added assertions checking `empty_domains` in raw frame, `share_trivial` / `mean_calls` / `max_calls` in summary, and `exp2_csp.LEVEL_PARAMS["high"] == (0.25, 0.4, 0.3)`.
4. **`results/exp2_csp_*`:** Re-ran the full Exp 2 benchmark (`uv run python -m experiments.exp2_csp`) and updated `results/exp2_csp_{raw,summary}.csv` and `results/exp2_csp_{calls,time,status}.png` (visually inspected — clean pure-log plots, crisp crossover in time, zero label overlaps). Left `results/exp1_search_*` untouched.

### Full Exp 2 acceptance & key numbers

- **Wall-clock time:** **50.94 s** (480 instances, 1,440 CSP solves, 10 s time limit, seed `0`).
- **Invariants:** `status_disagreements = 0`; overall status counts: `solved = 915`, `infeasible = 523`, `timeout = 2` (both `solved` and `infeasible` present).
- **Feasibility & non-triviality:** every `(family_value, level)` point has `share_solved > 0` (`min share_solved = 0.2333`, range `low`: `0.7333–0.9667`, `high`: `0.2333–0.7000`); overall share of trivial (`empty_domains > 0` / `calls = 0`) instances dropped from **58.5%** to **1.88%** (9/480 instances).

| Family | Point | Level | `share_solved` | `share_trivial` | `bt` med / mean / max calls (TO) | `bt_mrv` med / mean / max calls (TO) | `bt_mrv_fc` med / mean / max calls (TO) |
|---|---|---|---:|---:|---:|---:|---:|
| `tasks` | `T=4` (2R, 3S) | `low` | 0.9667 | 0.0333 | 5.0 / 5.40 / 15 (0) | 5.0 / 5.00 / 7 (0) | 5.0 / 4.83 / 5 (0) |
| `tasks` | `T=4` (2R, 3S) | `high` | 0.7000 | 0.0333 | 5.0 / 8.03 / 31 (0) | 5.0 / 4.67 / 8 (0) | 5.0 / 3.97 / 6 (0) |
| `tasks` | `T=6` (2R, 4S) | `low` | 0.9000 | 0.0000 | 7.5 / 16.30 / 134 (0) | 7.0 / 14.00 / 131 (0) | 7.0 / 11.10 / 83 (0) |
| `tasks` | `T=6` (2R, 4S) | `high` | 0.5000 | 0.0000 | 15.0 / 65.07 / 1,053 (0) | 7.0 / 8.17 / 47 (0) | 7.0 / 5.77 / 25 (0) |
| `tasks` | `T=8` (2R, 5S) | `low` | 0.8333 | 0.0333 | 13.5 / 1,230.53 / 32,901 (0) | 9.0 / 12.90 / 109 (0) | 9.0 / 9.60 / 40 (0) |
| `tasks` | `T=8` (2R, 5S) | `high` | 0.4667 | 0.0667 | 80.0 / 1,127.53 / 13,323 (0) | 9.0 / 9.53 / 38 (0) | 9.0 / 6.57 / 25 (0) |
| `tasks` | `T=10` (2R, 6S) | `low` | 0.8000 | 0.0000 | 24.5 / 12,265.60 / 318,727 (0) | 12.0 / 1,858.80 / 45,008 (0) | 11.0 / 1,178.57 / 28,476 (0) |
| `tasks` | `T=10` (2R, 6S) | `high` | 0.2667 | 0.0667 | 198.5 / 3,995.87 / 46,805 (0) | 5.5 / 29.70 / 235 (0) | 3.0 / 17.87 / 156 (0) |
| `tasks` | `T=12` (2R, 7S) | `low` | 0.7333 | 0.0333 | 106.0 / 113,259.30 / 1,696,875 (1) | 14.0 / 22,435.23 / 518,328 (1) | 13.0 / 36,324.03 / 991,564 (0) |
| `tasks` | `T=12` (2R, 7S) | `high` | 0.3000 | 0.0000 | 1,671.5 / 38,262.43 / 453,078 (0) | 8.5 / 47.93 / 539 (0) | 4.5 / 27.43 / 349 (0) |
| `robots` | `R=2` (8T, 5S) | `low` | 0.8667 | 0.0000 | 10.0 / 500.00 / 7,205 (0) | 9.0 / 69.43 / 1,804 (0) | 9.0 / 46.60 / 1,142 (0) |
| `robots` | `R=2` (8T, 5S) | `high` | 0.5667 | 0.0000 | 28.0 / 79.93 / 383 (0) | 9.0 / 8.83 / 33 (0) | 9.0 / 6.57 / 16 (0) |
| `robots` | `R=3` (8T, 4S) | `low` | 0.8333 | 0.0000 | 9.0 / 9,761.03 / 148,537 (0) | 9.0 / 10.47 / 61 (0) | 9.0 / 8.17 / 16 (0) |
| `robots` | `R=3` (8T, 4S) | `high` | 0.4000 | 0.0000 | 485.5 / 1,849.07 / 14,185 (0) | 9.5 / 58.70 / 1,122 (0) | 9.0 / 24.80 / 453 (0) |
| `robots` | `R=4` (8T, 3S) | `low` | 0.8000 | 0.0000 | 16.5 / 8,990.30 / 120,985 (0) | 9.5 / 10.07 / 21 (0) | 9.0 / 7.77 / 10 (0) |
| `robots` | `R=4` (8T, 3S) | `high` | 0.2333 | 0.0333 | 380.5 / 2,861.83 / 32,216 (0) | 9.0 / 82.20 / 1,901 (0) | 3.5 / 40.93 / 989 (0) |

*(Note: on `tasks`, `T=12`, `low`, `bt` and `bt_mrv` each hit 1 timeout at 10 s while `bt_mrv_fc` resolved all 30/30 instances — which is why `bt_mrv_fc` shows a higher `max_calls` than `bt_mrv` on that single hard infeasible seed where `bt_mrv` timed out early.)*

### Fix round 1 Definition of Done output

```text
$ uv run ruff format . && uv run ruff check . && uv run pytest
38 files left unchanged
All checks passed!
229 passed in 23.61s

$ uv run python -m experiments.exp2_csp --quick
[Exp 2 — nhanh (quick)] Hoàn thành sau 0.65s (36 lượt giải).
  CSV: exp2_csp_raw.csv, exp2_csp_summary.csv
  PNG: exp2_csp_calls.png, exp2_csp_time.png, exp2_csp_status.png
  Kiểm tra nhất quán kết luận (status_disagreements): 0  |  Tỷ lệ khả thi nhỏ nhất (min share_solved): 0.3333

$ uv run python -m experiments.exp2_csp
[Exp 2 — đầy đủ (full)] Hoàn thành sau 50.94s (1440 lượt giải).
  CSV: exp2_csp_raw.csv, exp2_csp_summary.csv
  PNG: exp2_csp_calls.png, exp2_csp_time.png, exp2_csp_status.png
  Kiểm tra nhất quán kết luận (status_disagreements): 0  |  Tỷ lệ khả thi nhỏ nhất (min share_solved): 0.2333
```
