# MS16 — All five search algorithms in Base + pin, shown honestly (modules M6, M8)

> New Antigravity conversation (Planning mode): `Execute @docs/antigravity/prompts/MS16-energy-all-algorithms-web.md`

## 0. Read first

- `AGENTS.md`, especially:
  - R1 (the web page never re-implements logic in JS);
  - R3 and R11 (`search.py`, `grid.py`, `csp.py`, `scheduling.py` stay frozen);
  - R7 (`web/bridge.py` may now also import `ui.leg_quality`);
  - R10.
- `docs/ARCHITECTURE.md`:
  - §5.6 (`plan_energy`);
  - §6 **C12 (revised)** and **C17 (new)**;
  - §9 (web demo, MS16 bullet);
  - §11 and **§11.1** (the numbers your tests must reproduce).
- `docs/spec/SPEC-base-pin.md`:
  - §6, the paragraph "Bảng chặng từ BFS, DFS, Greedy (chốt 19/12/2026)";
  - §8.2;
  - §9;
  - §15;
  - §19.3 (who owns BFS and DFS);
  - Appendix C.
- Existing code:
  - `warehouse/planner.py` (`_ENERGY_ALGOS`, `plan_energy`, `round_trip_table`, `mode_table`, `leg_points`);
  - `web/bridge.py` (`plan`, `energy_path`, `_OPTIMAL_ALGOS`);
  - `web/js/worker.js` (`ALLOWED_FUNCTIONS`);
  - `web/js/results.js` (`renderResultsSection`, the C12 fallback banner, `renderEnergyPathOutput`);
  - `web/js/editor.js` (`_renderGrid`, the `#energy-ep-*` form, `_runEnergyPathQuery`);
  - `web/js/charts.js` (`renderWarehouseGrid`);
  - `web/content/qa.json`, `web/content/glossary.json`;
  - `ui/state.py` (`resolve_energy_algo`, `OPTIMAL_ALGOS`, `NON_OPTIMAL_ALGOS`);
  - `ui/tab_energy.py`.
- Tests that lock the **old** C12 and must be rewritten (not deleted without a replacement):
  - `tests/test_planner_energy.py::test_plan_energy_validation_ucs_and_timeout`;
  - `tests/test_web_bridge.py`: the `algo_fallback` asserts and `test_plan_c12_algo_fallback_flag`;
  - `tests/test_ui_smoke.py`: the "C12" info-text asserts, around lines 290–324.

## 1. Preconditions

- MS15 approved; `uv run pytest` is green.
- Run it first and record the count in the hand-off.

## 2. Goal

Today the Base + pin tab lets the user pick BFS, DFS or Greedy, but then silently plans with A* (old
C12). From now on (revised C12), **every algorithm the page offers really runs**. The page also says
clearly:

- what each algorithm means for the battery;
- whether its legs are the fastest;
- why a non-optimal algorithm can make a feasible warehouse look infeasible.

| Part | What | Owner (spec §19.3) | Status |
|---|---|---|---|
| A | `plan_energy` accepts all 5 algorithms; rewrite the tests that locked the old C12 | TV1 | required |
| B | `ui/leg_quality.py`: leg quality (C17) and the 5-algorithm comparison, shared by web and Streamlit | TV1 | required |
| C | Bridge: remove the fallback; add `leg_quality` to `plan`, plus `compare_plan_algorithms` and `compare_energy_paths` | TV5 | required |
| D | Web tab 2: applicability panel, honest labels, a 5-algorithm comparison drawn on the grid, and "run all 5" for the 1b energy search | TV5 | required |
| E | Web tab 1: the same comparison card (Base mode) | TV5 | required |
| F | Streamlit tab 2: no fallback, a warning, and the comparison table | TV1 | required |
| G | Per-algorithm test files `tests/test_bfs.py` and `tests/test_dfs.py` (Base and Base + pin) | TV4 (BFS), TV5 (DFS) | required |
| H | Content: rewrite the C12 Q&A and glossary entries; add Q&A for TV4 (BFS) and TV5 (DFS); README | TV4, TV5 | required |

## 3. Files you may create/modify

