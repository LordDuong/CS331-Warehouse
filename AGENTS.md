# AGENTS.md — rules for coding agents (Antigravity)

You are the **coding agent** for the *Smart Warehouse Robot Simulator (Base + battery)*, a Python
course project (Intro to AI, Chapter 3). A human architect designs the system and reviews every
milestone; you implement exactly one milestone per conversation.

The product: a planner that (1) finds routes on a weighted grid with BFS, DFS, UCS, Greedy and A*,
(2) assigns pickup tasks to (robot, slot) with a hand-written CSP solver (Backtracking, +MRV, +MRV+FC),
(3) extends both with batteries and charging stations, explains infeasibility, and (4) shows
everything in a 2-tab Streamlit app with reproducible experiments.

## 1. Sources of truth (read before coding)

| Priority | File | What it is |
|---|---|---|
| 1 | `docs/spec/SPEC-base-pin.md` | Team spec (Vietnamese). **§14 is the binding interface contract.** |
| 2 | `docs/spec/ASSIGNMENT.md` | Lecturer's brief (English): Base requirements and grading. |
| 3 | `docs/ARCHITECTURE.md` | Architect's design: data model, module APIs, conventions, contract clarifications C1–C15, verified numbers. |
| 4 | `docs/antigravity/prompts/MSxx-*.md` | The milestone you are executing. |

If sources conflict or something is ambiguous: **stop and ask** with concrete options. Never guess a
formula — the spec states every formula you need (§6–§10).

## 2. How to work (every milestone)

1. Read this file, the milestone prompt, and every document section the prompt lists.
2. Run `uv run pytest` first; it must be green before you change anything (except in MS00).
3. Produce an implementation plan that lists **every file you will create or modify**. Only touch
   files the prompt allows. If you need another file, say why in the plan.
4. Implement with tests. Run the Definition of Done (§8) and fix until it is green.
5. Write the hand-off `docs/milestones/MSxx-handoff.md` from `docs/milestones/_HANDOFF_TEMPLATE.md`.
6. **Stop.** Do not start the next milestone. Do not commit or push — the human commits after review.

## 3. Hard rules

