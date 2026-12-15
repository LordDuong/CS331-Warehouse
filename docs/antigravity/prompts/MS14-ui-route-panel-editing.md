# MS14 — Route panel, random warehouse, task editor, validation (module M8, part 3)

> New Antigravity conversation (Planning mode): `Execute @docs/antigravity/prompts/MS14-ui-route-panel-editing.md`

## 0. Read first

- `AGENTS.md` (R1, R5, R7, R10, R11 matter most here).
- `docs/ARCHITECTURE.md` §5.3 (`search`, goal test on pop, not-found rules), §5.6 (`with_*` edits),
  §5.8 (`generator`), §9 (UI), §11 (verified numbers).
- `docs/spec/ASSIGNMENT.md`:
  - Module 1 outputs: path, moves, cost, expanded nodes, runtime.
  - Figure 1 (`docs/spec/img/figure-1.png`), the mock-up with the "Route planner" and "Validation" panels.
  - "The manager must be able to change the map, tasks or robot availability and recalculate".
- `docs/spec/SPEC-base-pin.md` §6, §12.1 (BFS vs UCS/A*), §14.4 (counting conventions), §15 (UI).
- Existing code:
  - `app.py`, `ui/state.py`, `ui/draw.py`, `ui/tab_base.py`, `ui/tab_energy.py`, `tests/test_ui_smoke.py`;
  - `experiments/exp1_search.py`, read only: seed formula `_random_seed` / `_walled_seed`, and how it calls
    `search_case` / `walled_case`.

## 1. Preconditions

MS12 approved (tag `ms12`); `uv run pytest` is green. MS14 does not depend on MS13 (either order works).

## 2. Goal

Close the gaps between tab 1 and the brief, and make the demo more lively, **without touching
`warehouse/`** (Base is frozen, R11).

| Part | What | Status |
|---|---|---|
| A | Panel "Tìm đường — so sánh 5 thuật toán": the Module 1 output (path, moves, cost, expanded, time) for all five algorithms. It runs either on the current tab-1 warehouse or on a **random warehouse from the Exp 1 generator** (size 10/20/50, obstacle density, uniform/weighted cost, seed, optional walled goal). | required |
| B | Task editor on tab 1: add, edit and delete tasks, then recalculate. | required |
| C | "Kiểm tra lịch" (Validation) panel, as in Figure 1. | required |
| D | Small editing additions: slow-cell toggle on tab 1; JSON import/export and station move on tab 2. | required |
| E | Time slider showing where each robot is at minute *t* (tab 1). | optional: do it last, only if A–D are green |

## 3. Files you may create/modify

- **Create:**
  - `ui/route_panel.py`
  - `ui/task_editor.py`
  - `ui/validation.py`
  - `tests/test_route_panel.py`
  - `tests/test_ui_helpers.py`
  - Part E only: `ui/timeline.py`
- **Modify:**
  - `ui/tab_base.py`, `ui/tab_energy.py`
  - `ui/draw.py`: add functions and optional keyword arguments only; existing calls must keep working.
  - `ui/state.py`: additions only.
  - `tests/test_draw.py`, `tests/test_ui_smoke.py`
  - `README.md`: UI section and demo walkthrough.
  - `docs/milestones/MS14-handoff.md`

Nothing under `warehouse/`, `experiments/`, `results/`, `data/`. If you find a bug there, stop and
report it in the hand-off. No new dependencies (R12): use plain Streamlit 1.68 widgets
(`st.data_editor`, `st.selectbox`, `st.number_input`, `st.slider`). Do not use clickable-canvas or other
custom components.

## 4. Specification (UI text Vietnamese; identifiers English; `ui/draw.py` stays streamlit-free)

### 4.1 Part A — `ui/route_panel.py`

**Pure helpers** (no Streamlit calls; tested directly):

```python
@dataclass(frozen=True)
class RouteCase:
    grid: tuple[str, ...]
    terrain: Mapping[str, str]
    cost: Mapping[str, int]
    start: Cell
    goal: Cell
    label: str                 # Vietnamese description shown as the map title
    point_labels: Mapping[Cell, str]   # e.g. {depot: "0", pickup: "A"}; {start: "S", goal: "G"} for random cases

def instance_route_case(instance: Instance, start: Cell, goal: Cell) -> RouteCase
def random_route_case(size: int, density: float, weighted: bool, seed: int, *, walled: bool = False) -> RouteCase
def run_all_algorithms(case: RouteCase) -> dict[str, SearchResult]      # keys in order bfs, dfs, ucs, greedy, astar
def results_table(results: Mapping[str, SearchResult]) -> pd.DataFrame
```