- **Create:**
  - `ui/leg_quality.py`
  - `web/content/algo_matrix.json`
  - `tests/test_bfs.py`, `tests/test_dfs.py`, `tests/test_leg_quality.py`
  - `docs/milestones/MS16-handoff.md`
- **Modify:**
  - `warehouse/planner.py`: **only** the `_ENERGY_ALGOS` guard and the `plan_energy` docstring.
    Nothing else in the file; its Base parts are frozen (R11).
  - `web/bridge.py`, `web/js/worker.js`, `web/js/results.js`, `web/js/editor.js`, `web/js/charts.js`
    (additions only), `web/css/style.css`.
  - `web/build.py`: add `"leg_quality.py"` to `_UI_PURE_FILES` so Pyodide can import
    `ui.leg_quality` (added after review; the original list forgot it).
  - `web/content/qa.json`, `web/content/glossary.json`, `web/content/tour.json` (only if a tour step
    mentions the fallback).
  - `ui/state.py`, `ui/tab_energy.py`.
  - Tests:
    - `tests/test_planner_energy.py`, `tests/test_web_bridge.py`, `tests/test_web_static.py`;
    - `tests/test_ui_smoke.py`, `tests/test_architecture.py` (add `leg_quality` to
      `WEB_ALLOWED_UI_MODULES`).
  - `README.md`: the Base + pin section and the web-demo walkthrough.

Not allowed:

- No change to `warehouse/search.py`, `search_energy.py`, `grid.py`, `csp.py`, `scheduling.py`,
  `scheduling_energy.py`, `battery.py`, `energy.py`, `demo.py`.
- No change to `experiments/` or `results/`.
- No new dependency.

If a test needs a change in one of those files, stop and write it under "Questions".

## 4. Specification (UI text Vietnamese; identifiers English)

### 4.1 Part A — `plan_energy` accepts all five algorithms

- Replace the guard: `plan_energy` accepts every `algo in ALGORITHMS`. An unknown name still raises
  `ValueError`, with the same message style as `plan_base`.
- Docstring:
  - cite C12 (revised): the legs are those of the chosen algorithm;
  - only UCS/A* are fastest;
  - the triangle inequality may fail;
  - "infeasible" then means "infeasible with these legs".
- Everything else (CSP build, replay, diagnosis) stays unchanged. Nothing in the battery CSP or the
  diagnosis assumes the triangle inequality: the CSP uses only `LegTable` entries, and the energy-map
  helpers used by the diagnosis look at single legs. **Check this claim while you implement and report
  it in the hand-off.** If you find code that does assume it, stop and ask.
- Rewrite `test_plan_energy_validation_ucs_and_timeout`:
  - `"ucs"` and every other valid algorithm are accepted;
  - `"xyz"` raises;
  - the timeout part stays.

### 4.2 Part B — `ui/leg_quality.py` (standard library + `warehouse` only; no streamlit/pandas)

```python
ALGO_ORDER: tuple[str, ...] = ("bfs", "dfs", "ucs", "greedy", "astar")

def leg_quality(instance: Instance, legs: LegTable, algo: str,
                optimal_legs: LegTable | None = None) -> dict[str, Any]
def compare_plans(instance: Instance, mode: str, method: str,
                  time_limit_s: float | None) -> dict[str, Plan]        # keys in ALGO_ORDER
def plan_summary_row(instance: Instance, mode: str, algo: str, plan: Plan,
                     quality: Mapping[str, Any]) -> dict[str, Any]
```

**`leg_quality`** (C17). `optimal_legs` defaults to `build_leg_table(instance, "astar")`; pass it in to
avoid recomputing. It returns:

| Key | Content |
|---|---|
| `algo` | the algorithm name |
| `optimal` | `algo in {"ucs", "astar"}` |
| `round_trips` | one entry per task in task order: `{task, algo_minutes, optimal_minutes}`, round trip depot → p → depot. A missing or unreachable leg gives `None`. |
| `extra_minutes` | sum of `algo_minutes − optimal_minutes` over tasks where both are not `None` |
| `n_triangle_violations` | the count of all violations |
| `triangle_violations` | at most 20, as `{u, k, v, via_station, direct}` with `via_station = T(u,k) + T(k,v)` and `direct = T(u,v)`, sorted by the position of (u, k, v) in `leg_points` order |

