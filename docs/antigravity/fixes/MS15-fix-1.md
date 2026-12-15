# Fix request — MS15 Phase 1, round 1

> Send `Execute @docs/antigravity/fixes/MS15-fix-1.md` in the **same** Antigravity conversation that
> implemented MS15 Phase 1. Do not start Phase 2 yet.

Re-read `AGENTS.md`. Stay within the Phase 1 file list of `docs/antigravity/prompts/MS15-web-interactive-demo.md` (§3).

## What the architect's review checked

The review passed everything except page start-up.

- **DoD:** ruff clean; 477 passed in 34.8 s; slow 3 passed.
- **Bundle:** sha256 `d9be9b8c…`, identical to yours.
- **`search.py`:** the diff is exactly the C16 hook.
- **JavaScript:** no re-implemented algorithm; only the pinned Pyodide URL.

**The defect is in the architect's prompt, not your code.** §4.3 asked for a *classic* Web Worker with
`importScripts`. Pyodide 314 refuses that: its `pyodide.js` contains
`throw new Error("Classic web workers are not supported")`. So in a real browser the page stops at
"Lỗi Pyodide". The prompt's §4.3 is now corrected; re-read it.

The architect then ran your bundle in a **module** worker. Pyodide 314.0.8 (CPython 3.14.2) loaded from
jsDelivr in 1.3–1.65 s, and your page works:
- all 5 Base and 7 energy demo steps show ✓; `plan` takes 1–11 ms per step;
- drawing a shelf at (6,6) with the mouse gives "Vô nghiệm" with A highlighted;
- energy-2 events: R1 is at K at t = 18 with battery 8, and its slot-2 `"end"` is t = 28 with battery 14;
- `compare_search` trace counts match `expanded`;
- Gantt hatching and the battery chart are correct;
- a random 15 × 15 instance generates fine.

Fix the rows below, re-run the Definition of Done, then append `## Phase 1 — Fix round 1` to
`docs/milestones/MS15-handoff.md` (what changed per row + DoD output). Then stop.

| # | Where (file:line) | Problem | Expected behaviour (spec/ARCHITECTURE reference) | Evidence (command / output) |
|---|---|---|---|---|
| 1 | `web/js/pyodide_client.js:62`; `web/js/worker.js:36–55` | Classic worker + `importScripts`. Pyodide 314 throws in classic workers, and the CDN fallback then fails with "Failed to execute 'importScripts'… failed to load". | `new Worker("js/worker.js", { type: "module" })`. In `worker.js`, drop `importScripts`: `try { mod = await import(new URL("../vendor/pyodide/pyodide.mjs", self.location.href).href) } catch { mod = await import("https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs") }`, then `mod.loadPyodide({ indexURL })` with the matching index URL. Keep the progress messages, the `source` field ("offline"/"cdn"), the allow-list and the protocol unchanged. `"Dừng"` must still terminate and recreate a module worker. (Prompt §4.3, ARCHITECTURE §9 "Web demo") | Architect's probe in the browser pane: `importScripts(blob of pyodide.js)` → `Error: Classic web workers are not supported`; the same bundle loaded through `import(".../pyodide.mjs")` in a `{type: "module"}` worker → all demo steps OK |
| 2 | `tests/test_web_static.py` | Nothing caught row 1. | Add a regression test: `pyodide_client.js` creates the worker with `type: "module"`; `worker.js` contains no `importScripts`; it imports `pyodide.mjs` from `../vendor/pyodide/` first and then from exactly `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs`. Update the allowed-URL test if it lists `pyodide.js`. | — |
| 3 | `README.md:87–90`; `web/js/worker.js:3–5` (comment) | The offline instructions say `web/vendor/pyodide/pyodide.js` exists. The module loader needs `pyodide.mjs`, which the core archive also contains. | Say that after extracting, `web/vendor/pyodide/pyodide.mjs` must exist. Also state that the page needs a browser with module-worker support (any current Chrome, Edge or Firefox). | — |
| 4 | `docs/milestones/MS15-handoff.md` §5 "Pyodide timing" | Timings were not measured (no browser available to you). | Record the architect's measurements, labelled as such: CDN load 1.3–1.65 s in the browser pane; `plan` on the demo 1–11 ms per step (energy-6a slowest). | — |

Constraints:
- Do not change anything unrelated to these rows; do not start Phase 2.
- Do not weaken, skip or delete tests; do not change expected numbers.
- If you disagree with a row, do not "fix" it — explain why under "Questions" in the hand-off.

Answers to your hand-off questions:
1. The layout looks good at 1440 px; no Part C changes beyond the rows above.
2. Yes, include Part F in Phase 2, but **after** D and E are complete and green. It is the first thing
   to cut if time runs short.
