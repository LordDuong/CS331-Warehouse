# MS14 hand-off — Route panel, random warehouse, task editor, validation & editing

- Date: 2026-12-16
- Agent / model: Antigravity (Gemini 4)
- Prompt: `docs/antigravity/prompts/MS14-ui-route-panel-editing.md`

## 1. Summary

Implemented all required parts (A–D) and optional Part E of MS14 entirely within the UI layer (`ui/`, `tests/`, `README.md`), keeping `warehouse/`, `experiments/`, `results/`, and `data/` completely untouched (R10, R11). Tab 1 now includes the Module 1 five-algorithm route comparison panel (supporting both the live Tab 1 warehouse and Exp 1 random/walled warehouses via `generator.search_case` / `walled_case`), a dynamic `st.data_editor` task editor with versioned keys, an independent 6-check schedule validation panel (`ui/validation.py`), a normal ↔ slow cell toggle, and a minute-by-minute robot position slider (`ui/timeline.py` + `draw_map(..., robot_positions=...)`). Tab 2 gains a dedicated `"Chỉnh trạm và dữ liệu"` expander for moving charging stations (`with_station_cell`) and importing/exporting JSON with `energy`-block validation. To keep the fast `pytest` suite well under the ~60 s budget (baseline was 54.73 s and initially jumped to 74.80 s with the extra matplotlib figure per rerun), matplotlib figures in the UI are rendered via bounded `@st.cache_data(max_entries=64)` base64 PNG data URIs (`st.image(..., width="stretch")`, matching `ui/experiments_view.py`) while keeping `run_all_algorithms` strictly uncached; this brought the full fast suite down to **30.83 s** (445 passed).

## 2. Files

| File | Created / Modified | Purpose |
|---|---|---|
| `ui/route_panel.py` | Created | `RouteCase`, `instance_route_case`, `random_route_case`, `run_all_algorithms`, `results_table`, and `render_route_panel` (Part A). |
| `ui/task_editor.py` | Created | `TASK_COLUMNS`, `tasks_to_rows`, `instance_with_task_rows` pure task-table parser/validator (Part B). |
| `ui/validation.py` | Created | `Check` and independent 6-check `base_checks(instance, plan)` (Part C). |
| `ui/timeline.py` | Created | `robot_positions(instance, plan, minute)` for integer-minute robot tracking (Part E). |
| `ui/draw.py` | Modified | Added `draw_search_case` (`imshow`-based, small/large grid styling) and optional `robot_positions` keyword on `draw_map`; stays Streamlit-free. |
| `ui/state.py` | Modified | Additions only: `ALGO_ORDER` and `figure_to_png_uri` PNG data-URI encoder. |
| `ui/tab_base.py` | Modified | Wired task editor + version bump, slow-cell toggle, validation panel, Part E time slider expander, route panel, and cached PNG map/Gantt wrappers. |
| `ui/tab_energy.py` | Modified | Added `"Chỉnh trạm và dữ liệu"` expander (station move + JSON import/export rejecting non-energy instances), path-query stale-key guards, and cached PNG wrappers. |
| `tests/test_route_panel.py` | Created | Architect-verified numbers for demo (depot → A, D), Exp 1 random cases (`100100`, `201200`, `501300`), walled (`105000`), determinism, and `draw_search_case` 10×10 / 50×50. |
| `tests/test_ui_helpers.py` | Created | Pure unit tests for task editor (round-trip, add/delete, `InstanceError`, `ValueError`), 6 validation checks + single-check tampering + AST independence check, and Part E timeline. |
| `tests/test_draw.py` | Modified | Added tests for `draw_search_case` (small & large styling) and `draw_map(..., robot_positions=...)`. |
| `tests/test_ui_smoke.py` | Modified | Updated line 138 (`at.dataframe[1]` → `_find_dataframe_by_columns`); added 2 AppTest functions covering route panel (current/random/walled), validation, slow toggle, and Tab 2 station move. |
| `README.md` | Modified | Documented new Tab 1 and Tab 2 UI panels/editors and updated repository structure listing. |
| `docs/milestones/MS14-handoff.md` | Created | This milestone hand-off report. |

## 3. Public API added or changed