A violation is a triple with:

- u ≠ v in {depot} ∪ tasks;
- k any station, active or not;
- all three legs found in `legs`;
- `T(u,k) + T(k,v) < T(u,v)`.

With UCS/A* the list is always empty; a test checks that.

**`compare_plans`**:

- runs `plan_base` (mode `"base"`) or `plan_energy` (mode `"energy"`) once per algorithm in `ALGO_ORDER`;
- same `method` and `time_limit_s` for all;
- in energy mode the instance must have energy enabled (the existing `ValueError` passes through).

**`plan_summary_row`** returns a flat, JSON-safe dict:

| Key | Content |
|---|---|
| `algo` | |
| `optimal` | from `quality` |
| `status` | |
| `diagnosis_code`, `diagnosis_tasks`, `diagnosis_message` | from `plan.diagnosis`, `None`/`[]` when there is none |
| `n_assigned` | number of timetable rows with a task |
| `travel_minutes` | sum over non-idle timetable rows of `end − start − charge_minutes`; this equals the energy spent, because e = τ |
| `charge_minutes` | sum of `charge_minutes` over rows |
| `n_charges` | rows whose activity ∈ {pre, post, charge} |
| `extra_minutes`, `n_triangle_violations` | from `quality` |
| `round_trips` | `{task: algo_minutes}` |
| `calls`, `backtracks`, `time_ms` | from `plan.stats` |

For `status != "solved"`, `travel_minutes`, `charge_minutes` and `n_charges` are `None`. `time_ms` is
the only time-dependent field.

### 4.3 Part C — bridge (`web/bridge.py`)

- `plan(...)`:
  - remove `algo_fallback`, `effective_algo` and `_OPTIMAL_ALGOS`;
  - the response's `algo` is the requested one;
  - add `"leg_quality": leg_quality(instance, plan_obj.legs, algo)`.

  Update the docstring: C12 revised, C17.
- New `compare_plan_algorithms(instance_json: str, mode: str, method: str, time_limit_s: float) -> str`:
  - returns `{"ok": true, "mode", "method", "rows": [plan_summary_row ...], "routes": {algo: [...]},
    "optimal_round_trips": {task: minutes}}`;
  - `routes[algo]` uses exactly the same JSON shape as `plan(...)["routes"]`, so the page can draw an
    algorithm's routes with the existing `renderWarehouseGrid` without calling `plan` again;
  - compute the optimal leg table once and reuse it for all five `leg_quality` calls;
  - validate `mode`, `method` and `time_limit_s` exactly as `plan` does (reuse the checks; do not copy
    them).
- New `compare_energy_paths(instance_json, start_r, start_c, b_start, goal_r, goal_c, prune_energy_map,
  prune_dominance, b_max=None) -> str`:
  - returns `{"ok": true, "rows": [...]}` with one row per algorithm in `ALGO_ORDER`;
  - each row has the same fields as `energy_path`'s response, minus `ok`;
  - implement it by calling the same internal helper `energy_path` uses (refactor that helper out of
    `energy_path` if needed; the `energy_path` response must not change).
- Add both names to `ALLOWED_FUNCTIONS` in `web/js/worker.js`.

### 4.4 Part D — web tab 2 "Base + pin"

1. **Remove the fallback banner** (`#energy-fallback-banner`) and every text that says the page
   switches to A*.
2. **Leg-quality alert** (`#energy-leg-quality`, class `alert-info`), shown when
   `plan.leg_quality.optimal` is false. Content:
   - one sentence, for example: "Bảng chặng dùng **BFS**: đường ít bước nhất, không phải nhanh nhất.
     Vì e = τ, chặng dài hơn cũng tốn pin hơn. Kết quả đúng với bảng chặng này; 'vô nghiệm' ở đây chưa
     chắc kho vô nghiệm thật.";
   - a small table, one row per task: round trip with this algorithm, the fastest round trip, and the
     difference. Show only tasks whose difference is > 0, or the text "Mọi chuyến đi-về đều bằng tối
     ưu" when there are none;
   - the triangle-violation count. When it is > 0, a `<details>` lists the triples
     ("đi qua trạm k nhanh hơn đi thẳng u → v").
