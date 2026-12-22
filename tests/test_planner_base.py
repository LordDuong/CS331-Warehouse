"""Kiểm thử bộ lập kế hoạch Base, chẩn đoán, bảng round trip và hàm chỉnh sửa (MS03 §5)."""

from __future__ import annotations

import pytest

from tests.base_checks import assert_valid_base_plan
from warehouse.csp import METHODS
from warehouse.instance_io import InstanceError, dumps, from_dict
from warehouse.models import Instance, LegTable
from warehouse.planner import (
    explain_base_infeasibility,
    feasible_slots,
    plan_base,
    round_trip_table,
    with_cell,
    with_robot_availability,
    with_slot_length,
    with_task,
)
from warehouse.scheduling import build_base_csp, round_trip
from warehouse.search import build_leg_table


@pytest.mark.parametrize("method", METHODS)
def test_plan_base_demo_solved_all_methods(base_instance: Instance, method: str) -> None:
    """Kho mẫu giải được với cả 3 phương pháp CSP và đạt mọi bất biến Base."""
    plan = plan_base(base_instance, algo="astar", method=method)
    assert_valid_base_plan(base_instance, plan)

    assert len(plan.timetable) == len(base_instance.robots) * base_instance.m
    assert plan.stats["algo"] == "astar"
    assert plan.stats["method"] == method
    assert plan.stats["n_variables"] == 4
    assert plan.stats["n_values"] == 2 + 6 + 3 + 2
    assert plan.stats["calls"] >= 1
    assert plan.stats["backtracks"] >= 0
    assert plan.stats["time_ms"] >= 0.0
    assert plan.stats["legs_time_ms"] >= 0.0


def test_round_trip_table_demo(base_instance: Instance, base_legs: LegTable) -> None:
    """round_trip_table trên kho mẫu khớp đúng bảng đề bài (MS03 §5)."""
    table = round_trip_table(base_instance, base_legs)
    assert table == [
        {"task": "A", "outward": 8, "return": 8, "round_trip": 16, "feasible_slots": [1]},
        {"task": "B", "outward": 6, "return": 6, "round_trip": 12, "feasible_slots": [2, 3]},
        {"task": "C", "outward": 4, "return": 4, "round_trip": 8, "feasible_slots": [1, 2, 3]},
        {"task": "D", "outward": 8, "return": 8, "round_trip": 16, "feasible_slots": [1]},
    ]


def test_round_trip_table_unreachable_and_feasible_slots_cycle() -> None:
    """round_trip_table trả về None cho chặng không tới được; feasible_slots dừng trên chu trình."""
    unreachable_inst = from_dict(
        {
            "name": "unreachable_for_table",
            "grid": [".#."],
            "depot": [0, 0],
            "slots": [10],
            "robots": [{"id": "R1"}],
            "tasks": [{"id": "X", "pickup": [0, 2]}],
        }
    )
    legs_u = build_leg_table(unreachable_inst, "astar")
    assert round_trip_table(unreachable_inst, legs_u) == [
        {"task": "X", "outward": None, "return": None, "round_trip": None, "feasible_slots": []}
    ]

    cycle_inst = from_dict(
        {
            "name": "cycle_precedence",
            "grid": ["..."],
            "depot": [0, 0],
            "slots": [10, 10],
            "robots": [{"id": "R1"}, {"id": "R2"}],
            "tasks": [
                {"id": "T1", "pickup": [0, 1], "after": ["T2"]},
                {"id": "T2", "pickup": [0, 2], "after": ["T1"]},
            ],
        }
    )
    legs_c = build_leg_table(cycle_inst, "astar")
    assert feasible_slots(cycle_inst, legs_c) == {"T1": [], "T2": []}


_EMPTY_DOMAIN_HEADER = "No schedule is possible: some tasks have no valid (robot, slot) pair left."


def _assert_empty_domain_format(message: str, expected_tasks: int) -> None:
    """Kiểm tra định dạng nhiều dòng chuẩn của thông điệp task_domain_empty."""
    lines = message.splitlines()
    assert len(lines) == 1 + expected_tasks
    assert lines[0] == _EMPTY_DOMAIN_HEADER
    for line in lines[1:]:
        assert line.startswith("- Task ")
        assert line.endswith(".")
    assert ".;" not in message
    assert ".." not in message


