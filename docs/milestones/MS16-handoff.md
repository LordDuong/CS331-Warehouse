# MS16 hand-off — All five search algorithms in Base + pin, shown honestly (M6, M8)

- Date: 2026-12-19
- Agent / model: Antigravity (Gemini 4 Neon)
- Prompt: `docs/antigravity/prompts/MS16-energy-all-algorithms-web.md`

## 1. Summary

MS16 implements the revised C12 contract and C17 leg-quality reporting across the planner, shared pure-Python helper layer, web bridge, static web UI, Streamlit Tab 2, tests, and defence content. `warehouse.planner.plan_energy` now accepts all five algorithms in `ALGORITHMS` (`bfs`, `dfs`, `ucs`, `greedy`, `astar`) without substituting A*. A new pure module `ui/leg_quality.py` (standard library + `warehouse` only) computes `leg_quality`, `compare_plans`, and `plan_summary_row` for both `web/bridge.py` and `ui/tab_energy.py`. Both front ends show honest non-optimal leg warnings (per-task round-trip diffs and triangle-inequality violations), 5-algorithm comparison tables (with on-grid route preview and "Chạy cả 5" for 1b energy search on the web), and the collapsible applicability panel `web/content/algo_matrix.json`. Dedicated per-member test suites were added for TV1 (`tests/test_leg_quality.py`), TV4 (`tests/test_bfs.py`), and TV5 (`tests/test_dfs.py`), raising the fast test suite from **494 passed (3 deselected)** to **513 passed (3 deselected)**.

## 2. Files

| File | Created / Modified | Purpose |
|---|---|---|
| `ui/leg_quality.py` | Created | Pure C17 module: `ALGO_ORDER`, `leg_quality`, `compare_plans`, `plan_summary_row` (stdlib + `warehouse` only) |
| `web/content/algo_matrix.json` | Created | Applicability matrix for 5 search algorithms + 3 CSP methods (6 columns) |
| `tests/test_leg_quality.py` | Created | TV1 tests for `leg_quality`, §11.1 triangle-violation counts, `compare_plans`, `plan_summary_row` |
| `tests/test_bfs.py` | Created | TV4 per-algorithm test suite for BFS (Base, Base + pin, 1b, validator, `leg_quality`) |
| `tests/test_dfs.py` | Created | TV5 per-algorithm test suite for DFS (Base, Base + pin, relaxed L×B table, 1b, validator, `leg_quality`) |
| `docs/milestones/MS16-handoff.md` | Created | This hand-off document |
| `warehouse/planner.py` | Modified | Replaced `_ENERGY_ALGOS` guard in `plan_energy` with `ALGORITHMS` and updated docstring (C12 revised); Base code untouched |
| `web/bridge.py` | Modified | Removed `algo_fallback`/`_OPTIMAL_ALGOS`, added `leg_quality` to `plan`, added `compare_plan_algorithms` and `compare_energy_paths` |
| `web/build.py` | Modified | Added `"leg_quality.py"` to `_UI_PURE_FILES` so `web/bundle/py.zip` bundles `ui/leg_quality.py` for Pyodide |
| `web/js/worker.js` | Modified | Added `compare_plan_algorithms` and `compare_energy_paths` to `ALLOWED_FUNCTIONS` |
| `web/js/results.js` | Modified | Removed `#energy-fallback-banner`, added shared `buildLegQualityAlert`, `renderAlgoCompareTable`, `renderEnergyPathCompareTable` |
| `web/js/editor.js` | Modified | Added Tab 1 & Tab 2 comparison cards with grid preview & invalidation, `#energy-algo-matrix`, `#energy-ep-compare`, and top-bar amber marker `#global-algo-nonopt-badge` |
| `web/css/style.css` | Modified | Added styles for top-bar badge, leg-quality alert, comparison tables, preview banner, stale state, and collapsible matrix |
| `web/content/glossary.json` | Modified | Added `leg_quality` and `triangle_violation` (51 → 53 entries) |
| `web/content/qa.json` | Modified | Rewrote `ms10-q1`; added 8 new Q&A entries (`ms16-q1`–`ms16-q4` for TV4 BFS, `ms16-q5`–`ms16-q8` for TV5 DFS) |
| `ui/state.py` | Modified | Updated `resolve_energy_algo` to return `(algo, False)` for every valid algorithm (C12 revised) |
| `ui/tab_energy.py` | Modified | Removed A* fallback `st.info`; added non-optimal `st.warning` + differing round-trip `st.dataframe` and cached "So sánh 5 thuật toán" expander |
| `tests/test_architecture.py` | Modified | Added `"leg_quality"` to `WEB_ALLOWED_UI_MODULES` |
| `tests/test_planner_energy.py` | Modified | Rewrote `test_plan_energy_validation_ucs_and_timeout` for revised C12 |
| `tests/test_web_bridge.py` | Modified | Rewrote fallback tests to `test_plan_energy_keeps_requested_algo`; added `test_compare_plan_algorithms_on_energy_demo` and `test_compare_energy_paths_reproduces_1b_table` |
| `tests/test_web_static.py` | Modified | Updated `REQUIRED_GLOSSARY_KEYS` (51 → 53) and added `test_algo_matrix_json_schema` |
| `tests/test_ui_smoke.py` | Modified | Rewrote C12 fallback test to `test_tab2_battery_edits_energy_layer_and_c12_warning` |
| `README.md` | Modified | Replaced old C12 fallback text in Sidebar/Web/Tab 2 sections; added MS16 walkthrough |

