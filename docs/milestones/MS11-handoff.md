# MS11 hand-off — Experiments 1+, 2+, 3+, 4+ (module M7, part 2)

- Date: 2026-12-15
- Agent / model: Antigravity (Gemini)
- Prompt: `docs/antigravity/prompts/MS11-energy-experiments.md`

## 1. Summary

Implemented the deterministic battery generators (`energy_search_case`, `energy_instance`) in `warehouse/generator.py` (stdlib + `warehouse` only), all four **Base + pin** experiment modules (`exp1p_energy_search.py`, `exp2p_energy_csp.py`, `exp3p_threshold.py`, `exp4p_ablation.py`) with **zero cuts** (including optional `50×50` grids in Exp 1+ and all 3 CSP methods in Exp 4+), and the unified `experiments/run_all.py` driver generating `results/README.md` / `results/quick/README.md`. Added `@st.cache_data` caching (keyed by file path, `st_mtime_ns`, and `st_size`) for CSV reads, raw check summaries, and PNG data URIs in `ui/experiments_view.py`, added `render_energy_experiments()` with `"Chạy bản nhanh"` (`key="exp_energy_quick"`), and wired it into the Tab 2 `"Thí nghiệm (Exp 1+ … 4+)"` expander in `ui/tab_energy.py`. Executed all four full experiments into `results/` in **396.98 s (~6.6 min)** total (well inside the 60-minute budget), visually inspected all 11 generated PNG charts, extended `tests/test_generator.py` and `tests/test_experiments.py`, updated the MS11 placeholder assertion in `tests/test_ui_smoke.py`, updated the `"Thí nghiệm"` section of `README.md`, and verified the full Definition of Done with the fast `pytest` suite dropping from **60.13 s** (before MS11) to **51.99 s** (after MS11, 412 passed).

## 2. Files

| File | Created / Modified | Purpose |
|---|---|---|
| `warehouse/generator.py` | Modified | Added stdlib-only deterministic `energy_search_case` and `energy_instance` (preserving Base part identically via `base_instance`) |
| `experiments/exp1p_energy_search.py` | Created | Exp 1+ (`NAME = "exp1p_energy_search"`): 5 algos × 4 prunings × 4 battery levels × 1/2/4 stations × sizes 10/20/50 |
| `experiments/exp2p_energy_csp.py` | Created | Exp 2+ (`NAME = "exp2p_energy_csp"`): 3 CSP methods across 4 families (`tasks`, `robots`, `slots`, `stations`) with 5-step diagnosis |
| `experiments/exp3p_threshold.py` | Created | Exp 3+ (`NAME = "exp3p_threshold"`): `α ∈ [0.5, 4.0]` battery threshold sweep + all `demo.ENERGY_CHECKPOINTS` & demo `B_max = 24..30` sweep |
| `experiments/exp4p_ablation.py` | Created | Exp 4+ (`NAME = "exp4p_ablation"`): default vs 4 single-toggle ablations (`refill`, `c4_station`, `modes`, `partial_check`) across all 3 methods |
| `experiments/run_all.py` | Created | Unified CLI driver running Exp 1, 2, 1+..4+ (with `--quick`, `--seed`, `--reuse-base`) and writing `results/[quick/]README.md` |
| `ui/experiments_view.py` | Modified | Added `st.cache_data` caching for CSVs, raw check summaries, and PNG data URIs; added `render_energy_experiments()` (`key="exp_energy_quick"`) |
| `ui/tab_energy.py` | Modified | Replaced MS11 placeholder inside `"Thí nghiệm (Exp 1+ … 4+)"` expander with `render_energy_experiments()` only |
| `tests/test_generator.py` | Modified | Added tests for `energy_search_case` & `energy_instance` determinism, Base-part equality, free normal stations, slot fit, battery formula, and invalid inputs |
| `tests/test_experiments.py` | Modified | Added quick-run schema/determinism/invariant/plot tests for Exp 1+..4+, Exp 3+ demo checkpoints, `run_all --quick`, and Tab 2 `exp_energy_quick` `AppTest` smoke test |
| `tests/test_ui_smoke.py` | Modified | Updated line 47 (`assert "Có ở MS11" in text` → `assert "Có ở MS11" not in text` and `assert "Exp 1+" in text`) to match replaced Tab 2 expander |
| `results/exp1p_energy_search_*` | Created | Full Exp 1+ raw CSV (21,600 rows), summary CSV (240 rows), and 3 PNG charts (`expanded`, `state_ratio`, `outcomes`) |
| `results/exp2p_energy_csp_*` | Created | Full Exp 2+ raw CSV (1,080 rows), summary CSV (36 rows), and 4 PNG charts (`calls`, `time`, `status`, `diagnosis`) |
| `results/exp3p_threshold_*` | Created | Full Exp 3+ raw CSV (1,380 rows), summary CSV (45 rows), and 2 PNG charts (`feasible`, `calls`) |
| `results/exp4p_ablation_*` | Created | Full Exp 4+ raw CSV (450 rows), summary CSV (15 rows), and 2 PNG charts (`solved`, `cost`) |
| `results/README.md` | Created | Generated 6-section summary covering files, runtimes, and key numbers for Exp 1, 2, 1+..4+ |
| `README.md` | Modified | Updated `"Thí nghiệm"` section with Exp 1+..4+ and `experiments.run_all` commands and output paths |
| `docs/milestones/MS11-handoff.md` | Created | This hand-off note |