**`random_route_case`** must call the existing generator. Do not write a new one:
- `walled=False`: `generator.search_case(seed, size, density, weighted)`.
- `walled=True`: `generator.walled_case(seed, size)`. That generator fixes density 0.2 and weighted
  cost itself, so `density` and `weighted` are ignored; the label says so.
- In both cases use `instance_io.DEFAULT_TERRAIN` / `DEFAULT_COST`, exactly as
  `experiments/exp1_search.py` does.

The result: the same `seed` (the `seed` column of `results/exp1_search_raw.csv`) with the same size,
density and cost type rebuilds exactly the Exp 1 case. Let `ValueError` from the generator propagate;
the UI shows it with `st.error`.

**`run_all_algorithms`** builds `Grid(case.grid, case.terrain, case.cost)` once and calls
`warehouse.search.search` for each algorithm. Start and goal are already tuples; keep them so (MS01
write-up §8). Do not cache: measured on 50 × 50, the generator takes ≈ 1.5 ms and all five searches
together ≈ 2 ms.

**`results_table`** has exactly these columns, one row per algorithm in the order BFS, DFS, UCS,
Greedy, A*:

| Column | Content |
|---|---|
| `Thuật toán` | `ui.state.ALGO_LABELS` |
| `Tìm thấy` | `Có` / `Không` |
| `Số bước` | `str(moves)` or `—` |
| `Chi phí (phút)` | `str(cost)` or `—` |
| `Tối ưu` | `✓` if found and cost equals UCS's cost; `✗ (+k phút)` if found but dearer; `—` if not found |
| `Node mở rộng` | `int` |
| `Thời gian (ms)` | `float`, rounded to 3 decimals |

Strings and numbers must not share a column (Arrow); this is the same "—" convention as
`_build_mode_table_df` in `ui/tab_energy.py`.

**Rendering:** `render_route_panel(instance: Instance) -> None`. Call it in `ui/tab_base.render` after
the map/Gantt columns and before the experiments expander, under the heading
`### Tìm đường — so sánh 5 thuật toán (Module 1)`. Fixed widget keys (tests use them):

