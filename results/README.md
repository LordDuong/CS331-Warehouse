# Experiment results

- **Mode:** full
- **Base seed:** `0`
- **Command:** `uv run python -m experiments.run_all --seed 0`

## Exp 1 — Search on random grids (5 algorithms)

- **Rows:** `3150` (saved results).
- **Files:** `exp1_search_raw.csv`, `exp1_search_summary.csv`, `exp1_search_expanded.png`, `exp1_search_cost_ratio.png`, `exp1_search_time.png`
- UCS and A* mismatches: `0`; unreachable cases detected: `100.0%`.
- Largest weighted grid (50×50): A* expands `333.64` nodes on average, UCS `1234.74` (`3.70×` more).

## Exp 2 — Standard CSP (3 solvers)

- **Rows:** `1440` (saved results).
- **Files:** `exp2_csp_raw.csv`, `exp2_csp_summary.csv`, `exp2_csp_calls.png`, `exp2_csp_time.png`, `exp2_csp_status.png`
- Status disagreements between solvers: `0`; timeouts: `2`.
- Lowest solved share over all settings: `23.3%`.
- Most recursive calls: `bt` = `1719325` vs `bt_mrv_fc` = `991564`.

## Exp 3 — Extended CSP (3 solvers)

- **Rows:** `1080` (saved results).
- **Files:** `exp2p_energy_csp_raw.csv`, `exp2p_energy_csp_summary.csv`, `exp2p_energy_csp_calls.png`, `exp2p_energy_csp_time.png`, `exp2p_energy_csp_status.png`, `exp2p_energy_csp_diagnosis.png`
- Status disagreements between solvers: `0`; timeouts: `6`.
- Median calls over all runs: `bt` = `27.0`, `bt_mrv_fc` = `14.0` (means: `10223.4` vs `105.7`).
- Diagnoses of infeasible runs (`bt_mrv_fc`): `{'task_time_or_base': 1, 'task_battery': 4, 'base_infeasible': 45, 'chain_battery': 28}`.

## Exp 4 — Battery size, fleet size and shared stations

- **Rows:** `3324` (saved results).
- **Files:** `exp3p_battery_raw.csv`, `exp3p_battery_summary.csv`, `exp3p_battery_threshold.png`, `exp3p_battery_hardness.png`, `exp3p_battery_fleet.png`, `exp3p_battery_sharing.png`
- Standard-infeasible draws skipped per part: `A=6, B=0, C=0`.
- Part A, `30` Standard-feasible instances: disagreements `0`; hardest region (`bt_mrv_fc`): `α = 1.75` (per solver: `{'bt': 1.75, 'bt_mrv': 1.75, 'bt_mrv_fc': 1.75}`).
- Part A, demo thresholds: `demo-no-station-27`=infeasible, `demo-no-station-28`=solved, `demo-station-x1`=solved, `demo-station-x2`=solved, `demo-station-x3`=infeasible.
- Part B, 6 tasks / 4 slots: 1 robot is Standard-infeasible in `100%` of cases; 2 robots need a median battery of `3.25×` (0 stations) and `≤2.75×` (2 stations); 3 robots need `2.25×` (0 stations).
- Part C, 1 station for 2 robots (`α=1.5`): solved share from `85.0%` (`N=2`) to `0.0%` (`N=6`); means over `N`: 1 station `33.0%`, 2 stations `43.0%`, fast charging `ρ=2` `36.0%`.
