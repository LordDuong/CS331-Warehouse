# MS10 hand-off — Tab 2 "Base + pin" (module M8, part 2)

- Date: 2026-12-15
- Agent / model: Antigravity (Gemini)
- Prompt: `docs/antigravity/prompts/MS10-ui-tab-energy.md`

## 1. Summary

Replaced the Tab 2 placeholder in `ui/tab_energy.py` with the full **"Base + pin"** Streamlit interface (module M8, part 2), keeping `warehouse/` untouched and `ui/draw.py` strictly `streamlit`-free. Added `"energy_instance"` session management, C12 optimal-algorithm resolution (`resolve_energy_algo`), and `@st.cache_data` wrappers `cached_plan_energy` and `cached_energy_search` (with defensive `(row, col)` tuple coercion) in `ui/state.py`. Extended `ui/draw.py` with backward-compatible `energy_layer` and `charge_points` options on `draw_map`, segmented travel/charge rendering on `draw_gantt(..., segments=...)`, per-robot battery trajectories in `draw_battery`, and independent energy-search path visualization in `draw_energy_path`, maintaining consistent task colours across all charts. Built the full Tab 2 experience (7-situation `ENERGY_STEPS` demo + reset with expected-vs-actual comparison including diagnosis step, tasks, and `no_stations`; `"Thông số pin"` expander with `InstanceError`-safe pure edits; status badge, 5-step diagnosis, stats, 10-column timetable, segmented Gantt, battery chart; map with `"Lớp energy map"` toggle; leg matrix and `mode_table` showing `None` as `"—"`; independent `"Tìm đường có pin"` query form; MS11 experiments placeholder), added drawing and `AppTest` smoke/interaction tests, and updated the UI section of `README.md`.

## 2. Files

| File | Created / Modified | Purpose |
|---|---|---|
| `ui/state.py` | Modified | Added `ENERGY_INSTANCE_KEY`, `OPTIMAL_ALGOS`, `resolve_energy_algo`, `cached_plan_energy`, `cached_energy_search` (with tuple coercion) |
| `ui/draw.py` | Modified | Extended `draw_map` (`energy_layer`, `charge_points`, active/inactive stations) and `draw_gantt(..., segments=...)`; added `OUTCOME_LABELS_VI`, `draw_battery`, `draw_energy_path` |
| `ui/tab_energy.py` | Modified | Replaced MS04 placeholder with full Tab 2 `"Base + pin"` (`render(ctx)`) |
| `tests/test_draw.py` | Modified | Added 4 test suites covering `draw_map(..., energy_layer=..., charge_points=...)`, `draw_gantt(..., segments=...)`, `draw_battery`, and `draw_energy_path` on solved (Step 2, Step 5, `v1_regression`) and infeasible/not-found cases |
| `tests/test_ui_smoke.py` | Modified | Renamed and updated load test to locate Tab 1 tables by columns instead of total dataframe count; added 3 Tab 2 `AppTest` suites covering all 7 `ENERGY_STEPS` + reset, `energy_path_form`, battery edits (valid & invalid), energy-map toggle, and C12 fallback |
| `README.md` | Modified | Updated `"Chạy giao diện"` section to describe Tab 2 `"Base + pin"` |
| `docs/milestones/MS10-handoff.md` | Created | This hand-off note |

## 3. Public API added or changed