## 3. Public API added or changed

```python
# warehouse/generator.py (stdlib + warehouse only)
def energy_search_case(seed: int, size: int, n_stations: int) -> tuple[Instance, Cell, Cell]: ...
def energy_instance(
    seed: int,
    *,
    size: int = 10,
    n_tasks: int = 4,
    n_robots: int = 2,
    n_slots: int = 3,
    n_stations: int = 1,
    b_max_factor: float = 1.0,
    rho: int = 1,
    mu: int = 0,
    refill: bool = False,
    precedence_p: float = 0.2,
    window_p: float = 0.2,
    eligibility_p: float = 0.2,
    density: float = 0.2,
    slow_ratio: float = 0.1,
    unavailable_p: float = 0.1,
) -> Instance: ...

# experiments/exp1p_energy_search.py
NAME = "exp1p_energy_search"
EXTRA_COLUMNS = (
    "stations", "level", "e_star", "B_max", "pruning", "outcome",
    "charge_minutes", "states_generated", "expanded_plain", "state_ratio",
)
CHART_NAMES = ("expanded", "state_ratio", "outcomes")
def run(quick: bool = False, seed: int = 0, *, sizes: Sequence[int] | None = None) -> pd.DataFrame: ...
def ucs_astar_mismatches(df: pd.DataFrame) -> int: ...
def outcome_shares_by_level(df: pd.DataFrame) -> dict[float, dict[str, float]]: ...
def summarize(df: pd.DataFrame) -> pd.DataFrame: ...  # attrs: ucs_astar_mismatches, outcome_shares_by_level
def plot(df: pd.DataFrame) -> list[Figure]: ...
def main(argv: Sequence[str] | None = None) -> tuple[pd.DataFrame, pd.DataFrame]: ...

# experiments/exp2p_energy_csp.py
NAME = "exp2p_energy_csp"
EXTRA_COLUMNS = ("family", "n_tasks", "n_robots", "n_slots", "n_stations", "B_max", "empty_domains", "diagnosis")
CHART_NAMES = ("calls", "time", "status", "diagnosis")
def run(quick: bool = False, seed: int = 0) -> pd.DataFrame: ...
def status_disagreements(df: pd.DataFrame) -> int: ...
def summarize(df: pd.DataFrame) -> pd.DataFrame: ...  # attrs: status_disagreements, diagnosis_distribution, non_mixed_family_values
def plot(df: pd.DataFrame) -> list[Figure]: ...
def main(argv: Sequence[str] | None = None) -> tuple[pd.DataFrame, pd.DataFrame]: ...

# experiments/exp3p_threshold.py
NAME = "exp3p_threshold"
EXTRA_COLUMNS = ("case", "alpha", "B_max")
CHART_NAMES = ("feasible", "calls")
def run(quick: bool = False, seed: int = 0) -> pd.DataFrame: ...
def status_disagreements(df: pd.DataFrame) -> int: ...
def summarize(df: pd.DataFrame) -> pd.DataFrame: ...  # attrs: status_disagreements, hardest_alpha, hardest_alpha_by_method, demo_checkpoints
def plot(df: pd.DataFrame) -> list[Figure]: ...
def main(argv: Sequence[str] | None = None) -> tuple[pd.DataFrame, pd.DataFrame]: ...

# experiments/exp4p_ablation.py
NAME = "exp4p_ablation"
EXTRA_COLUMNS = ("toggle", "toggle_value", "n_stations", "B_max", "empty_domains")
CHART_NAMES = ("solved", "cost")
def run(quick: bool = False, seed: int = 0, *, methods: Sequence[str] | None = None) -> pd.DataFrame: ...
def summarize(df: pd.DataFrame) -> pd.DataFrame: ...  # attrs: hardest_constraint
def plot(df: pd.DataFrame) -> list[Figure]: ...
def main(argv: Sequence[str] | None = None) -> tuple[pd.DataFrame, pd.DataFrame]: ...

# experiments/run_all.py
ALL_MODULES: tuple[tuple[str, ModuleType], ...]
def write_results_readme(records: Sequence[ExperimentRecord], *, quick: bool, seed: int, total_elapsed_s: float) -> Path: ...
def main(argv: Sequence[str] | None = None) -> list[ExperimentRecord]: ...

# ui/experiments_view.py
def render_energy_experiments() -> None: ...
```

