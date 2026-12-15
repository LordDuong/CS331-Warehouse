# MS15 — Interactive web demo (HTML/JS + Pyodide), search trace hook (R11 exception)

> New Antigravity conversation (Planning mode): `Execute @docs/antigravity/prompts/MS15-web-interactive-demo.md`
>
> This milestone runs in **two phases in the same conversation**.
> - Do **Phase 1** (Parts A–C), write the hand-off, and stop.
> - After the architect's review, the user sends `Continue with Phase 2 of @docs/antigravity/prompts/MS15-web-interactive-demo.md`.
> - Then do **Phase 2** (Parts D–F), append to the hand-off, and stop.

## 0. Read first

- `AGENTS.md`: especially R1, R7, R11 (with the **MS15 exception**), R12, R13 and the `web/` rules.
- `docs/ARCHITECTURE.md`:
  - §5.3 (`search`, including the new `trace` keyword);
  - §5.6 (`plan_base`, `plan_energy`, `activity_segments`, `Route.charge_at`);
  - §5.7 (`BASE_STEPS`, `ENERGY_STEPS`);
  - §5.8 (`generator`), §5.10 (`battery.transition`), §5.11 (`energy_search`);
  - §6 C16, §9 (UI and web), §11 (verified numbers).
- `docs/spec/SPEC-base-pin.md` §6–§9, §12 (demo numbers), §15 (what each tab shows).
- `docs/spec/ASSIGNMENT.md`: Module 1 outputs, Figure 1.
- Existing code that the web page must **reuse, not rewrite**:
  - `warehouse/*`;
  - `ui/validation.py` and `ui/timeline.py` (both pure, import only `warehouse`);
  - `ui/route_panel.py` and `ui/tab_energy.py`, read only, to see what the Streamlit app shows.
- Milestone write-ups `docs/milestones/MS*-*.md` (not the hand-offs): §9.2 of each holds the defence
  Q&A that Part E turns into `qa.json`. Do **not** use `docs/ON-TAP-BAO-VE.md`; it is not reviewed.

## 1. Preconditions

MS14 approved (tag `ms14`); `uv run pytest` is green. MS13 is independent.

## 2. Goal

A second front end, `web/`: one static HTML/JS page that does what the Streamlit app does, plus things
Streamlit cannot do well:
- drawing the warehouse with the mouse;
- animating the robots along the timetable, with battery levels;
- replaying a search algorithm step by step;
- plain-language explanations of every number, for defending the project in front of non-specialists.