```python
# ui/state.py (additions only)
ALGO_ORDER: tuple[str, ...] = ("bfs", "dfs", "ucs", "greedy", "astar")
def figure_to_png_uri(fig: Figure) -> str: ...

# ui/draw.py (additions & optional keyword only)
def draw_map(
    instance: Instance,
    routes: Mapping[str, Sequence[Cell]] | None = None,
    *,
    highlight: Iterable[Cell] = (),
    title: str | None = None,
    energy_layer: Sequence[Sequence[int | None]] | None = None,
    charge_points: Iterable[Cell] | None = None,
    robot_positions: Mapping[str, Cell] | None = None,
) -> Figure: ...

def draw_search_case(
    case: RouteCase,
    paths: Mapping[str, Sequence[Cell]],
    *,
    title: str | None = None,
) -> Figure: ...

# ui/route_panel.py
ROUTE_TABLE_COLUMNS: list[str]
@dataclass(frozen=True)
class RouteCase:
    grid: tuple[str, ...]
    terrain: Mapping[str, str]
    cost: Mapping[str, int]
    start: Cell
    goal: Cell
    label: str
    point_labels: Mapping[Cell, str]

def instance_route_case(instance: Instance, start: Cell, goal: Cell) -> RouteCase: ...
def random_route_case(
    size: int,
    density: float,
    weighted: bool,
    seed: int,
    *,
    walled: bool = False,
) -> RouteCase: ...
def run_all_algorithms(case: RouteCase) -> dict[str, SearchResult]: ...
def results_table(results: Mapping[str, SearchResult]) -> pd.DataFrame: ...
def render_route_panel(instance: Instance) -> None: ...

# ui/task_editor.py
TASK_COLUMNS: list[str]
def tasks_to_rows(instance: Instance) -> list[dict[str, Any]]: ...
def instance_with_task_rows(instance: Instance, rows: Sequence[Mapping[str, Any]]) -> Instance: ...

# ui/validation.py
@dataclass(frozen=True)
class Check:
    label: str
    ok: bool
    detail: str = ""

def base_checks(instance: Instance, plan: Plan) -> list[Check]: ...

# ui/timeline.py (Part E — implemented)
def robot_positions(instance: Instance, plan: Plan, minute: int) -> dict[str, Cell]: ...
```

### Layout, widget keys, and button actions

- **Tab 1 — Expander `Chỉnh dữ liệu` (`ui/tab_base.py`):**
  1. `Độ dài các slot (phút)` (`base_slot_<j>`)
  2. `Slot sẵn sàng của từng robot` (`base_avail_<id>`)
  3. **`Danh sách task`** (new): `st.data_editor` with versioned key `base_task_editor_<version>` (version bumped on demo step, reset, shelf toggle, slow toggle, slot/availability edit, JSON upload, and successful task apply); button `base_apply_tasks` (`"Áp dụng thay đổi task"`) → calls `instance_with_task_rows(instance, edited_tasks_df.to_dict("records"))`.
  4. **`Đổi vật cản và ô chậm trên bản đồ`**: `base_cell_row`, `base_cell_col`, `base_toggle_cell` (`"Đổi kệ ↔ ô thường"` → `_on_toggle_cell` → `planner.with_cell`), and new `base_toggle_slow` (`"Đổi ô thường ↔ ô chậm"` → `_on_toggle_slow` → rejects shelves with `"Ô đang là kệ; đổi sang ô thường trước."`, otherwise `planner.with_cell` toggling normal ↔ slow).
  5. `Nhập / xuất dữ liệu JSON` (`base_download_json`, `base_upload_json`).
- **Tab 1 — Left column (`ui/tab_base.py`):**
  - Expander **`Vị trí robot theo thời gian`** (Part E, shown only when `plan.status == "solved"`): slider `base_time_slider` (`0 … Σ L_j`) → computes `robot_positions(instance, plan, minute)` and passes positions into `draw_map(..., robot_positions=...)`.
- **Tab 1 — Right column (`ui/tab_base.py`):**
  - Under `Thời gian biểu (Robot × Slot)` and before `Biểu đồ Gantt`: heading **`#### Kiểm tra lịch`** rendering 6 lines from `base_checks(instance, plan)` (`✅ label` / `❌ label — detail`), or a caption when not solved.
