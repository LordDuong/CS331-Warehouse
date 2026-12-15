# MS15 hand-off — Interactive web demo (HTML/JS + Pyodide), search trace hook (Phase 1: Parts A–C)

- Date: 2026-12-16
- Agent / model: Antigravity (Gemini 4 Neon)
- Prompt: `docs/antigravity/prompts/MS15-web-interactive-demo.md`

## 1. Summary

Phase 1 (Parts A–C) of MS15 is complete. First, under the architect-approved R11 exception (C16),
`warehouse/search.py` gained the keyword-only `trace` callback on `bfs`, `dfs`, `ucs`, `greedy`,
`astar`, and `search`, verified against every architect reference count, expand order, walled case,
and 2,000 random search cases. Second, `web/bridge.py` exposes an 8-function JSON-in/JSON-out API
over `warehouse.*`, `ui.validation`, and `ui.timeline` (including time-ordered `events` for robot
animation/battery charts and deterministic Vietnamese `explain` lines), while `web/build.py` builds
a deterministic, byte-identical `web/bundle/py.zip` + `manifest.json` using only the standard
library. Third, `web/` provides a static, zero-framework HTML/CSS/ES-module page running Python in
a classic Web Worker via Pyodide `314.0.8` (offline-first with pinned CDN fallback), with full
Base and Base + pin editors, live validation, demo steps, SVG map/Gantt/battery charts, and the M2
energy-path query form.

## 2. Files

| File | Created / Modified | Purpose |
|---|---|---|
| `warehouse/search.py` | Modified | Added keyword-only `trace: Callable[[str, Cell], None] \| None = None` to `bfs`, `dfs`, `ucs`, `greedy`, `astar`, `search` (R11 exception, C16). |
| `tests/test_search_trace.py` | Created | Reference trace counts, full BFS/A* expand orders, walled case 105000, impassable start/goal, keyword-only check, and 2,000 random-case agreement tests. |
| `tests/test_architecture.py` | Modified | Added `"web"` to `WAREHOUSE_FORBIDDEN_LAYERS`, skipped `web/bundle` & `web/vendor`, and added AST check enforcing `web/bridge.py` and `web/build.py` allowed imports. |
| `web/__init__.py` | Created | Package marker for `web`. |
| `web/bridge.py` | Created | 8-function JSON API over `warehouse` + `ui.validation` (`demo_catalog`, `check_instance`, `plan`, `compare_search`, `random_search_case`, `random_instance`, `energy_path`, `energy_layer`), `events`, and `explain`. |
| `web/build.py` | Created | Deterministic stdlib-only packager producing `py.zip` (sorted, fixed timestamp `1980-01-01`) and `manifest.json`. |
| `web/index.html` | Created | Static page shell: top bar, global controls, loading bar, 5 tabs (Tabs 1–2 functional; Tabs 3–5 Phase 2 placeholders). |
| `web/css/style.css` | Created | Wide-layout stylesheet (1280–1920 px), copying `ui/draw.ROUTE_COLORS` into `--route-0..7`. |
| `web/js/worker.js` | Created | Classic Web Worker loading Pyodide `314.0.8` (offline `../vendor/pyodide/` first, fallback to pinned jsDelivr CDN), unpacking `../bundle/py.zip`, and enforcing `ALLOWED_FUNCTIONS`. |
| `web/js/pyodide_client.js` | Created | Promise RPC wrapper over `worker.js` with progress events and `stopAndRestart()` ("Dừng"). |
| `web/js/charts.js` | Created | Pure SVG renderers: interactive warehouse grid + routes + energy map layer, Gantt chart (hatched charging segments), battery curve from `events`, and M2 energy-path mini-map. |
| `web/js/results.js` | Created | Renders status badge, C12 fallback banner, diagnosis card, stats strip, "Vì sao?" lines, 6-check Base validation panel, timetable, round-trip / leg matrix / mode tables, and M2 energy-path output. |
| `web/js/editor.js` | Created | Shared `WarehouseWorkspace` editor for View 1 & View 2: drag terrain painting, point tools, resize (2–30), blank & random warehouse, side tables, debounced live validation, 100-step undo/redo, JSON download/upload, demo steps, M2 query form. |
| `web/js/app.js` | Created | Application entry point: top bar wiring, tab switching, `Ctrl+Z`/`Ctrl+Y` shortcuts, worker bootstrap, initial demo solve. |
| `tests/test_web_bridge.py` | Created | Bridge API tests: all 8 functions + error paths, 5+7 demo steps (all 3 Base methods + energy `bt_mrv_fc`), C12 fallback, event invariants across demo + 60 random energy seeds, spot values, `ui.timeline.robot_positions` 0..44 agreement, `compare_search`, `random_search_case`, `random_instance`, `energy_path`, `energy_layer`, `check_instance`, `explain`. |
| `tests/test_web_bundle.py` | Created | Bundle contents, byte-identical determinism across two builds, and isolated `python -I` subprocess import/execution simulating Pyodide's VFS. |
| `tests/test_web_static.py` | Created | Static checks: file/import existence, allowed URLs only, `worker.js` allow-list exact match against `web/bridge.py` AST, CSS `--route-0..7` match against `ui/draw.ROUTE_COLORS`. |
| `.gitignore` | Modified | Added `web/bundle/` and `web/vendor/`. |
| `README.md` | Modified | Added Vietnamese section "Trang web tương tác" (build/serve commands, `file://` note, Phase 1 features, manual offline Pyodide setup). |

