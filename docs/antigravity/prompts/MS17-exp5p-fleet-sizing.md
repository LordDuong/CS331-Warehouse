# MS17 — Exp 5+: fleet sizing, station sharing, station placement, leg algorithm (module M7)

> New Antigravity conversation (Planning mode): `Execute @docs/antigravity/prompts/MS17-exp5p-fleet-sizing.md`

## 0. Read first

- `AGENTS.md` (R2, R5, R6, R7, R11 matter most).
- `docs/ARCHITECTURE.md`:
  - §8: the experiment conventions and the **Exp 5+** bullet, which is the design you implement;
  - §11.1 and §11.2 (prototype numbers; they are indicative, your run recomputes them).
- `docs/spec/SPEC-base-pin.md`:
  - §8.2, Property 1: feasibility is monotone in `B_max` when `b0 = B_max`;
  - §9 (diagnosis codes);
  - §16.2 (the Exp 5+ row);
  - §19 and §19.3 (owners).
- Existing code, to copy patterns from:
  - `experiments/exp3p_threshold.py`: seed formula, Base-feasible filter, `α → B_max`, `summarize`, `plot`, `main`;
  - `experiments/exp4p_ablation.py`;
  - `experiments/common.py`;
  - `experiments/run_all.py` (`ALL_MODULES`, `_extract_highlights`, `--reuse-base`);
  - `experiments/make_report_tables.py`;
  - `ui/experiments_view.py`, `web/js/experiments_view.js`, `tests/test_experiments.py`,
    `tests/test_web_static.py`;
  - `ui/leg_quality.py` (from MS16).
- Read only:
  - `warehouse/generator.energy_instance`;
  - `warehouse/instance_io.to_dict`/`from_dict`;
  - `warehouse/planner.plan_energy`/`with_battery`/`with_station_active`;
  - `warehouse/scheduling.build_base_csp`, `warehouse/scheduling_energy.build_energy_csp`, `warehouse/csp.solve`.

## 1. Preconditions

- MS16 approved: `plan_energy` accepts all 5 algorithms, and `ui/leg_quality.py` exists.
- `uv run pytest` is green; record the count.

## 2. Goal

The battery experiments so far (Exp 1+ … 4+) measure the **algorithms**. Exp 5+ answers the
**warehouse owner's** questions with the same code:

| Part | Question | Status |
|---|---|---|
| A | How many robots, how many stations and what battery capacity are needed to finish a fixed workload? | required |
| B | Is one station enough for two robots as the workload grows? Is a second station better than a faster charger? | required |
| C | Where should a single station be placed? | required |
| D | What does a non-optimal search algorithm cost in battery and in feasibility? | required |
| E | A practical reading of Exp 3+, 4+ and 5+ in the README and in both experiment viewers | required |

## 3. Files you may create/modify

- **Create:** `experiments/exp5p_fleet.py`, `docs/milestones/MS17-handoff.md`.
- **Modify:**
  - experiments:
    - `experiments/run_all.py`;
    - `experiments/make_report_tables.py`, only if it lists modules explicitly;
  - UI and web:
    - `ui/experiments_view.py`;
    - `web/js/experiments_view.js`;
    - `web/content/qa.json`: add ≥ 3 entries for TV4 and ≥ 1 for TV3, from your results;
  - tests:
    - `tests/test_experiments.py`;
    - `tests/test_web_static.py`: the result-file count;
  - results and docs:
    - `results/exp5p_fleet_*`;
    - `results/README.md`, regenerated;
    - `README.md`: the experiments section.

Not allowed:

- No file under `warehouse/` or `web/bridge.py`.
- No other `results/` file may change: use `--only` from §4.7.
- No new dependency.

## 4. Specification

### 4.1 Module skeleton (as Exp 3+)