- **Tab 1 — Below map/Gantt columns, before experiments expander (`ui/route_panel.py`):**
  - Heading **`### Tìm đường — so sánh 5 thuật toán (Module 1)`**.
  - Radio `route_source` (`"current"` / `"random"`).
  - Current mode: `route_start`, `route_goal`, conditional `route_start_row`, `route_start_col`, `route_goal_row`, `route_goal_col`.
  - Random mode: `route_rand_size`, `route_rand_seed`, `route_rand_walled`, `route_rand_density` (disabled when walled), `route_rand_weighted` (disabled when walled), `route_rand_generate` (`"Sinh kho ngẫu nhiên"` → `_generate_random_from_state(increment_seed=False)` → `random_route_case`), `route_rand_next` (`"Seed kế tiếp"` → `_generate_random_from_state(increment_seed=True)` → increments `route_rand_seed` and calls `random_route_case`).
  - Left column: multiselect `route_show_algos` (default `["bfs", "astar"]`) + map from `draw_search_case`.
  - Right column: 5-algorithm table from `results_table(run_all_algorithms(case))` + explanatory Vietnamese caption.
- **Tab 2 — New expander `Chỉnh trạm và dữ liệu` below `Thông số pin` (`ui/tab_energy.py`):**
  - Per-station row: `energy_station_row_<id>`, `energy_station_col_<id>`, button `energy_move_<id>` (`"Dời trạm"` → `_on_move_station` → `planner.with_station_cell`).
  - JSON section: `energy_download_json` (`instance_io.to_dict`) and `energy_upload_json` (UTF-8 + SHA-256 signature guard + `instance_io.loads` + rejects instances where `energy is None` or `not energy.enabled`).
- **Part E status:** **Done** (`ui/timeline.py`, `draw_map(..., robot_positions=...)`, Tab 1 expander + slider, unit and draw tests).

## 4. Acceptance criteria

| Criterion (prompt §4–§5) | Evidence (test node id / command output) | Status |
|---|---|---|
| Part A pure numbers (demo depot → A, D; Exp 1 `100100`, `201200`, `501300`; walled `105000`; determinism; `results_table`) | `tests/test_route_panel.py` (8 tests passed) | ✅ |
| `draw_search_case` (`imshow`, small/large rules, `len(ax.texts) <= len(point_labels)`, width ≤ 8.5 in, Streamlit-free) | `tests/test_route_panel.py::test_draw_search_case_10x10_and_50x50_large_grid_rules`, `tests/test_draw.py::test_draw_search_case_small_and_large_styling`, `tests/test_draw.py::test_ui_draw_does_not_import_streamlit` | ✅ |
| Part B task editor (round-trip, add/delete, `InstanceError` & `ValueError` cases, versioned `data_editor`) | `tests/test_ui_helpers.py` (13 task-editor test cases passed) | ✅ |
| Part C independent validation (6 checks, exact single-check tampering, non-solved `[]`, AST independence) | `tests/test_ui_helpers.py` (4 validation tests passed) | ✅ |
| Part D Tab 1 slow toggle + Tab 2 station move & JSON import/export | `tests/test_ui_smoke.py::test_validation_slow_toggle_and_tab2_station_move` + extra interactive checks (shelf error, custom shelf warning, stale-param notice, Seed kế tiếp) | ✅ |
| Part E time slider (`robot_positions` at 0, 8, 20, 22, 44; slow-cell cumulative timing; `draw_map` overlay) | `tests/test_ui_helpers.py::test_robot_positions_demo_default_verified_timestamps`, `test_robot_positions_slow_cell_timing_and_edge_cases`, `tests/test_draw.py::test_draw_map_with_robot_positions_overlapping_and_separate` | ✅ |
| AppTest smoke tests (≤ 2 new functions, size 10 for random, fast suite < ~60 s) | `tests/test_ui_smoke.py::test_route_panel_current_and_random_cases`, `test_validation_slow_toggle_and_tab2_station_move`; full suite **30.83 s** | ✅ |
| Architecture & layer isolation (`warehouse/`, `experiments/`, `results/`, `data/` untouched) | `tests/test_architecture.py` (6 passed) and `git status` verified | ✅ |

## 5. Definition of Done output

