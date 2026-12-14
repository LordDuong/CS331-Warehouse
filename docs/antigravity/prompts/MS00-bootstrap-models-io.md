# MS00 — Bootstrap, data model, instance I/O

> Run in a **new** Antigravity conversation (Planning mode). Send:
> `Execute @docs/antigravity/prompts/MS00-bootstrap-models-io.md`

## 0. Read first

- `AGENTS.md` (all).
- `docs/ARCHITECTURE.md` §1–§4, §5.1, §6 (C6, C10, C15), §7 (architecture test), §11 (map data).
- `docs/spec/SPEC-base-pin.md` §4, §5, §14.1, §14.2.
- `docs/spec/ASSIGNMENT.md` — "Module 2 → Example input".
- Reference only (do not copy blindly): `legacy/robot-warehouse-simulator/data/base_instance.json`
  (old `(x, y)` coordinates, old format).

## 1. Preconditions

- Git repo initialised on `main` (no commits yet). A stale `.venv` from another project exists —
  `uv sync` will reconcile it. There is no Python code yet, so skip the "pytest green first" step.

## 2. Goal

Create the project skeleton, the shared data model (`warehouse/models.py`), the JSON loader/validator
(`warehouse/instance_io.py`), the four data files, and the guard-rail tests. No algorithms yet.

## 3. Files you may create/modify

`pyproject.toml`, `uv.lock` (generated), `README.md`, `.github/workflows/ci.yml`, `results/.gitkeep`,
`warehouse/__init__.py`, `warehouse/models.py`, `warehouse/instance_io.py`,
`data/assignment_instance.json`, `data/assignment_energy.json`, `data/figure2_instance.json`,
`data/legacy_10x10.json`, `tests/__init__.py`, `tests/conftest.py`, `tests/test_models.py`,
`tests/test_instance_io.py`, `tests/test_architecture.py`, `docs/milestones/MS00-handoff.md`.

## 4. Specification

### 4.1 `pyproject.toml`

- `[project]`: name `smart-warehouse`, version `0.1.0`, `requires-python = ">=3.12"`,
  `dependencies = ["streamlit>=1.40", "pandas>=2.2", "matplotlib>=3.9"]`.
- `[dependency-groups] dev = ["pytest>=8.3", "ruff>=0.8"]`.
- `[tool.uv] package = false` (flat layout, not installed as a package; no `[build-system]`).
- `[tool.pytest.ini_options]`: `testpaths = ["tests"]`, `pythonpath = ["."]`,
  `addopts = "-q -m 'not slow'"`, `markers = ["slow: heavy suites, run with: uv run pytest -m slow"]`,
  `norecursedirs = ["legacy", ".venv", "results", "docs", "data"]`.
  (A later `-m slow` on the command line overrides the default marker expression.)
- `[tool.ruff]`: `line-length = 100`, `target-version = "py312"`, `extend-exclude = ["legacy", "*.md"]`
  (ruff ≥ 0.17 also formats Python blocks inside Markdown; without `*.md`, `uv run ruff format .` would
  rewrite architect-owned docs); `[tool.ruff.lint] select = ["E", "F", "W", "I", "B", "UP", "SIM"]`.
- Run `uv sync` to create `uv.lock`.

### 4.2 `warehouse/models.py`

Implement **exactly** the dataclasses, aliases and `DIAGNOSIS_CODES` of `docs/ARCHITECTURE.md` §4
(names, field order, defaults, `frozen=True`, `field(hash=False)` on `Instance.terrain`/`cost`).
Add these `Instance` members (no extra stored fields):

| Member | Behaviour |
|---|---|
| `m` (property) | number of slots |
| `slot_start(j)` | `T_j = L_1 + … + L_{j-1}` (`slot_start(1) == 0`); `ValueError` if `j ∉ [1, m]` |
| `slot_end(j)` | `slot_start(j) + L_j` |
| `robot(id)`, `task(id)` | lookup; `KeyError` with a Vietnamese message if missing |
| `energy_enabled` (property) | `energy is not None and energy.enabled` |
| `active_stations()` | tuple of active stations (empty if energy is `None`) — independent of `enabled` |
| `point_cell(point_id)` | cell of `"depot"`, a task id (pickup) or a station id |

