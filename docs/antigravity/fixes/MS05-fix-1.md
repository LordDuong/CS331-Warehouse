# Fix request — MS05, round 1

> Send in the **same** Antigravity conversation that implemented MS05:
> `Execute @docs/antigravity/fixes/MS05-fix-1.md`

Re-read `AGENTS.md`. Stay within the file list of `docs/antigravity/prompts/MS05-generator-exp1-exp2.md`
(§3). This round needs only `warehouse/generator.py`, `experiments/exp2_csp.py`,
`tests/test_generator.py`, `tests/test_experiments.py`, `results/exp2_csp_*.csv|png` and
`docs/milestones/MS05-handoff.md`.

The architect's review found the defects below. They come from the architect's own design in the
MS05 prompt, not from your code: everything else passed (quick runs reproducible, full Exp 1
reproducible, UI quick button works). Fix all rows, add the regression tests, re-run the Definition of
Done and the full Exp 2, then append a section `## Fix round 1` to `docs/milestones/MS05-handoff.md`
(what changed, new key numbers, DoD output). Then stop.

**Spec change, already made by the architect.** `docs/ARCHITECTURE.md` §5.8 and the MS05 prompt §4.1,
§4.4 and §5 now describe the new slot rule, the new `high` level and the new summary columns. Re-read
them. This also answers your question in §9 of the hand-off.

| # | Where (file:line) | Problem | Expected behaviour (spec/ARCHITECTURE reference) | Evidence (command / output) |
|---|---|---|---|---|
| 1 | `warehouse/generator.py:275–276` (`base_instance`, slot lengths) | `L_j = round trip of a random task + randint(0, 4)`: slots are often too short for the longer tasks, so many tasks lose every slot before search. In the full Exp 2, 58.5% of instances are infeasible with `calls = 0`, and at level `high` with 8 or more tasks no instance is feasible. The brief asks for "enough slots to permit some feasible instances". | Every slot: `L_j = max_rt + rng.randint(0, 4)`, where `max_rt` is the largest UCS round trip (legs as now). Every task then fits every slot by length. Keep the rest of the generator unchanged (same seed ⇒ same `dumps`). Update the docstring (ARCHITECTURE §5.8). | The command below prints `share calls=0: 0.585` and solved counts of 0 for every `high` point with 8+ tasks. |
| 2 | `experiments/exp2_csp.py:63–66` (`LEVEL_PARAMS["high"]`) | Even after row 1, `(0.4, 0.5, 0.4)` leaves almost no feasible instance at 10–12 tasks. | `high = (0.25, 0.4, 0.3)`; `low` unchanged `(0.1, 0.2, 0.1)` (MS05 prompt §4.4). The architect simulated rows 1 + 2 with 30 seeds per point: feasible share `low` 70–97%, `high` 23–63%, very few instances decided before search, full run ≈ 1.5 min. | — |
| 3 | `experiments/exp2_csp.py` (`run`, `summarize`, `main`) | Medians alone hide the heavy tail (`bt` reaches 651,131 calls) and how many instances are decided without search. | Raw extra column `empty_domains` = number of tasks whose CSP domain is empty before search (from `csp.domains`, computed outside timing; add it to `EXTRA_COLUMNS`). Summary adds `share_trivial` (share of instances with `empty_domains > 0`), `mean_calls` and `max_calls` per (family value, level, method); keep every existing column. `main` also prints the smallest `share_solved` over all data points. | — |
| 4 | `results/exp2_csp_*` | The committed Exp 2 outputs come from the old design. | Re-run the full Exp 2 (`uv run python -m experiments.exp2_csp`) and keep the new outputs in `results/`. Exp 1 does not use `base_instance`, so leave its results untouched. | — |

Evidence command (rows 1–2):

```bash
uv run python -c "import pandas as pd; d = pd.read_csv('results/exp2_csp_raw.csv'); b = d[d.algo_or_method == 'bt']; print('share calls=0:', round((b.calls == 0).mean(), 3)); print(b.groupby(['family', 'n_tasks', 'n_robots', 'level']).status.apply(lambda s: int((s == 'solved').sum())).to_string())"
```

Regression tests:

- `tests/test_generator.py`: for several seeds and shapes (for example `n_tasks` 4, 8, 12 with 2 robots,
  and 8 tasks with 3 robots), every task's UCS round trip ≤ every slot length. Keep the existing tests,
  including "30 default seeds give at least one solved and one infeasible instance".
- `tests/test_experiments.py`: the quick Exp 2 raw frame has column `empty_domains`; its summary has
  `share_trivial`, `mean_calls` and `max_calls`; `LEVEL_PARAMS["high"] == (0.25, 0.4, 0.3)`. Keep the
  determinism and `status_disagreements == 0` checks.

Acceptance for the full Exp 2 (report in `## Fix round 1`):

- `status_disagreements == 0`;
- every (family value, level) point has `share_solved > 0`, and both `solved` and `infeasible` appear
  in the run;
- a table per point: `share_solved`, `share_trivial`, median / mean / max calls per method, number of
  timeouts;
- the wall-clock time of the full run.

Definition of Done:

```bash
uv run ruff format . && uv run ruff check . && uv run pytest
uv run python -m experiments.exp2_csp --quick
uv run python -m experiments.exp2_csp
```

Constraints:

- Do not change anything unrelated to these rows.
- Do not weaken, skip or delete tests; do not change expected numbers of other milestones.
- Do not edit architect-owned files (R10).
- If you disagree with a row, do not "fix" it — explain why under "Questions" in the hand-off.
