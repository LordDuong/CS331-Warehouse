# MS04 hand-off — Streamlit app, tab 1 "Base — đề bài" (module M8, part 1)

- Date: 2026-12-15
- Agent / model: Antigravity (Gemini)
- Prompt: `docs/antigravity/prompts/MS04-ui-tab-base.md`

## 1. Summary

Implemented the first part of Module M8: the wide-layout Streamlit entry point (`app.py`), shared sidebar and session/cache state helpers (`ui/state.py`), pure-matplotlib visualization helpers (`ui/draw.py`), the interactive Tab 1 `"Base — đề bài"` (`ui/tab_base.py`), the Tab 2 `"Base + pin"` placeholder (`ui/tab_energy.py`), and `.streamlit/config.toml`. Tab 1 loads the Base demo instance from `warehouse.demo.base_default()`, exposes all five `BASE_STEPS` buttons plus `"Khôi phục mặc định"` with expected-vs-actual comparison banners, lets users edit slot durations, robot availability, map obstacles, and JSON import/export via `warehouse.planner.with_*` and `warehouse.instance_io` (catching `InstanceError` cleanly without losing the previous instance), displays Vietnamese status badges, verbatim Markdown diagnosis messages, CSP/leg-table metrics, the warehouse route map, round-trip table, Robot × Slot timetable, and Gantt chart. Added unit tests in `tests/test_draw.py` and `AppTest` smoke/interaction tests in `tests/test_ui_smoke.py` (213 total tests passing) and updated the `"Chạy giao diện"` section in `README.md`.

## 2. Files

| File | Created / Modified | Purpose |
|---|---|---|
| `.streamlit/config.toml` | Created | Light theme, `runOnSave = false`, `gatherUsageStats = false` |
| `app.py` | Created | Streamlit entry (`st.set_page_config`, shared sidebar, tabs `"Base — đề bài"` and `"Base + pin"`) |
| `ui/__init__.py` | Created | UI package marker (Module M8) |
| `ui/state.py` | Created | `Context`, `sidebar()`, `get_instance`, `set_instance`, `reset_instance`, `cached_plan_base` |
| `ui/draw.py` | Created | Pure-matplotlib `draw_map`, `draw_gantt`, `task_color_map` (no `streamlit` import, no `plt.show`) |
| `ui/tab_base.py` | Created | Tab 1 `"Base — đề bài"` (`render(ctx)`): demo buttons, editor expander, status/diagnosis/metrics, map, tables, Gantt |
| `ui/tab_energy.py` | Created | Tab 2 placeholder (`st.info("Tab Base + pin sẽ có ở milestone MS10.")`) |
| `tests/test_draw.py` | Created | 5 `Agg`-backend matplotlib tests (solved/infeasible/timeout/stations, idle omission, PNG rendering) + AST check forbidding `streamlit` in `ui/draw.py` |
| `tests/test_ui_smoke.py` | Created | 4 `AppTest` suites covering load, tables, Tab 2 placeholder, `base-1`..`base-4b` + `base_reset`, sidebar warnings, and valid/invalid edits |
| `README.md` | Modified | Updated `"Chạy giao diện"` section only with `uv run streamlit run app.py` instructions |
| `docs/milestones/MS04-handoff.md` | Created | This hand-off note |

## 3. Public API added or changed

```python
# ui/state.py
ALGO_LABELS: dict[str, str]
METHOD_LABELS: dict[str, str]
NON_OPTIMAL_ALGOS: frozenset[str]

@dataclass(frozen=True)
class Context:
    algo: str
    method: str
    time_limit_s: float

def sidebar() -> Context: ...
def get_instance(key: str, default_factory: Callable[[], Instance]) -> Instance: ...
def set_instance(key: str, instance: Instance) -> None: ...
def reset_instance(key: str, default_factory: Callable[[], Instance]) -> Instance: ...
@st.cache_data(show_spinner=False)
def cached_plan_base(instance_json: str, algo: str, method: str, time_limit_s: float) -> Plan: ...

# ui/draw.py (pure matplotlib; no streamlit import)
def task_color_map(instance: Instance) -> dict[str, str]: ...
def draw_map(
    instance: Instance,
    routes: Mapping[str, Sequence[Cell]] | None = None,
    *,
    highlight: Iterable[Cell] = (),
    title: str | None = None,
) -> Figure: ...
def draw_gantt(instance: Instance, plan: Plan) -> Figure: ...

# ui/tab_base.py & ui/tab_energy.py
BASE_INSTANCE_KEY: str = "base_instance"
def render(ctx: Context) -> None: ...

# app.py
def main() -> None: ...
```

### Layout & Widget Keys