```python
# ui/state.py
OPTIMAL_ALGOS: frozenset[str] = frozenset({"ucs", "astar"})
ENERGY_INSTANCE_KEY: str = "energy_instance"

def resolve_energy_algo(algo: str) -> tuple[str, bool]: ...

@st.cache_data(show_spinner=False)
def cached_plan_energy(
    instance_json: str,
    algo: str,
    method: str,
    time_limit_s: float,
) -> Plan: ...

@st.cache_data(show_spinner=False)
def cached_energy_search(
    instance_json: str,
    start: Cell,
    b_start: int,
    goal: Cell,
    algo: str,
    prune_energy_map: bool,
    prune_dominance: bool,
    b_max: int | None,
) -> EnergySearchResult: ...

# ui/draw.py (pure matplotlib; no streamlit import)
OUTCOME_LABELS_VI: dict[str, str]

def draw_map(
    instance: Instance,
    routes: Mapping[str, Sequence[Cell]] | None = None,
    *,
    highlight: Iterable[Cell] = (),
    title: str | None = None,
    energy_layer: Sequence[Sequence[int | None]] | None = None,
    charge_points: Iterable[Cell] | None = None,
) -> Figure: ...

def draw_gantt(
    instance: Instance,
    plan: Plan,
    segments: Mapping[tuple[str, int], Sequence[Mapping[str, Any]]] | None = None,
) -> Figure: ...

def draw_battery(instance: Instance, plan: Plan, legs: LegTable) -> Figure: ...
def draw_energy_path(instance: Instance, result: EnergySearchResult) -> Figure: ...

# ui/tab_energy.py
def render(ctx: Context) -> None: ...
```

### Tab 2 Layout

Top-to-bottom inside `"Base + pin"` (`ui/tab_energy.py`):
1. **Header & model explanation**: subheader + short Vietnamese summary of battery carry-over across slots, external stations (1 robot/station/slot), and charging consuming slot time; followed by a C12 `st.info` fallback notice whenever `ctx.algo ∉ {"ucs", "astar"}`.
2. **Kịch bản demo**: 2 rows × 4 columns of full-width buttons (`energy-1` … `energy-6b` + `"Khôi phục mặc định"`), active step styled as `primary`; underneath, comparison banner (`st.info` on `✓`, `st.warning` on `✗`) showing step title, `step.note`, and expected vs actual status, diagnosis step, tasks, and `no_stations`.
3. **Thông số pin** (`st.expander`, collapsed by default; auto-expands on validation error): `B_max` (all robots, also sets `b0`), `ρ`, `μ` in 3 columns; per-robot `b0` inputs; active checkboxes for every station + `refill` checkbox. Invalid edits show `st.error` and revert widget values while preserving the previous valid instance.
4. **Kết quả lịch**: status badge (`st.success` / `st.error` with 5-step diagnosis step number, message, tasks, and `no_stations` note / `st.warning` timeout); 4 `st.metric` cards (`calls`, `backtracks`, `time_ms`, `legs_time_ms`) + CSP variable-count caption (`n_variables`, `n_x_vars`, `n_y_vars`, effective leg algo); 10-column detailed timetable (`Slot`, `Robot`, `Hoạt động`, `Task`, `Chế độ`, `Trạm`, `Bắt đầu (phút)`, `Kết thúc (phút)`, `Sạc (phút)`, `Pin (đầu → cuối)`).
5. **Bản đồ & biểu đồ** (2-column wide layout `[1.05, 1.25]`):
   - Left column: `"Lớp energy map"` toggle + warehouse map (`draw_map` with task-ordered routes, active/inactive stations, `⚡` charge markers, and optional heat-coloured `energy_layer`) + caption.
   - Right column: segmented Gantt chart (`draw_gantt(..., segments=...)` with solid travel & hatched charging bars) stacked directly above the per-robot battery chart (`draw_battery`) sharing the aligned time axis `0..ΣL`.
6. **Bảng chặng** (2-column layout `[1.0, 1.15]`):
   - Left: leg matrix (`Từ \ Đến` across depot, tasks, and all stations, formatted `<time>′ / <energy>p` or `"—"`).
   - Right: `mode_table` (`Task`, `Chế độ`, `Trạm`, `τ (phút)`, `E1 (pin)`, `E2 (pin)`, `Slot vừa τ`, showing all `None` and empty lists as `"—"`).
7. **Tìm đường có pin (truy vấn độc lập M2)**: `st.form(key="energy_path_form")` with start/goal point selectors (depot, tasks, stations, or custom `(row, col)`), robot selector (for `B_max`), `b_start` (default 5), all 5 search algorithms (default `A*`), two pruning checkboxes (default `True`), collapsible custom `(row, col)` inputs, and submit button; renders Vietnamese outcome banner, 6 metrics, and `draw_energy_path` figure, with an explicit note of independence from the scheduler (spec §7, §9).
8. **Thí nghiệm (Exp 1+ … 4+)**: placeholder expander showing `st.info("Có ở MS11.")`.