**All computation runs in the browser on the project's own Python code** via
[Pyodide](https://pyodide.org) 314.0.8 (CPython 3.14 compiled to WebAssembly). `warehouse/` uses only
the standard library, and the architect ran every demo step on CPython 3.15 with identical results, so
the code runs unchanged.

JavaScript only edits data, calls Python, renders and animates. It never re-implements search, CSP,
battery or diagnosis logic (R1, see `AGENTS.md`).

The Streamlit app stays the official deliverable (spec §1, §15). `web/` is an extra demo and study aid.
Nothing in `ui/`, `app.py`, `experiments/` or `results/` changes.

| Phase | Part | What | Status |
|---|---|---|---|
| 1 | A | `trace` hook in `warehouse/search.py` (R11 exception) | required |
| 1 | B | `web/bridge.py` (JSON API over `warehouse`) and `web/build.py` (bundle) | required |
| 1 | C | Page shell: Pyodide in a Web Worker, warehouse editor, Base and Base + pin planning, results | required |
| 2 | D | Animations: robots on the timetable (with battery); search replay step by step | required |
| 2 | E | Explanations: tooltip glossary, "Vì sao?" panels, narrated demo, defence Q&A page | required |
| 2 | F | Experiments viewer (summary tables + PNGs from `results/`) | optional, cut first |

## 3. Files you may create/modify

- **Phase 1:**
  - `warehouse/search.py`: the `trace` keyword only, see Part A.
  - `tests/test_search_trace.py`
  - `tests/test_architecture.py`: add the `web/` import rules.
  - `web/__init__.py`, `web/bridge.py`, `web/build.py`
  - `web/index.html`, `web/css/**`, `web/js/**`
  - `tests/test_web_bridge.py`, `tests/test_web_bundle.py`, `tests/test_web_static.py`
  - `.gitignore`: add `web/bundle/`, `web/vendor/`.
  - `README.md`: a new section "Trang web tương tác".
  - `docs/milestones/MS15-handoff.md`
- **Phase 2:** the `web/**` files above, `web/content/**`, the three `tests/test_web_*.py`, `README.md`,
  and the hand-off.

Nothing else. In particular, no change to any other `warehouse/` file, `ui/`, `app.py`, `experiments/`,
`results/`, `data/`, `pyproject.toml` or `uv.lock`.

**No npm, no bundler, no JS framework, no CSS framework, no web fonts, no CDN** other than the pinned
Pyodide URL. Use plain ES modules, SVG and/or `<canvas>`, and hand-written CSS.

## 4. Specification

### 4.1 Part A — `trace` hook in `warehouse/search.py` (R11 exception, C16)

Add a keyword-only parameter `trace: Callable[[str, Cell], None] | None = None` to `bfs`, `dfs`, `ucs`,
`greedy`, `astar` and `search` (which forwards it). Leave `ALGORITHMS`, `build_leg_table`, `SearchResult`
and every other line unchanged. Events, where the callback is invoked **only if `trace is not None`**:

| Event | Where |
|---|---|
| `("push", start)` | once, right after `expanded = 0` (so not when start or goal is impassable: those return before any event) |
| `("push", cell)` | right after each frontier insertion: BFS `frontier.append`; DFS `stack.append` (duplicates included); UCS / Greedy / A* `heapq.heappush` |
| `("expand", cell)` | right after each `expanded += 1`, before the goal test |
| `("skip", cell)` | right before each `continue` that discards a popped entry (DFS: already visited; UCS / Greedy / A*: already closed). BFS never discards. *(Added after the Phase 2 review: without it the frontier counter over-counts.)* |

Consequences, all tested:
- the number of `"expand"` events equals `expanded`;
- the first `"expand"` is the start;
- when found, the last event is `("expand", goal)`;
- with `trace=None`, results are identical to before.

`time_ms` with a trace includes the callback's cost: the bridge times a separate run without trace
(§4.2). Do **not** re-run Exp 1: committed results stay as they are.

**`tests/test_search_trace.py`** (architect-verified numbers; demo map depot (3,4) → A (7,4)):

| Algorithm | expand events | push events | first 3 expands |
|---|---|---|---|
| BFS | 11 | 13 | (3,4), (2,4), (4,4) |
| DFS | 7 | 9 | (3,4), (2,4), (1,4) |
| UCS | 21 | 23 | (3,4), (2,4), (4,4) |
| Greedy | 5 | 8 | (3,4), (4,4), (5,4) |
| A* | 14 | 19 | (3,4), (4,4), (2,4) |

- **Full expand orders:**
  - BFS `(3,4) (2,4) (4,4) (3,3) (1,4) (5,4) (4,5) (3,2) (6,4) (4,6) (7,4)`
  - A* `(3,4) (4,4) (2,4) (3,3) (4,5) (5,4) (1,4) (3,2) (4,6) (5,6) (6,6) (7,6) (7,5) (7,4)`
- **Walled case** `walled_case(105000, 10)`, A*: 68 expand, 72 push, `found=False`.
- **Agreement:** on `search_case(seed, size, 0.2, True)` for seeds 0–199 and sizes 10, 20, all five
  algorithms give the same `path`, `moves`, `cost`, `expanded` with and without trace; the expand count
  equals `expanded`; the last event is `("expand", goal)`. The architect's prototype gave 2,000/2,000
  agreements.
- **Impassable start:** no events.

### 4.2 Part B — `web/bridge.py` and `web/build.py`

`web/bridge.py` is the only Python the page calls. It runs inside Pyodide as the top-level module
`bridge`, and in CPython tests as `web.bridge`.

- **Imports:** only the standard library, `warehouse.*`, `ui.validation`, `ui.timeline`. It must not
  import `streamlit`, `pandas`, `matplotlib`, other `ui` modules or `experiments`;
  `tests/test_architecture.py` checks this with AST.
- **Calling convention:** every public function takes plain arguments (str/int/float/bool) and returns a
  **JSON string**, built with `json.dumps(..., ensure_ascii=False)`.
- **Errors:** a function never raises to JS. Errors come back as `{"ok": false, "error": "<Vietnamese
  message>"}`; successes carry `"ok": true`.
- **Cells:** always `[row, col]` in JSON, converted to tuples before calling `warehouse` (MS01 write-up
  §8).

```python
def demo_catalog() -> str
# {"base": {"instance": {...}, "steps": [{"id","title","note","expect_status","expect_code",
#   "expect_tasks","expect_no_stations","instance"}]}, "energy": {... same ...}}
# Each step's "instance" is step.apply(default), serialised with instance_io.to_dict.

def check_instance(instance_json: str) -> str
# {"ok": true} or {"ok": false, "error": InstanceError message}. Used for live validation in the editor.

def plan(instance_json: str, mode: str, algo: str, method: str, time_limit_s: float) -> str
# mode "base" → plan_base; mode "energy" → plan_energy. With a non-UCS/A* algo, use "astar" and set
# "algo_fallback": true (C12).
# Keys:
#   status;
#   stats {calls, backtracks, time_ms, legs_time_ms};
#   diagnosis {code, step, tasks, message, no_stations} | null;
#   timetable: list of every TimetableRow field;
#   routes: [{robot, slot, cells, charge_at}];
#   points {id: [r, c]};
#   legs: [{from, to, time, energy}] over leg_points;
#   round_trip: round_trip_table rows (base);
#   mode_table: mode_table rows (energy);
#   checks: [{label, ok, detail}] from ui.validation.base_checks (base; [] for energy);
#   events (§4.2.1);
#   explain (§4.2.2).

def compare_search(case_json: str, with_trace: bool) -> str
# case {"grid": [...], "terrain": {...}, "cost": {...}, "start": [r, c], "goal": [r, c]}
# → {"results": {algo: {found, path, moves, cost, expanded, time_ms, trace?}}}, keys in order
#   bfs, dfs, ucs, greedy, astar.
# time_ms comes from a run WITHOUT trace. trace = [["push"|"expand", r, c], ...] from a second run
# whose path/moves/cost/expanded must equal the first; raise internally if not.

def random_search_case(size: int, density: float, weighted: bool, seed: int, walled: bool) -> str
# Same generator calls as ui/route_panel.random_route_case (search_case / walled_case,
# DEFAULT_TERRAIN / DEFAULT_COST).

def random_instance(kind: str, seed: int, size: int, n_tasks: int, n_robots: int, n_slots: int,
                    n_stations: int) -> str
# kind "base" → generator.base_instance(seed, size=..., n_tasks=..., n_robots=..., n_slots=...);
# kind "energy" → generator.energy_instance(..., n_stations=...).
# Returns {"ok": true, "instance": to_dict(...)}.

def energy_path(instance_json: str, start_r: int, start_c: int, b_start: int, goal_r: int, goal_c: int,
                algo: str, prune_energy_map: bool, prune_dominance: bool, b_max: int) -> str
# energy_search result: found, outcome, cost (= minutes, charging included), charge_minutes, moves, expanded, states_generated,
# time_ms, path, states.

def energy_layer(instance_json: str) -> str
# energy_map_matrix(Grid.from_instance(inst), active station cells); None → null.
```

#### 4.2.1 `events`: what the animation plays

For every robot, give a time-ordered list of events `{"t", "cell", "battery", "phase", "slot", "task"}`.
- `phase ∈ {"start", "move", "pickup", "charge", "end"}`.
- `battery` is `null` for Base plans.
- Work slot by slot, with `T_j = L_1 + … + L_{j-1}`. For the row `(robot, j)`:
  1. **Slot start:** `{"t": T_j, "cell": depot, "battery": row.battery_start, "phase": "start"}`.
  2. **Each move:** for each `cells[i]`, `i ≥ 1`, of `plan.routes[(robot, j)]`, set `t += τ(cell)` and
     `battery -= e(cell)` (`Grid.tau` / `Grid.energy`). Emit `"move"`, or `"pickup"` when the cell is
     the row's task pickup cell the first time it is reached.
  3. **Charging:** when `i == route.charge_at` and `row.charge_minutes > 0`, emit one `"charge"` event
     per minute: `t += 1`, `battery = min(B_max, battery + ρ)`.
  4. **Slot end:** after the last cell, emit `"end"` at the same `t` and cell (the depot).
  5. **Idle rows:** only the `"start"` event.
- Then also return `"horizon": Σ L_j`.

**Invariants**, tested on every solved demo step (5 Base and 7 energy) and on the solved plans of
`energy_instance(seed, n_stations=1 + seed % 2, b_max_factor=0.8, refill=r)` for seeds 0–29 and
`r` ∈ {False, True}. The architect's prototype held on all 67 solved plans of seeds 0–79, which cover
the `direct`, `pre`, `post` and `charge` activities:
- times never decrease;
- consecutive `move`/`pickup` cells are 4-neighbours;
- every event of slot j has `T_j ≤ t ≤ T_j + L_j`;
- the `"end"` event has `t == row.end`, cell = depot and `battery == row.battery_end`;
- `battery ≥ μ` everywhere;
- `"charge"` events happen only on the row's station cell.

**Spot values** (architect-verified; `algo="astar"`, `method="bt_mrv_fc"`, `time_limit_s=10`):
- Base demo: R1 is at A (7,4) at t = 8, and at (5,8) = B at t = 22.
- `energy-2` step, R1 slot 2 (charging at K):
  - arrives at K (1,4) at t = 18 with battery 8;
  - the last charge event is t = 26, battery 16;
  - `"end"` at t = 28, battery 14 (spec chain 10 → 8 → 16 → 14).

The position at an arbitrary minute is a simple lookup done in JS: the last event with `t ≤ minute`.
That is rendering, not planning. Reuse `ui.timeline.robot_positions` in a test to cross-check positions
for Base plans at every minute 0 … 44.

#### 4.2.2 `explain`: sentences for the "Vì sao?" panels

A list of `{"kind", "text"}` in Vietnamese, built deterministically from the plan data. No new logic:
only formatting of numbers the planner already produced.
- **`kind: "assignment"`**, one per task row. Example: `"A → R1, slot 1: đi-về 16 phút ≤ slot 16 phút;
  cửa sổ [1, 1]; R1 được phép"`. Energy plans also give mode, station, battery start → end and charging
  minutes.
- **`kind: "reason"`** for infeasible/timeout plans:
  - the diagnosis message, split into lines;
  - for codes `task_domain_empty` / `task_time_or_base`, one line per listed task, giving its round trip
    and every slot length. Example: `"A: đi-về 16 phút, nhưng Slot 1 chỉ dài 15 phút"`.
- **`kind: "summary"`**, one line, e.g. `"4 task, 2 robot, 3 slot — Khả thi; CSP gọi 5 lần, 0 lần quay lui"`,
  using the real stats.

#### 4.2.3 `web/build.py`

`uv run python web/build.py` writes `web/bundle/` (gitignored):
- **`py.zip`**, deterministic: sorted entries, fixed timestamp `1980-01-01`, no `__pycache__`.
  - `warehouse/*.py`, `ui/__init__.py`, `ui/validation.py`, `ui/timeline.py`;
  - `web/bridge.py` stored as top-level `bridge.py`;
  - `data/*.json`.

  `warehouse/demo.py` finds `data/` relative to its own file, so `data/` must sit next to `warehouse/`
  inside the zip.
- **`manifest.json`**: file list, sha256 of `py.zip`, and the Pyodide version string `"314.0.8"`.
- **Phase 2 (Part F):** `results/*_summary.csv` and `results/*.png` copied to `web/bundle/results/`.

The build uses the standard library only and never touches the network (R13). Running it twice gives
byte-identical `py.zip`.

### 4.3 Part C — the page

**Run it:** `uv run python web/build.py`, then `uv run python -m http.server 8600 --directory web`, then
open `http://localhost:8600`. Document this in README; `file://` cannot load the worker.

**Pyodide loading** (`web/js/worker.js`, a **module** Web Worker: `new Worker("js/worker.js", {type: "module"})`):
- Pyodide 314 refuses to run in a classic worker: `pyodide.js` throws "Classic web workers are not
  supported". Never use `importScripts`. *(Corrected after Phase 1 review; the first version of this
  prompt asked for a classic worker.)*