`Leg.found` is a property: `self.time is not None`. Module docstring in Vietnamese citing §14.2.

### 4.3 `warehouse/instance_io.py`

API and rules: `docs/ARCHITECTURE.md` §5.1. Details:

- `from_dict(data)`: apply defaults (`terrain`, `cost`, `window = [1, m]`, `available = all slots`,
  `after = []`, `eligible = all robots`), then validate; raise `InstanceError` listing **all**
  problems (one per line, Vietnamese). Convert lists to tuples / frozensets as the model requires.
- `energy` key absent ⇒ `Instance.energy = None`. Present, enabled or not ⇒ integer `rho ≥ 1`
  (default 1) and integer `mu ≥ 0` (default 0), never silently replaced; stations on normal cells,
  not on the depot, unique ids. Present with `enabled: false` ⇒ keep an
  `EnergyConfig(enabled=False, ...)` (stations preserved) and **skip** the per-robot battery checks
  (`B_max`/`b0` may be missing). Present and enabled ⇒ every robot needs integer `B_max ≥ 1` and
  `mu ≤ b0 ≤ B_max`. (`rho`/`mu` rule tightened after the MS00 review — fix round 1.)
- Cells must be 2-element integer lists `[row, col]` inside the grid. Depot, pickups and stations must
  be on a cell whose terrain kind is `"normal"`.
- Ids: robot ids unique; ids unique across `{"depot"} ∪ task ids ∪ station ids`.
- `to_dict(instance)`: canonical dict with defaults written out explicitly (lists, not tuples; sorted
  `available` and `eligible`; tasks/robots/stations in instance order). Omit `energy` when it is `None`.
- `dumps` = `json.dumps(to_dict(inst), ensure_ascii=False, sort_keys=True, separators=(",", ":"))`.
- `loads`, `load(path)`, `save(inst, path)` (UTF-8, `indent=2`, `ensure_ascii=False`, trailing newline).
- Round trip: `from_dict(to_dict(x)) == x` for every valid instance.

### 4.4 Data files (`data/`)

1. `assignment_energy.json` — **exactly** the JSON of spec §14.1 (`name: "assignment_energy"`).
2. `assignment_instance.json` — same `grid`, `depot`, `slots`, `tasks` as (1); `name:
   "assignment_instance"`; robots `{"id": "R1", "available": [1, 2, 3]}`, same for R2; **no**
   `energy` key.
3. `figure2_instance.json` — the 5×5 map of the brief's Figure 2: `name: "figure2_instance"`,
   `grid: ["..~~.", ".###.", ".....", ".###.", "....."]`, `depot: [0, 0]`, `slots: [16, 12, 16]`,
   robots R1, R2 (all slots), tasks A `[0, 4]` window `[1, 1]`; B `[2, 4]` after `["A"]`;
   C `[4, 0]` eligible `["R2"]`; D `[4, 4]` window `[1, 2]`. No energy.
4. `legacy_10x10.json` — convert `legacy/robot-warehouse-simulator/data/base_instance.json`:
   old `(x, y)` ⇒ new `[row = y, col = x]`; replace `s` with `~` and `D` with `.` in the rows;
   `name: "legacy_10x10"`, `depot: [9, 0]`, `slots: [16, 20]`, robots R1, R2, tasks
   A `[2, 1]` window `[1, 1]`; B `[7, 4]`; C `[9, 9]`; D `[7, 5]` after `["B"]`. No energy.

### 4.5 Tests

- `tests/conftest.py`: `REPO_ROOT`, `DATA_DIR`; fixtures `energy_instance`, `base_instance`,
  `figure2_instance`, `legacy_instance` (loaded from the files above).
