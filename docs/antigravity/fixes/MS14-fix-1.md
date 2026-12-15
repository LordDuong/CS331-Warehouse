# Fix request — MS14, round 1

> Send `Execute @docs/antigravity/fixes/MS14-fix-1.md` in the **same** Antigravity conversation that
> implemented MS14.

Re-read `AGENTS.md`. Stay within the file list of `docs/antigravity/prompts/MS14-ui-route-panel-editing.md` (§3).

The architect's review passed the rest of the milestone. What was checked:
- DoD: 445 passed in 30.6 s.
- `random_route_case` + `run_all_algorithms` reproduce all 3,150 rows of `results/exp1_search_raw.csv`
  with zero mismatches.
- Task-editor round trip and `base_checks` agree with `plan_base` on 39 instances.
- `robot_positions` moves at most one cell per minute.
- Figures inspected; the 50 × 50 case looks right.

Two defects remain. Fix both, re-run the Definition of Done, then append a section `## Fix round 1`
to `docs/milestones/MS14-handoff.md` (what changed per row + DoD output). Then stop.

| # | Where (file:line) | Problem | Expected behaviour (spec/ARCHITECTURE reference) | Evidence (command / output) |
|---|---|---|---|---|
| 1 | `ui/route_panel.py:473–505` | The 5-algorithm table sits in the right column (`st.columns([1.1, 1.15])`) and is too narrow for 7 columns. In a 1440 × 900 browser window, `Node mở rộng` and `Thời gian (ms)` are cut off behind a horizontal scrollbar. Those are exactly the Module 1 outputs the brief asks for (expanded nodes, runtime). | Render the table **full width**, outside `st.columns`, directly below the source/start/goal controls and above the map. Keep the caption under the table. Then put the `route_show_algos` multiselect and the map below. The map may stay in a column (e.g. `st.columns([1.4, 1])`, with the caption or empty space beside it) so a 10 × 10 map is not blown up to full width. All seven columns must be visible without horizontal scrolling at 1440 px. Keep every widget key and the table's columns unchanged (MS14 prompt §4.1). | Architect's screenshot at 1440 × 900: the table shows `Thuật toán … Tối ưu` and a cut-off `Node mở r…`; `Thời gian (ms)` is not visible. No AppTest can check layout. Attach a short description, or a PNG export, of the new layout to the hand-off; the architect re-checks by screenshot. |
| 2 | `tests/test_ui_smoke.py:396–410` | The tab-2 station checks are weak. `any("Khả thi" in msg.value for msg in at.success)` also matches tab 1's banner, and nothing checks that K actually moved, or that it stayed put after the rejected move. | After the valid move: `at.session_state["energy_instance"]` has station K at `(2, 4)`, and tab 2 itself shows "Khả thi" (look in `at.tabs[1]`, not the whole page). After the depot attempt: the error mentions depot, K is **still** at `(2, 4)`, and tab 2 still shows "Khả thi". Strengthen the existing test; do not add a new AppTest function. | Read the current assertions at the lines given |

Constraints:
- Do not change anything unrelated to these rows.
- Do not weaken, skip or delete tests; do not change expected numbers.
- Keep `uv run pytest` under about 60 s and report the time.
- If you disagree with a row, do not "fix" it — explain why under "Questions" in the hand-off.