```python
NAME = "exp5p_fleet"
EXTRA_COLUMNS = ("part", "robots", "stations", "rho", "n_tasks", "n_slots", "alpha", "B_max",
                 "utilisation", "station_cell", "t_depot_station", "mean_t_station_pickup",
                 "mean_detour", "travel_minutes", "extra_minutes", "n_triangle_violations",
                 "diagnosis", "scan_upper_bound")
CHART_NAMES = ("fleet", "sharing", "placement", "algorithms")

def run(quick: bool = False, seed: int = 0) -> pd.DataFrame       # raw rows, all parts
def summarize(df: pd.DataFrame) -> pd.DataFrame                   # one table, column "part"
def plot(df: pd.DataFrame) -> list[Figure]                       # 4 figures, CHART_NAMES order
def main(argv: Sequence[str] | None = None) -> tuple[pd.DataFrame, pd.DataFrame]
```

Common CSV columns follow ARCHITECTURE §8:

- `exp`, `instance_id`, `seed`, `size`, `algo_or_method`, `status`, `moves`, `cost`, `expanded`,
  `calls`, `backtracks`, `time_ms`;
- `algo_or_method` is `"bt_mrv_fc"` in parts A–C and the search algorithm in part D;
- leave not-applicable cells empty.

**One raw row = one CSP solve** (a status) or one `plan_energy` call (a diagnosis).

Seeds and offsets:

| Part | Offset |
|---|---|
| A | 500_000 |
| B | 510_000 |
| C | 520_000 |
| D | 530_000 |

- `inst_seed = base_seed * 1_000_000 + offset + idx`, with idx = 0, 1, … in draw order.
- Skipped draws (Base filter) are counted in `summary.attrs["skipped_base_infeasible"]`, per part.

**Instances:**

- `generator.energy_instance(inst_seed, size=10, …)` with
  `eligibility_p = window_p = precedence_p = unavailable_p = 0`; otherwise the defaults (μ 0, ρ 1,
  refill False).
- Variants come only from `instance_io.to_dict` → edit → `from_dict`:
  - keep the first k robots (and every per-robot field), the first s stations, and the first N tasks;
  - set ρ.
- `B_max = b0 = max(1, round(α × mean_rt))`. `mean_rt` is the mean A* round trip of the tasks of
  **that variant**. Write a helper; do not copy Exp 3+'s private function.
- Battery: use `with_battery`. Use `with_station_active` only if you need it; prefer dropping the
  station.

**Status runs** use `build_energy_csp(instance, build_leg_table(instance, "astar"))` and
`solve(csp, "bt_mrv_fc", limit)`. Build the legs once per variant. Only stations change between
variants, so do not rebuild legs when only `B_max` changes.

**Diagnosis runs** use `plan_energy(instance, algo, "bt_mrv_fc", limit)`, only where the part asks
for a diagnosis.

### 4.2 Part A — fleet sizing

- **Draw:** n_tasks 6, n_slots 4, n_robots 4, n_stations 2. Keep draws whose Base CSP with 4 robots
  is solved.
- **Configurations:** k ∈ {1, 2, 3, 4} robots × s ∈ {0, 1, 2} stations.
- **For each (instance, k, s):**
  1. Solve the Base CSP with k robots.
     - If it is not `solved`, write one row with `status = "base_infeasible"` (the diagnosis
       vocabulary; no battery helps).
     - Skip the scan.
  2. Otherwise scan α upward over `1.0, 1.25, …, 4.0`.
     - Write one row per α tried.
     - Stop at the first `solved`.
     - A `timeout` is recorded, and the scan continues.
     - If a timeout happened before the first `solved`, set `scan_upper_bound = True` on that row.
  3. If no α ≤ 4.0 is solved, run `plan_energy` once at α 4.0 and write its diagnosis.
- **Summary (part A), per (k, s):**
  - `n_instances`;
  - `share_base_infeasible`;
  - `share_solved_by_4` (solved at some α ≤ 4.0);
  - `median_min_alpha`, `p90_min_alpha` (over instances solved by 4.0);
  - `median_min_B_max`;
  - `n_upper_bound`;
  - the most common diagnosis among instances not solved by 4.0.