### Widget Keys & Calls

| Key | Widget | Callback / Underlying Call |
|---|---|---|
| `energy_step_energy-1` … `energy_step_energy-6b` | `st.button` | `_on_select_demo_step(step)` → `step.apply(demo.energy_default())` → `set_instance("energy_instance", ...)` → `cached_plan_energy(...)` |
| `energy_reset` | `st.button` | `_on_reset_demo()` → `reset_instance("energy_instance", demo.energy_default)` → `cached_plan_energy(...)` |
| `energy_b_max_all` | `st.number_input` | `_on_change_b_max_all()` → `planner.with_battery(instance, B_max=val)` (sets `b0` too; catches `InstanceError`) |
| `energy_b0_{robot_id}` | `st.number_input` | `_on_change_b0(robot_id)` → `planner.with_battery(instance, b0=val, robot_id=robot_id)` (catches `InstanceError`) |
| `energy_rho` | `st.number_input` | `_on_change_rho()` → `planner.with_charge_params(instance, rho=val)` (catches `InstanceError`) |
| `energy_mu` | `st.number_input` | `_on_change_mu()` → `planner.with_charge_params(instance, mu=val)` (catches `InstanceError`) |
| `energy_station_{station_id}` | `st.checkbox` | `_on_toggle_station(station_id)` → `planner.with_station_active(instance, station_id, active)` |
| `energy_refill` | `st.checkbox` | `_on_toggle_refill()` → `planner.with_refill(instance, refill)` |
| `energy_show_energy_layer` | `st.checkbox` | Computes `energy.energy_map_matrix(Grid.from_instance(instance), active_station_cells)` and passes `energy_layer=` to `draw.draw_map` |
| `energy_path_form` | `st.form` | Form submit button `"Tìm đường có pin"` coerces start/goal to `tuple[int, int]` and runs `state.cached_energy_search(...)` → `search_energy.energy_search(...)` + `draw.draw_energy_path(...)` |
| `energy_path_start_select`, `energy_path_goal_select`, `energy_path_start_row`, `energy_path_start_col`, `energy_path_goal_row`, `energy_path_goal_col`, `energy_path_robot`, `energy_path_b_start`, `energy_path_algo`, `energy_path_prune_map`, `energy_path_prune_dom` | Form inputs | Parameters for `energy_path_form` (defaults: `depot` → `A`, `R1`, `b_start=5`, `astar`, both pruning checks `True`) |

**Session-state keys**: `"energy_instance"`, `"energy_active_step_id"`, `"energy_edit_error"`, `"energy_path_query"`.

## 4. Acceptance criteria