```text
$ uv run ruff format . && uv run ruff check . && uv run pytest --durations=10
64 files left unchanged
All checks passed!
........................................................................ [ 16%]
........................................................................ [ 32%]
........................................................................ [ 48%]
........................................................................ [ 64%]
........................................................................ [ 80%]
........................................................................ [ 97%]
.............                                                            [100%]
============================= slowest 10 durations =============================
3.97s call     tests/test_experiments.py::test_tab1_experiments_quick_button_smoke
3.49s call     tests/test_experiments.py::test_run_all_quick_writes_all_outputs_and_readme
2.58s call     tests/test_experiments.py::test_tab2_experiments_quick_button_smoke
2.22s call     tests/test_ui_smoke.py::test_tab2_energy_demo_steps_and_reset
2.15s call     tests/test_experiments.py::test_exp4p_quick_toggle_monotonicity_and_hardest_constraint_attrs
1.87s call     tests/test_ui_smoke.py::test_sidebar_warnings_and_manual_edits_preserve_validity
1.14s call     tests/test_experiments.py::test_cli_quick_writes_csv_and_png_into_results_quick
1.01s call     tests/test_ui_smoke.py::test_validation_slow_toggle_and_tab2_station_move
0.90s call     tests/test_experiments.py::test_exp4p_quick_schema_determinism_toggles_and_plots
0.72s call     tests/test_ui_smoke.py::test_demo_steps_4a_and_4b_behave_as_expected
445 passed, 3 deselected in 30.83s
```

### Visual description of the 50 × 50 random case (`seed=501300`, density `0.3`, weighted `True`)

- **Title:** `Kho ngẫu nhiên 50×50 (seed=501300, mật độ=0.3, chi phí không đều (15% ô chậm))` in bold slate at the top.
- **Grid:** Crisp 50 × 50 square raster rendered with a single `ax.imshow` call — slate gray obstacles (`#475569`), warm amber slow cells (`#F6C873`), and white normal cells separated by ultra-thin `0.25 pt` light-gray grid lines. No per-cell `"5"` text is drawn (`len(ax.texts) == 2`).
- **Axes & ticks:** Row 0 at the top, ticks spaced every 5 cells (`0, 5, 10, ..., 45`) on both `Cột (col)` and `Hàng (row)`; figure width `8.4 in` (≤ 8.5 in).
- **Start / Goal markers:** Crisp blue-bordered white badge **`S`** at `(19, 2)` and green-bordered white badge **`G`** at `(2, 14)`.
- **Paths & legend:** Two smooth, marker-free paths (`linewidth=1.8`) with slight offset where overlapping: blue **BFS** (`35 bước / 63 phút`) cutting across several amber slow cells in the upper-left corridor, and orange **A*** (`39 bước / 51 phút`) visibly detouring around those slow cells (left along col 4 and right around cols 14–15) to save 12 minutes. Both appear in a clean rounded legend box centered below the x-axis.

## 6. Deviations from spec / ARCHITECTURE / prompt

- **PNG data-URI caching for UI charts:** Initially, adding `st.pyplot(draw_search_case(...))` on every rerun pushed the full `pytest` suite from 54.73 s to 74.80 s (exceeding the ~65 s threshold in §5) because each `st.pyplot` call re-encoded matplotlib PNGs through PIL on every rerun of both tabs (~244 ms/chart). Following the pattern already used in `ui/experiments_view.py`, `ui/state.py` adds `figure_to_png_uri` and the UI views render figures via bounded `@st.cache_data(show_spinner=False, max_entries=64)` PNG data URIs passed to `st.image(..., width="stretch")`. `run_all_algorithms` itself remains **completely uncached** (as required by §4.1), so timing and results are freshly computed on every run while keeping the full suite at **30.83 s** and making live UI interactions noticeably snappier.
- **Index-independent lookup in `tests/test_ui_smoke.py`:** Line 138 (`test_demo_steps_4a_and_4b_behave_as_expected`) previously indexed `at.dataframe[1]`, which shifted because Streamlit 1.68 registers `st.data_editor` in `AppTest.dataframe`. Updated that single lookup to use the existing `_find_dataframe_by_columns` helper while preserving the exact assertion.

## 7. Known issues / limitations

- Live headless Chrome browser automation was unavailable on this host because Chrome was not running with remote debugging enabled (`DevToolsActivePort` absent). `uv run streamlit run app.py` was started and confirmed listening cleanly on port 8501 (then stopped afterwards), all interactive widget flows were verified via `AppTest`, and rendered PNG figures (`50×50` random case, demo depot → A, and Part E minute-8 map) were exported and visually inspected directly.

## 8. Questions for the architect

