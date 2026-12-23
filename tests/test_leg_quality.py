"""Tests for leg quality and the five-algorithm comparison."""

from __future__ import annotations

import json

import pytest

from ui.leg_quality import ALGO_ORDER, compare_plans, leg_quality, plan_summary_row
from warehouse import generator
from warehouse.demo import base_default, energy_default
from warehouse.search import build_leg_table


def test_ucs_and_astar_zero_extra_minutes_and_no_triangle_violations_on_seeds_0_39() -> None:
    for seed in range(40):
        inst = generator.energy_instance(seed, n_stations=2)
        opt_legs = build_leg_table(inst, "astar")
        for algo in ("ucs", "astar"):
            legs = opt_legs if algo == "astar" else build_leg_table(inst, algo)
            q = leg_quality(inst, legs, algo, optimal_legs=opt_legs)
            assert q["algo"] == algo
            assert q["optimal"] is True
            assert q["extra_minutes"] == 0
            assert q["n_triangle_violations"] == 0
            assert q["triangle_violations"] == []


def test_triangle_violation_instance_counts_match_architecture_11_1() -> None:
    counts = {algo: 0 for algo in ("bfs", "dfs", "greedy", "ucs")}
    for seed in range(40):
        inst = generator.energy_instance(seed, n_stations=2)
        opt_legs = build_leg_table(inst, "astar")
        for algo in counts:
            legs = build_leg_table(inst, algo)
            q = leg_quality(inst, legs, algo, optimal_legs=opt_legs)
            assert len(q["triangle_violations"]) <= 20
            if q["n_triangle_violations"] > 0:
                counts[algo] += 1

    assert counts == {"bfs": 15, "dfs": 19, "greedy": 20, "ucs": 0}


def test_compare_plans_returns_keys_in_algo_order() -> None:
    base_plans = compare_plans(base_default(), "base", "bt_mrv_fc", 10.0)
    assert tuple(base_plans.keys()) == ALGO_ORDER

    energy_plans = compare_plans(energy_default(), "energy", "bt_mrv_fc", 10.0)
    assert tuple(energy_plans.keys()) == ALGO_ORDER

    with pytest.raises(ValueError):
        compare_plans(base_default(), "energy", "bt_mrv_fc", 10.0)

    with pytest.raises(ValueError):
        compare_plans(base_default(), "invalid", "bt_mrv_fc", 10.0)


def test_plan_summary_row_keys_and_unsolved_none_rule() -> None:
    inst = energy_default()
    opt_legs = build_leg_table(inst, "astar")
    plans = compare_plans(inst, "energy", "bt_mrv_fc", 10.0)

    expected_keys = {
        "algo",
        "optimal",
        "status",
        "diagnosis_code",
        "diagnosis_tasks",
        "diagnosis_message",
        "n_assigned",
        "travel_minutes",
        "charge_minutes",
        "n_charges",
        "extra_minutes",
        "n_triangle_violations",
        "round_trips",
        "calls",
        "backtracks",
        "time_ms",
    }

    for algo in ALGO_ORDER:
        plan = plans[algo]
        q = leg_quality(inst, plan.legs, algo, optimal_legs=opt_legs)
        row = plan_summary_row(inst, "energy", algo, plan, q)
        assert set(row.keys()) == expected_keys
        assert json.loads(json.dumps(row, ensure_ascii=False)) == row

        if plan.status == "solved":
            assert row["optimal"] is True
            assert row["diagnosis_code"] is None
            assert row["diagnosis_tasks"] == []
            assert row["diagnosis_message"] is None
            assert row["n_assigned"] == len(inst.tasks)
            assert isinstance(row["travel_minutes"], int) and row["travel_minutes"] > 0
            assert isinstance(row["charge_minutes"], int) and row["charge_minutes"] >= 0
            assert isinstance(row["n_charges"], int) and row["n_charges"] >= 0
        else:
            assert row["travel_minutes"] is None
            assert row["charge_minutes"] is None
            assert row["n_charges"] is None
            assert row["n_assigned"] == 0
            assert row["diagnosis_code"] == "task_time_or_base"