3. **Applicability panel** "Thuật toán nào dùng được với pin?" (`#energy-algo-matrix`, collapsible, data
   from `web/content/algo_matrix.json`).
   - Schema: `{"columns": [...], "rows": [{"key", "label", "kind": "search"|"csp", "cells": {...},
     "note"}]}`.
   - Rows: BFS, DFS, UCS, Greedy, A*, then the CSP methods bt, bt_mrv, bt_mrv_fc, and mac if MS13 is
     done.
   - Columns:
     - "Dùng cho lịch Base";
     - "Dùng cho lịch Base + pin";
     - "Dùng cho tìm đường có pin (1b)";
     - "Chặng nhanh nhất?";
     - "Ảnh hưởng tới pin";
     - "Ghi chú".
   - Content you must reflect, in Vietnamese, from spec §6, §12.1 and ARCHITECTURE §11.1:
     - BFS: fewest moves; ignores τ, so on slow cells legs are longer ⇒ more battery (demo: A, D round
       trip 24 instead of 16).
     - DFS: neither shortest nor fastest; often much longer (demo B 36 instead of 12) ⇒ the most
       battery and the most infeasible verdicts.
     - Greedy: follows h only; not optimal; on the demo the same as BFS.
     - UCS, A*: fastest legs ⇒ least travel energy. A* expands fewer nodes. This is the reference
       answer.
     - CSP methods: **do not change** which schedules exist, only effort (calls, backtracks) and
       therefore the chance of `timeout`.
   - Highlight the row of the algorithm and method currently selected in the top bar.
   - Add a test in `test_web_static.py`: the JSON parses; it has the 5 search rows and ≥ 3 CSP rows;
     every row has every column.
4. **Comparison card** "So sánh 5 thuật toán trên kho này" (`#energy-algo-compare`):
   - a button "Chạy cả 5 thuật toán" calls `compare_plan_algorithms(…, "energy", method, limit)`;
   - render a table with one row per algorithm, columns:
     - status badge;
     - diagnosis code (with the existing `data-explain` keys) and tasks;
     - travel minutes (= energy);
     - charge minutes;
     - number of charges;
     - extra minutes vs fastest;
     - triangle violations;
     - calls;
     - time;
   - clicking a row (or a "Xem trên lưới" button in it):
     - draws that algorithm's routes on the main grid (`renderWarehouseGrid` with the row's `routes`);
     - marks the row as selected;
     - shows a small label above the grid "Đang xem lộ trình của: DFS". A "Quay về kế hoạch hiện tại"
       button restores the normal plan.
   - No animation is required for compared plans. The animator keeps using the main plan.
   - The table is invalidated (greyed with "Kho đã thay đổi — chạy lại") whenever the instance changes.
5. **Energy search 1b**: next to "🔍 Tìm đường có pin", add "Chạy cả 5" (`#energy-ep-compare`):
   - it calls `compare_energy_paths` with the form's values and shows a table: outcome, minutes,
     charge minutes, moves, expanded, states generated, time;
   - clicking a row draws that path with the existing `renderEnergyPathOutput`.
6. **Top bar**: when tab 2 is active and the selected algorithm is not optimal, show a small
   amber marker next to `#global-algo`: "không tối ưu thời gian". It must not disable anything.

### 4.5 Part E — web tab 1 "Base"

- Same comparison card (`#base-algo-compare`), with `mode="base"`: status, travel minutes, round trips
  per task, extra minutes, calls, time.
- Clicking a row draws that algorithm's routes.
- The existing Base warning for bfs/dfs/greedy stays, and now also shows the per-task round-trip
  table from `plan.leg_quality`. Reuse the tab-2 renderer.

### 4.6 Part F — Streamlit tab 2