## 4. Full-run runtimes & key findings

Total full-run wall-clock time via `uv run python -m experiments.run_all --reuse-base` (seed `0`): **396.98 s (~6.6 min)** — well under the 60-minute target, with **nothing cut** (and optional `50×50` in Exp 1+ plus all 3 CSP methods in Exp 4+ included).

### Exp 1+ — Search on `(cell, battery)` (`263.00 s`, 21,600 runs)
- **Zero mismatches:** `ucs_astar_mismatches = 0` across all 2,160 `(instance, pruning)` pairs (sizes 10, 20, 50 × 1/2/4 stations × 4 levels × 30 seeds).
- **State-space blowup & pruning gains (averaged over 4 levels × 3 stations × 30 seeds = 360 runs per cell):**

| Size | Algo | `none` expanded (`state_ratio`, ms) | `energy_map` expanded (ms) | `dominance` expanded (ms) | `both` expanded (`state_ratio`, ms) | Reduction `none → both` |
|---:|---|---:|---:|---:|---:|---:|
| 10×10 | A* | 92.12 (`3.22×`, 0.26) | 51.79 (0.35) | 47.24 (0.20) | 30.13 (`1.08×`, 0.32) | **3.06×** |
| 20×20 | A* | 413.92 (`5.56×`, 1.31) | 187.25 (1.42) | 210.14 (0.96) | 115.98 (`1.49×`, 1.37) | **3.57×** |
| 50×50 | A* | 5,106.77 (`14.49×`, 22.83) | 1,730.98 (13.41) | 2,289.51 (17.08) | 1,077.28 (`2.75×`, 13.52) | **4.74×** |
| 50×50 | UCS | 17,396.43 (`11.73×`, 79.70) | 9,067.19 (48.62) | 5,043.13 (38.21) | 3,113.87 (`2.00×`, 29.22) | **5.59×** |
| 50×50 | BFS | 23,748.16 (`15.89×`, 99.15) | 11,003.52 (52.72) | 7,119.52 (22.66) | 3,992.84 (`2.57×`, 18.65) | **5.95×** |
| 50×50 | DFS | 16,099.40 (`20.36×`, 59.27) | 4,636.77 (22.74) | 12,686.96 (40.50) | 3,928.03 (`4.00×`, 18.54) | **4.10×** |
| 50×50 | Greedy | 5,569.56 (`88.24×`, 23.00) | 1,209.87 (10.92) | 3,893.14 (13.55) | 1,061.44 (`15.89×`, 9.27) | **5.25×** |

- **Outcome shares (A*, `both`):** At `1.0×E*` and `1.5×E*`, 100% reach the goal with `no_charge`. At `0.75×E*`, `with_charge` rises sharply with station count: **17.8%** (1 station) → **36.7%** (2 stations) → **62.2%** (4 stations); at `0.5×E*`: **0.0%** → **4.4%** → **17.8%**.
- **Overhead crossover:** On 10×10 and 20×20, `dominance` alone is faster in `time_ms` than `both` because `energy_map` pays two reverse-Dijkstra runs up front; on 50×50, `both` wins decisively in both expanded nodes (**4.74×** fewer for A*) and wall time (**1.69×–5.32×** faster).

### Exp 2+ — Battery CSP (`122.65 s`, 1,080 solves)
- **Zero disagreements:** `status_disagreements = 0` across all 360 instances; 6 total timeouts (all at `tasks = 8`: 4 on `bt`, 1 on `bt_mrv`, 1 on `bt_mrv_fc`).
- **Mixed-status check (MS11 §4.3):** Every single one of the **12 family values** contains both solved and infeasible instances (`non_mixed_family_values = []`; `share_solved` spans `0.4333`–`0.9667`, `share_infeasible` spans `0.0333`–`0.5333` on `bt_mrv_fc`).
- **Diagnosis distribution (`bt_mrv_fc`, 78 infeasible instances):** `base_infeasible`: 45, `chain_battery`: 28, `task_battery`: 4, `task_time_or_base`: 1 (`station_shortage`: 0, `inconclusive`: 0).
- **Scaling on `tasks` family (`n_robots=2`, `n_stations=1`, 30 seeds/point):**