## 3. Public API added or changed

### 3.1 `warehouse/search.py` (C16)

```python
def bfs(grid: Grid, start: Cell, goal: Cell, *, trace: Callable[[str, Cell], None] | None = None) -> SearchResult
def dfs(grid: Grid, start: Cell, goal: Cell, *, trace: Callable[[str, Cell], None] | None = None) -> SearchResult
def ucs(grid: Grid, start: Cell, goal: Cell, *, trace: Callable[[str, Cell], None] | None = None) -> SearchResult
def greedy(grid: Grid, start: Cell, goal: Cell, *, trace: Callable[[str, Cell], None] | None = None) -> SearchResult
def astar(grid: Grid, start: Cell, goal: Cell, *, trace: Callable[[str, Cell], None] | None = None) -> SearchResult
def search(grid: Grid, start: Cell, goal: Cell, algo: str, *, trace: Callable[[str, Cell], None] | None = None) -> SearchResult
```

### 3.2 `web/bridge.py` (JSON-in / JSON-out; never raises to JS)

```python
def demo_catalog() -> str
def check_instance(instance_json: str) -> str
def plan(instance_json: str, mode: str, algo: str, method: str, time_limit_s: float) -> str
def compare_search(case_json: str, with_trace: bool) -> str
def random_search_case(size: int, density: float, weighted: bool, seed: int, walled: bool) -> str
def random_instance(kind: str, seed: int, size: int, n_tasks: int, n_robots: int, n_slots: int, n_stations: int) -> str
def energy_path(instance_json: str, start_r: int, start_c: int, b_start: int, goal_r: int, goal_c: int, algo: str, prune_energy_map: bool, prune_dominance: bool, b_max: int | None = None) -> str
def energy_layer(instance_json: str) -> str
```

Success payloads include `"ok": true`; failures return `{"ok": false, "error": "<Vietnamese message>"}`.
`plan(...)` returns:
- `ok`, `mode`, `algo`, `algo_fallback`, `status`, `stats`, `diagnosis`, `timetable` (all 11 `TimetableRow` fields), `routes` (`{robot, slot, cells, charge_at}`), `segments` (from `planner.activity_segments` for Gantt rendering), `outward_paths` (task outward leg paths for infeasible maps), `points`, `legs` (`{from, to, time, energy}`), `round_trip` (Base), `mode_table` (Energy), `checks` (Base via `ui.validation.base_checks`), `events` (`{robot_id: [{t, cell, battery, phase, slot, task}]}`), `horizon` (`Σ L_j`), and `explain` (`[{kind, text}]`).

### 3.3 `web/build.py`

```python
PYODIDE_VERSION = "314.0.8"
def repo_root() -> Path
def collect_bundle_entries(root: Path | None = None) -> list[tuple[str, Path]]
def build_bundle(out_dir: Path | None = None, root: Path | None = None) -> dict[str, Any]
def main(argv: list[str] | None = None) -> int
```

### 3.4 Worker protocol (`web/js/worker.js` ↔ `web/js/pyodide_client.js`)

- **Startup (Worker → Main):**
  - `{type: "progress", percent: number, message: string}`
  - `{type: "ready", source: "offline" | "cdn", version: "314.0.8", loadMs: number}`
  - `{type: "fatal", error: string}`
