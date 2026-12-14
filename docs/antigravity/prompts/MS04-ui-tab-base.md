# MS04 — Streamlit app, tab 1 "Base — đề bài" (module M8, part 1)

> New Antigravity conversation (Planning mode): `Execute @docs/antigravity/prompts/MS04-ui-tab-base.md`

## 0. Read first

- `AGENTS.md`.
- `docs/ARCHITECTURE.md` §5.6 (`plan_base`, `round_trip_table`, edits), §5.7 (`BASE_STEPS`), §9 (UI).
- `docs/spec/SPEC-base-pin.md` §15 (Tab 1).
- `docs/spec/ASSIGNMENT.md` — Figure 1 (mock-up, **not** a required layout), Figure 2 (map style),
  Worked demonstration, Live demonstration sequence.
- Reference only: `legacy/robot-warehouse-simulator/base_app.py`.

## 1. Preconditions

MS03 approved (tag `ms03`); `uv run pytest` is green.

## 2. Goal

A one-page Streamlit app with a shared sidebar and two tabs. Tab 1 runs the brief's four-step live demo
on the demo instance and lets the user edit the input and recompute. Tab 2 is a placeholder until MS10.

## 3. Files you may create/modify

`app.py`, `ui/__init__.py`, `ui/state.py`, `ui/draw.py`, `ui/tab_base.py`, `ui/tab_energy.py`
(placeholder only), `.streamlit/config.toml`, `tests/test_draw.py`, `tests/test_ui_smoke.py`,
`README.md` (section "Chạy giao diện" only), `docs/milestones/MS04-handoff.md`.

## 4. Specification

All UI text in Vietnamese. `ui/draw.py` must not import streamlit.

### 4.1 `app.py`

`st.set_page_config(page_title="Smart Warehouse", layout="wide")`. Sidebar (`ui.state.sidebar()` returns
a `Context`): search algorithm (labels BFS, DFS, UCS, Greedy, A*; default A*), CSP method (labels
"Backtracking", "Backtracking + MRV", "Backtracking + MRV + FC"; default the last), time limit in
seconds (1–60, default 10). If the algorithm is BFS/DFS/Greedy show a warning: those algorithms do not
guarantee the cheapest route, so round trips may be longer and the plan may become infeasible.
Tabs: "Base — đề bài" → `ui.tab_base.render(ctx)`; "Base + pin" → `ui.tab_energy.render(ctx)`.

### 4.2 `ui/state.py`

- `@dataclass(frozen=True) Context(algo, method, time_limit_s)`; `sidebar() -> Context`.
- Session-state helpers: `get_instance(key, default_factory)`, `set_instance(key, instance)`,
  `reset_instance(key, default_factory)`. Tab 1 uses key `"base_instance"`.
- Cached computation: `cached_plan_base(instance_json, algo, method, time_limit_s) -> Plan` decorated
  with `st.cache_data`, where `instance_json = instance_io.dumps(instance)`.

### 4.3 `ui/draw.py` (pure matplotlib; return `Figure`, never call `plt.show`)

- `draw_map(instance, routes=None, *, highlight=(), title=None) -> Figure`: grid cells (shelf dark
  slate, slow amber, normal white, thin grid lines), depot labelled `0`/"Depot", pickups labelled with
  task ids, stations (if any) labelled with their ids; optional routes `{label: tuple[Cell, ...]}`
  drawn as polylines through cell centres, one colour per label, with a legend. Row 0 at the top.
- `draw_gantt(instance, plan) -> Figure`: x = minutes from 0 to Σ L; dashed vertical lines at slot
  boundaries labelled "Slot j (L phút)"; one lane per robot; one bar per task row from `start` to
  `end` labelled `"<task> (<minutes>′)"`; idle rows not drawn.

### 4.4 `ui/tab_base.py` — `render(ctx)`

1. Header and two-sentence intro (what Base solves).
2. **Kịch bản demo**: one button per `BASE_STEPS` item (`key=f"base_step_{step.id}"`, label = title)
   plus "Khôi phục mặc định" (`key="base_reset"`). Clicking applies the step to the default instance and
   stores it. Show the active step, its note, and "Kỳ vọng: …  •  Thực tế: …  ✓/✗".
3. **Chỉnh dữ liệu** (expander): number input per slot length; multiselect of available slots per
   robot; obstacle toggle (row, col number inputs + button "Đổi kệ ↔ ô thường"); download current
   instance JSON (`st.download_button`); upload an instance JSON (`st.file_uploader`). Any
   `InstanceError` is shown with `st.error` and the previous instance is kept.
4. **Kết quả**: status badge (solved = green "Khả thi", infeasible = red "Vô nghiệm (đã chứng minh)",
   timeout = amber "Hết thời gian — chưa kết luận"), diagnosis message, stats (calls, backtracks,
   solve time, leg-table time). A `task_domain_empty` message has several lines (a header, then one
   `- Task …` line per task); render it as Markdown (e.g. inside `st.error`) so the task lines show as
   a list. Do not reword or parse the message.
5. Map with each task's round trip (`draw_map` with routes from the plan, or the outward legs when the
   plan is infeasible), round-trip table (`round_trip_table`: Task, Đi, Về, Đi-về, Slot khả thi),
   timetable as a table (robot × slot like the brief's "Worked demonstration", "Idle" for idle rows)
   and the Gantt chart.

### 4.5 `ui/tab_energy.py`

`render(ctx)`: `st.info("Tab Base + pin sẽ có ở milestone MS10.")`.

### 4.6 `.streamlit/config.toml`

`[theme] base = "light"`; `[server] runOnSave = false`; `[browser] gatherUsageStats = false`.

## 5. Required tests

- `tests/test_draw.py`: `draw_map` and `draw_gantt` return `matplotlib.figure.Figure` for the demo plan
  (and for an infeasible plan without crashing); close figures; an AST check that `ui/draw.py` does not
  import streamlit. Use the non-interactive `Agg` backend.
- `tests/test_ui_smoke.py` with `streamlit.testing.v1.AppTest`:
  - `AppTest.from_file("app.py", default_timeout=60).run()` ⇒ no exception;
  - click `base_step_base-3` ⇒ the page shows "Vô nghiệm" and mentions tasks A and D;
  - click `base_reset` ⇒ the page shows "Khả thi".

## 6. Out of scope

Battery features, experiments section (MS05), any change to `warehouse/`.

## 7. Definition of Done

```bash
uv run ruff format . && uv run ruff check . && uv run pytest
uv run streamlit run app.py     # manual check: steps 1–4b behave as expected; stop the server after
```

## 8. Hand-off

Write `docs/milestones/MS04-handoff.md` (describe the layout; list widget keys), then stop. The
architect will review the running app with screenshots.