| Key | Widget | Default / options |
|---|---|---|
| `route_source` | radio | `"current"` "Kho hiện tại (tab 1)" · `"random"` "Kho ngẫu nhiên (bộ sinh Exp 1)"; default current |
| `route_start`, `route_goal` | selectbox | `"depot"`, every task id, `"custom"`; labels `Depot (r, c)`, `Task A (r, c)`, `Ô tuỳ chọn`; default depot → first task |
| `route_start_row`, `route_start_col`, `route_goal_row`, `route_goal_col` | number_input | shown only for `"custom"`; bounded by the grid |
| `route_rand_size` | selectbox | 10, 20, 50; default 20 |
| `route_rand_density` | selectbox | 0.1, 0.2, 0.3; default 0.2 |
| `route_rand_weighted` | checkbox | "Chi phí không đều (15% ô chậm)"; default on |
| `route_rand_walled` | checkbox | "Đích bị vây kín (ca không tới được)"; default off; when on, disable `route_rand_density` and `route_rand_weighted` (`walled_case` ignores them) |
| `route_rand_seed` | number_input | int ≥ 0; default 0 |
| `route_rand_generate` | button | "Sinh kho ngẫu nhiên" |
| `route_rand_next` | button | "Seed kế tiếp": seed + 1, then generate (use an `on_click` callback: a widget's key cannot be set after the widget is drawn) |
| `route_show_algos` | multiselect | algorithms whose paths are drawn; default `["bfs", "astar"]` |

Behaviour:
- **Random source.** The case is built only when the user presses a button, and is stored in
  `st.session_state["route_random_case"]` together with the parameters used. The map therefore stays
  put while the user picks which paths to draw.
  - Before the first press, show a caption telling the user to press the button.
  - If the widgets differ from the stored parameters, show a caption: "Thông số đã đổi — bấm Sinh kho
    ngẫu nhiên để áp dụng".
  - Seed caption, in Vietnamese: entering the `seed`, size, density and cost type of a row of
    `results/exp1_search_raw.csv` rebuilds exactly that Exp 1 case. Example: 100100 = 10 × 10, uniform
    cost, density 0.1. With "đích bị vây kín", try 105000.
- **Current source.** Use the tab-1 instance (`instance.grid`, `terrain`, `cost`); point labels are the
  depot and task pickups. The case is rebuilt on every rerun (it is cheap), so edits made with the
  editor show up immediately. If the start or goal is a shelf, show `st.warning`. The searches already
  return "not found" with 0 expanded (ARCHITECTURE §5.3).
- **Under the table**, show a caption (Vietnamese):
  - moves = number of steps;
  - cost = Σ τ of the cells entered (normal 1, slow 5);
  - expanded = pops including the goal (§14.4);
  - time is measured around the algorithm only;
  - BFS/DFS ignore weights and Greedy follows only h, so they may be dearer; UCS and A* always have the
    same optimal cost.
  - Also say that this panel runs all five algorithms whatever the sidebar says.
- **Map:** `draw_search_case(case, paths)`, where `paths` maps `"<Algo>: <moves> bước / <cost> phút"` to
  the path, for the selected algorithms that found one.

**New `ui/draw.py` function:**

```python
def draw_search_case(case: RouteCase, paths: Mapping[str, Sequence[Cell]], *, title: str | None = None) -> Figure
```

`ui/draw.py` must not import `ui.route_panel` at runtime (it would pull in Streamlit). Either accept
the fields as plain arguments, or import `RouteCase` under `TYPE_CHECKING` only.

- Same terrain colours as `draw_map`. Draw the terrain with one `ax.imshow` of an RGB array, not one
  `Rectangle` per cell, so a 50 × 50 map renders quickly.
- Start: blue cell with label; goal: green cell with label.
- Paths in `ROUTE_COLORS` order, with a legend below the axes.
- **Large grids** (`max(rows, cols) > 20`):
  - no per-cell text;
  - ticks every 5 cells;
  - grid lines ≤ 0.3 pt or none;
  - no path markers;
  - figure no wider than ~8.5 in.
- Small grids look like `draw_map` (cost "5" on slow cells, a tick per cell).

### 4.2 Part B — task editor (`ui/task_editor.py` + tab 1)

**Pure helpers:**

```python
TASK_COLUMNS = ["Mã task", "Hàng", "Cột", "Robot được phép", "Slot sớm nhất", "Slot muộn nhất", "Làm sau"]
def tasks_to_rows(instance: Instance) -> list[dict[str, Any]]
def instance_with_task_rows(instance: Instance, rows: Sequence[Mapping[str, Any]]) -> Instance
```

- `tasks_to_rows` builds one row per task. "Robot được phép" and "Làm sau" are comma-separated text
  (`"R1, R2"`, `"A"`).
- `instance_with_task_rows` builds `data = instance_io.to_dict(instance)` and replaces `data["tasks"]`
  with the rows. Then it returns `instance_io.from_dict(data)`, so the loader validates everything:
  pickup on a normal cell, unique ids, known robots, valid window, known `after` ids.
- Parsing of each row:
  - Skip rows whose "Mã task" is blank.
  - Strip spaces.
  - An empty "Robot được phép" omits `eligible` (loader default: all robots).
  - Empty slot bounds omit `window` (default `[1, m]`). Exactly one bound given raises `ValueError`.
  - An empty "Làm sau" gives `after = []`.
  - A non-integer row/col/slot raises `ValueError` with a Vietnamese message naming the row.
- Why not `planner.with_task`: it cannot add or delete tasks, and the Base planner is frozen (R11).

**UI:** in the "Chỉnh dữ liệu" expander, after robot availability, add a section **Danh sách task**:
- `st.data_editor(..., num_rows="dynamic", hide_index=True)` with key
  `f"base_task_editor_{st.session_state['base_task_editor_version']}"`.
- Increment the version whenever the instance is replaced from outside the editor: demo step, reset,
  JSON upload, successful apply. Otherwise the editor keeps showing stale edits.
- Button `base_apply_tasks`, "Áp dụng thay đổi task":
  - On `InstanceError`/`ValueError`, show the message with `st.error` and keep the previous instance.
  - On success, replace the instance, clear the active demo step and the highlight, and rerun.
- Caption: "Ô lấy hàng phải là ô thường; để trống cột robot = mọi robot; để trống slot = cả ca".

### 4.3 Part C — validation panel (`ui/validation.py` + tab 1)

**Pure helpers:**

```python
@dataclass(frozen=True)
class Check:
    label: str
    ok: bool
    detail: str = ""        # offenders, e.g. "A: slot 3 ngoài cửa sổ [1, 1]"

def base_checks(instance: Instance, plan: Plan) -> list[Check]
```

- Return `[]` unless `plan.status == "solved"`.
- Otherwise return the six checks below, in this order, computed **only** from `plan.timetable` rows
  with `activity == "task"`, the instance and `plan.legs`. Do not call `scheduling`, `csp` or
  `plan_base`: the point is an independent check.

1. `Mọi task được giao đúng một lần`
2. `Không robot nào làm hai task trong một slot`
3. `Đúng cửa sổ slot và robot đủ điều kiện` (window and eligibility)
4. `Robot chỉ làm việc trong slot sẵn sàng`
5. `Thứ tự trước–sau được tôn trọng` (`slot(u) < slot(t)` for every `u ∈ t.after`)
6. `Đi-về vừa độ dài slot` (`legs[(depot, t)].time + legs[(t, depot)].time ≤ L_j`)

**UI:** in the right column under the timetable, add `#### Kiểm tra lịch`, then one line per check:
`✅ label`, or `❌ label — detail`. For a non-solved plan, show a caption saying there is no timetable to
check.

### 4.4 Part D — editing additions

**Tab 1:** button `base_toggle_slow`, "Đổi ô thường ↔ ô chậm", next to `base_toggle_cell`, using the
same row/col inputs.
- The terrain chars come from `_find_terrain_char` (normal ↔ slow).
- A shelf cell shows the error "Ô đang là kệ; đổi sang ô thường trước". Loader errors are shown and the
  instance is kept, as for the shelf toggle.
- Highlight the changed cell and bump the task-editor version.

**Tab 2** (`ui/tab_energy.py`), inside the "Thông số pin" expander or a new expander "Chỉnh trạm và
dữ liệu":
- **Station move.** One row per station: row/col inputs (`energy_station_row_<id>`,
  `energy_station_col_<id>`) and a button `energy_move_<id>`, "Dời trạm", calling
  `planner.with_station_cell`. Errors are shown (station on the depot, on a shelf…) and the instance is
  kept.
- **JSON import/export.**
  - `energy_download_json` and `energy_upload_json`, the same pattern as tab 1 (upload signature
    guard, UTF-8 check).
  - An uploaded instance without an `energy` block is rejected with an `st.error` explaining that tab 2
    needs the battery part, and the instance is kept.
  - After a successful upload, clear the active step and re-sync the battery widgets.

### 4.5 Part E (optional) — time slider (`ui/timeline.py` + tab 1)

```python
def robot_positions(instance: Instance, plan: Plan, minute: int) -> dict[str, Cell]
```

- `T_j = L_1 + … + L_{j-1}`. For slot j with `T_j ≤ minute < T_j + L_j`, a robot doing a task walks
  `plan.routes[(robot, j)].cells`. With `e = minute − T_j`, it is at the last cell whose cumulative
  entry time (Σ τ of the cells entered) is ≤ e.
- An idle robot, a robot that has returned, and any robot at `minute ≥ Σ L_j` is at the depot.
- Integer minutes only.
- **UI:** an expander "Vị trí robot theo thời gian" with slider `base_time_slider` (0 … Σ L_j), shown
  only when the plan is solved.
- **Drawing:** `draw_map(..., robot_positions=...)` gains this optional keyword and draws a labelled
  marker per robot using the `_ROBOT_STYLES` colours. Existing calls stay unchanged.

## 5. Required tests

Keep the fast suite under ~60 s. It is **55.6 s now** and the AppTest tests are the slow ones (2–11 s
each). So:
- put the numbers in pure-function tests;
- add **at most two** new AppTest test functions;
- use size 10 for any random case in AppTest.

Report the suite time and `--durations=10` in the hand-off. If it exceeds ~65 s, stop and ask. Do
not mark acceptance tests `slow`.

**`tests/test_route_panel.py`** (architect-verified numbers):

- Default demo, depot (3,4) → A (7,4), as (moves, cost, expanded):

  | BFS | DFS | UCS | Greedy | A* |
  |---|---|---|---|---|
  | 4, 12, 11 | 4, 12, 7 | 8, 8, 21 | 4, 12, 5 | 8, 8, 14 |

  `Tối ưu` is `✓` only for UCS and A*; BFS shows `✗ (+4 phút)`.
- Depot → D: BFS 8 moves / 16 min (expanded 30); UCS 8 / 8 (22); A* 8 / 8 (15).
- Random cases rebuild Exp 1 rows exactly (start, goal, then per algorithm moves/cost/expanded):

  | Arguments | Start → goal | BFS | DFS | UCS | Greedy | A* |
  |---|---|---|---|---|---|---|
  | `(10, 0.1, False, 100100)` | (3,2) → (3,7) | 5/5/44 | 55/55/65 | 5/5/44 | 5/5/6 | 5/5/6 |
  | `(20, 0.2, True, 201200)` | (10,0) → (9,18) | 23/27/287 | 139/199/261 | 23/27/291 | 25/33/33 | 23/27/119 |
  | `(50, 0.3, True, 501300)` | (19,2) → (2,14) | 35/63/527 | 65/101/130 | 39/51/475 | 35/63/43 | 39/51/167 |

- `random_route_case(10, 0.2, True, 105000, walled=True)`: all five not found, expanded 68 each,
  `Tối ưu` `—`.
- Same arguments twice give an equal `RouteCase` (R5).
- `draw_search_case` returns a `Figure` for the 10 × 10 and 50 × 50 cases. On 50 × 50 the axes hold
  no per-cell text (`len(ax.texts)` ≤ the number of point labels).

**`tests/test_ui_helpers.py`:**

- **Task editor** (from `base_default()`):
  - `instance_with_task_rows(inst, tasks_to_rows(inst))` round-trips: same `instance_io.dumps`.
  - Add `E` at (4,8), no window: `plan_base` solved; E in slot 3 (round trip 10).
  - Add `E` at (4,8) with window [1,1]: infeasible.
  - Add `E` at (7,0): infeasible, diagnosis tasks `("E",)` (round trip 24 > every slot).
  - Delete D: solved.
  - Errors (`InstanceError`): pickup on (1,1) (shelf); eligible `R9`; `after` `X`; duplicate id `A`.
  - `ValueError`: one slot bound only; non-integer row.
- **Validation:**
  - Demo default plan: six checks, all `ok`.
  - Tampered inputs each fail **exactly** the intended check (all others stay `ok`). The demo plan is
    R1: A (slot 1), B (slot 2); R2: D (slot 1), C (slot 2); slot 3 idle.
    - C's row turned idle (`dataclasses.replace(row, activity="idle", task_id=None)`) → check 1;
    - D's row given robot R1, so R1 has A and D in slot 1 → check 2;
    - old plan, instance `with_task(inst, "A", window=(2, 3))` → check 3;
    - old plan, instance `with_robot_availability(inst, "R1", [2, 3])` → check 4;
    - old plan, instance `with_task(inst, "D", after=["B"])` (D in slot 1, B in slot 2) → check 5;
    - old plan, instance `with_slot_length(inst, 1, 15)` (A's round trip is 16) → check 6.
  - Non-solved plan: `[]`.
- **Part E**, if done (demo default plan):
  - minute 0: both robots at (3,4);
  - minute 8: R1 at A (7,4), R2 at D (7,8);
  - minute 20: R2 at C (4,7);
  - minute 22: R1 at B (5,8), R2 at (4,5);
  - minute 44: both at the depot.

**`tests/test_ui_smoke.py`** (≤ 2 new functions; extend existing ones where it is cheaper):

1. **Route panel.**
   - Default: the route table exists (find it by its columns); the A* row has cost `8`, the BFS row
     `12`.
   - Set `route_source` = random, size 10, density 0.1, weighted off, seed 100100, then click
     `route_rand_generate`: BFS row `5` moves and expanded 44, DFS `55`.
   - Check `route_rand_walled` with seed 105000 and generate: five rows `Không`.
2. **Editing.**
   - Validation lines: six `✅`.
   - Set row/col (7,6), click `base_toggle_slow`: "Vô nghiệm" with A in the message (A's round trip
     becomes 24). Click again: "Khả thi".
   - Tab 2: `energy_station_row_K` = 2, `energy_station_col_K` = 4, click `energy_move_K`: no exception,
     still "Khả thi". Then row 3, col 4: an error mentioning depot, and the plan unchanged.

## 6. Out of scope

- `warehouse/`, `experiments/`, `results/`, `data/`.
- Validation panel on tab 2.
- Using the random warehouse for scheduling: the Exp 1 generator makes search cases, not full
  instances.
- Robot animation beyond the Part E slider.
- Click-to-edit canvases or new packages.

## 7. Definition of Done

```bash
uv run ruff format . && uv run ruff check . && uv run pytest
uv run streamlit run app.py     # manual: current + random (10/20/50, walled), task edits, validation, tab-2 station move/JSON; stop the server afterwards
```

## 8. Hand-off

Write `docs/milestones/MS14-handoff.md`, then stop. Include:
- the layout of the new sections and every widget key;
- what each button calls;
- whether Part E was done;
- the suite time with `--durations=10`;
- a screenshot description of the 50 × 50 random case.

The architect will review with screenshots.