- **R1 — Self-implemented algorithms.** BFS, DFS, UCS, Greedy, A*, the energy search, backtracking,
  MRV, forward checking and AC-3 are written by hand. Code under `warehouse/` imports **only the
  Python standard library** and other `warehouse` modules. Forbidden everywhere: `networkx`,
  `python-constraint`/`constraint`, `ortools`, `simpleai`, `aima*`, `igraph`, `scipy.sparse.csgraph`,
  any search/CSP/graph library. `numpy` is not used in `warehouse/`. The web page (`web/`, MS15) never
  re-implements search, CSP, battery or diagnosis logic in JavaScript: it edits data, calls
  `web/bridge.py` (the project's Python, run by Pyodide) and renders or replays what it returns.
- **R2 — No hard-coding.** Never hard-code graphs, routes, travel times, durations or schedules.
  Schedulers read durations and energies only from the `LegTable` built by `search.build_leg_table`.
  Expected numbers belong in tests and in `warehouse/demo.py` expectations — never in algorithm code.
- **R3 — Contract.** Names, fields and signatures in spec §14 and `docs/ARCHITECTURE.md` §4–§6 are
  frozen. Extensions are allowed only where ARCHITECTURE lists them. Need a change? Stop and ask.
- **R4 — Conventions.** Cells are `(row, col)`, 0-based, row 0 on top; slots are 1-based; neighbour
  order is up, down, left, right; priority-queue ties break by an insertion counter (FIFO).
- **R5 — Determinism.** All randomness flows from an explicit `random.Random(seed)`. No global
  `random`, no time-based seeds. Results must not depend on set/dict iteration order.
- **R6 — Measurement (§14.4).** `expanded`: pops not discarded, goal included. `calls`: every entry
  into the recursive solver. `backtracks`: non-root recursive calls returning failure. Timing uses
  `time.perf_counter()` around the algorithm only.
- **R7 — Layers.** `warehouse/` never imports `ui`, `experiments`, `streamlit`, `pandas`,
  `matplotlib`. `warehouse/planner.py` never imports `warehouse.search_energy`. Nothing imports `legacy/`.
  `warehouse/` never imports `web`. `web/bridge.py` and `web/build.py` import only the standard library,
  `warehouse`, `ui.validation`, `ui.timeline` and `ui.leg_quality` (MS16). These three `ui` modules
  stay free of `streamlit`, `pandas` and `matplotlib`.
- **R8 — Vocabulary.** Status ∈ `solved | infeasible | timeout`; energy outcome ∈ `no_charge |
  with_charge | no_path | insufficient_battery`; activity ∈ `direct | pre | post | charge | idle`;
  algo ∈ `bfs | dfs | ucs | greedy | astar`; method ∈ `bt | bt_mrv | bt_mrv_fc | mac`.
- **R9 — Battery invariants.** Battery never below μ at any cell; at most one robot per station per
  slot; with unlimited battery and no stations, Base + battery gives exactly the Base result.
- **R10 — Architect-owned files are read-only:** `AGENTS.md`, `CLAUDE.md`, `docs/spec/**`,
  `docs/ARCHITECTURE.md`, `docs/CODEBASE.md`, `docs/antigravity/**`, `docs/milestones/_*.md`,
  `legacy/**`, `.claude/**`. If you think one is wrong, write it under "Questions" in the hand-off.
- **R11 — Base freeze.** After tag `base-freeze` (MS05 approved), `grid.py`, `search.py`, `csp.py`,
  `scheduling.py` and the Base parts of `planner.py`/`demo.py` get bug fixes only, each listed in the
  hand-off with a regression test.
  **Exception (MS15, approved by the architect):** `search.py` gains the keyword-only parameter
  `trace: Callable[[str, Cell], None] | None = None` on `bfs`, `dfs`, `ucs`, `greedy`, `astar` and
  `search` (ARCHITECTURE C16; events `push`, `expand`, `skip`). With `trace=None` every result must stay
  identical (regression tests);
  nothing else in the frozen files may change.
  **Exception (MS18, approved by the user, 22/12/2026):** the text of messages, titles and notes in the
  frozen files was translated to English; no logic changed.
- **R12 — Dependencies.** Use only what `pyproject.toml` declares. Ask before adding any package.
- **R13 — Terminal safety.** Never run `git commit`, `git push`, `git reset`, `git checkout`/`switch`
  of other branches, `git clean`, or `rm -rf`. Never write outside the repository. No network access
  from project code. The only exception is the web page (`web/`), which may load the pinned Pyodide
  runtime from `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/` when no local copy exists in
  `web/vendor/pyodide/`; never download it from a script.

## 4. Language

- Identifiers, file names, status strings, CSV columns: **English**.
- Docstrings, comments, the Streamlit UI (`ui/tab_*.py`, `ui/*_panel.py`, …) and CLI output: **Vietnamese**.
- **English** (since 22/12/2026, the defence is in English): everything the web page shows, that is
  `web/index.html`, `web/js/`, `web/content/`, all messages and demo texts produced by `warehouse/`,
  `web/bridge.py`, `ui/validation.py`, `ui/timeline.py` and `ui/leg_quality.py`, plus every chart in
  `results/`. `tests/test_web_static.py` enforces this.
- **Display names:** *Standard* = the spec's "Base"; *Extended* = the spec's "Base + pin"; *Exp 3* =
  module `exp2p_energy_csp` (spec "Exp 2+"); *Exp 4* = module `exp3p_battery` (spec "Exp 3+").
  Identifiers, file names, mode values (`"base"`, `"energy"`) and CSV columns keep their old names.
- Every public function's docstring says what it computes and cites the spec section it implements,
  e.g. `"""Hàm chuyển pin F_a (đặc tả §8.2). ..."""`.
- Hand-off notes: English.

## 5. Commands (uv, Python 3.12)

```bash
uv sync                                   # install/refresh the environment
uv run pytest                             # fast suite (must stay < ~60 s)
uv run pytest -m slow                     # slow suite (brute-force agreement, big sweeps)
uv run ruff check .                       # lint
uv run ruff format .                      # format (run before hand-off)
uv run streamlit run app.py               # UI
uv run python -m experiments.exp1_search --quick   # any experiment module, quick mode
```

## 6. Repository map

```text
app.py                      Streamlit entry (sidebar + 2 tabs)                         M8
warehouse/models.py         shared dataclasses (ARCHITECTURE §4)                       M0
warehouse/instance_io.py    JSON load/save/validate (spec §14.1)                       M0
warehouse/grid.py           terrain, τ, e, neighbours                                  M1
warehouse/search.py         BFS/DFS/UCS/Greedy/A*, build_leg_table                     M1
warehouse/csp.py            generic CSP solver (+ global checks)                       M3
warehouse/scheduling.py     Base CSP                                                   M4
warehouse/planner.py        plans, timetable, diagnosis, instance edits                M6
warehouse/demo.py           demo scenarios + expected results                          M6/M8
warehouse/generator.py      seeded instances                                           M7
warehouse/energy.py         energy maps (reverse Dijkstra)                             M2
warehouse/battery.py        activities, F_a, feasibility, bounds                       M5
warehouse/search_energy.py  search on (cell, battery)                                  M2
warehouse/scheduling_energy.py  battery CSP, BATTERY_OK                                M5
ui/                         Streamlit components; ui/draw.py is pure matplotlib        M8
experiments/                Exp 1, 2, 3, 4 → results/                               M7
web/                        HTML/JS demo page; bridge.py = JSON API run by Pyodide; build.py  M8 (MS15)
tests/                      pytest; brute_force.py and schedule_validator.py are independent oracles
data/                       instance JSON files
legacy/                     old code — reference only, never import or edit
docs/                       spec, architecture, prompts, milestone hand-offs/write-ups
```

## 7. Coding conventions

- Type hints on every function; `from __future__ import annotations`.
- Frozen dataclasses for data; pure functions; edits return new objects (`dataclasses.replace`).
- No `print` in `warehouse/`; return data, raise `ValueError`/`InstanceError` with Vietnamese messages.
- Small functions with clear names; comments explain *why*, linking to the formulation.
- Never mutate inputs (instances, CSP domains, leg tables).
- Tests: pytest, descriptive names (`test_ucs_and_astar_same_cost_on_random_maps`), shared fixtures
  in `tests/conftest.py`, `@pytest.mark.slow` for heavy suites. Never weaken or delete an acceptance
  test to make it pass; every bug fix adds a regression test.

## 8. Definition of Done (every milestone)

```bash
uv run ruff format . && uv run ruff check . && uv run pytest
```

All green, plus `uv run pytest -m slow` when the prompt says so, plus the prompt's own acceptance
commands. Then write the hand-off and stop.

## 9. Hand-off (`docs/milestones/MSxx-handoff.md`)

Use `docs/milestones/_HANDOFF_TEMPLATE.md`: summary, files created/modified, public API added,
how each acceptance criterion is met (with command output excerpts), deviations and why, known
issues, questions for the architect.
