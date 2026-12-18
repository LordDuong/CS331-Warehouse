# Fix request — MS17, round 1

> Send `Execute @docs/antigravity/fixes/MS17-fix-1.md` in the **same** Antigravity conversation that
> implemented MS17.

Re-read `AGENTS.md`. Stay within the file list of `docs/antigravity/prompts/MS17-exp5p-fleet-sizing.md` (§3).

The architect's review found the defects below. Fix **all** of them, add a regression test for each
(unless the row says "test exists"), re-run the Definition of Done, then append a section
`## Fix round 1` to `docs/milestones/MS17-handoff.md` (what changed per defect + DoD output). Then stop.

Context:

- The review re-ran the DoD: 515 passed; ruff is clean; two quick runs gave 145 identical rows with 0
  timeouts; the web card renders.
- The review also checked the full-run CSV:
  - Part D: UCS = A* on every (instance, α);
  - Part A: there is **no** case where a configuration with more stations or more robots is *proven*
    infeasible at an α where a configuration with fewer of them is solved. The data is sound.
- What remains is how Part A is **reported**.

| # | Where (file:line) | Problem | Expected behaviour (spec/ARCHITECTURE reference) | Evidence (command / output) |
|---|---|---|---|---|
| 1 | `README.md:194` ("Quy mô đội robot & pin"); `web/content/qa.json` `ms17-q1` | Part A medians are given as exact values. Many of them are upper bounds: k=2 s=1 has 11/20, k=2 s=2 has 18/20, k=3 s=2 has 15/20 and k=4 s=0 has 12/20 `scan_upper_bound` scans. The recommendation sentence rests on these numbers, and a defence examiner can ask about it. | Each number that comes from a (k, s) with `n_upper_bound > 0` is written as an upper bound (e.g. "≤ 2,75×"), with the count "(x/20 lần quét là cận trên do timeout 3 s)". Add one sentence: with stations, the true minimum can only be lower, so the station benefit is, if anything, under-estimated. Keep every other number. Apply the same wording in `ms17-q1`. | `n_upper_bound` column of `results/exp5p_fleet_summary.csv`, part A; hand-off §5.3 |
| 2 | `experiments/exp5p_fleet.py` (`_plot_fleet`, from line 1049) | The `fleet` chart shows medians that are mostly upper bounds and does not say so. | Mark each (k, s) point with `n_upper_bound > 0`, e.g. a hollow marker or an annotation "≤" plus the count. Add a footnote under the chart: "≤: trung vị gồm lần quét có timeout (cận trên)". Regenerate only `results/exp5p_fleet_fleet.png` from the existing raw CSV; do **not** re-run the full experiment. A small `plot(pd.read_csv(...))` call is fine. Do not commit a script for it. | `results/exp5p_fleet_fleet.png` has no upper-bound marking |
| 3 | `experiments/run_all.py:274`–`286` (Part A highlight) | The highlight sentence quotes the medians without the upper-bound caveat. | When the quoted (k, s) has `n_upper_bound > 0`, prefix the value with `≤`. Then regenerate `results/README.md` from the existing CSVs **without re-running the full experiment**. If `--only` always re-runs its modules, add the smallest option that only rebuilds the README (for example `--only` with an empty module list, or `--readme-only`), or explain in the hand-off how you regenerated it. No other `results/` file may change except `exp5p_fleet_fleet.png`. | `results/README.md` sentence 1 |
| 4 | `experiments/run_all.py:286` (`"Với 6 task / 4 slot: "`) and `:318` (`` "Đặt trạm (`α=1.5`)" ``) | These are hard-coded numbers in a highlight sentence. Prompt §4.7 says no number in these sentences may be hard-coded. | Take `n_tasks`, `n_slots` (part A) and `alpha` (part C) from the raw CSV rows. Format the α as the other sentences do. | `grep -n "6 task / 4 slot\|α=1.5" experiments/run_all.py` |
| 5 | `docs/milestones/MS17-handoff.md` §7 or §8 | Not reported: in 12 (instance, k, s) cells, the recorded min α with 2 stations is **higher** than with 0 or 1 station (e.g. seed 500001 k=3: s=0 2.25, s=2 2.75). All 12 are `scan_upper_bound` scans, so a timeout explains them; they are not a model error. | List the 12 cases under Known issues, with this explanation. This is a hand-off change only; no test is needed. | The review's check over `results/exp5p_fleet_raw.csv` part A, (seed, k, s) min α vs. s' > s |

Regression tests:

- #3, #4: a test of `_extract_highlights` (or the function you factor out) on a small hand-made summary/raw
  frame:
  - with `n_upper_bound > 0`, the sentence contains `≤`;
  - with `n_tasks = 5` the sentence says `5 task`;
  - with a Part C α of `2.0`, the sentence shows that α.
- #2: assert that `plot` still returns 4 figures (test exists). Asserting the marker is optional.
- #1: a static check that the `ms17-q1` answer contains `≤`.

Constraints:

- Do not change anything unrelated to these rows.
- Do not weaken, skip or delete tests; do not change expected numbers.
- Do not re-run the full Exp 5+ (the data is accepted as is).
- If you disagree with a row, do not "fix" it — explain why under "Questions" in the hand-off.