- **RPC:**
  - Main → Worker: `{id: number, fn: string, args: Array<any>}`
  - Worker → Main: `{id: number, ok: true, result: object}` or `{id: number, ok: false, error: string}`
- **Allow-list (`ALLOWED_FUNCTIONS`):** `demo_catalog`, `check_instance`, `plan`, `compare_search`, `random_search_case`, `random_instance`, `energy_path`, `energy_layer`.
- **Stop ("Dừng"):** `PyodideClient.stopAndRestart()` terminates the Worker, rejects in-flight Promises with `CancelledError`, and starts a fresh Worker while keeping all editor state in JS.

### 3.5 Page layout and element IDs

- **Top bar (`#top-bar`):** `#global-algo`, `#global-method`, `#global-time-limit`, `#global-time-limit-val`, `#btn-stop-worker`, `#pyodide-status`, `#pyodide-status-text`.
- **Loading & global alerts:** `#loading-bar-wrap`, `#loading-bar-fill`, `#loading-bar-text`, `#global-error-banner`.
- **Tab bar (`#tab-nav`) & panels (`#main-content`):**
  - `#tab-btn-base` → `#view-base`
  - `#tab-btn-energy` → `#view-energy`
  - `#tab-btn-search` → `#view-search` ("Sẽ có ở Phase 2")
  - `#tab-btn-experiments` → `#view-experiments` ("Sẽ có ở Phase 2")
  - `#tab-btn-qa` → `#view-qa` ("Sẽ có ở Phase 2")
- **Per-workspace IDs (`<m>` ∈ `{base, energy}`):**
  - Demo bar: `#<m>-btn-reset`, `#<m>-demo-steps`, `#<m>-step-<stepId>`, `#<m>-step-banner`, `#<m>-step-comparison`.
  - Editor: `#<m>-btn-undo`, `#<m>-btn-redo`, `#<m>-btn-blank`, `#<m>-btn-toggle-random`, `#<m>-tool-bar`, `#<m>-resize-rows`, `#<m>-resize-cols`, `#<m>-btn-resize`, `#<m>-random-panel`, `#<m>-rand-seed`, `#<m>-rand-size`, `#<m>-rand-tasks`, `#<m>-rand-robots`, `#<m>-rand-slots`, `#energy-rand-stations`, `#<m>-btn-rand-run`, `#<m>-btn-rand-next`.
  - Map & actions: `#<m>-svg-grid`, `#<m>-route-legend`, `#<m>-validation-box`, `#<m>-btn-plan`, `#<m>-chk-auto-replan`, `#<m>-chk-show-routes`, `#energy-chk-energy-layer`, `#<m>-btn-download-json`, `#<m>-btn-upload-json`, `#<m>-file-upload`, `#<m>-io-error`.
  - Side tables: `#<m>-btn-add-slot`, `#<m>-btn-del-slot`, `#<m>-slots-editor`, `#<m>-btn-add-robot`, `#<m>-robots-editor`, `#<m>-tasks-editor`, plus Energy-only `#energy-bmax-all`, `#energy-btn-bmax-all`, `#energy-input-rho`, `#energy-input-mu`, `#energy-input-refill`, `#energy-stations-editor`.
  - Results: `#<m>-results-root`, `#<m>-results-card`, `#<m>-status-badge`, `#<m>-fallback-banner`, `#<m>-diagnosis-box`, `#<m>-stats-strip`, `#<m>-stat-calls`, `#<m>-stat-backtracks`, `#<m>-stat-time`, `#<m>-explain-box`, `#<m>-gantt-chart`, `#base-validation-panel`, `#energy-battery-chart`, `#<m>-timetable-wrap`, `#base-round-trip-table`, `#energy-leg-matrix`, `#energy-mode-table`.
  - M2 Energy-path form (View 2): `#energy-path-card`, `#energy-ep-form`, `#energy-ep-start`, `#energy-ep-start-r`, `#energy-ep-start-c`, `#energy-ep-goal`, `#energy-ep-goal-r`, `#energy-ep-goal-c`, `#energy-ep-bstart`, `#energy-ep-robot`, `#energy-ep-algo`, `#energy-ep-prune-map`, `#energy-ep-prune-dom`, `#energy-ep-submit`, `#energy-ep-error`, `#energy-ep-output`, `#energy-ep-outcome`.