- `tests/test_models.py`: `slot_start`/`slot_end` on the demo (`T = 0, 16, 28`; ends `16, 28, 44`);
  `robot`/`task` lookup and `KeyError`; `active_stations()` of the energy demo is `(K,)`;
  `point_cell("depot") == (3, 4)`, `point_cell("A") == (7, 4)`, `point_cell("L") == (3, 2)`;
  frozen dataclasses raise `FrozenInstanceError`; `hash(instance)` works; `Leg(None, None, ()).found`
  is False.
- `tests/test_instance_io.py`:
  - All four data files load; demo energy has 3 slots, 2 robots with `B_max == b0 == 26`, stations K
    (active) and L (inactive); `assignment_instance` has `energy is None`.
  - Round trip for each file: `from_dict(to_dict(inst)) == inst`; `save` → `load` equality (use
    `tmp_path`); `dumps` is identical across two loads.
  - Defaults are applied to a minimal dict (no `window`, `available`, `after`, `eligible`, `terrain`,
    `cost`).
  - One test per rejected input (assert `InstanceError` and a recognisable fragment of the message):
    non-rectangular grid; unknown grid char; depot on a shelf; pickup on a slow cell; station on the
    depot; station on a shelf; window `[0, 1]`, `[2, 1]`, `[1, 4]` (m = 3); unknown robot in
    `eligible`; empty `eligible`; unknown task in `after`; task after itself; duplicate task id; task id
    `"depot"`; task id equal to a station id; duplicate robot id; `b0 > B_max`; `b0 < mu`; `rho = 0`;
    `mu = -1`; slot length `0`; `available` containing slot 4; cell out of bounds; cell with 3 numbers.
  - Several problems in one input are all reported in a single `InstanceError`.
  - `enabled: false` with robots lacking `B_max` loads fine; with `enabled: false`, `rho = 0`,
    `mu = -1` and `rho = "x"` are still rejected.
- `tests/test_architecture.py` (AST-based, no imports of the scanned modules):
  - every `.py` under `warehouse/` imports only modules in `sys.stdlib_module_names` or `warehouse`
    (relative imports allowed);
  - no `.py` file in the repo (excluding `.venv/`, `legacy/`) imports `networkx`, `constraint`,
    `ortools`, `simpleai`, `igraph`, `pyswip`, any module starting with `aima`, `scipy.sparse.csgraph`,
    or `legacy`;
  - `warehouse/planner.py`, if it exists, does not import `search_energy`;
  - `warehouse/**` does not import `streamlit`, `pandas`, `matplotlib`, `numpy`, `ui`, `experiments`.

### 4.6 `README.md` (Vietnamese, skeleton)

Title, one-paragraph description, setup (recommended: `uv sync`; without uv: `python -m venv .venv`,
activate it, `pip install streamlit pandas matplotlib pytest ruff`), commands (tests, lint), short
folder map, links to `docs/spec/`, `docs/ARCHITECTURE.md`, `docs/antigravity/README.md`. Sections
"Chạy giao diện" and "Thí nghiệm" are placeholders ("sẽ bổ sung").

### 4.7 CI (`.github/workflows/ci.yml`)

On push and pull_request: checkout, `astral-sh/setup-uv` (current major), `uv sync --locked`,
`uv run ruff format --check .`, `uv run ruff check .`, `uv run pytest`.

## 5. Out of scope

Any algorithm (grid, search, CSP), UI, experiments. Do not create files not listed in §3.

## 6. Definition of Done

```bash
uv sync
uv run ruff format . && uv run ruff check . && uv run pytest
uv run python -c "from warehouse.instance_io import load; i = load('data/assignment_energy.json'); print(i.m, i.slot_start(3), [s.id for s in i.active_stations()])"
# expected: 3 28 ['K']
```

## 7. Hand-off

Write `docs/milestones/MS00-handoff.md` from `docs/milestones/_HANDOFF_TEMPLATE.md`, then stop.