- **Chart `fleet`:**
  - x = number of robots, y = median min α;
  - one line per number of stations;
  - mark the share solved by 4.0 in the label or as a second panel.
  - Title in Vietnamese, for example "Pin tối thiểu (× chuyến đi-về TB) theo số robot và số trạm".

### 4.3 Part B — station sharing (one station for two robots?)

- **Draw:** n_tasks 6, n_slots 3, n_robots 2, n_stations 2. Keep draws whose Base CSP with all 6
  tasks is solved. (With these parameters that should be all of them; report the count.)
- **Workload:** N ∈ {2, 3, 4, 5, 6}, the first N tasks of the draw, so the map and the slots stay
  the same. `utilisation = N / (2 × 3)`.
- **Battery:** `B_max` comes from the mean round trip of **all 6 tasks**, the same for every N.
  The robot's battery does not change with the workload. This is the one exception to "mean_rt of
  that variant" in §4.1.
- **Charging set-ups**, written as (stations, ρ): (0, 1), (1, 1), (2, 1), and (1, 2), a single
  station that charges twice as fast.
- **α ∈ {1.5, 2.5}.**
- **One `plan_energy` per (instance, N, set-up, α)**, because the diagnosis is the point here.
- **Summary (part B), per (N, set-up, α):**
  - `share_solved`;
  - the share of each diagnosis code, with `station_shortage` and `chain_battery` called out;
  - mean charge minutes of solved plans.
- **Chart `sharing`:**
  - x = N (utilisation on a second axis label), y = share solved;
  - one line per set-up;
  - one panel per α.

### 4.4 Part C — station placement

- **Draw:** n_tasks 4, n_slots 3, n_robots 2, n_stations 1, α 1.5. Keep Base-feasible draws.
- **Instances:** 10 in full mode, 1 in quick mode.
- **Cells:** for each instance, every **normal** cell that is not the depot and not a pickup. Stations
  must be on normal cells; a slow cell raises `InstanceError`.
- **Per cell:** move the single station there (edit its cell in the dict), run `plan_energy`, and
  record:
  - `station_cell` as `"r,c"`;
  - the status and the diagnosis;
  - `t_depot_station` = fastest time depot → cell;
  - `mean_t_station_pickup` = mean fastest time cell → pickup;
  - `mean_detour` = mean over tasks of `T(d,k) + T(k,p) − T(d,p)`.

  Take the times from `build_leg_table(variant, "astar")`.
- Also write one row per instance with no station (`stations = 0`) as the baseline.
- **Summary (part C):**
  - per instance: number of cells tried, share solved, the baseline status, and the best cells (the
    3 solved cells with the smallest `mean_detour`);
  - over all instances: share solved per `mean_detour` bucket (quartiles) and per
    `t_depot_station` bucket.
- **Chart `placement`, two panels:**
  - left: a heatmap of instance 0, cell colour = status or diagnosis, with depot, pickups and
    shelves drawn;
  - right: share solved vs `mean_detour` bucket over all instances.

  Use plain matplotlib (`imshow` + annotations). Do not import `ui.draw` into `experiments/`, unless
  an existing experiment already does that.

### 4.5 Part D — leg algorithm

- **Draw:** Exp 3+-like: n_tasks 4, n_slots 3, n_robots 2, n_stations 1. Keep draws whose Base CSP with
  A* legs is solved.
- **α ∈ {1.5, 2.0, 2.5, 3.0}.**
- **Algorithms:** every algorithm in `ui.leg_quality.ALGO_ORDER`.
- **Per (instance, α, algo):**
  - run `plan_energy(algo=…)`;
  - record the status and the diagnosis;
  - `travel_minutes` from `plan_summary_row`;
  - `extra_minutes` and `n_triangle_violations` from `leg_quality` (compute the A* legs once per
    instance and pass them as `optimal_legs`).