## 3. Public API added or changed

```python
# warehouse/planner.py (signature unchanged; guard relaxed to ALGORITHMS)
def plan_energy(
    instance: Instance,
    algo: str = "astar",
    method: str = "bt_mrv_fc",
    time_limit_s: float | None = 10,
) -> Plan: ...

# ui/leg_quality.py (new)
ALGO_ORDER: tuple[str, ...] = ("bfs", "dfs", "ucs", "greedy", "astar")

def leg_quality(
    instance: Instance,
    legs: LegTable,
    algo: str,
    optimal_legs: LegTable | None = None,
) -> dict[str, Any]: ...

def compare_plans(
    instance: Instance,
    mode: str,
    method: str,
    time_limit_s: float | None,
) -> dict[str, Plan]: ...

def plan_summary_row(
    instance: Instance,
    mode: str,
    algo: str,
    plan: Plan,
    quality: Mapping[str, Any],
) -> dict[str, Any]: ...

# web/bridge.py (updated + new)
def plan(
    instance_json: str,
    mode: str,
    algo: str,
    method: str,
    time_limit_s: float,
) -> str: ...  # no algo_fallback; adds "leg_quality"

def compare_plan_algorithms(
    instance_json: str,
    mode: str,
    method: str,
    time_limit_s: float,
) -> str: ...

def compare_energy_paths(
    instance_json: str,
    start_r: int,
    start_c: int,
    b_start: int,
    goal_r: int,
    goal_c: int,
    prune_energy_map: bool,
    prune_dominance: bool,
    b_max: int | None = None,
) -> str: ...

# ui/state.py (kept name/signature; always returns (algo, False) for valid algo)
def resolve_energy_algo(algo: str) -> tuple[str, bool]: ...
```

## 4. Acceptance criteria

| Criterion (prompt §4–§5) | Evidence (test node id / command output) | Status |
|---|---|---|
| Part A: `plan_energy` accepts all 5 algorithms, rejects unknown, keeps timeout | `tests/test_planner_energy.py::test_plan_energy_validation_ucs_and_timeout` | ✅ |
| Part A: Triangle-inequality audit | Audited `warehouse/battery.py`, `warehouse/scheduling_energy.py`, and `warehouse/planner.py` (`diagnose_detail`): see details below | ✅ |
| Part B: `ui/leg_quality.py` pure stdlib + `warehouse`, exact §11.1 violation counts (BFS 15, DFS 19, Greedy 20, UCS 0) | `tests/test_architecture.py::test_web_bridge_and_build_only_import_allowed_modules`, `tests/test_leg_quality.py` (4 passed) | ✅ |
| Part C: Bridge removes fallback, adds `leg_quality`, `compare_plan_algorithms`, `compare_energy_paths`, worker allow-list | `tests/test_web_bridge.py::test_plan_energy_keeps_requested_algo`, `test_compare_plan_algorithms_on_energy_demo`, `test_compare_energy_paths_reproduces_1b_table`, `tests/test_web_static.py::test_worker_allow_list_only_names_bridge_functions` | ✅ |
| Part D & E: Web Tab 2 & Tab 1 alerts, `#energy-algo-matrix`, 5-algo comparison with grid preview, 1b "Chạy cả 5", top-bar amber badge | Implemented in `web/js/results.js`, `web/js/editor.js`, `web/css/style.css`, `web/content/algo_matrix.json`; `tests/test_web_static.py` all passed; `web/build.py` packed 23 files | ✅ |
| Part F: Streamlit Tab 2 removes fallback `st.info`, shows warning + differing round-trips + cached 5-algo expander | `tests/test_ui_smoke.py::test_tab2_battery_edits_energy_layer_and_c12_warning` | ✅ |
| Part G: Per-algorithm test suites for TV1, TV4 (BFS), TV5 (DFS) | `tests/test_leg_quality.py` (4), `tests/test_bfs.py` (6), `tests/test_dfs.py` (6) — all passed | ✅ |
| Part H: `qa.json` (rewritten `ms10-q1` + 8 `ms16-q*`), `glossary.json` (53 keys), `README.md` | `tests/test_web_static.py::test_glossary_has_all_required_keys_and_matches_all_data_explain_attrs`, `test_qa_json_schema_sources_and_members`, `grep` confirmed 0 old C12 fallback strings | ✅ |