@pytest.mark.parametrize("method", METHODS)
def test_slot_1_15_infeasible_all_methods(base_instance: Instance, method: str) -> None:
    """Đổi Slot 1 = 15 phút: vô nghiệm với cả 3 phương pháp, báo đúng cả A và D rỗng miền."""
    edited = with_slot_length(base_instance, 1, 15)
    plan = plan_base(edited, algo="astar", method=method)

    assert plan.status == "infeasible"
    assert plan.timetable == ()
    assert plan.routes == {}
    assert plan.diagnosis is not None
    assert plan.diagnosis.code == "task_domain_empty"
    assert plan.diagnosis.step is None
    assert plan.diagnosis.tasks == ("A", "D")
    expected_message = (
        "No schedule is possible: some tasks have no valid (robot, slot) pair left.\n"
        "- Task A: the round trip takes 16 min, longer than every usable slot "
        "in the window [1, 1]: "
        "Slot 1 (15 min).\n"
        "- Task D: the round trip takes 16 min, longer than every usable slot "
        "in the window [1, 2]: "
        "Slot 1 (15 min), Slot 2 (12 min)."
    )
    assert plan.diagnosis.message == expected_message
    _assert_empty_domain_format(plan.diagnosis.message, expected_tasks=2)
    assert "16" in plan.diagnosis.message
    assert "15" in plan.diagnosis.message
    assert "12" in plan.diagnosis.message


def test_durations_come_from_legs_not_hardcoded(base_instance: Instance) -> None:
    """Đặt kệ (6, 6) tăng round trip của A lên 20; mở Slot 1 = 20 thì giải được với A dài 20."""
    edited = with_slot_length(with_cell(base_instance, (6, 6), "#"), 1, 20)
    plan = plan_base(edited, algo="astar", method="bt_mrv_fc")
    assert_valid_base_plan(edited, plan)

    a_rows = [row for row in plan.timetable if row.task_id == "A"]
    assert len(a_rows) == 1
    assert a_rows[0].end - a_rows[0].start == 20


def test_figure2_and_legacy_instances_and_legacy_shelf_9_3(
    figure2_instance: Instance,
    legacy_instance: Instance,
) -> None:
    """Bản đồ Figure 2 và kho 10x10 cũ đều giải được; đặt kệ (9, 3) làm task C rỗng miền."""
    fig2_plan = plan_base(figure2_instance)
    assert_valid_base_plan(figure2_instance, fig2_plan)

    legacy_plan = plan_base(legacy_instance)
    assert_valid_base_plan(legacy_instance, legacy_plan)

    blocked_legacy = with_cell(legacy_instance, (9, 3), "#")
    blocked_plan = plan_base(blocked_legacy)
    assert blocked_plan.status == "infeasible"
    assert blocked_plan.diagnosis is not None
    assert blocked_plan.diagnosis.code == "task_domain_empty"
    assert blocked_plan.diagnosis.tasks == ("C",)
    assert round_trip(blocked_plan.legs, "C") == 22
    _assert_empty_domain_format(blocked_plan.diagnosis.message, expected_tasks=1)
    assert "22" in blocked_plan.diagnosis.message
    assert "20" in blocked_plan.diagnosis.message


def test_plan_base_with_bfs_is_infeasible_on_demo(base_instance: Instance) -> None:
    """Chạy plan_base với BFS trên kho mẫu cho kết quả vô nghiệm do A và D đều cần 24 phút."""
    plan = plan_base(base_instance, algo="bfs", method="bt_mrv_fc")
    assert plan.status == "infeasible"
    assert plan.diagnosis is not None
    assert plan.diagnosis.code == "task_domain_empty"
    assert plan.diagnosis.tasks == ("A", "D")
    assert round_trip(plan.legs, "A") == 24
    assert round_trip(plan.legs, "D") == 24
    assert "24" in plan.diagnosis.message


def test_plan_base_time_limit_zero_returns_timeout(base_instance: Instance) -> None:
    """time_limit_s=0 trả về status='timeout' và diagnosis.code='inconclusive'."""
    plan = plan_base(base_instance, algo="astar", method="bt_mrv_fc", time_limit_s=0)
    assert plan.status == "timeout"
    assert plan.timetable == ()
    assert plan.routes == {}
    assert plan.diagnosis is not None
    assert plan.diagnosis.code == "inconclusive"
    assert plan.diagnosis.step is None
    assert plan.diagnosis.tasks == ()
    assert plan.diagnosis.message