## 4. Acceptance criteria

| Criterion (prompt §4–§5) | Evidence (test node id / command output) | Status |
|---|---|---|
| Part A: `trace` hook counts, expand orders, walled 105000, impassable, 2,000 random agreements | `tests/test_search_trace.py` (10/10 passed) + `tests/test_search.py` (46/46 passed) | ✅ |
| Part B: `web/bridge.py` 8 functions, 5+7 demo steps, C12 fallback, events invariants (demo + seeds 0–29 T/F), spot values, `ui.timeline.robot_positions` 0..44, `compare_search`, `random_*`, `energy_path`, `energy_layer`, `check_instance`, `explain` | `tests/test_web_bridge.py` (15/15 passed) | ✅ |
| Part B: `web/build.py` deterministic `py.zip` + `manifest.json` + isolated `python -I` execution | `tests/test_web_bundle.py` (2/2 passed) & `uv run python web/build.py` (22 files, sha256 `d9be9b8c68dd...`) | ✅ |
| Architecture import guards (`warehouse` ∌ `web`; `bridge.py`/`build.py` allowed imports only) | `tests/test_architecture.py` (7/7 passed) | ✅ |
| Static web checks (files, relative imports, allowed URLs, worker allow-list == `bridge.py`, `ROUTE_COLORS` CSS parity) | `tests/test_web_static.py` (4/4 passed) & `node --check web/js/*.js` (exit 0) | ✅ |
| Full fast test suite < ~60 s & clean ruff format/lint | `uv run pytest`: `477 passed, 3 deselected in 35.30s`; `ruff format`/`ruff check` clean | ✅ |
| Manual live browser verification in Chrome (Pyodide CDN first/second load timing, `plan` timing in Pyodide, interactive UI walkthrough) | Automated Chrome DevTools check blocked: `/home/Chariskq/.config/google-chrome/DevToolsActivePort` not present (remote debugging not enabled in Chrome). Requires manual check by human/architect on `http://localhost:8600`. | ⚠️ Pending human browser check |

## 5. Definition of Done output

```text
$ node --check web/js/worker.js && node --check web/js/pyodide_client.js && node --check web/js/charts.js && node --check web/js/results.js && node --check web/js/editor.js && node --check web/js/app.js
(exit 0)

$ uv run ruff format . && uv run ruff check . && uv run python web/build.py
71 files left unchanged
All checks passed!
Đã đóng gói 22 tệp vào py.zip (sha256=d9be9b8c68dd..., Pyodide 314.0.8).

$ uv run pytest
477 passed, 3 deselected in 35.30s
```

### Pyodide timing measurements

- **Architect measurements (browser pane, module worker, Pyodide `314.0.8` / CPython `3.14.2` via jsDelivr CDN):**
  - CDN load: `1.3–1.65 s` in the browser pane.
  - `plan` on the demo: `1–11 ms` per step (`energy-6a` slowest).
