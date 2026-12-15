# Fix request — MS15 Phase 2, round 1 (MS15 fix 2)

> Send `Execute @docs/antigravity/fixes/MS15-fix-2.md` in the **same** Antigravity conversation that
> implemented MS15.

Re-read `AGENTS.md`. Stay within the file list of `docs/antigravity/prompts/MS15-web-interactive-demo.md`
(§3, both phases). This round also touches `warehouse/search.py` and `tests/test_search_trace.py`,
under the C16 exception.

## What the architect's review checked

The review passed Phase 2 apart from the two rows below.

- **DoD:** 482 passed in 33.6 s; bundle unchanged; `results/` copied (23 files).
- **Real page, 1440 × 900 browser pane:**
  - Robot animation at t = 22 of energy-2: R1 is charging at K with battery 12; R2 is returning with
    battery 4; A, D and C are ticked. Playheads and the active-slot rows are in sync.
  - Search replay of seed 201200 matches MS14 (BFS 287 expanded, A* 119).
  - Glossary drawer and tour work.
  - Q&A: 114 entries, search works, and the `show` presets switch views.
  - Experiments: 6 cards, 17 images.
- **Content:**
  - `qa.json` covers **every** §9.2 question of the 14 write-ups (114/114).
  - Every number in `qa.json`, `glossary.json` and `tour.json` appears in the cited write-ups,
    ARCHITECTURE or `results/README.md`.

Both rows come from the architect's spec, not from your code. Prompt §4.1 / §4.4, ARCHITECTURE C16 and
AGENTS R11 are updated; re-read them.

Fix both rows, re-run the Definition of Done, then append `## Phase 2 — Fix round 1` to
`docs/milestones/MS15-handoff.md` (what changed per row + DoD output). Then stop.

| # | Where (file:line) | Problem | Expected behaviour (spec/ARCHITECTURE reference) | Evidence (command / output) |
|---|---|---|---|---|
| 1 | `warehouse/search.py` (`dfs`, `ucs`, `greedy`, `astar`: the `continue` after the visited/closed check); `web/js/search_replay.js:28`, `:59`; `web/content/glossary.json` key `frontier`; `tests/test_search_trace.py` | The "Frontier" counter is pushes − expands. Discarded pops (stale heap entries, DFS duplicates) are not traced, so the counter over-counts: on seed 201200, DFS shows 162 (true 131) and A* shows 31 (true 27). Under questioning this number would be wrong. | Add the event `("skip", cell)` right before each such `continue`, only when `trace is not None` (C16). BFS has none. Counter = pushes − expands − skips. Pass `skip` through `bridge.compare_search` unchanged. The frontier set in JS: remove a cell on `skip` exactly as on `expand`, so the colours stay right. Glossary `frontier`: mention that entries already closed are discarded when popped, and keep the demo example (A* 19 push, 14 expand, 0 skip → 5 left). | Architect-verified (push, expand, skip): demo depot → A all skips 0. Seed 201200 (20, 0.2, weighted): DFS (423, 261, 31), A* (150, 119, 4), UCS (300, 291, 0). Seed 501300 (50, 0.3, weighted): DFS (191, 130, 11), A* (211, 167, 4). `walled_case(105000, 10)`: every algorithm has push = expand + skip (BFS 68/68/0, DFS 101/68/33, UCS 68/68/0, Greedy 68/68/0, A* 72/68/4). |
| 2 | `web/js/search_replay.js` (time column and "Kết quả cuối" lines); `web/js/results.js` (stat "Thời gian giải CSP"); `glossary.json` key `time_ms` | In the browser, `time.perf_counter` is coarsened to 0.1 ms steps, so the page shows `0.000 ms` and `0.100 ms`. That reads as "zero time" or as a real measurement. Also the `time_ms` example says "giải CSP … 1–11 ms": that range was the architect's timing of the whole `plan` call, not the CSP alone. | Show values < 0.1 ms as `< 0,1 ms`. Under the 5-algorithm table and next to the CSP time, add one caption: browser clocks are coarse (0.1 ms), so compare speed using Exp 1/Exp 2 (CPython, `results/`). Reword the `time_ms` example: "Cả lượt lập lịch (bảng chặng + CSP) trên kho mẫu mất khoảng 1–11 ms trong trình duyệt (kiến trúc sư đo)". | Architect's run: table times `0.100, 0.100, 0.100, 0.000, 0.000` ms for depot → A |

Tests to add:
- **`tests/test_search_trace.py`:**
  - the skip counts above (demo, 201200, 501300);
  - for `walled_case(105000, 10)`, all five algorithms satisfy push = expand + skip;
  - on the 2,000 random cases, push − expand − skip ≥ 0 when found;
  - `trace=None` results unchanged (existing agreement test).
- **`tests/test_web_bridge.py`:** `compare_search(..., true)` on seed 201200 returns 31 `skip` events for
  DFS and 4 for A*.
- **`tests/test_web_static.py`:** `search_replay.js` handles `"skip"` and subtracts it in the frontier
  counter.

Constraints:
- Nothing else changes in `warehouse/`.
- Do not weaken, skip or delete tests; do not change expected numbers.
- Keep `uv run pytest` under about 60 s.
- If you disagree with a row, do not "fix" it — explain why under "Questions" in the hand-off.