- `await import(<local>/vendor/pyodide/pyodide.mjs)` first (offline copy). If that import rejects, fall
  back to `await import("https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs")`. Pass the matching
  `indexURL` to `loadPyodide`.
- Fetch `bundle/py.zip` and unpack it with `pyodide.unpackArchive(buf, "zip", {extractDir: "/home/pyodide/app"})`.
  Add that directory to `sys.path`, then `import bridge`.
- Message protocol `{id, fn, args}` → `{id, ok, result | error}`. Only bridge functions in an allow-list
  can be called.
- The page shows a loading bar while Pyodide starts, and the source used ("bản offline" or "CDN").
- A long CSP run must not freeze the page.
  - The "Dừng" button terminates the worker and starts a fresh one; the current editor state stays in JS.
  - The time-limit slider (1–60 s, default 10) is passed to `plan`, as the Streamlit sidebar does.
- **Offline copy** (human step, documented in README, never automated): download
  `pyodide-core-314.0.8.tar.bz2` (6.8 MB) from the Pyodide GitHub release 314.0.8 and extract it so that
  `web/vendor/pyodide/pyodide.mjs` exists. The core archive is enough: no extra packages are needed.

**Layout** (Vietnamese UI, wide layout, works at 1280–1920 px):
- **Top bar:** title, global controls (search algorithm, CSP method, time limit), Pyodide status.
- Five views (tabs). In Phase 1 only the first two are functional; the others show "Sẽ có ở Phase 2".