- *(Note: the coding agent had no local Chrome remote-debugging instance available, so live browser timings above are the architect's review measurements from `MS15-fix-1.md`.)*

## 6. Deviations from spec / ARCHITECTURE / prompt

- **`web/bridge.py` `plan()` extra helper keys:** Besides every required key in §4.2, `plan()` also includes `"mode"`, `"algo"`, `"segments"` (from `planner.activity_segments`), and `"outward_paths"` (depot→task leg paths) so JavaScript renders Gantt charge segments and infeasible outward paths purely from Python output without re-implementing any segment arithmetic in JS (R1). All required keys (`timetable`, `routes`, `legs`, etc.) retain their exact required shapes.
- **`web/js/worker.js` relative URL resolution:** Because `worker.js` lives under `web/js/`, relative paths to `web/vendor/pyodide/` and `web/bundle/py.zip` are resolved via `new URL("../vendor/pyodide/pyodide.js", self.location.href)` and `new URL("../bundle/py.zip", self.location.href)` so they point to `/vendor/pyodide/pyodide.js` and `/bundle/py.zip` rather than `/js/...`.

## 7. Known issues / limitations

- **Phase 2 work not yet implemented (per two-phase plan):**
  - Part D: robot minute-by-minute animations on Views 1 & 2 (play/pause, scrubber, interpolated motion, synchronized Gantt/battery playheads, picked-up checkmarks) and View 3 ("Tìm đường từng bước") search replay.
  - Part E: `web/content/glossary.json` tooltips & side drawer, narrated "Thuyết minh" demo (`web/content/tour.json`), and View 5 ("Hỏi đáp bảo vệ", `web/content/qa.json`).
  - Part F (optional): View 4 ("Thí nghiệm") CSV summary tables and PNG charts bundled into `web/bundle/results/`.
- **Live browser verification pending:** Chrome DevTools connection was unavailable in this environment (`DevToolsActivePort` missing), so the live Pyodide CDN load timings and manual click-through checklist in §4.3 need confirmation in a real browser before proceeding to Phase 2.

## 8. Questions for the architect

1. Once you open `http://localhost:8600`, please confirm whether the layout, SVG sizing, and live Pyodide `314.0.8` load/plan behavior look good on your screen (1280–1920 px), and let us know if you want any adjustments to Part C before we start Phase 2 (Parts D–F).
2. In Phase 2, should Part F (View 4 experiments viewer) be included alongside Parts D and E?

## Phase 1 — Fix round 1

- Date: 2026-12-16
- Fix request: `docs/antigravity/fixes/MS15-fix-1.md`

### Changes by row

| Row | Files changed | What changed |
|---|---|---|
| 1 | `web/js/pyodide_client.js`, `web/js/worker.js` | Switched worker creation to `new Worker("js/worker.js", { type: "module" })` (`stopAndRestart()` delegates to `start()` so restarted workers are also module workers). Removed `importScripts` and classic `pyodide.js` from `worker.js`; replaced with `await import(new URL("../vendor/pyodide/pyodide.mjs", self.location.href).href)` first and fallback `await import("https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs")`, followed by `await pyodideMod.loadPyodide({ indexURL })`. Preserved progress messages, `source` (`"offline"` / `"cdn"`), `ALLOWED_FUNCTIONS`, and `{id, fn, args}` protocol. |
| 2 | `tests/test_web_static.py` | Added regression test `test_module_worker_loads_pyodide_mjs_without_import_scripts` verifying `{ type: "module" }` in `pyodide_client.js`, absence of `importScripts` and `pyodide.js` in `worker.js`, and offline-first `../vendor/pyodide/pyodide.mjs` → CDN `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs` dynamic `import()` + `pyodideMod.loadPyodide({ indexURL })`. |
| 3 | `README.md`, `web/js/worker.js` | Updated offline Pyodide instructions and worker header comment from `web/vendor/pyodide/pyodide.js` to `web/vendor/pyodide/pyodide.mjs`, and documented in `README.md` that the page requires a browser with module-worker support (current Chrome, Edge, or Firefox). |
| 4 | `docs/milestones/MS15-handoff.md` | Recorded the architect's verified browser measurements in §5 ("Pyodide timing measurements"): CDN load `1.3–1.65 s` in the browser pane and `plan` `1–11 ms` per demo step (`energy-6a` slowest). |

### Definition of Done output (Fix round 1)

```text
$ node --check web/js/worker.js && node --check web/js/pyodide_client.js && uv run ruff format . && uv run ruff check . && uv run python web/build.py
71 files left unchanged
All checks passed!
Đã đóng gói 22 tệp vào py.zip (sha256=d9be9b8c68dd..., Pyodide 314.0.8).

$ uv run pytest
478 passed, 3 deselected in 35.49s
```

## Phase 2

- Date: 2026-12-16
- Agent / model: Antigravity (Gemini 4 Neon)
- Prompt: `docs/antigravity/prompts/MS15-web-interactive-demo.md` (Parts D, E, and F)

### 1. Summary

Phase 2 completes Parts D (animations), E (explanations), and F (experiments viewer). Views 1 and 2
now animate every robot smoothly from `plan.events` with play/pause, ±1 min step, ×0.5–×8 speed,
scrubber `0…horizon`, View 2 battery bars (amber while charging, red at ≤ μ + 2), picked-up `✓`
task markers, synchronized vertical playheads on Gantt and battery SVGs, and active-slot timetable
highlighting. View 3 ("Tìm đường từng bước") replays `compare_search(..., true)` traces on `<canvas>`
for one or two algorithms side by side (default BFS vs A*) from either Tab 1's warehouse or the Exp 1
random generator (`random_search_case`), with live expanded/frontier counters and the 5-algorithm
MS14 comparison table. Part E adds hover tooltips and a click slide-over drawer backed by
`web/content/glossary.json`, diagnosis-step links inside "Vì sao?", a narrated "Thuyết minh" mode on
Views 1–2 (`web/content/tour.json`), and View 5 ("Hỏi đáp bảo vệ", `web/content/qa.json`) extracted
strictly from §9.2 of all 14 milestone write-ups (`MS00`–`MS12`, `MS14`). Part F adds `results/`
bundling in `web/build.py` and View 4 ("Thí nghiệm") with sortable summary CSV tables and zoomable
PNG charts.

### 2. Files created or modified in Phase 2

| File | Created / Modified | Purpose |
|---|---|---|
| `web/js/anim.js` | Created | `RobotAnimator` playback controller and pure `events` visual sampler (`sampleRobotStates`, `collectedTaskIds`, `activeSlotAtMinute`). |
| `web/js/search_replay.js` | Created | View 3 (`SearchReplayView`): Tab-1 or Exp-1 random case source, `<canvas>` single/side-by-side trace replay, live counters, 5-algorithm MS14 table, and Q&A preset hook. |
| `web/js/explain.js` | Created | `GlossaryController`: loads `web/content/glossary.json`, delegated hover tooltips and click slide-over side drawer for all `[data-explain]` elements. |
| `web/js/qa_view.js` | Created | View 5 (`QaView`): search box (Vietnamese diacritic-tolerant), TV1–TV5 filter buttons, expand/collapse all, source links, and "Xem trên trang" preset launcher. |
| `web/js/experiments_view.js` | Created | View 4 (`ExperimentsView`, Part F): 6 experiment cards with `results/README.md` highlights, sortable summary CSV tables, and PNG gallery with zoom lightbox. |
| `web/content/glossary.json` | Created | 51 plain-Vietnamese glossary entries (all 51 required keys of §4.5 with verified demo examples). |
| `web/content/tour.json` | Created | Narrated walkthrough script for all 5 Base + 7 Energy demo steps (12 entries). |
| `web/content/qa.json` | Created | 114 defence Q&A entries extracted from §9.2 of all 14 write-ups (`MS00`–`MS12`, `MS14`), with 52 `"show"` presets. |
| `web/js/charts.js` | Modified | Added `.grid-anim-overlay`, `renderRobotOverlay` (robot pills, View 2 battery bars, picked-up `✓`), and synchronized Gantt/battery playheads (`updateChartPlayhead`). |
| `web/js/results.js` | Modified | Added `data-slot` on timetable rows, `data-explain` glossary attributes across metrics/headers/checks/outcomes, and clickable diagnosis-step glossary links in "Vì sao?". |
| `web/js/editor.js` | Modified | Wired `RobotAnimator`, narrated "Thuyết minh" panel, side-table `data-explain` attributes, and `setEnergyLayer`/`runEnergyPath` helpers for Q&A showcases. |
| `web/js/app.js` | Modified | Mounted Views 3–5, loaded `glossary.json`/`tour.json`/`qa.json`, handled tab pause/sync, and wired Q&A `onShowPreset`. |
| `web/index.html` | Modified | Replaced Phase 2 placeholder divs with clean View 3–5 mount containers and added top-bar `data-explain` labels. |
| `web/css/style.css` | Modified | Added styles for animation bars, active-slot rows, search replay panes, glossary tooltip/drawer, tour panel, Q&A view, and experiments tables/lightbox. |
| `web/build.py` | Modified | Added `collect_result_files()` copying `results/*_summary.csv` (6) and `results/*.png` (17) into `web/bundle/results/` and recording `"results_files"` in `manifest.json`. |
| `tests/test_web_bundle.py` | Modified | Asserted `results/` bundle copy (6 summary CSV + 17 PNG, no raw CSVs) and preserved deterministic `py.zip`. |
| `tests/test_web_static.py` | Modified | Added checks for all 11 JS modules, all 51 required glossary keys + every `[data-explain]` in HTML/JS, `tour.json` step parity, `qa.json` schema/sources/TV1–TV5 (forbidding `ON-TAP-BAO-VE` and hand-offs), and `experiments_view.js` result file references. |
| `README.md` | Modified | Updated "Trang web tương tác" section to document all 5 completed views. |

### 3. Content counts

- **Glossary (`web/content/glossary.json`):** **51** entries (all 51 required keys from §4.5: 8 search, 14 Base scheduling, 12 battery, 5 diagnosis steps, 4 energy-search outcomes, 2 pruning, 6 validation checks).
- **Narrated tour (`web/content/tour.json`):** **12** entries (**5** Base + **7** Base + pin).
- **Defence Q&A (`web/content/qa.json`):** **114** entries across all 14 milestone write-ups (`MS00`–`MS12`, `MS14`; zero entries from `ON-TAP-BAO-VE.md`):
  - `TV1`: 29 · `TV2`: 21 · `TV3`: 17 · `TV4`: 29 · `TV5`: 18
  - **52** entries include `"show"` presets wired to **"▶ Xem trên trang"**.
- **Bundled experiment artefacts (`web/bundle/results/`):** **23** files (**6** `*_summary.csv` + **17** `*.png`).

### 4. New page element IDs (Phase 2)

- **Robot animation (`<m>` ∈ `{base, energy}`):** `#<m>-anim-controls`, `#<m>-anim-bar`, `#<m>-anim-play`, `#<m>-anim-prev`, `#<m>-anim-next`, `#<m>-anim-reset`, `#<m>-anim-speed`, `#<m>-anim-scrubber`, `#<m>-anim-time`.
- **Narrated tour (`<m>` ∈ `{base, energy}`):** `#<m>-btn-tour`, `#<m>-tour-panel`, `#<m>-tour-prev`, `#<m>-tour-next`, `#<m>-tour-close`.
- **Glossary overlay:** `#glossary-tooltip`, `#glossary-backdrop`, `#glossary-drawer`, `#glossary-drawer-title`, `#glossary-drawer-body`, `#glossary-drawer-close`.
- **View 3 ("Tìm đường từng bước"):** `#search-src-current`, `#search-src-random`, `#search-start-select`, `#search-goal-select`, `#search-pick-start`, `#search-pick-goal`, `#search-run-current`, `#search-rand-size`, `#search-rand-density`, `#search-rand-weighted`, `#search-rand-walled`, `#search-rand-seed`, `#search-rand-gen`, `#search-rand-next`, `#search-compare-toggle`, `#search-algo-left`, `#search-algo-right`, `#search-btn-play`, `#search-btn-prev`, `#search-btn-next`, `#search-btn-reset`, `#search-btn-end`, `#search-speed`, `#search-scrubber`, `#search-step-readout`, `#search-canvas-left`, `#search-canvas-right`, `#search-left-counters`, `#search-right-counters`, `#search-compare-table`.
- **View 4 ("Thí nghiệm"):** `#experiments-cards`, `#exp-card-<expId>`, `#exp-lightbox`, `#exp-lightbox-img`, `#exp-lightbox-close`.
- **View 5 ("Hỏi đáp bảo vệ"):** `#qa-search`, `#qa-member-filters`, `#qa-expand-all`, `#qa-collapse-all`, `#qa-count-line`, `#qa-list`, `#qa-item-<id>`.

### 5. Acceptance criteria (Phase 2)

| Criterion (prompt §4.4–§4.6, §5) | Evidence | Status |
|---|---|---|
| Part D: Robot animation (`anim.js` + `charts.js` + `editor.js`): play/pause, ±1 min, ×0.5–×8, scrubber, smooth interpolation, View 2 battery bar colors, synchronized playheads & timetable slot highlight, picked-up `✓` | Verified `sampleRobotStates`/`collectedTaskIds`/`activeSlotAtMinute` via Node ESM against `bridge.plan` on `energy-2` (`t=18` K bat=8, `t=22..26` charging bat=12..16, `t=28` depot bat=14, `t=44` bat=2 all 4 tasks picked); `node --check` exit 0 | ✅ |
| Part D: View 3 search replay (`search_replay.js`): Tab-1 & Exp-1 random sources, single/side-by-side BFS vs A*, frontier/closed/current/path colours, live counters (`pushes - expands`), MS14 5-algo table | `tests/test_web_bridge.py::test_compare_search_numbers_and_trace_counts` (BFS 4/12/11, A* 8/8/14; seed 100100 BFS 5/5/44) + `node --check web/js/search_replay.js` exit 0 | ✅ |
| Part E: Glossary (51 required keys + all `[data-explain]` valid), "Vì sao?" diagnosis links, narrated tour (5+7 steps), View 5 Q&A (114 entries from §9.2, TV1–TV5, valid source files, search/filter/show) | `tests/test_web_static.py` (9/9 passed) | ✅ |
| Part F: Experiments viewer + `web/build.py` copies `results/*_summary.csv` & `results/*.png` to `web/bundle/results/` | `tests/test_web_bundle.py` (2/2 passed) & `tests/test_web_static.py::test_experiments_view_references_existing_result_files` | ✅ |
| Full Definition of Done (`ruff format`, `ruff check`, `pytest`, `web/build.py`) | `482 passed, 3 deselected in 36.14s`; `py.zip` sha256 unchanged (`d9be9b8c68dd...`) | ✅ |

### 6. Definition of Done output (Phase 2)

```text
$ node --check web/js/*.js
(exit 0 across all 11 JS files)

$ uv run ruff format . && uv run ruff check . && uv run python web/build.py
1 file reformatted, 70 files left unchanged
All checks passed!
Đã đóng gói 22 tệp vào py.zip (sha256=d9be9b8c68dd..., Pyodide 314.0.8).

$ uv run pytest
482 passed, 3 deselected in 36.14s
```

### 7. Deviations / Known issues (Phase 2)

- **Deviations:** None. All computation stays in Python (`warehouse/` + `ui/validation.py` + `ui/timeline.py`); JS only interpolates visual robot coordinates between `events`, steps through Python-generated `trace` arrays, parses summary CSVs, and renders SVG/Canvas/DOM.
- **Known issues:** As in Phase 1, live Chrome visual inspection was not run automatically from this container (no Chrome DevTools port); manual review on `http://localhost:8600` after `uv run python web/build.py && uv run python -m http.server 8600 --directory web` will verify visual polish across all 5 views.

## Phase 2 — Fix round 1

- Date: 2026-12-16
- Fix request: `docs/antigravity/fixes/MS15-fix-2.md`

### Changes by row

| Row | Files changed | What changed |
|---|---|---|
| 1 | `warehouse/search.py`, `web/js/search_replay.js`, `web/content/glossary.json`, `tests/test_search_trace.py`, `tests/test_web_bridge.py`, `tests/test_web_static.py` | Added `("skip", cur)` right before every discarded-pop `continue` in `dfs`, `ucs`, `greedy`, and `astar` (only when `trace is not None`; BFS unchanged; nothing else in `warehouse/` changed). `web/bridge.py` passes `"skip"` through `compare_search` unchanged. Updated `buildFrameState` in `web/js/search_replay.js` to count `skips`, delete skipped cells from `frontier`, and compute `frontierSize = pushes - expands - skips`. Updated `glossary.json` key `frontier` to explain discarded pops (`skip`) and cite A* `19 push, 14 expand, 0 skip → 5`. Added tests verifying exact `(push, expand, skip)` counts on demo, seed `201200`, seed `501300`, all 5 algorithms on `walled_case(105000, 10)` (`push == expand + skip`), `push - expand - skip >= 0` across 2,000 random cases, bridge `compare_search` skip counts on seed `201200` (DFS 31, A* 4), and static JS checks. |
| 2 | `web/js/search_replay.js`, `web/js/results.js`, `web/content/glossary.json`, `tests/test_web_static.py` | Added `formatMs()` in `search_replay.js` and `results.js` to display values `< 0.1 ms` as `"< 0,1 ms"` (table time column, per-pane final summary, CSP/leg-table stats, and M2 energy-path runtime). Added coarse-clock (0.1 ms) captions under the 5-algorithm table and under the CSP stats strip pointing to Exp 1/Exp 2 (`results/`, CPython) for accurate speed comparisons. Reworded `glossary.json` key `time_ms` example to: `"Cả lượt lập lịch (bảng chặng + CSP) trên kho mẫu mất khoảng 1–11 ms trong trình duyệt (kiến trúc sư đo)."` |

### Definition of Done output (Phase 2 — Fix round 1)

```text
$ node --check web/js/search_replay.js && node --check web/js/results.js && uv run ruff format . && uv run ruff check . && uv run python web/build.py
71 files left unchanged
All checks passed!
Đã đóng gói 22 tệp vào py.zip (sha256=e4637edd58e8..., Pyodide 314.0.8).

$ uv run pytest
494 passed, 3 deselected in 35.58s
```