- **Summary (part D), per (algo, α):**
  - `share_solved`;
  - mean `extra_minutes`;
  - mean `travel_minutes` of solved plans;
  - share with ≥ 1 triangle violation;
  - the most common diagnosis.
- **Chart `algorithms`:** x = α, y = share solved; one line per algorithm. Use the Exp 1 colours if
  `common` defines them.

### 4.6 Sizes and time limits

| | Full | Quick |
|---|---|---|
| Instances per data point | 20 (part C: 10) | 2 (part C: 1) |
| Part A k × s | {1,2,3,4} × {0,1,2} | {2,3} × {0,1} |
| Part A α grid | 1.0 … 4.0 step 0.25 | 1.0, 1.25, 3.0, 4.0 ¹ |
| Part B N | 2 … 6 | 2, 4 ¹ |
| Part D α | 1.5, 2.0, 2.5, 3.0 | 1.5, 3.0 |
| CSP time limit | 3 s | 1 s |

¹ Revised during MS17: with α = 2.0 and N = 6, the 1 s quick limit timed out near the hard region
(α ≈ 1.75–2.0). Quick mode skips that region; full mode is unchanged and still scans it. The instance
draws are the same in both modes.

- **Quick mode:** at most ~20 s, with **zero timeouts**. A test asserts this. With zero timeouts, two
  quick runs give identical non-time columns.
- **Full mode:** aim for ≤ 30 min in total. Report the real time per part in the hand-off. If a part is
  much slower, stop and ask before shrinking it.

### 4.7 Wiring

- **`experiments/run_all.py`:**
  - add `("Exp 5+ — Quy mô đội robot, trạm sạc, dung lượng pin", exp5p_fleet)` to `_ENERGY_MODULES`;
  - update the "6 thí nghiệm" texts to 7;
  - add `--only NAME[,NAME…]`: run only those modules and reuse the existing CSVs of the others for the
    README, which generalises `--reuse-base`. Keep `--reuse-base` working;
  - `_extract_highlights` for `exp5p_fleet` writes practical sentences computed from the data, for
    example:
    - "Với 6 task / 4 slot: 1 robot luôn vô nghiệm Base; 2 robot cần pin ≈ X× chuyến đi-về TB (0 trạm)
      và Y× (2 trạm); 3 robot cần Z×.";
    - "1 trạm cho 2 robot: tỉ lệ khả thi giảm từ … (N=2) xuống … (N=6); thêm trạm thứ 2: …; sạc nhanh
      ρ=2: …";
    - "Đặt trạm: các ô có độ vòng TB ≤ … phút khả thi …%, ô xa nhất …%.";
    - "DFS làm chặng dài thêm TB … phút và giảm tỉ lệ khả thi từ …% (A*) xuống …%."

    No number in these sentences may be hard-coded.
- **`ui/experiments_view.py`:** add Exp 5+ to the quick-run buttons and the check-summary dict, with a
  `_exp5p_check_summary` that shows the part A table.
- **`web/js/experiments_view.js`:**
  - add an Exp 5+ entry: the summary CSV and the 4 PNGs, with a Vietnamese caption each;
  - the `highlight` text tells the reader what to look at;
  - update the count in `tests/test_web_static.py::test_experiments_view_references_existing_result_files`
    (23 → 28) and its comment.
- **`experiments/make_report_tables.py`:** if it enumerates modules or builds per-experiment tables,
  add an Exp 5+ table: part A, the median min α per (k, s).

### 4.8 Part E — practical reading (Vietnamese)

Add a section "Ý nghĩa thực tiễn của phần pin" to `README.md`, in the experiments section, with one
short paragraph per experiment and **numbers from your own results**:

- **Exp 3+:** below which battery capacity (× mean round trip) the plan is never possible, and from
  which it is always possible (current results: 0% at α ≤ 1.0, 100% from α 2.5). It also shows that
  around the threshold (α ≈ 1.75) planning is hardest, so a real system needs a time limit and a
  fallback.