1. **"Kho & lịch Base"**
2. **"Base + pin"**
3. **"Tìm đường từng bước"**
4. **"Thí nghiệm"**
5. **"Hỏi đáp bảo vệ"**

**Warehouse editor** (views 1 and 2 share the component; each view keeps its own instance):
- Grid as SVG or canvas, row 0 on top, row/col labels.
- **Tools:** Kệ `#`, Ô thường `.`, Ô chậm `~`, Depot, Task (click places the next free id A, B, …; click
  on an existing pickup selects it), Trạm sạc (view 2 only), Xoá điểm.
- Click-and-drag painting for terrain.
- Resize: rows/cols 2–30 (keep cells that still fit).
- "Kho mới trống" and "Sinh kho ngẫu nhiên": seed, size 8–20, tasks, robots, slots, stations, via
  `random_instance`.
- **Side tables:**
  - slots (length; add/remove);
  - robots (id, available slots as checkboxes; view 2 also B_max, b0);
  - tasks (id, eligible robots as checkboxes, window e–l, "làm sau" multi-select);
  - view 2 also ρ, μ, refill and station active toggles.
- **Live validation:** every edit calls `check_instance` (debounced ~200 ms). The loader's Vietnamese
  message appears under the grid. "Lập lịch" is disabled while invalid.
