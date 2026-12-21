# MS13 (optional) — MAC with AC-3 (module M3 extension)

> Optional; first item to cut (spec §17). Only start when the architect says so.
> New Antigravity conversation (Planning mode): `Execute @docs/antigravity/prompts/MS13-optional-mac-ac3.md`

## 0. Read first

- `AGENTS.md` (R11: this milestone is the one allowed **additive** change to the frozen `csp.py`).
- `docs/ARCHITECTURE.md` §5.4 (MAC note), §6 (C7, C8).
- `docs/spec/SPEC-base-pin.md` §8.6 ("MAC/AC-3 (tùy chọn)"), §16.2 (Exp 2+ mentions MAC).
- `docs/spec/ASSIGNMENT.md` — Module 2 ("MAC using AC-3 is optional").

## 1. Preconditions

MS12 approved (or the architect explicitly schedules MS13 earlier); all tests green.

## 2. Goal

Add method `"mac"`: backtracking + MRV + Maintaining Arc Consistency with AC-3 over **binary**
constraints, plus the same global-check filtering as forward checking. Global checks are never put in
the arc queue (spec §8.6).

## 3. Files you may create/modify

`warehouse/csp.py` (additive), `tests/test_csp.py` (extend), `tests/test_brute_force_agreement.py`
(extend), `experiments/exp2_csp.py` and `experiments/exp2p_energy_csp.py` (add the method),
`ui/state.py` (sidebar option "Backtracking + MRV + MAC (AC-3)"), `results/exp2_*`, `results/exp2p_*`,
`results/exp3p_*`, `results/README.md` (re-run), `web/index.html` (add
`<option value="mac">` to `#global-method`; the web page passes the method straight to `bridge.plan`),
`docs/milestones/MS13-handoff.md`. After changing `warehouse/csp.py`, rebuild the web bundle
(`uv run python web/build.py`).

Note (MS11, revised 21/12/2026): `exp2p_energy_csp` and `exp3p_battery` (Part A) take their method list from
`warehouse.csp.METHODS`, so adding `"mac"` adds it to both without code changes. `exp2_csp` has a
fixed list and needs the edit. Exp 1+ and Exp 4+ no longer exist. Re-run all three in full and regenerate `results/README.md`
(`uv run python -m experiments.run_all`).

## 4. Specification

- `METHODS = ("bt", "bt_mrv", "bt_mrv_fc", "mac")`. Selection for `mac` = MRV as in `bt_mrv_fc`.
- After assigning `var = val`: `nd[var] = [val]`; run the global-check filtering of FORWARD_CHECK;
  then AC-3 with the queue initialised to arcs `(Z, var)` for every unassigned binary neighbour `Z` of
  `var`; `REVISE(Z, X)` removes values of `Z` with no support in `nd[X]`; when `Z` is revised, enqueue
  `(W, Z)` for unassigned neighbours `W ≠ X`. Wipe-out ⇒ try the next value. Counting conventions
  unchanged (§14.4, C7).
- The behaviour and the counts of `bt`, `bt_mrv`, `bt_mrv_fc` must not change (the hand-traced count
  tests of MS02 stay green unchanged).

## 5. Required tests

- Hand-traced triangle 2-colouring: `mac` infeasible with `calls ≤ 3`; global sum ≤ 3: solved.
- `mac` agrees with the other methods on n-queens 1..8, map colouring, all Base and battery demo
  cases, and the slow brute-force agreement suite (seeds 0..319).
- Exp 2 and Exp 2+ include `mac`; their quick runs keep `status_disagreements == 0`.
- `tests/test_csp.py::test_unknown_method_raises_value_error` lists `"mac"` among the invalid names.
  Remove `"mac"` from that list (it becomes valid) and add a test that `solve(..., "mac")` runs. This
  is the only change allowed to an existing MS02 test; it is not a weakening.

## 6. Definition of Done

```bash
uv run ruff format . && uv run ruff check . && uv run pytest && uv run pytest -m slow
uv run python -m experiments.exp2_csp && uv run python -m experiments.exp2p_energy_csp
```

## 7. Hand-off

Write `docs/milestones/MS13-handoff.md` (MAC vs FC numbers from Exp 2/2+), then stop.
