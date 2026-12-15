# MS10 — Tab 2 "Base + pin" (module M8, part 2)

> New Antigravity conversation (Planning mode): `Execute @docs/antigravity/prompts/MS10-ui-tab-energy.md`

## 0. Read first

- `AGENTS.md`.
- `docs/ARCHITECTURE.md` §5.6 (`plan_energy`, `mode_table`, `activity_segments`, battery edits), §5.7
  (`ENERGY_STEPS`), §5.9 (`energy_map_matrix`), §5.10 (`transition`), §5.11 (`energy_search`), §9 (UI).
- `docs/spec/SPEC-base-pin.md` §12.2 (scenario table and explanations), §15 (Tab 2).
- Existing UI code: `app.py`, `ui/state.py`, `ui/draw.py`, `ui/tab_base.py`.

## 1. Preconditions

MS09 approved (tag `ms09`); `uv run pytest` is green.

## 2. Goal

Replace the tab-2 placeholder with the full "Base + pin" experience: battery/station controls, the
six-step (seven-situation) demo, map with stations and an energy-map layer, leg and mode tables, the
"Tìm đường có pin" query box, a Gantt chart with charging segments and a battery chart per robot.

## 3. Files you may create/modify

`ui/tab_energy.py`, `ui/draw.py` (add functions; keep existing signatures), `ui/state.py` (add energy
helpers), `tests/test_draw.py`, `tests/test_ui_smoke.py`, `README.md` (UI section), `docs/milestones/MS10-handoff.md`.

## 4. Specification (UI text in Vietnamese; `ui/draw.py` stays streamlit-free)

### 4.1 `ui/state.py` additions

Session key `"energy_instance"` (default `demo.energy_default()`); cached
`cached_plan_energy(instance_json, algo, method, time_limit_s)`; cached
`cached_energy_search(instance_json, start, b_start, goal, algo, prune_energy_map, prune_dominance, b_max)`.
If the sidebar algorithm is not UCS/A*, tab 2 shows a notice and plans with A* (C12).
Convert cells read from widgets to tuples `(row, col)` before calling `energy_search` or `search`: the
search code uses cells as dict keys and compares them with `==`, so a list start raises `TypeError` and a
list goal is never reached (MS01 write-up §8).

### 4.2 `ui/draw.py` additions

- `draw_map(...)` gains `energy_layer: list[list[int | None]] | None = None` (numbers in cells, light
  heat colouring) and a `charge_points` option (cells drawn with a ⚡ marker). Stations: active ones
  highlighted, inactive ones greyed.
- `draw_gantt(instance, plan, segments=None)`: when `segments` (`{(robot, slot): activity_segments(...)}`)
  is given, draw travel parts solid and charge parts hatched, labels `"<task> (<mode>)"` or `"Sạc <k>"`.
- `draw_battery(instance, plan, legs) -> Figure`: one line per robot over time; for each row plot
  `(start, battery_start)` → (station arrival, `b_station`) → (after charging, `b_after_charge`) →
  `(end, battery_end)`, flat until the next slot; dashed line at μ, dotted line at each robot's B_max;
  slot boundaries as vertical lines. Use `battery.transition`/`activity_cost` to get intermediate values.
- `draw_energy_path(instance, result: EnergySearchResult) -> Figure`: the map with the path and the
  charging cell(s) marked, title with outcome, minutes and charging minutes.
- Colours: `draw_map` colours routes by their order in the `routes` dict, while `draw_gantt` uses
  `task_color_map(instance)` (task order). Build `routes` in instance task order, as `ui/tab_base.py`
  does, so a task has the same colour on the map, the Gantt chart and the battery chart.

### 4.3 `ui/tab_energy.py` — `render(ctx)`

1. Header + short explanation of the battery model (carry-over between slots, stations outside the
   depot, charging takes slot time).
2. **Kịch bản demo**: buttons for `ENERGY_STEPS` (`key=f"energy_step_{step.id}"`) and
   "Khôi phục mặc định" (`key="energy_reset"`); show the step note and expected vs actual (✓/✗),
   including the diagnosis step, tasks and `no_stations` (`DemoStep.expect_no_stations`, added in
   MS09).
3. **Thông số pin** (expander): B_max for all robots (number input; sets b0 too), b0 per robot,
   ρ, μ, one checkbox per station (active), refill checkbox. Invalid edits ⇒ `st.error`, keep the
   previous instance.
4. **Kết quả lịch**: status badge as in tab 1; diagnosis (step number, message, tasks); stats;
   timetable table (slot, robot, activity, task, mode, station, start, end, charge minutes,
   battery start → end); Gantt with charging segments; battery chart.
5. **Bản đồ**: map with routes of the plan, stations, toggle "Lớp energy map" (energy to the nearest
   active station per cell).
6. **Bảng chặng**: leg table (time and energy) between depot, tasks and stations; mode table
   (`mode_table`). Show `None` as "—": `direct` rows have `E1 = None`, and a mode with an
   unreachable leg has `tau`, `E1`, `E2` = `None` and `fits_slots = []` (ARCHITECTURE §5.6, as built
   in MS09).
7. **Tìm đường có pin** (form, `key="energy_path_form"`): start and goal (select among depot / tasks /
   stations, or custom row/col), robot (for B_max), battery at start (default 5), algorithm (all five),
   two pruning checkboxes. Show outcome in Vietnamese (`no_charge` "Tới được, không cần sạc",
   `with_charge` "Tới được nhờ sạc", `no_path` "Không có đường", `insufficient_battery` "Có đường nhưng
   không đủ pin"), minutes, charging minutes, moves, expanded, states generated, time; and the path
   figure. Note that this query is independent of the scheduler (spec §7, §9).
8. Placeholder expander "Thí nghiệm (Exp 1+ … 4+)" → "Có ở MS11".

## 5. Required tests

- `tests/test_draw.py`: `draw_battery`, `draw_energy_path`, `draw_gantt(..., segments=...)` and
  `draw_map(..., energy_layer=...)` return figures for the demo step-2 plan and for an infeasible plan.
- `tests/test_ui_smoke.py` (AppTest): tab 2 renders without exception; clicking `energy_step_energy-3`
  shows "Vô nghiệm" and both A and D; clicking `energy_step_energy-6b` shows "Khả thi"; submitting the
  path form with defaults (depot → A, battery 5, A*, K active) shows "Tới được nhờ sạc" and `19`.
- Update the existing `test_app_loads_with_demo_solved_tables_and_tab2_placeholder` (MS04, adjusted in
  MS05). It asserts the tab-2 placeholder text and `len(at.dataframe) == 2 + exp_tables`, where
  `exp_tables` counts the experiment summaries in `results/`. AppTest collects the dataframes of
  **both** tabs, so tab 2's tables break that count. Rename the test, replace the placeholder assertion
  with a check on tab 2, and find the two tab-1 tables by their columns (round-trip table
  `["Task", "Đi", "Về", "Đi-về", "Slot khả thi"]`, then the robot × slot timetable) instead of by the
  total count. Keep every other MS04 check.

## 6. Out of scope

Experiments (MS11). No changes to `warehouse/` (ask if you find a bug; list it in the hand-off).

## 7. Definition of Done

```bash
uv run ruff format . && uv run ruff check . && uv run pytest
uv run streamlit run app.py     # manual: run the 7 situations; stop the server afterwards
```

## 8. Hand-off

Write `docs/milestones/MS10-handoff.md` (layout, widget keys, what each button calls), then stop. The
architect will review with screenshots.