### Triangle-inequality audit (§4.1)

- `warehouse/battery.py`: `activity_cost` sums individual directed `LegTable` entries (`(d,p)+(p,d)`, `(d,k)+(k,p)+(p,d)`, `(d,p)+(p,k)+(k,d)`, `(d,k)+(k,d)`) without assuming `direct` is shorter than `pre`/`post`. `transition`, `one_slot_upper_bound`, and `start_upper_bound` rely only on `E1, E2 >= 0`, `rho >= 1`, `B >= 0`, `L >= 0`.
- `warehouse/scheduling_energy.py`: `task_domains` and `build_energy_csp` evaluate each candidate mode independently from `activity_cost`; `battery_ok` / `_make_battery_check` replay each slot via `transition` and `one_slot_upper_bound`. No code assumes `T(u, k) + T(k, v) >= T(u, v)`.
- `warehouse/planner.py`: `plan_energy` replays solved assignments via `activity_cost` + `transition` and concatenates leg paths via `_build_energy_route`. `diagnose_detail` never calls `search_energy` or energy-map helpers; Steps 1–2 inspect `task_domains` across all active modes, Step 3 solves `build_base_csp` (`direct` legs only), Step 4 solves `build_energy_csp(..., drop_station=True)`, and Step 5 reports `chain_battery`. None of these steps crashes or assumes triangle inequality.

### Test count & per-member split

- **Before MS16:** `494 passed, 3 deselected in 33.93s`
- **After MS16:** `513 passed, 3 deselected in 35.39s` (+19 net new tests)
- **Split of new/rewritten tests by member:**
  - **TV1 (`ui/leg_quality.py`, `plan_energy`, Streamlit):** `tests/test_leg_quality.py` (4 tests), `tests/test_planner_energy.py::test_plan_energy_validation_ucs_and_timeout` (rewritten), `tests/test_ui_smoke.py::test_tab2_battery_edits_energy_layer_and_c12_warning` (rewritten), `tests/test_architecture.py` (updated allow-list).
  - **TV4 (BFS):** `tests/test_bfs.py` (6 tests: base search fewest-moves/demo/trace, base plan infeasible A/D, energy steps + relaxed L×B table + R9, seeds 0–19 validator, 1b energy search table, `leg_quality` on demo).
  - **TV5 (DFS + Web):** `tests/test_dfs.py` (6 tests: base search completeness/demo/trace, base plan infeasible A–D, energy steps + relaxed L×B table + R9, seeds 0–19 validator, 1b energy search table, `leg_quality` on demo), `tests/test_web_bridge.py` (+2 new tests + 1 rewritten), `tests/test_web_static.py` (+1 new schema test + glossary 53-key check).

### Where old C12 fallback text was removed