- `ui/state.resolve_energy_algo`: keep the name and the signature so callers keep working. It now
  returns `(algo, False)` for every valid algorithm. Update its docstring: C12 revised. Alternatively,
  remove it and its callers; say which in the hand-off.
- `ui/tab_energy.py`:
  - remove the "đã tự động dùng A*" `st.info`;
  - when the sidebar algorithm is not optimal, show `st.warning` with the same sentence as the web
    alert, plus a `st.dataframe` of the round trips that differ (from `leg_quality`);
  - add an expander "So sánh 5 thuật toán" that builds a table from `compare_plans` +
    `plan_summary_row` (cached through the existing `st.cache_data` pattern, keyed by instance JSON,
    method and time limit).
- No drawing of compared routes is needed in Streamlit.

### 4.7 Part G — per-algorithm test files (owners TV4/TV5)

These files collect, in one place, the tests a member presents at the defence. They may call helpers
from other test modules or repeat a few existing checks; do **not** delete or weaken existing tests.

- **`tests/test_bfs.py`** (TV4):
  1. **Base search:**
     - BFS returns the fewest moves (compare with a brute-force move count on small random grids,
       seeded);
     - on the demo map, BFS round trips are A, B, C, D = 24, 12, 8, 24 (§11.1);
     - the `trace=None` result equals the traced result.
  2. **Base plan:** `plan_base(demo, "bfs")` is infeasible with code `task_domain_empty`, tasks (A, D)
     (Base uses `explain_base_infeasibility`; `task_time_or_base` is the Base + pin step-1 code).
  3. **Base + pin:**
     - every energy demo step with `"bfs"` is infeasible, step 1, tasks (A, D);
     - the "all slots L, B_max = b0 = B" table of §11.1 (rows L 24/36 × B 26/40), BFS column, with the
       charge minutes the table shows;
     - R9 for BFS: unlimited battery and no active station ⇒ same status as `plan_base(…, "bfs")`.
  4. **Validator:** every solved BFS energy plan on seeds 0–19 of `generator.energy_instance(seed,
     n_stations=1 + seed % 2)` passes `tests/schedule_validator.validate_plan`.
  5. **Energy search 1b**, demo depot → A, K active, B_max 26 (§11.1):
     - b0 5 → `with_charge` 19 / 7;
     - b0 8 → `no_charge` 8;
     - b0 12 → `no_charge` 12 (4 moves);
     - b0 26 → `no_charge` 12.
  6. **`leg_quality` for BFS on the demo:**
     - `extra_minutes == 16`;
     - round trips A 24 / opt 16 and D 24 / opt 16;
     - no triangle violation.
- **`tests/test_dfs.py`** (TV5): the same structure for DFS, with these numbers:
  - round trips 24 / 36 / 28 / 36;
  - `plan_base` infeasible (A, B, C, D);
  - every energy step infeasible (A, B, C, D);
  - relaxed table: L 24 → `task_time_or_base` (B, C, D); L 36, B 26 → `task_battery` (B, C, D);
    L 36, B 40 → `station_shortage`;
  - 1b: b0 5 → `with_charge` 19 / 7; b0 8 and 10 → `with_charge` 17 / 5; b0 12 → `with_charge` 21;
    b0 26 → `no_charge` 12;
  - `extra_minutes == 8 + 24 + 20 + 20 = 72`;
  - for property 1, replace "fewest moves" with: DFS finds a path iff one exists (seeded random
    grids, compare with BFS `found`).
- **`tests/test_leg_quality.py`** (TV1):
  - UCS/A* give `extra_minutes == 0` and no violation on seeds 0–39;
  - on seeds 0–39 of `energy_instance(seed, n_stations=2)` the number of instances with ≥ 1 violation is
    BFS 15, DFS 19, Greedy 20, UCS 0 (§11.1). If your numbers differ, **stop and report**; do not edit
    the expected values;
  - `plan_summary_row` keys and the `None` rule for unsolved plans;
  - `compare_plans` returns the keys in `ALGO_ORDER`.