| `n_tasks` | `n_slots` | Solved (`FC`) | `bt` med/mean calls (med ms) | `bt_mrv` med/mean calls (med ms) | `bt_mrv_fc` med/mean calls (med ms) |
|---:|---:|---:|---:|---:|---:|
| 3 | 3 | 93.3% | 10.0 / 24.8 (0.07) | 10.0 / 14.1 (1.38) | 10.0 / 11.3 (0.67) |
| 4 | 3 | 60.0% | 39.5 / 105.9 (0.33) | 15.0 / 28.9 (2.83) | 11.0 / 15.9 (1.28) |
| 5 | 4 | 90.0% | 43.5 / 586.1 (0.66) | 17.5 / 108.9 (7.98) | 14.0 / 23.1 (3.68) |
| 6 | 4 | 56.7% | 491.5 / 5,227.3 (6.67) | 46.0 / 285.4 (15.15) | 18.5 / 85.2 (6.44) |
| 8 | 5 | 43.3% | 5,885.0 / 107,481.7 (83.04) | 288.5 / 3,141.7 (122.48) | 117.0 / 952.7 (35.84) |

- On `n_tasks = 8`, `bt_mrv_fc` cuts mean calls by **112.8×** (`952.7` vs `107,481.7`) and median time by **2.32×** (`35.84 ms` vs `83.04 ms`). On `stations = 1 → 2` (`5 tasks, 4 slots`), doubling stations enlarges every X domain from `1 + 2(1) = 3` to `1 + 2(2) = 5` modes, pushing `bt` mean calls from `536.8` to `7,090.3` (`13.2×`) while `bt_mrv_fc` rises only from `17.8` to `29.9` (`1.68×`).

### Exp 3+ — Battery threshold (`3.02 s`, 1,380 solves)
- **Zero disagreements, zero timeouts:** `status_disagreements = 0`.
- **Easy–hard–easy phase transition:** `% solved` climbs from `0.0%` (`α ≤ 1.0`) → `3.3%` (`1.25–1.50`) → `16.7%` (`1.75`) → `46.7%` (`2.00`) → `83.3%` (`2.25`) → `86.7%` (`≥ 2.50`, Base ceiling).
- **Hardest region:** All three methods peak at **`α = 1.75`** (`bt`: 90.0 med calls / 1.32 ms; `bt_mrv`: 32.5 calls / 4.93 ms; `bt_mrv_fc`: 13.5 calls / 1.55 ms), with `α = 2.00` as the second peak (`46.7%` solved).
- **Demo checkpoints (all 3 methods identical):** `demo-no-station-24..27` = `infeasible`, `demo-no-station-28..30` = `solved`, `demo-station-x1` = `solved`, `demo-station-x2` = `solved`, `demo-station-x3` = `infeasible`.

### Exp 4+ — Constraint ablation (`8.06 s`, 450 solves across all 3 methods)
- **Exact MS11 §4.5 parameters (`5 tasks, 2 robots, 3 slots, 1–2 stations, b_max_factor = 1.0`, 30 seeds):**

| Variant | Solved | `bt` med/mean bt (med ms) | `bt_mrv` med/mean bt (med ms) | `bt_mrv_fc` med/mean bt (med ms) |
|---|---:|---:|---:|---:|
| `default` | 73.3% | 14.5 / 314.2 (0.27) | 0.0 / 266.9 (4.39) | 0.0 / 73.6 (1.93) |
| `refill=on` | 73.3% | 4.5 / 498.3 (0.20) | 0.0 / 454.9 (4.17) | 0.0 / 113.9 (1.97) |
| `c4_station=off` | 73.3% | 14.5 / 382.1 (0.28) | 0.5 / 392.1 (3.91) | 0.0 / 87.7 (1.78) |
| `modes=charge_only` | 73.3% | 9.0 / 14.5 (0.18) | 0.5 / 11.3 (1.21) | 0.0 / 5.6 (0.68) |
| `partial_check=off` | 73.3% | 51.0 / 1,120.5 (0.45) | 5.5 / 458.6 (1.34) | 1.0 / 114.4 (0.54) |

- **Dominant difficulty factors at `b_max_factor = 1.0`:**
  1. **Task charging-mode branching (`pre`/`post`):** Switching to `modes=charge_only` (`modes=("direct",)`) cuts mean backtracks by **13.1×** on `bt_mrv_fc` (`73.6 → 5.6`, median time `0.352×`, mean time `13.66 → 0.93 ms`, **14.6× faster**), **23.6×** on `bt_mrv`, and **21.7×** on `bt`.
  2. **Partial-assignment battery checking (`partial_check`):** Disabling `partial_check` inflates backtracks across all three methods (`bt`: median `14.5 → 51.0` [**3.5×**], mean `314.2 → 1,120.5` [**3.6×**]; `bt_mrv`: mean `266.9 → 458.6`; `bt_mrv_fc`: median `0.0 → 1.0`, mean `73.6 → 114.4`).
  3. **Why `% solved` stayed `73.3%` across toggles:** With `n_tasks=5, n_robots=2, n_slots=3, b_max_factor=1.0`, `ceil(5/2) = 3 = n_slots` gives `B_max ≈ 3 × mean_rt`, so all 8 infeasible instances are `base_infeasible` (0 `chain_battery` / `station_shortage`). See §8 (Questions for the architect).