| Criterion (prompt §4–§5) | Evidence (test node id / command output) | Status |
|---|---|---|
| `ui/state.py`: `"energy_instance"`, `cached_plan_energy`, `cached_energy_search` (tuple coercion), C12 fallback notice when sidebar algo ∉ `{ucs, astar}` | `ui/state.py`, `tests/test_ui_smoke.py::test_tab2_battery_edits_energy_layer_and_c12_fallback`, `test_tab2_energy_path_form_defaults_and_no_station` | ✅ |
| `ui/draw.py` stays `streamlit`-free; `draw_map(..., energy_layer=..., charge_points=...)`, active/inactive stations | `tests/test_draw.py::test_ui_draw_does_not_import_streamlit`, `test_draw_map_energy_layer_and_charge_points_step2_and_infeasible` + visual inspection of `step2_map_energy.png` | ✅ |
| `draw_gantt(..., segments=...)` with solid travel, hatched charge, `"<task> (<mode>)"` / `"Sạc <k>"`; `draw_battery` with intermediate station/charge vertices, `μ` dashed, `B_max` dotted, slot boundaries; `draw_energy_path` with `⚡` and outcome/minutes/charge title | `tests/test_draw.py::test_draw_gantt_with_segments_step2_pre_post_and_infeasible`, `test_draw_battery_step2_refill_pre_post_and_infeasible`, `test_draw_energy_path_all_four_outcomes` + visual inspection of 7 rendered PNGs | ✅ |
| Consistent task colour ordering across map (`routes` built in `instance.tasks` order), Gantt, and battery chart | `ui/tab_energy.py::_build_map_routes_and_charges`, `ui/draw.py::task_color_map` + visual inspection of `step2_map_energy.png`, `step2_gantt.png`, `step2_battery.png` | ✅ |
| Tab 2 `ENERGY_STEPS` buttons (`energy_step_*`), `energy_reset`, expected-vs-actual (`✓/✗`) incl. step, tasks, `no_stations`; `energy-3` shows `"Vô nghiệm"` + A & D; `energy-6b` shows `"Khả thi"` | `tests/test_ui_smoke.py::test_tab2_energy_demo_steps_and_reset` | ✅ |
| `"Thông số pin"` expander (`B_max` setting `b0`, per-robot `b0`, `ρ`, `μ`, station checkboxes, `refill`), invalid edit ⇒ `st.error` keeping previous instance | `tests/test_ui_smoke.py::test_tab2_battery_edits_energy_layer_and_c12_fallback` | ✅ |
| Schedule results (badge, diagnosis, stats, 10-col timetable, Gantt, battery), map with `"Lớp energy map"`, leg matrix & `mode_table` (`None` → `"—"`), MS11 placeholder | `tests/test_ui_smoke.py::test_app_loads_with_both_tabs_solved_and_tables`, `test_tab2_battery_edits_energy_layer_and_c12_fallback` | ✅ |
| `energy_path_form` defaults (`depot → A`, battery 5, A*, K active) show `"Tới được nhờ sạc"` and `19` (and `"Có đường nhưng không đủ pin"` with K off); independence note | `tests/test_ui_smoke.py::test_tab2_energy_path_form_defaults_and_no_station` | ✅ |
| Updated MS04 load test renamed and finds Tab 1 tables by columns instead of total dataframe count; all MS04 checks retained | `tests/test_ui_smoke.py::test_app_loads_with_both_tabs_solved_and_tables` + all 3 remaining MS04 smoke tests passing | ✅ |
| `README.md` UI section updated; no changes to `warehouse/`; Streamlit server starts and stops cleanly | `git status -s`, `tests/test_architecture.py` (6 passed), `uv run streamlit run app.py` boot check | ✅ |

## 5. Definition of Done output

```text
$ uv run ruff format . && uv run ruff check . && uv run pytest
52 files left unchanged
All checks passed!
........................................................................ [ 18%]
........................................................................ [ 36%]
........................................................................ [ 54%]
........................................................................ [ 72%]
........................................................................ [ 90%]
........................................                                 [100%]
400 passed, 3 deselected in 56.15s

$ uv run pytest -v tests/test_architecture.py tests/test_draw.py tests/test_ui_smoke.py
tests/test_architecture.py ......                                        [ 27%]
tests/test_draw.py .........                                             [ 68%]
tests/test_ui_smoke.py .......                                           [100%]
22 passed in 50.69s

$ uv run streamlit run app.py --server.headless true --server.port 8501
2026-12-15 19:31:22.755 Uvicorn server started on :::8501
  Local URL: http://localhost:8501
  Network URL: http://127.0.0.1:8501
(Stopped cleanly after startup check.)
```

## 6. Deviations from spec / ARCHITECTURE / prompt

None.

## 7. Known issues / limitations

- As noted in MS04, interactive Chrome DevTools browser click-through was not used in this headless environment; server startup (`uv run streamlit run app.py`) was verified directly and stopped cleanly, all 7 situations plus form submission, valid/invalid edits, energy-map toggle, and C12 fallback were verified end-to-end via `streamlit.testing.v1.AppTest`, and 7 rendered PNG charts (Step 2 map+energy layer, Step 2 Gantt & battery, Step 5 refill battery, Step 6b Gantt & battery, default `draw_energy_path`) were visually inspected to confirm layout and legibility.

## 8. Questions for the architect

None.
