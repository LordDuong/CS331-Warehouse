# Fix request — MS11, round 1

> Send `Execute @docs/antigravity/fixes/MS11-fix-1.md` in the **same** Antigravity conversation that
> implemented MS11.

Re-read `AGENTS.md`. Stay within the file list of `docs/antigravity/prompts/MS11-energy-experiments.md` (§3).

The architect's review passed everything except the design of Exp 3+ and Exp 4+. Your question in
the hand-off (§9) was right: the defect is in the architect's experiment design, not in your code.
`ARCHITECTURE.md` §8 and the MS11 prompt §4.4–§4.5 have been updated; re-read them first.

The architect checked both designs with a sweep (seed 0, same seed formulas as your modules, `bt_mrv_fc`,
10 s). Base-feasible filtering and `b_max_factor = 0.7` give the numbers below; your full run must
reproduce them.

Fix **all** rows, add the tests listed, re-run the Definition of Done, then append a section
`## Fix round 1` to `docs/milestones/MS11-handoff.md` (what changed per row + DoD output + new full-run
numbers for Exp 3+ and Exp 4+). Then stop.

| # | Where (file:line) | Problem | Expected behaviour (spec/ARCHITECTURE reference) | Evidence (command / output) |
|---|---|---|---|---|
| 1 | `experiments/exp4p_ablation.py:89`, `:141–152` | `b_max_factor = 1.0` and no Base filter. Battery never binds (`ceil(5/2) = 3` = number of slots), all 8 infeasible instances are Base-infeasible, so every toggle shows the same 73.3 % solved and the ablation says nothing about refill or C4. | `b_max_factor = 0.7`. Draw `idx = 0, 1, 2, …` with the existing seed formula; keep `n_stations = 1 if idx % 2 == 0 else 2` on the **draw** index; skip a draw when `solve(build_base_csp(inst, legs), "bt_mrv_fc", time_limit_s)` is not `solved` (outside timing); stop at 30 kept instances (quick: 4). Record the number of skipped draws in `summary.attrs["skipped_base_infeasible"]` and in the module docstring's seed note. (MS11 prompt §4.5, ARCHITECTURE §8) | Expected full run, `bt_mrv_fc`: 40 draws, 10 skipped; solved: default **10/30**, `refill=on` **30/30**, `c4_station=off` **12/30**, `modes=charge_only` **1/30**, `partial_check=off` **10/30** |
| 2 | `experiments/exp3p_threshold.py:129` | Random instances include Base-infeasible ones, so the curve plateaus at 86.7 % and 4 of 30 instances are infeasible at every α, which hides the battery threshold. | Same Base filter as row 1 (seed formula unchanged; skip Base-infeasible draws; 30 kept, quick as now). Record `skipped_base_infeasible` in `summary.attrs`. Demo checkpoint rows are unchanged. (MS11 prompt §4.4, ARCHITECTURE §8) | Expected full run, `bt_mrv_fc` % solved by α: 0.5–1.0 → 0 %; 1.25 → 3.3 %; 1.5 → 3.3 %; 1.75 → 26.7 %; 2.0 → 56.7 %; 2.25 → 93.3 %; ≥ 2.5 → **100 %**; 36 draws, 6 skipped |
| 3 | `experiments/exp4p_ablation.py:184–325` (`summarize`, `hardest_constraint`) | "Hardest constraint" is chosen over all toggles, so it picked `modes=charge_only`. That toggle restricts the model rather than removing a constraint. | `hardest_constraint` = the constraint whose **removal** (`refill=on` or `c4_station=off`) raises `% solved` the most for `bt_mrv_fc`, with Δ points, Δ mean backtracks and median-time ratio. Add `summary.attrs["effort_toggles"]` with the same numbers for `modes=charge_only` and `partial_check=off`. Update the captions in `run_all.py` (~190–205) and `ui/experiments_view.py` (~150–160). (MS11 prompt §4.5) | Expected: `hardest_constraint.toggle == "refill"`, Δ = +66.7 points |
| 4 | `experiments/exp4p_ablation.py:351`, `:524`; `experiments/run_all.py:196`, `:204`; `ui/experiments_view.py:155` | The unit `đ%` is unclear in Vietnamese text. | Write percentage-point changes as `+66,7 điểm %` (or `+66.7 điểm %`), consistently in charts, README and UI. | `grep -n "đ%" experiments ui` → no matches |
| 5 | `results/exp3p_*`, `results/exp4p_*`, `results/README.md` | Outputs must reflect rows 1–4. | Re-run the full Exp 3+ and Exp 4+ and regenerate `results/README.md` (`uv run python -m experiments.run_all --reuse-base` is fine; Exp 1+ and Exp 2+ may then differ only in time columns). The README states the skipped-draw counts and the hardest constraint with numbers. Re-inspect the 4 PNGs. | Paste the new Exp 3+/4+ README sections into the hand-off |

Tests to add (`tests/test_experiments.py`):
- Exp 3+ and Exp 4+ quick: every random instance in the raw CSV is Base-feasible (rebuild it from its
  `seed` and solve the Base CSP).
- Exp 4+ quick, per instance and method, ignoring pairs where either run timed out: removing a
  constraint never loses feasibility (`refill=on` and `c4_station=off` are solved whenever `default`
  is), and `modes=charge_only` is never solved when `default` is infeasible. `partial_check=off` has
  the same status as `default`.
- `summary.attrs["hardest_constraint"]["toggle"] ∈ {"refill", "c4_station"}`; `skipped_base_infeasible`
  is present and ≥ 0 for both modules.

Constraints:
- Do not change anything unrelated to these rows. Exp 1+, Exp 2+ and the generators stay as they are.
- Do not weaken, skip or delete tests; do not change expected numbers.
- Keep `uv run pytest` under about 60 s and report the time.
- If you disagree with a row, do not "fix" it — explain why under "Questions" in the hand-off.
