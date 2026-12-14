# Fix request — MS03, round 1

> Send in the **same** Antigravity conversation that implemented MS03:
> `Execute @docs/antigravity/fixes/MS03-fix-1.md`

Re-read `AGENTS.md`. Stay within the file list of `docs/antigravity/prompts/MS03-base-scheduling-planner.md`
(§3). This round needs only `warehouse/planner.py`, `tests/test_planner_base.py` and
`docs/milestones/MS03-handoff.md`.

The architect's review found the defect below; everything else passed (including an independent
brute-force check on 1,500 random instances), so change nothing else. Fix it, add the regression tests,
re-run the Definition of Done, then append a section `## Fix round 1` to
`docs/milestones/MS03-handoff.md` (what changed + DoD output). Then stop.

| # | Where (file:line) | Problem | Expected behaviour (spec/ARCHITECTURE reference) | Evidence (command / output) |
|---|---|---|---|---|
| 1 | `warehouse/planner.py:134–172` (`explain_base_infeasibility`, `task_domain_empty` branch) | Every reason ends with `.` and the reasons are joined with `"; "`, so the message shown in the live demo (step base-3) contains `)).; Task D:` and puts all tasks on one line. | The message is a header line followed by one line per empty-domain task, joined with `"\n"`. Header: `Không thể xếp lịch: có task không còn cặp (robot, slot) hợp lệ.` Each task line starts with `- Task <id>: ` and ends with exactly one `.`. Keep the same facts per reason (see the exact texts below). No `.;` or `..` anywhere. `code`, `step` and `tasks` are unchanged. The `pairwise_conflict` and timeout messages stay as they are. | The command below currently prints the one-line message with `.;`. |

Evidence command:

```bash
uv run python -c "from warehouse.demo import BASE_STEPS, base_default; from warehouse.planner import plan_base; print(plan_base(BASE_STEPS[2].apply(base_default())).diagnosis.message)"
```

Expected output after the fix (exact text for base-3, Slot 1 = 15):

```text
Không thể xếp lịch: có task không còn cặp (robot, slot) hợp lệ.
- Task A: cần 16 phút đi-về, dài hơn mọi slot dùng được trong cửa sổ [1, 1]: Slot 1 (15 phút).
- Task D: cần 16 phút đi-về, dài hơn mọi slot dùng được trong cửa sổ [1, 2]: Slot 1 (15 phút), Slot 2 (12 phút).
```

The other two reason lines (same structure):

- no path: `- Task <id>: không có đường đi giữa depot và ô lấy hàng (<row>, <col>).`
- no available robot: `- Task <id>: không có robot đủ điều kiện nào sẵn sàng trong cửa sổ [<e_t>, <l_t>].`

"Slot dùng được" means, as today, a slot of the window in which at least one eligible robot is
available.

Regression tests (`tests/test_planner_base.py`):

- base-3 (Slot 1 = 15): the message equals the exact three-line text above, for all three methods.
- In `test_explain_base_infeasibility_unreachable_availability_and_pairwise` and the legacy
  shelf (9, 3) test: for every `task_domain_empty` message, the first line is the header, every
  following line starts with `- Task `, and the message contains neither `.;` nor `..`.
- Keep every existing assertion (`16`, `15`, `12`, `22`, `20`, `không có đường`, `sẵn sàng`, …).

Definition of Done:

```bash
uv run ruff format . && uv run ruff check . && uv run pytest
uv run python -c "from warehouse.demo import BASE_STEPS, base_default; from warehouse.planner import plan_base; print(plan_base(BASE_STEPS[2].apply(base_default())).diagnosis.message)"
# expected: the three lines above
```

Constraints:

- Do not change anything unrelated to this row.
- Do not weaken, skip or delete tests; do not change expected numbers.
- Do not edit architect-owned files (R10).
- If you disagree with the row, do not "fix" it — explain why under "Questions" in the hand-off.