- **Undo / redo** (Ctrl+Z / Ctrl+Y, ≥ 50 steps), JSON download/upload (same format as `data/*.json`),
  "Khôi phục mặc định".
- **Demo steps:** buttons from `demo_catalog`. Applying a step loads its instance and shows the note,
  expected vs actual (✓/✗) and, for step 4b, highlights cell (6,6).

**Results** (after "Lập lịch", or automatically after each valid edit if a "Tự tính lại" toggle is on):
- Status badge: Khả thi (green), Vô nghiệm (red), Hết thời gian (amber), as in Streamlit.
- Diagnosis: step and message, tasks highlighted on the map.
- Stats: CSP calls, backtracks, time.
- Map with routes coloured per task. Use the same palette as `ui/draw.ROUTE_COLORS`; copy the hex
  values into CSS.
- Timetable robot × slot; round-trip table (Base) or leg matrix + mode table (Base + pin).
- Gantt chart (SVG): travel bars; charge parts hatched.
- Battery chart (SVG): from `events`; dashed μ line, dotted B_max.
- Validation panel (`checks`, Base).
- Energy layer toggle (`energy_layer`).
- "Tìm đường có pin" form (`energy_path`) in view 2: defaults depot, battery 5 → A, A*, both prunes on.
- JS only draws what the bridge returns.

