"""Tests for the plan checks and robot positions."""

from __future__ import annotations

import ast
from dataclasses import replace
from pathlib import Path

import pytest

from ui.timeline import robot_positions
from ui.validation import base_checks
from warehouse import instance_io
from warehouse.demo import BASE_STEPS, base_default
from warehouse.planner import plan_base, with_robot_availability, with_slot_length, with_task

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_validation_module_is_independent_of_csp_and_planner() -> None:
    val_path = REPO_ROOT / "ui" / "validation.py"
    tree = ast.parse(val_path.read_text(encoding="utf-8"), filename=str(val_path))

    forbidden = {"scheduling", "csp", "planner"}
    violations: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if any(part in forbidden for part in alias.name.split(".")):
                    violations.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if any(part in forbidden for part in mod.split(".")):
                violations.append(mod)
            for alias in node.names:
                if alias.name in forbidden:
                    violations.append(f"{mod}.{alias.name}")
    assert not violations


def test_base_checks_demo_default_all_six_ok() -> None:
    inst = base_default()
    plan = plan_base(inst)
    assert plan.status == "solved"

    checks = base_checks(inst, plan)
    assert [c.label for c in checks] == [
        "Every task is assigned exactly once",
        "No robot does two tasks in one slot",
        "Correct slot window and eligible robot",
        "Robots only work in their available slots",
        "Precedence is respected",
        "Round trips fit their slots",
    ]
    assert all(c.ok for c in checks)


def test_base_checks_non_solved_plans_return_empty() -> None:
    inst = base_default()
    step3 = next(s for s in BASE_STEPS if s.id == "base-3")
    infeas_inst = step3.apply(inst)
    infeas_plan = plan_base(infeas_inst)
    assert infeas_plan.status == "infeasible"
    assert base_checks(infeas_inst, infeas_plan) == []

    timeout_plan = plan_base(inst, time_limit_s=0)
    assert timeout_plan.status == "timeout"
    assert base_checks(inst, timeout_plan) == []


def test_base_checks_tampered_inputs_fail_exact_single_check() -> None:
    inst = base_default()
    plan = plan_base(inst)
    assert plan.status == "solved"

    tt_missing_c = tuple(
        replace(row, activity="idle", task_id=None)
        if row.activity == "task" and row.task_id == "C"
        else row
        for row in plan.timetable
    )
    checks_1 = base_checks(inst, replace(plan, timetable=tt_missing_c))
    assert [c.ok for c in checks_1] == [False, True, True, True, True, True]
    assert "C" in checks_1[0].detail

    tt_dup_r1 = tuple(
        replace(row, robot="R1") if row.activity == "task" and row.task_id == "D" else row
        for row in plan.timetable
    )
    checks_2 = base_checks(inst, replace(plan, timetable=tt_dup_r1))
    assert [c.ok for c in checks_2] == [True, False, True, True, True, True]
    assert "R1" in checks_2[1].detail

    inst_win = with_task(inst, "A", window=(2, 3))
    checks_3 = base_checks(inst_win, plan)
    assert [c.ok for c in checks_3] == [True, True, False, True, True, True]
    assert "A" in checks_3[2].detail

    inst_avail = with_robot_availability(inst, "R1", [2, 3])
    checks_4 = base_checks(inst_avail, plan)
    assert [c.ok for c in checks_4] == [True, True, True, False, True, True]
    assert "R1" in checks_4[3].detail

    inst_after = with_task(inst, "D", after=["B"])
    checks_5 = base_checks(inst_after, plan)
    assert [c.ok for c in checks_5] == [True, True, True, True, False, True]
    assert "D" in checks_5[4].detail and "B" in checks_5[4].detail

    inst_slot = with_slot_length(inst, 1, 15)
    checks_6 = base_checks(inst_slot, plan)
    assert [c.ok for c in checks_6] == [True, True, True, True, True, False]
    assert "A" in checks_6[5].detail


def test_robot_positions_demo_default_verified_timestamps() -> None:
    inst = base_default()
    plan = plan_base(inst)
    assert plan.status == "solved"

    assert robot_positions(inst, plan, 0) == {"R1": (3, 4), "R2": (3, 4)}
    assert robot_positions(inst, plan, 8) == {"R1": (7, 4), "R2": (7, 8)}

    pos_20 = robot_positions(inst, plan, 20)
    assert pos_20["R2"] == (4, 7)

    assert robot_positions(inst, plan, 22) == {"R1": (5, 8), "R2": (4, 5)}
    assert robot_positions(inst, plan, 44) == {"R1": (3, 4), "R2": (3, 4)}
    assert robot_positions(inst, plan, 100) == {"R1": (3, 4), "R2": (3, 4)}


def test_robot_positions_slow_cell_timing_and_edge_cases() -> None:
    inst = base_default()
    step3 = next(s for s in BASE_STEPS if s.id == "base-3")
    infeas_inst = step3.apply(inst)
    infeas_plan = plan_base(infeas_inst)
    assert robot_positions(infeas_inst, infeas_plan, 5) == {"R1": (3, 4), "R2": (3, 4)}

    slow_inst = instance_io.from_dict(
        {
            "name": "slow_timeline",
            "grid": [".~."],
            "depot": [0, 0],
            "slots": [14],
            "robots": [{"id": "R1", "available": [1]}],
            "tasks": [{"id": "T1", "pickup": [0, 2]}],
        }
    )
    slow_plan = plan_base(slow_inst)
    assert slow_plan.status == "solved"
    assert robot_positions(slow_inst, slow_plan, 0) == {"R1": (0, 0)}
    assert robot_positions(slow_inst, slow_plan, 4) == {"R1": (0, 0)}
    assert robot_positions(slow_inst, slow_plan, 5) == {"R1": (0, 1)}
    assert robot_positions(slow_inst, slow_plan, 6) == {"R1": (0, 2)}
    assert robot_positions(slow_inst, slow_plan, 10) == {"R1": (0, 2)}
    assert robot_positions(slow_inst, slow_plan, 11) == {"R1": (0, 1)}
    assert robot_positions(slow_inst, slow_plan, 12) == {"R1": (0, 0)}

    with pytest.raises(ValueError):
        robot_positions(slow_inst, slow_plan, 1.5)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        robot_positions(slow_inst, slow_plan, True)