- **Page layout** (`layout="wide"`, light theme):
  - **Shared sidebar (`ui.state.sidebar`)**: search algorithm selectbox (with warning box directly underneath when `BFS`, `DFS`, or `Greedy` is active), CSP method selectbox, and CSP time-limit slider (1–60 s).
  - **Main area**: page title + two tabs (`"Base — đề bài"`, `"Base + pin"`).
  - **Tab 1 (`ui/tab_base.py`) top-to-bottom**:
    1. Subheader and two-sentence Vietnamese introduction.
    2. **Kịch bản demo**: 2 rows × 3 columns of full-width buttons (`BASE_STEPS` + `"Khôi phục mặc định"`), active button highlighted as `primary`; underneath, active step banner displaying title, `step.note`, and `"Kỳ vọng: …  •  Thực tế: …  ✓/✗"`.
    3. **Chỉnh dữ liệu** (`st.expander`, collapsed by default; auto-expands if an edit error is pending): slot length inputs in columns, robot availability multiselects in columns, `(row, col)` obstacle toggle with live current-cell caption, and side-by-side JSON download / upload controls.
    4. **Kết quả**: status alert (`st.success` green `"Khả thi"`, `st.error` red `"Vô nghiệm (đã chứng minh)"` + verbatim Markdown `plan.diagnosis.message`, or `st.warning` amber `"Hết thời gian — chưa kết luận"` + diagnosis), followed by 4 `st.metric` columns (`calls`, `backtracks`, `time_ms`, `legs_time_ms`).
    5. **Visualizations & tables** (2-column wide layout `[1.05, 1.25]`):
       - Left column: warehouse route map (`draw_map`, showing solved round trips or outward legs when infeasible, highlighting modified cells) + terrain legend caption.
       - Right column: round-trip table (`Task`, `Đi`, `Về`, `Đi-về`, `Slot khả thi`), Robot × Slot timetable (`Idle` for idle cells), and Gantt chart (`draw_gantt`).
  - **Tab 2 (`ui/tab_energy.py`)**: single `st.info` placeholder message.

- **Widget keys**:

| Key | Location | Widget | Purpose |
|---|---|---|---|
| `sidebar_algo` | `ui/state.py` | `st.selectbox` | Search algorithm (`bfs`, `dfs`, `ucs`, `greedy`, `astar`; default `astar`) |
| `sidebar_method` | `ui/state.py` | `st.selectbox` | CSP method (`bt`, `bt_mrv`, `bt_mrv_fc`; default `bt_mrv_fc`) |
| `sidebar_time_limit` | `ui/state.py` | `st.slider` | CSP time limit in seconds (1–60, default 10) |
| `base_step_base-1` | `ui/tab_base.py` | `st.button` | Demo step 1 (`Nạp kho mẫu, tính đường cho mọi task`) |
| `base_step_base-2` | `ui/tab_base.py` | `st.button` | Demo step 2 (`Xếp lịch khả thi, vẽ từng chuyến trong slot`) |
| `base_step_base-3` | `ui/tab_base.py` | `st.button` | Demo step 3 (`Đổi Slot 1 từ 16 xuống 15 phút`) |
| `base_step_base-4a` | `ui/tab_base.py` | `st.button` | Demo step 4a (`Khôi phục Slot 1; R1 nghỉ Slot 2`) |
| `base_step_base-4b` | `ui/tab_base.py` | `st.button` | Demo step 4b (`Khôi phục Slot 1; đặt kệ tại (6, 6)`) |
| `base_reset` | `ui/tab_base.py` | `st.button` | Reset Tab 1 to `base_default()` |
| `base_slot_{j}` | `ui/tab_base.py` | `st.number_input` | Duration (minutes) of 1-based slot `j` (`base_slot_1`, `base_slot_2`, `base_slot_3`, ...) |
| `base_avail_{robot_id}` | `ui/tab_base.py` | `st.multiselect` | Available 1-based slots for each robot (`base_avail_R1`, `base_avail_R2`, ...) |
| `base_cell_row` | `ui/tab_base.py` | `st.number_input` | Target cell row for obstacle toggle |
| `base_cell_col` | `ui/tab_base.py` | `st.number_input` | Target cell column for obstacle toggle |
| `base_toggle_cell` | `ui/tab_base.py` | `st.button` | Toggle `#` ↔ `.` at `(base_cell_row, base_cell_col)` |
| `base_download_json` | `ui/tab_base.py` | `st.download_button` | Download current Base instance as formatted JSON |
| `base_upload_json` | `ui/tab_base.py` | `st.file_uploader` | Upload a replacement instance JSON |