- None. Please review the rendered layouts and confirm whether keeping PNG data-URI caching on the matplotlib charts in `tab_base.py`, `tab_energy.py`, and `route_panel.py` looks good when taking final screenshots in Chrome.

## Fix round 1

Addressed both defects from `docs/antigravity/fixes/MS14-fix-1.md`:

| # | File | Change |
|---|---|---|
| 1 | `ui/route_panel.py` | Moved `#### Bảng so sánh 5 thuật toán`, `st.dataframe(df, hide_index=True, width="stretch")`, and its explanatory caption **outside** `st.columns` to full content width directly beneath the source/start/goal (or random-generator) controls. Placed `route_show_algos` and the rendered search map below inside `map_col, _spacer = st.columns([1.4, 1], gap="large")`. All widget keys and table columns remain unchanged. |
| 2 | `tests/test_ui_smoke.py` | Strengthened `test_validation_slow_toggle_and_tab2_station_move` without adding any new `AppTest` function: after moving `K` to `(2, 4)`, asserts `at.session_state["energy_instance"].point_cell("K") == (2, 4)` and `any("Khả thi" in msg.value for msg in at.tabs[1].success)`; after attempting to move `K` to `(3, 4)`, asserts `"depot"` in `at.tabs[1].error`, `K` remains at `(2, 4)`, and `at.tabs[1].success` still shows `"Khả thi"`. |

### Updated Route Panel Layout (1440 × 900)

```text
### Tìm đường — so sánh 5 thuật toán (Module 1)
[ radio: route_source (Kho hiện tại / Kho ngẫu nhiên) ]
[ source controls: start/goal selectboxes OR random size/seed/walled/density/weighted/buttons ]

#### Bảng so sánh 5 thuật toán
+------------+----------+---------+----------------+--------+--------------+----------------+
| Thuật toán | Tìm thấy | Số bước | Chi phí (phút) | Tối ưu | Node mở rộng | Thời gian (ms) |  <-- full width (~1,040 px at 1440 px viewport)
+------------+----------+---------+----------------+--------+--------------+----------------+
[ Vietnamese caption explaining moves, cost, expanded, time_ms, optimality, sidebar independence ]

+-------------------------------------------+  +------------------------------+
| [ multiselect: route_show_algos ]         |  | (empty right spacer column   |
| [ map image: draw_search_case (~58% w) ]  |  |  keeps 10×10 / 50×50 maps    |
|                                           |  |  at clean aspect & ~600 px)  |
+-------------------------------------------+  +------------------------------+
```

- All 7 columns fit comfortably across the full wide-mode container without horizontal scrolling at 1440 × 900, while `st.columns([1.4, 1])` keeps the map below at a balanced ~58% width (~600 px) so neither 10 × 10 nor 50 × 50 maps are blown up to full page width.

### Definition of Done output (Fix round 1)

```text
$ uv run ruff format . && uv run ruff check . && uv run pytest --durations=10
64 files left unchanged
All checks passed!
........................................................................ [ 16%]
........................................................................ [ 32%]
........................................................................ [ 48%]
........................................................................ [ 64%]
........................................................................ [ 80%]
........................................................................ [ 97%]
.............                                                            [100%]
============================= slowest 10 durations =============================
3.95s call     tests/test_experiments.py::test_tab1_experiments_quick_button_smoke
3.47s call     tests/test_experiments.py::test_run_all_quick_writes_all_outputs_and_readme
2.55s call     tests/test_experiments.py::test_tab2_experiments_quick_button_smoke
2.14s call     tests/test_ui_smoke.py::test_tab2_energy_demo_steps_and_reset
2.11s call     tests/test_experiments.py::test_exp4p_quick_toggle_monotonicity_and_hardest_constraint_attrs
1.85s call     tests/test_ui_smoke.py::test_sidebar_warnings_and_manual_edits_preserve_validity
1.17s call     tests/test_experiments.py::test_cli_quick_writes_csv_and_png_into_results_quick
1.00s call     tests/test_ui_smoke.py::test_validation_slow_toggle_and_tab2_station_move
0.90s call     tests/test_experiments.py::test_exp4p_quick_schema_determinism_toggles_and_plots
0.75s call     tests/test_ui_smoke.py::test_demo_steps_4a_and_4b_behave_as_expected
445 passed, 3 deselected in 30.64s
```