**Phase 1 acceptance (manual, then the architect reviews by screenshot):**
- the default instances solve;
- all 5 Base steps and 7 energy steps show ✓;
- drawing a shelf at (6,6) with the mouse gives "Vô nghiệm", with A highlighted;
- a random 15 × 15 instance can be generated, edited, downloaded, re-uploaded.

### 4.4 Part D — animations (Phase 2)

**Robot animation** (views 1 and 2):
- Play / pause, step ±1 minute, speed ×0.5–×8, scrubber 0…`horizon`.
- **At each minute,** every robot is drawn at its cell from `events`. Make the movement smooth by
  interpolating between consecutive event cells; this is visual only. Each robot shows:
  - an id badge;
  - the current task;
  - in view 2, a small battery bar with a number, which turns amber when charging and red at ≤ μ + 2.
- **Synchronised:** a vertical playhead moves on the Gantt and battery charts; the timetable cell of the
  current slot is highlighted.
- Picked-up tasks get a ✓ on the map.

**Search replay** (view 3, "Tìm đường từng bước"):
- **Source:** the current warehouse of view 1 (choose start/goal: depot, task, or click a cell), or a
  random Exp 1 case (`random_search_case`, sizes 10/20/50, density, weighted, walled, seed). Use the
  same seed caption as MS14: seed 100100 rebuilds the Exp 1 row.
- **Replay:** pick one algorithm or two side by side (default BFS vs A*). Controls: play/pause, step,
  speed, jump to end.
- **Colours per frame:**
  - pushed-not-yet-expanded cells = frontier (light);
  - expanded = closed (darker);
  - the cell just expanded = outlined;
  - at the end, the path.
- **Live counters:** expanded so far, frontier size = pushes − expands − skips (exactly the length of the
  queue/stack/heap at that moment), and the final numbers from `results`.
- The final numbers must equal MS14's table for the same case: depot → A gives BFS 4/12/11 and A*
  8/8/14; seed 100100 gives BFS 5/5/44.
