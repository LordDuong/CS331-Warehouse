"""Kiểm thử kịch bản demo Tab 2 Base + pin và các mốc ngưỡng trong warehouse/demo.py (MS09 §5)."""

from __future__ import annotations

import pytest

from tests.schedule_validator import validate_plan
from warehouse.csp import METHODS
from warehouse.demo import ENERGY_CHECKPOINTS, ENERGY_STEPS, DemoStep, energy_default
from warehouse.instance_io import dumps
from warehouse.planner import diagnose, diagnose_detail, plan_energy


def test_energy_default_loads_demo_instance() -> None:
    """energy_default() nạp đúng data/assignment_energy.json độc lập với thư mục làm việc."""
    inst = energy_default()
    assert inst.name == "assignment_energy"
    assert inst.slots == (16, 12, 16)
    assert [r.id for r in inst.robots] == ["R1", "R2"]
    assert all(r.B_max == 26 and r.b0 == 26 for r in inst.robots)
    assert [t.id for t in inst.tasks] == ["A", "B", "C", "D"]
    assert inst.energy_enabled
    assert [s.id for s in inst.active_stations()] == ["K"]


def test_energy_steps_and_checkpoints_metadata() -> None:
    """ENERGY_STEPS gồm đủ 7 bước chuẩn và ENERGY_CHECKPOINTS gồm đủ 5 mốc ngưỡng."""
    assert [step.id for step in ENERGY_STEPS] == [
        "energy-1",
        "energy-2",
        "energy-3",
        "energy-4",
        "energy-5",
        "energy-6a",
        "energy-6b",
    ]
    assert [cp.id for cp in ENERGY_CHECKPOINTS] == [
        "no-station-27",
        "no-station-28",
        "station-x1",
        "station-x2",
        "station-x3",
    ]
    for item in (*ENERGY_STEPS, *ENERGY_CHECKPOINTS):
        assert item.title
        assert item.note


@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("step", ENERGY_STEPS, ids=lambda s: s.id)
def test_energy_steps_match_expectations_all_methods(step: DemoStep, method: str) -> None:
    """Mọi bước trong ENERGY_STEPS khớp status/code/tasks/no_stations với cả 3 phương pháp CSP."""
    default = energy_default()
    snapshot = dumps(default)

    inst = step.apply(default)
    assert dumps(default) == snapshot

    plan = plan_energy(inst, algo="astar", method=method)
    assert plan.status == step.expect_status

    if step.expect_status == "solved":
        assert plan.diagnosis is None
        assert validate_plan(inst, plan) == []
    else:
        assert plan.diagnosis is not None
        assert plan.diagnosis.code == step.expect_code
        assert plan.diagnosis.tasks == step.expect_tasks
        assert plan.diagnosis.no_stations is step.expect_no_stations
        detail = diagnose_detail(inst, plan.legs, method, 10)
        assert diagnose(inst, plan.legs, method, 10) == detail.message == plan.diagnosis.message


@pytest.mark.parametrize("checkpoint", ENERGY_CHECKPOINTS, ids=lambda c: c.id)
def test_energy_checkpoints_match_bt_mrv_fc(checkpoint: DemoStep) -> None:
    """Mọi mốc trong ENERGY_CHECKPOINTS khớp kết quả kỳ vọng với bt_mrv_fc."""
    default = energy_default()
    snapshot = dumps(default)

    inst = checkpoint.apply(default)
    assert dumps(default) == snapshot

    plan = plan_energy(inst, algo="astar", method="bt_mrv_fc")
    assert plan.status == checkpoint.expect_status

    if checkpoint.expect_status == "solved":
        assert plan.diagnosis is None
        assert validate_plan(inst, plan) == []
    else:
        assert plan.diagnosis is not None
        assert plan.diagnosis.code == checkpoint.expect_code
        assert plan.diagnosis.tasks == checkpoint.expect_tasks
        assert plan.diagnosis.no_stations is checkpoint.expect_no_stations
        detail = diagnose_detail(inst, plan.legs, "bt_mrv_fc", 10)
        assert (
            diagnose(inst, plan.legs, "bt_mrv_fc", 10) == detail.message == plan.diagnosis.message
        )