def test_explain_base_infeasibility_unreachable_availability_and_pairwise() -> None:
    """Kiểm tra đủ 3 nhóm lý do rỗng miền (no path, robot không sẵn sàng) và pairwise_conflict."""
    # 1. Không có đường tới ô lấy hàng
    no_path_inst = from_dict(
        {
            "name": "no_path",
            "grid": [".#."],
            "depot": [0, 0],
            "slots": [10],
            "robots": [{"id": "R1"}],
            "tasks": [{"id": "T1", "pickup": [0, 2]}],
        }
    )
    legs1 = build_leg_table(no_path_inst, "astar")
    diag1 = explain_base_infeasibility(no_path_inst, legs1, build_base_csp(no_path_inst, legs1))
    assert diag1.code == "task_domain_empty"
    assert diag1.tasks == ("T1",)
    _assert_empty_domain_format(diag1.message, expected_tasks=1)
    assert (
        diag1.message.splitlines()[1]
        == "- Task T1: no path between the depot and the pickup cell (0, 2)."
    )
    assert "no path" in diag1.message.lower()

    # 2. Không có robot đủ điều kiện sẵn sàng trong cửa sổ
    no_avail_inst = from_dict(
        {
            "name": "no_avail",
            "grid": ["..."],
            "depot": [0, 0],
            "slots": [10, 10],
            "robots": [{"id": "R1", "available": [2]}],
            "tasks": [{"id": "T1", "pickup": [0, 1], "window": [1, 1]}],
        }
    )
    legs2 = build_leg_table(no_avail_inst, "astar")
    diag2 = explain_base_infeasibility(no_avail_inst, legs2, build_base_csp(no_avail_inst, legs2))
    assert diag2.code == "task_domain_empty"
    assert diag2.tasks == ("T1",)
    _assert_empty_domain_format(diag2.message, expected_tasks=1)
    assert (
        diag2.message.splitlines()[1]
        == "- Task T1: no eligible robot is available in the window [1, 1]."
    )
    assert "available" in diag2.message.lower()

    # 3. Xung đột ràng buộc đôi C1/C2 khi mọi miền đều khác rỗng
    conflict_inst = from_dict(
        {
            "name": "pairwise_conflict",
            "grid": ["...."],
            "depot": [0, 0],
            "slots": [10],
            "robots": [{"id": "R1"}],
            "tasks": [
                {"id": "T1", "pickup": [0, 1]},
                {"id": "T2", "pickup": [0, 2]},
            ],
        }
    )
    plan3 = plan_base(conflict_inst)
    assert plan3.status == "infeasible"
    assert plan3.diagnosis is not None
    assert plan3.diagnosis.code == "pairwise_conflict"
    assert plan3.diagnosis.tasks == ()
    assert "C1" in plan3.diagnosis.message and "C2" in plan3.diagnosis.message


def test_edits_are_pure_and_validate_rules(base_instance: Instance) -> None:
    """Các hàm with_* không sửa instance gốc, kiểm tra lại bằng loader và báo lỗi đúng loại."""
    before_json = dumps(base_instance)

    # Đặt kệ lên depot phải báo InstanceError và không làm đổi instance gốc
    with pytest.raises(InstanceError):
        with_cell(base_instance, base_instance.depot, "#")
    assert dumps(base_instance) == before_json

    # Các lỗi biên cho with_cell, with_slot_length, with_robot_availability
    with pytest.raises(InstanceError):
        with_cell(base_instance, (99, 0), "#")
    with pytest.raises(InstanceError):
        with_cell(base_instance, (4, 5), "?")
    with pytest.raises(InstanceError):
        with_cell(base_instance, (4, 5), "##")
    with pytest.raises(InstanceError):
        with_slot_length(base_instance, 0, 10)
    with pytest.raises(InstanceError):
        with_slot_length(base_instance, 1, 0)
    with pytest.raises(InstanceError):
        with_robot_availability(base_instance, "UNKNOWN", [1])
    with pytest.raises(InstanceError):
        with_robot_availability(base_instance, "R1", [1, 99])

    # Chỉnh sửa hợp lệ trả về instance mới, giữ nguyên instance gốc
    r1_edited = with_robot_availability(base_instance, "R1", [1, 3])
    assert r1_edited.robot("R1").available == frozenset({1, 3})
    assert base_instance.robot("R1").available == frozenset({1, 2, 3})

    task_edited = with_task(base_instance, "A", window=(1, 2))
    assert task_edited.task("A").window == (1, 2)
    assert base_instance.task("A").window == (1, 1)

    task_multi = with_task(base_instance, "C", eligible=["R1", "R2"], after=["A"], pickup=(4, 6))
    assert task_multi.task("C").eligible == frozenset({"R1", "R2"})
    assert task_multi.task("C").after == ("A",)
    assert task_multi.task("C").pickup == (4, 6)

    # Khóa lạ trong with_task báo ValueError; giá trị không hợp lệ báo InstanceError
    with pytest.raises(ValueError):
        with_task(base_instance, "A", unknown_key=123)
    with pytest.raises(InstanceError):
        with_task(base_instance, "NO_TASK", window=(1, 2))
    with pytest.raises(InstanceError):
        with_task(base_instance, "A", window=(3, 1))
    with pytest.raises(InstanceError):
        with_task(base_instance, "A", eligible=[])
    with pytest.raises(InstanceError):
        with_task(base_instance, "A", after=["A"])
    with pytest.raises(InstanceError):
        with_task(base_instance, "A", pickup=(0, 0))  # ô kệ

    assert dumps(base_instance) == before_json