1. `warehouse/planner.py`: removed `_ENERGY_ALGOS = frozenset({"ucs", "astar"})` and its `ValueError` message; updated `plan_energy` docstring.
2. `web/bridge.py`: removed `_OPTIMAL_ALGOS`, `algo_fallback`, `effective_algo`, and fallback docstring text.
3. `web/js/results.js`: removed `#energy-fallback-banner` and its `"đã tự động dùng A*"` message.
4. `ui/state.py`: updated `resolve_energy_algo` (always returns `(algo, False)` for valid algorithms) and docstring.
5. `ui/tab_energy.py`: removed `if fell_back: st.info("...đã tự động dùng A*...")`.
6. `web/content/qa.json`: rewrote `ms10-q1` (removed fallback explanation).
7. `README.md`: replaced fallback description in Sidebar section and updated Web / Tab 2 descriptions.
8. `tests/test_planner_energy.py`, `tests/test_web_bridge.py`, `tests/test_ui_smoke.py`: rewrote old C12 fallback assertions.

### Timing & manual checks

- `compare_plan_algorithms` on `energy_default()` (`bt_mrv_fc`, `10.0s`): **7.83 ms** in CPython (`[('bfs', 'infeasible', 16), ('dfs', 'infeasible', 72), ('ucs', 'solved', 0), ('greedy', 'infeasible', 16), ('astar', 'solved', 0)]`).
- **Manual check 5 (Streamlit Tab 2 with BFS):** verified automatically via `streamlit.testing.v1.AppTest` in `tests/test_ui_smoke.py::test_tab2_battery_edits_energy_layer_and_c12_warning` (shows `st.warning` with BFS leg-quality text, no `"đã tự động dùng"` info, `plan.stats["algo"] == "bfs"`).
- **Manual checks 1–4 (Web browser at `http://localhost:8600`):** `web/bundle/py.zip` built cleanly (`23` files, `sha256=e71011e031df...`), static server verified on port 8600 and stopped; live Chrome DevTools automation could not connect because Chrome remote debugging was not active in this environment (`/home/Chariskq/.config/google-chrome/DevToolsActivePort` missing). Pyodide wall-clock timing for `compare_plan_algorithms` and visual browser checks 1–4 should be spot-checked by the human reviewer via `uv run python -m http.server 8600 --directory web`.

## 5. Definition of Done output

```text
$ uv run ruff format . && uv run ruff check . && uv run pytest
75 files left unchanged
All checks passed!
........................................................................ [ 14%]
........................................................................ [ 28%]
........................................................................ [ 42%]
........................................................................ [ 56%]
........................................................................ [ 70%]
........................................................................ [ 84%]
........................................................................ [ 98%]
.........                                                                [100%]
513 passed, 3 deselected in 35.39s

$ uv run python web/build.py
Đã đóng gói 23 tệp vào py.zip (sha256=e71011e031df..., Pyodide 314.0.8).
```

## 6. Deviations from spec / ARCHITECTURE / prompt

1. **`web/build.py` modified (extra file):** Added `"leg_quality.py"` to `_UI_PURE_FILES` so `web/bundle/py.zip` includes `ui/leg_quality.py` when `web/bridge.py` imports it inside Pyodide. Without this, Pyodide would raise `ModuleNotFoundError: No module named 'ui.leg_quality'` in the browser.
2. **`compare_plan_algorithms` extra keys (`timetables`, `outward_paths`):** Kept `routes[algo]` in the exact JSON shape of `plan(...)["routes"]`, and also returned `timetables` and `outward_paths` per algorithm so `renderWarehouseGrid` can draw both solved routes (with task colors/labels) and infeasible outward paths (such as DFS on the default demo in manual check 2) without calling `plan` again.
3. **`tests/test_bfs.py` item 2 (`plan_base` diagnosis code):** Prompt §4.7 item 2 mentioned `task_time_or_base` for `plan_base(demo, "bfs")`, whereas frozen `warehouse/planner.py::explain_base_infeasibility` (R11) returns `code="task_domain_empty"` (and `plan_energy` returns `code="task_time_or_base"`). `tests/test_bfs.py` and `tests/test_dfs.py` assert `"task_domain_empty"` for `plan_base` and `"task_time_or_base"` (step 1) for `plan_energy`.

## 7. Known issues / limitations

- Automated browser verification (manual checks 1–4 and Pyodide wall-clock timing of `compare_plan_algorithms`) could not run in this session because Chrome remote debugging (`DevToolsActivePort`) was not active. All bridge functions, static assets, glossary keys, Q&A schemas, `algo_matrix.json`, and `worker.js` allow-list are covered by automated pytest suites.

## 8. Questions for the architect

None.