## 5. Acceptance criteria

| Criterion (prompt §4–§5) | Evidence (test node id / command output) | Status |
|---|---|---|
| `energy_search_case` & `energy_instance` deterministic, validated, Base part == `base_instance`, stations on distinct free normal cells, round trip ≤ every slot, battery formula exact | `tests/test_generator.py::test_energy_search_case_determinism_stations_and_validation`, `test_energy_instance_determinism_base_part_stations_and_battery_formula`, `test_energy_instance_every_task_round_trip_fits_every_slot`, `test_generator_invalid_inputs_raise_value_error` | ✅ |
| Exp 1+ (`exp1p_energy_search`): 5 algos, 4 prunings, 1/2/4 stations, 4 levels, sizes 10/20/50, `ucs_astar_mismatches == 0`, 3 charts | `tests/test_experiments.py::test_exp1p_quick_schema_determinism_ucs_astar_and_plots`; full run in `results/exp1p_energy_search_*` (263.00 s, 21,600 runs, 0 mismatches) | ✅ |
| Exp 2+ (`exp2p_energy_csp`): 4 families, `n_slots` dynamic, 3 methods, `empty_domains`, `diagnosis`, `status_disagreements == 0`, every family value mixed | `tests/test_experiments.py::test_exp2p_quick_schema_determinism_agreement_and_diagnosis`; full run in `results/exp2p_energy_csp_*` (122.65 s, 1,080 solves, 0 disagreements, 12/12 family values mixed) | ✅ |
| Exp 3+ (`exp3p_threshold`): 30 instances × 15 α + all `ENERGY_CHECKPOINTS` & demo `24..30` sweep; demo rows match expectations (`27` infeasible, `28` solved, `x1`/`x2` solved, `x3` infeasible) | `tests/test_experiments.py::test_exp3p_quick_schema_determinism_and_demo_checkpoints`; full run in `results/exp3p_threshold_*` (3.02 s, 1,380 solves, 0 disagreements, peak `α = 1.75`) | ✅ |
| Exp 4+ (`exp4p_ablation`): 30 instances, all 4 toggles vs default across all 3 methods, deltas vs default, hardest constraint reported with numbers | `tests/test_experiments.py::test_exp4p_quick_schema_determinism_toggles_and_plots`; full run in `results/exp4p_ablation_*` (8.06 s, 450 solves) | ✅ |
| `experiments/run_all.py`: runs exp1, exp2, exp1p..exp4p, writes `results/[quick/]README.md` | `tests/test_experiments.py::test_run_all_quick_writes_all_outputs_and_readme`; `uv run python -m experiments.run_all --quick` (3.39 s); `results/README.md` | ✅ |
| UI caching in `ui/experiments_view.py` + `render_energy_experiments()` (`key="exp_energy_quick"`) in Tab 2 expander | `tests/test_experiments.py::test_tab2_experiments_quick_button_smoke`, `tests/test_ui_smoke.py` (7 passed); `pytest` runtime improved **60.13 s → 51.99 s** | ✅ |
| Fast `pytest` suite < ~60 s; architecture rules intact; nothing cut; all 11 PNGs visually inspected | `uv run pytest`: **412 passed, 3 deselected in 51.99 s**; `tests/test_architecture.py` (6 passed); visual inspection of all 11 PNGs (3 legend placements polished and re-verified) | ✅ |

## 6. Definition of Done output

**Suite runtime comparison (MS11 §5):**
- Before MS11 (tag `ms10`): `400 passed, 3 deselected in 60.13s`
- After MS11: `412 passed, 3 deselected in 51.99s` (**−8.14 s** net speedup via `st.cache_data` on CSV reads, raw check captions, and PNG data URIs)

```text
$ uv run ruff format . && uv run ruff check . && uv run pytest
57 files left unchanged
All checks passed!
........................................................................ [ 17%]
........................................................................ [ 34%]
........................................................................ [ 52%]
........................................................................ [ 69%]
........................................................................ [ 87%]
....................................................                     [100%]
412 passed, 3 deselected in 51.99s

$ uv run python -m experiments.run_all --quick
[exp1_search] Xong sau 0.62s (80 dòng).
[exp2_csp] Xong sau 0.61s (36 dòng).
[exp1p_energy_search] Xong sau 0.45s (80 dòng).
[exp2p_energy_csp] Xong sau 0.50s (12 dòng).
[exp3p_threshold] Xong sau 0.49s (60 dòng).
[exp4p_ablation] Xong sau 0.70s (20 dòng).
[run_all] Hoàn thành sau 3.39s. Đã ghi /home/Chariskq/Projects/AI-warehouse/results/quick/README.md.
```