- **Session-state keys**: `"base_instance"`, `"base_active_step_id"`, `"base_highlight_cells"`, `"base_edit_error"`, `"base_last_upload_sig"`.

## 4. Acceptance criteria

| Criterion (prompt §4–§5) | Evidence (test node id / command output) | Status |
|---|---|---|
| `app.py` config, shared sidebar (BFS/DFS/UCS/Greedy/A*, 3 CSP methods, 1–60 s default 10), BFS/DFS/Greedy warning, 2 tabs | `tests/test_ui_smoke.py::test_app_loads_with_demo_solved_tables_and_tab2_placeholder`, `test_sidebar_warnings_and_manual_edits_preserve_validity` | ✅ |
| `ui/state.py`: `Context`, `sidebar()`, `get_instance`, `set_instance`, `reset_instance`, `"base_instance"`, `@st.cache_data` `cached_plan_base` keyed by `instance_io.dumps` | `ui/state.py`; exercised by all tests in `tests/test_ui_smoke.py` | ✅ |
| `ui/draw.py` pure matplotlib (no `streamlit` import, no `plt.show`), `draw_map` and `draw_gantt` return `Figure` for solved/infeasible/timeout/stationed instances, idle omitted, row 0 on top | `tests/test_draw.py` (5 passed: `test_ui_draw_does_not_import_streamlit`, `test_draw_map_demo_solved_and_renders_png`, `test_draw_map_infeasible_no_routes_and_with_stations`, `test_draw_gantt_demo_solved_draws_only_task_bars`, `test_draw_gantt_infeasible_and_timeout_without_crashing`) | ✅ |
| Tab 1 demo buttons (`base_step_*`, `base_reset`), active step note + `"Kỳ vọng: … • Thực tế: … ✓/✗"`, `base-3` → `"Vô nghiệm"` + `- Task A:` / `- Task D:` Markdown list, `base_reset` → `"Khả thi"` | `tests/test_ui_smoke.py::test_demo_steps_1_through_3_and_reset`, `test_demo_steps_4a_and_4b_behave_as_expected` | ✅ |
| Tab 1 editor (`Chỉnh dữ liệu`): slot lengths, robot availability, obstacle toggle, JSON download/upload, `InstanceError` via `st.error` keeping previous instance | `tests/test_ui_smoke.py::test_sidebar_warnings_and_manual_edits_preserve_validity` | ✅ |
| Tab 1 round-trip table (`Task`, `Đi`, `Về`, `Đi-về`, `Slot khả thi`), Robot × Slot timetable (`Idle`), Gantt chart, map routes (round trips or outward legs when infeasible) | `tests/test_ui_smoke.py::test_app_loads_with_demo_solved_tables_and_tab2_placeholder`, `test_demo_steps_4a_and_4b_behave_as_expected`, plus visual PNG inspection of `draw_map` / `draw_gantt` | ✅ |
| Tab 2 placeholder `st.info("Tab Base + pin sẽ có ở milestone MS10.")` | `tests/test_ui_smoke.py::test_app_loads_with_demo_solved_tables_and_tab2_placeholder` | ✅ |
| `.streamlit/config.toml` light theme, `runOnSave = false`, `gatherUsageStats = false`; `README.md` `"Chạy giao diện"` updated; no edits to `warehouse/` | `git status -s`, `git diff README.md`, `tests/test_architecture.py` (4 passed) | ✅ |
| Streamlit server startup (`uv run streamlit run app.py`) | Verified server boots cleanly on `http://localhost:8501` and stopped cleanly afterward | ✅ |

## 5. Definition of Done output

```text
$ uv run ruff format . && uv run ruff check . && uv run pytest
30 files left unchanged
All checks passed!
........................................................................ [ 33%]
........................................................................ [ 67%]
.....................................................................    [100%]
213 passed in 8.41s

$ uv run streamlit run app.py --server.headless true --server.port 8501
2026-12-15 04:46:51.502 Uvicorn server started on :::8501
  Local URL: http://localhost:8501
  Network URL: http://127.0.0.1:8501
(Stopped cleanly after startup check.)
```

## 6. Deviations from spec / ARCHITECTURE / prompt

None.

## 7. Known issues / limitations

- Live interactive browser click-through against `http://localhost:8501` via Chrome DevTools could not connect because Chrome remote debugging (`DevToolsActivePort`) was not enabled in this environment. Server startup was verified directly, all matplotlib figures (`draw_map` solved/infeasible/step-4b and `draw_gantt` solved/infeasible) were rendered and visually inspected, and every interactive flow (`base-1` through `base-4b`, `base_reset`, sidebar warnings, tables, and valid/invalid edits) was verified via `streamlit.testing.v1.AppTest`.

## 8. Questions for the architect

- None.