- **Exp 4+:**
  - refilling the battery between slots (swap or a full charge between shifts) moves the feasible share
    from 33% to 100%;
  - "charge only, no pickup" alone costs 30 percentage points;
  - capacity C4 matters little in these instances;
  - partial battery checks keep backtracks low.

  Use the current numbers from `results/exp4p_ablation_summary.csv`.
- **Exp 5+:** the answers to the four questions of §2, as numbers and one recommendation sentence each.
  For example: "Với khối lượng này, 2 robot + 1 trạm cần pin ≥ … phút; thêm robot thứ 3 giảm yêu cầu pin
  xuống …".
- **Limitations:** 10 × 10 grids, ≤ 6 tasks, e = τ, ρ fixed per run, no queueing beyond one robot per
  station per slot. Say that the numbers are relative (× mean round trip), not real kWh.

Also add web Q&A entries, each with `source` = `README.md#…` or `results/README.md#…` (file + anchor):

- ≥ 3 for TV4: what Exp 5+ answers, how the α scan works, why timeouts give an upper bound;
- ≥ 1 for TV3: why one station is (or is not) enough for two robots.

## 5. Required tests (`tests/test_experiments.py`, fast suite)

- `exp5p_fleet.run(quick=True, seed=0)` twice:
  - same non-time columns;
  - all four parts present;
  - zero timeouts;
  - the columns are the common columns plus `EXTRA_COLUMNS`, in `ordered` order.
- **Part A invariants:**
  - every scan stops at its first `solved`;
  - within one (instance, k, s) scan the α values are increasing;
  - `base_infeasible` rows have no α;
  - per instance and k: the set of α solved with s = 1 contains the set solved with s = 0, so the min α
    with one station is ≤ the min α without one. A station only adds schedules (a robot may ignore it).
    If the quick data contradicts this, stop and report; do not relax the test.
- **Part B:**
  - `B_max` is the same for every N of one instance;
  - N = 2 rows exist for every set-up;
  - do **not** assert that the share falls with N. It usually does, but it is not a theorem: removing
    a task can turn a `pre` into an `idle`. Report the shape in the hand-off.
- **Part C:**
  - no `station_cell` is the depot, a pickup or a non-normal cell;
  - the baseline row exists.
- **Part D:**
  - UCS and A* have the same status on every (instance, α);
  - their `extra_minutes` are 0;
  - BFS/DFS/Greedy `extra_minutes ≥ 0`.
- `summarize` returns all four parts.
- `plot` returns `len(CHART_NAMES)` figures.
- `run_all --only exp5p_fleet --quick` writes `results/quick/README.md` with an Exp 5+ section and does
  not rewrite the other modules' CSVs. Check the mtime, or run into `tmp_path` if `run_all` supports it.
- The web result-file count test.

## 6. Out of scope

- No change to any formula, solver or generator.
- No real-world units (kWh, metres).
- No optimisation algorithm for station placement beyond trying every cell.
- No re-run of Exp 1 … 4+.

## 7. Definition of Done

```bash
uv run ruff format . && uv run ruff check . && uv run pytest
uv run python -m experiments.exp5p_fleet --quick
uv run python -m experiments.exp5p_fleet --quick
uv run python -m experiments.run_all --only exp5p_fleet
uv run python web/build.py
```

- Run the quick module twice and diff the non-time columns of `results/quick/exp5p_fleet_raw.csv`.
- `run_all --only exp5p_fleet` is the full run; it regenerates `results/README.md`.
- `git status` must show no other `results/` file changed.
- Then check the experiments view in the web page (`http.server`) and in Streamlit.

## 8. Hand-off

`docs/milestones/MS17-handoff.md`, following the template. Include:

- the full-run time per part;
- the four summary tables (part A per (k, s); part B per N × set-up × α; part C per instance; part D per
  algo × α);
- the four practical sentences produced by `run_all`;
- the skipped-draw counts;
- every `scan_upper_bound` case;
- any test you had to stop on (§5).

Then stop.