## 7. Deviations from spec / ARCHITECTURE / prompt

- **Nothing cut.** Included both optional full-run extensions (`50×50` in Exp 1+ and all 3 methods in Exp 4+) after benchmarking showed total full-run time of only 6.6 min vs the 60-min budget.
- **Additional UI cache helper (`_cached_png_data_uri`):** Beyond caching CSV reads and raw check captions in `ui/experiments_view.py`, PNG files are cached as `data:image/png;base64,...` URIs keyed by `(path, mtime_ns, size)`. Profiling showed Streamlit's `st.image(path_or_bytes)` re-decoded all 17 PNGs via PIL on every rerun (`653 ms/rerun`), which pushed `pytest` to 82.5 s; caching data URIs reduced image rendering to `64 ms/rerun` and brought the full fast suite to `51.99 s`.
- **`--reuse-base` option on `experiments/run_all.py`:** Default `run_all` runs all 6 experiments as specified; `--reuse-base` was used for the MS11 full run so MS05's frozen `results/exp1_*` and `results/exp2_*` files were not overwritten while still populating all 6 sections of `results/README.md`.
- **`tests/test_ui_smoke.py` line 47:** Updated `assert "Có ở MS11" in text` (from MS10's placeholder) to assert the placeholder is gone and the Tab 2 experiments section is present (pre-approved in the MS11 plan).
- **No `@pytest.mark.slow` added:** All 12 new tests run in the default fast suite within the 51.99 s budget.

## 8. Known issues / limitations

- In `experiments/exp2p_energy_csp.py` (`n_tasks=8, n_slots=5`), 6 of 90 solves hit the 10 s time limit (`4` on `bt`, `1` on `bt_mrv`, `1` on `bt_mrv_fc`), accurately demonstrating exponential scaling at 8 tasks with battery constraints while keeping `status_disagreements = 0`.
- `station_shortage` did not appear among the 78 infeasible instances of Exp 2+ at `b_max_factor = 1.0` (`base_infeasible`: 45, `chain_battery`: 28, `task_battery`: 4, `task_time_or_base`: 1), because `station_shortage` specifically requires two robots simultaneously needing the same station in the same slot (as isolated by demo Step 6a).

## 9. Questions for the architect

1. **Exp 4+ battery tightness (`b_max_factor = 1.0` on `5 tasks, 2 robots, 3 slots`):** With the exact formula of MS11 §4.1 (`B_max = round(b_max_factor × mean_rt × ceil(n_tasks / n_robots))`), `ceil(5 / 2) = 3 = n_slots`, so `B_max ≈ 3 × mean_rt` covers almost every 3-slot robot schedule without charging. As a result, all 8 infeasible instances in Exp 4+ are `base_infeasible`, so `% solved` is `73.3%` across all 5 variants (`default`, `refill=on`, `c4_station=off`, `modes=charge_only`, `partial_check=off`) and the ablation cleanly measures **solver difficulty** (`modes=charge_only` cuts mean backtracks 13×–24×; `partial_check=off` increases backtracks 1.6×–3.6×) rather than **feasibility lift** from `refill` or dropping `C4`. Should we keep `b_max_factor = 1.0` as specified, or would you prefer a follow-up sweep / tighter factor (e.g. `b_max_factor ≈ 0.65`–`0.75`, matching Exp 3+'s `α ≈ 1.75–2.0` phase transition) so `refill` and `C4` also produce a measurable `% solved` change?


---

## Fix round 1

- Prompt: `docs/antigravity/fixes/MS11-fix-1.md`
- Date: 2026-12-15

### Changes per row

| # | Files modified | What changed | Verification |
|---|---|---|---|
| 1 | `experiments/exp4p_ablation.py` | Set `_B_MAX_FACTOR = 0.7`. Updated `run()` to draw `idx = 0, 1, 2, …` with `n_stations = 1 if idx % 2 == 0 else 2` on the draw index, skip draws whose `solve(build_base_csp(inst, legs), "bt_mrv_fc", time_limit_s)` is not `"solved"` (outside timing), and keep 30 instances (quick: 4). Recorded `skipped_base_infeasible` in `raw_df.attrs` and `summary.attrs` (with deterministic inference from `seed` on CSV reload) and documented the draw rule in the module docstring. | Full run: 40 draws, **10 skipped**; `bt_mrv_fc` solved: `default` **10/30** (`33.3%`), `refill=on` **30/30** (`100.0%`), `c4_station=off` **12/30** (`40.0%`), `modes=charge_only` **1/30** (`3.3%`), `partial_check=off` **10/30** (`33.3%`) — exact match. |
| 2 | `experiments/exp3p_threshold.py` | Added the same Base-feasible draw filter (`idx = 0, 1, 2, …`, skip when Base CSP is not `"solved"`, keep 30 / quick 2; demo checkpoints unchanged) and `summary.attrs["skipped_base_infeasible"]` (both in-memory and inferred on CSV reload). | Full run: 36 draws, **6 skipped**; `bt_mrv_fc` `% solved` by `α`: `0.5–1.0 → 0.0%`, `1.25 → 3.3%`, `1.5 → 3.3%`, `1.75 → 26.7%`, `2.0 → 56.7%`, `2.25 → 93.3%`, `≥ 2.5 → 100.0%` — exact match. |
| 3 | `experiments/exp4p_ablation.py`, `experiments/run_all.py`, `ui/experiments_view.py` | Restricted `summary.attrs["hardest_constraint"]` to constraint-removal toggles (`refill=on`, `c4_station=off`) ranked by highest `delta_pct_solved` for `bt_mrv_fc`; added `summary.attrs["effort_toggles"]` for `modes=charge_only` and `partial_check=off` with the same numeric metrics. Updated `run_all.py` README highlights and `ui/experiments_view.py` captions for both Exp 3+ and Exp 4+ to show `skipped_base_infeasible`, `hardest_constraint`, and `effort_toggles`. | Full run: `hardest_constraint["toggle"] == "refill"`, `delta_pct_solved = +66.67` (`+66.7 điểm %`), `delta_mean_backtracks = -55.50`, `time_ratio_vs_default = 0.414×`. |
| 4 | `experiments/exp4p_ablation.py`, `experiments/run_all.py`, `ui/experiments_view.py` | Replaced all occurrences of `đ%` with `điểm %` across charts, console output, README, and UI captions. | `grep -rn --exclude-dir=__pycache__ "đ%" experiments ui results/README.md` → `NO_MATCHES`. |
| 5 | `results/exp3p_*`, `results/exp4p_*`, `results/README.md` | Re-ran full suite via `uv run python -m experiments.run_all --reuse-base` (397.82 s total; Exp 3+ `2.96 s`, Exp 4+ `16.88 s`), regenerated `results/README.md`, and visually re-inspected all 4 updated PNGs (`exp3p_threshold_{feasible,calls}.png`, `exp4p_ablation_{solved,cost}.png`) — all crisp, zero overlaps. | See pasted README sections and tables below. |

### Tests added (`tests/test_experiments.py`)

- `test_exp3p_and_exp4p_quick_instances_are_base_feasible_and_track_skipped`: rebuilds every random instance in Exp 3+ and Exp 4+ quick runs from `seed` (and checks Exp 4+ `n_stations` parity on draw index), asserts `solve(build_base_csp(...), "bt_mrv_fc").status == "solved"`, and verifies `summary.attrs["skipped_base_infeasible"] >= 0` both in-memory and after clearing `df.attrs` (CSV reload path).
- `test_exp4p_quick_toggle_monotonicity_and_hardest_constraint_attrs`: across all 3 methods (`bt`, `bt_mrv`, `bt_mrv_fc`) and all quick instances (ignoring timeouts), verifies `refill=on` and `c4_station=off` never lose feasibility vs `default`, `modes=charge_only` is never solved when `default` is infeasible, `partial_check=off` matches `default` status, `hardest_constraint["toggle"] ∈ {"refill", "c4_station"}`, and `effort_toggles` contains `{"modes", "partial_check"}`.

### New full-run numbers (Exp 3+ and Exp 4+)

**Pasted sections from `results/README.md`:**

```markdown
## Exp 3+ — Ngưỡng dung lượng pin B_max

- **Thời gian chạy:** `2.96 s` (`1380` dòng).
- **Tệp sinh ra:** `exp3p_threshold_raw.csv`, `exp3p_threshold_summary.csv`, `exp3p_threshold_feasible.png`, `exp3p_threshold_calls.png`
- Lọc Base-feasible: giữ `30` instance (bỏ qua `6` lượt rút Base-infeasible trong tổng `36` lượt rút).
- Mâu thuẫn kết luận: `0`; vùng khó nhất (`bt_mrv_fc`): `α = 1.75` (theo phương pháp: `{'bt': 1.75, 'bt_mrv': 1.75, 'bt_mrv_fc': 1.75}`).
- Mốc kiểm chứng demo: `demo-no-station-27`=infeasible, `demo-no-station-28`=solved, `demo-station-x1`=solved, `demo-station-x2`=solved, `demo-station-x3`=infeasible.

## Exp 4+ — Bật/tắt ràng buộc (ablation)

- **Thời gian chạy:** `16.88 s` (`450` dòng).
- **Tệp sinh ra:** `exp4p_ablation_raw.csv`, `exp4p_ablation_summary.csv`, `exp4p_ablation_solved.png`, `exp4p_ablation_cost.png`
- Lọc Base-feasible (`b_max_factor = 0.7`): giữ `30` instance (bỏ qua `10` lượt rút Base-infeasible trong tổng `40` lượt).
- So sánh các biến thể (`bt_mrv_fc`): `default=default`: solved `33.3%` (+0.0 điểm %), med bt `31.5`, med ms `4.320`; `refill=on`: solved `100.0%` (+66.7 điểm %), med bt `0.0`, med ms `1.787`; `c4_station=off`: solved `40.0%` (+6.7 điểm %), med bt `24.5`, med ms `3.411`; `modes=charge_only`: solved `3.3%` (-30.0 điểm %), med bt `20.0`, med ms `1.357`; `partial_check=off`: solved `33.3%` (+0.0 điểm %), med bt `99.5`, med ms `7.295`.
- Ràng buộc khó nhất (bỏ ràng buộc): `refill=on` (Δ% khả thi `+66.7 điểm %`, Δbacktrack TB `-55.50`, tỷ số thời gian trung vị `0.414×`).
- Biến thể mô hình / bộ giải: `modes=charge_only` (Δ% khả thi `-30.0 điểm %`, Δbacktrack TB `-8.30`, tỷ số thời gian `0.314×`); `partial_check=off` (Δ% khả thi `+0.0 điểm %`, Δbacktrack TB `+639.10`, tỷ số thời gian `1.689×`).
```

**Exp 4+ full 3-method table (`b_max_factor = 0.7`, 30 Base-feasible instances, 40 draws / 10 skipped, 0 timeouts):**

| Variant | Solved (Δ điểm %) | `bt` med/mean bt (med ms) | `bt_mrv` med/mean bt (med ms) | `bt_mrv_fc` med/mean bt (med ms, ratio) |
|---|---:|---:|---:|---:|
| `default` | 33.3% (+0.0) | 206.5 / 924.6 (3.14) | 86.0 / 235.0 (12.75) | 31.5 / 55.5 (4.32, 1.000×) |
| `refill=on` | **100.0% (+66.7)** | 0.0 / 12.8 (0.12) | 0.0 / 0.8 (3.84) | **0.0 / 0.03 (1.79, 0.414×)** |
| `c4_station=off` | 40.0% (+6.7) | 197.5 / 1,106.4 (3.23) | 94.5 / 288.8 (12.44) | 24.5 / 57.1 (3.41, 0.790×) |
| `modes=charge_only` | 3.3% (−30.0) | 48.0 / 67.9 (0.56) | 40.0 / 103.2 (2.86) | 20.0 / 47.2 (1.36, 0.314×) |
| `partial_check=off` | 33.3% (+0.0) | 1,865.0 / 19,844.4 (8.17) | 436.5 / 3,214.3 (21.35) | 99.5 / 694.6 (7.30, 1.689×) |

### Fix round 1 Definition of Done output

- Fast `pytest` suite time: **52.87 s** (414 passed, 3 deselected — still 7.26 s faster than the 60.13 s MS10 baseline and well under the ~60 s budget).

```text
$ uv run ruff format . && uv run ruff check . && uv run pytest
57 files left unchanged
All checks passed!
........................................................................ [ 17%]
........................................................................ [ 34%]
........................................................................ [ 52%]
........................................................................ [ 69%]
........................................................................ [ 86%]
......................................................                   [100%]
414 passed, 3 deselected in 52.87s

$ uv run python -m experiments.run_all --quick
[exp1_search] Xong sau 0.59s (80 dòng).
[exp2_csp] Xong sau 0.59s (36 dòng).
[exp1p_energy_search] Xong sau 0.43s (80 dòng).
[exp2p_energy_csp] Xong sau 0.48s (12 dòng).
[exp3p_threshold] Xong sau 0.48s (60 dòng).
[exp4p_ablation] Xong sau 0.80s (20 dòng).
[run_all] Hoàn thành sau 3.38s. Đã ghi /home/Chariskq/Projects/AI-warehouse/results/quick/README.md.

$ grep -rn --exclude-dir=__pycache__ "đ%" experiments ui results/README.md || echo "NO_MATCHES"
NO_MATCHES
```