- **Below the replay:** the 5-algorithm table (same columns as MS14's `results_table`).

### 4.5 Part E — explanations (Phase 2)

**`web/content/glossary.json`:** `{key: {"title", "short", "long", "example"?}}`, in Vietnamese, for a
non-specialist.
- `short`: ≤ 1 sentence. `long`: ≤ 5 sentences. `example` cites a verified demo number.
- Any element with `data-explain="<key>"` shows `short` on hover and `long` in a side drawer on click.
- **Minimum keys:**
  - search: `moves, cost, expanded, time_ms, frontier, closed, heuristic, optimal`;
  - Base scheduling: `round_trip, slot, window, eligible, available, precedence, calls, backtracks,
    status_solved, status_infeasible, status_timeout, method_bt, method_mrv, method_fc`;
  - battery: `battery, b_max, b0, rho, mu, refill, station, mode_direct, mode_pre, mode_post,
    activity_charge, energy_map`;
  - diagnosis steps: `diag_step1` … `diag_step5`;
  - energy-search outcomes: `no_charge, with_charge, no_path, insufficient_battery`;
  - pruning: `prune_energy_map, prune_dominance`;
  - validation checks: `check_1` … `check_6`.

**"Vì sao?" panel** next to the results: the `explain` lines of §4.2.2, plus a link from each diagnosis
step to its glossary entry.

**Narrated demo:** a "Thuyết minh" mode on views 1 and 2 walks through the demo steps. For each step:
1. apply the step;
2. show the note;
3. show 2–4 sentences on what to point at;
4. offer "Tiếp" / "Lùi".

Content goes in `web/content/tour.json`; numbers come from §11 of ARCHITECTURE and the write-ups.

**"Hỏi đáp bảo vệ" view** (`web/content/qa.json`):
- **Entry format:** `{"id", "member": "TV1"…"TV5", "topic", "question", "answer", "source", "show"?}`.
- **Content:** take the questions and suggested answers from §9.2 of every write-up
  `docs/milestones/MS00…MS14-*.md`. Rephrase for clarity, but never add a claim or number that is not
  in the source.
- **`source`:** the write-up path plus heading anchor.
- **`show`:** optional. It sets the page state that illustrates the answer (view, demo step, or search
  case), and a "Xem trên trang" button applies it.
- **Page features:** search box, filter by member, expand/collapse.

### 4.6 Part F — experiments viewer (Phase 2, optional)

View 4 lists the six experiments. For each: the summary CSV as a sortable table, and its PNGs from
`web/bundle/results/`. Add one sentence per experiment telling what to look at; take it from
`results/README.md`. The page does not run experiments.

## 5. Required tests (fast suite stays under ~60 s; it is ~30 s now)

- **`tests/test_search_trace.py`:** §4.1.
- **`tests/test_web_bridge.py`** (CPython, `from web import bridge`):
  - every function returns valid JSON with `"ok"`;
  - `demo_catalog`: 5 + 7 steps;
  - `plan` reproduces every demo step's expected status/code/tasks/`no_stations` (all 3 methods for
    Base, `bt_mrv_fc` for energy);
  - C12 fallback flag;
  - events invariants and spot values (§4.2.1), plus Base positions equal `ui.timeline.robot_positions`
    for every minute 0…44;
  - `compare_search` numbers (MS14 table and §4.1 trace counts), and trace-run vs plain-run equality;
  - `random_search_case(10, 0.1, False, 100100, False)` gives start (3,2), goal (3,7);
  - `random_instance("base", 0, 10, 6, 2, 3, 0)` equals `instance_io.to_dict(base_instance(0, size=10))`;
  - `energy_path` defaults on the energy demo: `with_charge`, `cost` 19, `charge_minutes` 7;
  - `check_instance` with a pickup on a shelf returns the loader's message;
  - `explain`:
    - base default has 4 `assignment` lines, the one for A contains `"16"`;
    - step base-3 (slot 1 = 15) has a `reason` line containing `"A"` and `"15"`;
    - energy step 6a's reasons mention the diagnosis step 4.
- **`tests/test_web_bundle.py`:**
  - build into `tmp_path` (`build.py` takes an output-dir argument);
  - expected zip entries present;
  - two builds byte-identical;
  - extract the zip, run a subprocess `python -I -c` with only that directory on `sys.path`, import
    `bridge` and call `demo_catalog()` successfully. This simulates Pyodide's file system.
- **`tests/test_web_static.py`:**
  - `web/index.html` and every `web/js/*.js` exist and reference only allowed URLs: relative paths, the
    pinned jsDelivr Pyodide URL, and the Pyodide GitHub release URL in comments/README;
  - every `data-explain` key used in `web/**/*.html|js` exists in `glossary.json` (Phase 2), and every
    required key of §4.5 is present;
  - `qa.json` / `tour.json` parse; each `source` file exists; members are in TV1…TV5;
  - the worker's allow-list names only functions defined in `web/bridge.py`.
- **`tests/test_architecture.py`:** `warehouse/` never imports `web`; `web/bridge.py` and
  `web/build.py` import only what §4.2 allows.

## 6. Out of scope

- No CSP step animation: `csp.py` stays frozen; the trace exception covers `search.py` only.
- No running experiments in the browser.
- No server, no deployment, no Docker change. Do not commit `web/bundle/` or `web/vendor/`.
- No change to the Streamlit app.

## 7. Definition of Done

```bash
uv run ruff format . && uv run ruff check . && uv run pytest
uv run python web/build.py && uv run python -m http.server 8600 --directory web   # manual check, then stop the server
```

## 8. Hand-off

`docs/milestones/MS15-handoff.md`:
- **Phase 1:** the bridge API as built, the worker protocol, the page layout and element ids, Pyodide load
  time (CDN, first and second load), how long `plan` takes on the demo in Pyodide, and what is not done.
- **Phase 2:** a section `## Phase 2` with the same items for D–F, plus the number of glossary/tour/Q&A
  entries.
- Then stop.
