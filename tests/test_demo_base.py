"""Kiểm thử kịch bản demo Base trong warehouse/demo.py (MS03 §5)."""

from __future__ import annotations

import pytest

from tests.base_checks import assert_valid_base_plan
from warehouse.csp import METHODS
from warehouse.demo import BASE_STEPS, DemoStep, base_default
from warehouse.instance_io import dumps
from warehouse.planner import plan_base, round_trip_table


def test_base_default_loads_demo_instance() -> None:
    """base_default() nạp đúng data/assignment_instance.json độc lập với thư mục làm việc."""
    inst = base_default()
    assert inst.name == "assignment_instance"
    assert inst.slots == (16, 12, 16)
    assert [r.id for r in inst.robots] == ["R1", "R2"]
    assert [t.id for t in inst.tasks] == ["A", "B", "C", "D"]
    assert not inst.energy_enabled


def test_base_steps_ids_and_metadata() -> None:
    """BASE_STEPS chứa đủ 5 bước demo Base chuẩn và bước nạp kho thứ hai theo đúng thứ tự."""
    assert [step.id for step in BASE_STEPS] == [
        "base-1",
        "base-2",
        "base-3",
        "base-4a",
        "base-4b",
        "base-5",
    ]
    for step in BASE_STEPS:
        assert step.title
        assert step.note


@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("step", BASE_STEPS, ids=lambda s: s.id)
def test_base_steps_match_expectations_all_methods(step: DemoStep, method: str) -> None:
    """Mọi bước trong BASE_STEPS cho đúng status, diagnosis.code và tasks với cả 3 phương pháp."""
    default = base_default()
    default_snapshot = dumps(default)

    inst = step.apply(default)
    assert dumps(default) == default_snapshot

    plan = plan_base(inst, algo="astar", method=method)
    assert plan.status == step.expect_status

    if step.expect_status == "solved":
        assert_valid_base_plan(inst, plan)
        assert plan.diagnosis is None
    else:
        assert plan.diagnosis is not None
        assert plan.diagnosis.code == step.expect_code
        assert plan.diagnosis.tasks == step.expect_tasks


@pytest.mark.parametrize("method", METHODS)
def test_base_4a_r1_has_no_task_in_slot_2(method: str) -> None:
    """Ở bước base-4a, R1 nghỉ ở Slot 2 nên không có task nào được gán vào (R1, 2)."""
    step_4a = next(step for step in BASE_STEPS if step.id == "base-4a")
    inst = step_4a.apply(base_default())
    plan = plan_base(inst, algo="astar", method=method)

    assert_valid_base_plan(inst, plan)
    r1_slot2 = [row for row in plan.timetable if row.robot == "R1" and row.slot == 2]
    assert len(r1_slot2) == 1
    assert r1_slot2[0].activity == "idle"
    assert r1_slot2[0].task_id is None
    assert r1_slot2[0].mode == "none"


def test_base_5_loads_a_different_map_with_expected_round_trips() -> None:
    """Bước base-5 thay cả kho: bản đồ khác kho mặc định, thời gian đi-về đúng như đã tính."""
    default = base_default()
    inst = next(step for step in BASE_STEPS if step.id == "base-5").apply(default)
    assert (len(inst.grid), len(inst.grid[0])) == (10, 12)
    assert inst.grid != default.grid

    plan = plan_base(inst, algo="astar", method="bt_mrv_fc")
    trips = {row["task"]: row["round_trip"] for row in round_trip_table(inst, plan.legs)}
    assert trips == {"A": 26, "B": 20, "C": 16, "D": 28, "E": 20, "F": 12, "G": 20}