- **Bridge tests (`tests/test_web_bridge.py`):**
  - the old fallback tests become `test_plan_energy_keeps_requested_algo`: `algo == "bfs"`,
    `leg_quality.optimal is False`, status infeasible on energy step 1;
  - `compare_plan_algorithms` on the energy demo default: 5 rows in order; UCS/A* solved; BFS, DFS,
    Greedy infeasible; `routes` keys match `rows`; JSON round-trips;
  - `compare_energy_paths` at b0 5 / 12 reproduces the 1b table;
  - the worker allow-list test still passes with the two new names.
- **Streamlit smoke (`tests/test_ui_smoke.py`):** replace the C12 info-text asserts with:
  - selecting BFS shows the warning;
  - the plan's `stats["algo"] == "bfs"`.

Write the expected numbers in the tests, never in `ui/` or `web/` code (R2).

### 4.8 Part H — content and README

- `web/content/qa.json`:
  - Rewrite every entry that says Base + pin switches to A* or accepts only UCS/A*. At least `ms10-q1`;
    find the others with `grep -n "A\*" web/content/qa.json` and read them. Keep their ids.
  - New answer of `ms10-q1`: all 5 run; why the result can be infeasible with BFS/DFS (longer legs ⇒
    more minutes and more battery, numbers from §11.1); what the leg-quality alert shows.
  - Add ≥ 4 entries for **TV4** (BFS) and ≥ 4 for **TV5** (DFS), ids `ms16-q1` … Topics:
    - why BFS still finds the fewest moves but not the fastest route;
    - why BFS/DFS make the battery problem harder;
    - what "infeasible with these legs" means;
    - what a triangle violation is and why it appears only with non-optimal algorithms;
    - why DFS gives the longest legs;
    - why the CSP method does not change feasibility.

    Sources: the spec §6 paragraph and ARCHITECTURE §11.1 (`source` needs a file plus `#anchor`).
- `web/content/glossary.json`:
  - add `leg_quality` and `triangle_violation`;
  - update any entry that mentions C12 or the fallback;
  - update the expected key count in `test_web_static.py` (51 → 53);
  - every `data-explain` key you use must exist.
- `README.md`: in the Base + pin and web-demo sections, replace the fallback text. Add one short
  walkthrough: "chọn BFS ở tab 2 → xem cảnh báo → bấm Chạy cả 5 → bấm dòng DFS để xem lộ trình".

## 5. Required tests

Everything in §4.7, plus:

- the existing suites stay green;
- the fast suite stays under ~60 s. Mark anything slower `@pytest.mark.slow`, for example validator
  sweeps over more than 20 seeds.

## 6. Out of scope

- No change to the search or CSP algorithms, or to any energy formula.
- No new experiment (that is MS17).
- No animation of compared plans; no new view or tab.
- Do not make non-optimal algorithms "smarter" (for example, recomputing legs with A* for the battery).
  The point is to show their real effect.

## 7. Definition of Done

```bash
uv run ruff format . && uv run ruff check . && uv run pytest
uv run python web/build.py
uv run python -m http.server 8600 --directory web
```

The last command is a manual check; stop the server afterwards.

Manual checks:

1. **Tab 2, default demo, BFS selected:**
   - the plan is infeasible;
   - the leg-quality alert lists A 24/16 and D 24/16;
   - there is no fallback text anywhere.
2. **Tab 2:**
   - "Chạy cả 5 thuật toán" gives UCS/A* solved and the others infeasible;
   - clicking DFS draws the DFS routes (B, C, D visibly longer);
   - "Quay về kế hoạch hiện tại" restores the plan.
3. **Tab 2, 1b with b0 12, "Chạy cả 5":** BFS `no_charge` 12, DFS `with_charge` 21, UCS/A* 8.
4. **Tab 1:** the comparison card works in Base mode.
5. **Streamlit tab 2 with BFS:** a warning, not an info about A*.

## 8. Hand-off

`docs/milestones/MS16-handoff.md`, following the template. Include:

- the test count before and after;
- the triangle-inequality audit of §4.1;
- screenshots or descriptions of the three manual checks;
- how long `compare_plan_algorithms` takes on the demo in Pyodide;
- every place where the old C12 text was removed;
- the split of the new tests per member (TV1, TV4, TV5).

Then stop.
