"""Kiểm thử hàm thuần trình sửa task và kiểm tra lịch độc lập (MS14 §4.2, §4.3, §5)."""

from __future__ import annotations

import ast
from dataclasses import replace
from pathlib import Path

import pytest

from ui.task_editor import instance_with_task_rows, tasks_to_rows
from ui.timeline import robot_positions
from ui.validation import base_checks
from warehouse import instance_io
from warehouse.demo import BASE_STEPS, base_default
from warehouse.instance_io import InstanceError
from warehouse.planner import plan_base, with_robot_availability, with_slot_length, with_task

REPO_ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# Part B — Trình sửa danh sách task (ui/task_editor.py)
# ---------------------------------------------------------------------------


def test_task_editor_round_trip_preserves_canonical_json() -> None:
    """``instance_with_task_rows(inst, tasks_to_rows(inst))`` giữ nguyên ``instance_io.dumps``."""
    inst = base_default()
    rows = tasks_to_rows(inst)
    rebuilt = instance_with_task_rows(inst, rows)
    assert instance_io.dumps(rebuilt) == instance_io.dumps(inst)


def test_task_editor_add_e_open_window_solved_in_slot_3() -> None:
    """Thêm task E tại (4,8) bỏ trống cửa sổ & robot: khả thi, E vào slot 3 (round trip 10)."""
    inst = base_default()
    rows = tasks_to_rows(inst)
    rows.append(
        {
            "Mã task": "  ",  # dòng trống phải được bỏ qua
            "Hàng": None,
            "Cột": None,
            "Robot được phép": "",
            "Slot sớm nhất": None,
            "Slot muộn nhất": None,
            "Làm sau": "",
        }
    )
    rows.append(
        {
            "Mã task": " E ",
            "Hàng": 4,
            "Cột": 8,
            "Robot được phép": "",
            "Slot sớm nhất": None,
            "Slot muộn nhất": None,
            "Làm sau": "",
        }
    )
    updated = instance_with_task_rows(inst, rows)
    task_e = updated.task("E")
    assert task_e.pickup == (4, 8)
    assert task_e.eligible == frozenset({"R1", "R2"})
    assert task_e.window == (1, 3)
    assert task_e.after == ()

    plan = plan_base(updated)
    assert plan.status == "solved"
    row_e = next(r for r in plan.timetable if r.activity == "task" and r.task_id == "E")
    assert row_e.slot == 3
    assert row_e.end - row_e.start == 10


def test_task_editor_add_e_window_1_1_infeasible() -> None:
    """Thêm task E tại (4,8) với cửa sổ [1, 1] làm Slot 1 quá tải (3 task / 2 robot) → vô nghiệm."""
    inst = base_default()
    rows = tasks_to_rows(inst)
    rows.append(
        {
            "Mã task": "E",
            "Hàng": 4,
            "Cột": 8,
            "Robot được phép": "",
            "Slot sớm nhất": 1,
            "Slot muộn nhất": 1,
            "Làm sau": "",
        }
    )
    updated = instance_with_task_rows(inst, rows)
    plan = plan_base(updated)
    assert plan.status == "infeasible"


def test_task_editor_add_e_far_cell_7_0_infeasible_diagnoses_e() -> None:
    """Thêm task E tại (7,0) (đi-về 24 > mọi slot): vô nghiệm, chẩn đoán nêu đúng task E."""
    inst = base_default()
    rows = tasks_to_rows(inst)
    rows.append(
        {
            "Mã task": "E",
            "Hàng": 7,
            "Cột": 0,
            "Robot được phép": "",
            "Slot sớm nhất": "",
            "Slot muộn nhất": "",
            "Làm sau": "",
        }
    )
    updated = instance_with_task_rows(inst, rows)
    plan = plan_base(updated)
    assert plan.status == "infeasible"
    assert plan.diagnosis is not None
    assert plan.diagnosis.tasks == ("E",)


def test_task_editor_delete_d_solved() -> None:
    """Xóa task D khỏi kho demo vẫn lập được lịch khả thi."""
    inst = base_default()
    rows = [row for row in tasks_to_rows(inst) if row["Mã task"] != "D"]
    updated = instance_with_task_rows(inst, rows)
    assert [t.id for t in updated.tasks] == ["A", "B", "C"]

    plan = plan_base(updated)
    assert plan.status == "solved"


@pytest.mark.parametrize(
    "bad_row",
    [
        {
            "Mã task": "E",
            "Hàng": 1,
            "Cột": 1,  # ô kệ
            "Robot được phép": "",
            "Slot sớm nhất": None,
            "Slot muộn nhất": None,
            "Làm sau": "",
        },
        {
            "Mã task": "E",
            "Hàng": 4,
            "Cột": 8,
            "Robot được phép": "R9",  # robot không tồn tại
            "Slot sớm nhất": None,
            "Slot muộn nhất": None,
            "Làm sau": "",
        },
        {
            "Mã task": "E",
            "Hàng": 4,
            "Cột": 8,
            "Robot được phép": "",
            "Slot sớm nhất": None,
            "Slot muộn nhất": None,
            "Làm sau": "X",  # task phụ thuộc không tồn tại
        },
        {
            "Mã task": "A",  # trùng mã với task A đã có
            "Hàng": 4,
            "Cột": 8,
            "Robot được phép": "",
            "Slot sớm nhất": None,
            "Slot muộn nhất": None,
            "Làm sau": "",
        },
    ],
)
def test_task_editor_loader_validation_raises_instance_error(bad_row: dict[str, object]) -> None:
    """Các lỗi dữ liệu kho (kệ, robot lạ, after lạ, trùng id) phát sinh ``InstanceError``."""
    inst = base_default()
    rows = [*tasks_to_rows(inst), bad_row]
    with pytest.raises(InstanceError):
        instance_with_task_rows(inst, rows)


@pytest.mark.parametrize(
    "bad_row",
    [
        {
            "Mã task": "E",
            "Hàng": 4,
            "Cột": 8,
            "Robot được phép": "",
            "Slot sớm nhất": 1,
            "Slot muộn nhất": None,  # chỉ nhập 1 cận slot
            "Làm sau": "",
        },
        {
            "Mã task": "E",
            "Hàng": 4,
            "Cột": 8,
            "Robot được phép": "",
            "Slot sớm nhất": "",
            "Slot muộn nhất": 2,  # chỉ nhập 1 cận slot
            "Làm sau": "",
        },
        {
            "Mã task": "E",
            "Hàng": "abc",  # hàng không phải số nguyên
            "Cột": 8,
            "Robot được phép": "",
            "Slot sớm nhất": None,
            "Slot muộn nhất": None,
            "Làm sau": "",
        },
        {
            "Mã task": "E",
            "Hàng": 4.5,  # hàng không nguyên
            "Cột": 8,
            "Robot được phép": "",
            "Slot sớm nhất": None,
            "Slot muộn nhất": None,
            "Làm sau": "",
        },
    ],
)
def test_task_editor_parse_errors_raise_value_error(bad_row: dict[str, object]) -> None:
    """Thiếu 1 cận slot hoặc tọa độ không nguyên phát sinh ``ValueError`` (không phải loader)."""
    inst = base_default()
    rows = [*tasks_to_rows(inst), bad_row]
    with pytest.raises(ValueError) as exc_info:
        instance_with_task_rows(inst, rows)
    assert not isinstance(exc_info.value, InstanceError)
    assert "Dòng" in str(exc_info.value)


# ---------------------------------------------------------------------------
# Part C — Kiểm tra lịch độc lập (ui/validation.py)
# ---------------------------------------------------------------------------


def test_validation_module_is_independent_of_csp_and_planner() -> None:
    """``ui/validation.py`` không import ``scheduling``, ``csp``, ``planner`` hay ``streamlit``."""
    val_path = REPO_ROOT / "ui" / "validation.py"
    tree = ast.parse(val_path.read_text(encoding="utf-8"), filename=str(val_path))

    forbidden = {"scheduling", "csp", "planner", "streamlit"}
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
    assert not violations, f"ui/validation.py import module cấm: {violations}"


def test_base_checks_demo_default_all_six_ok() -> None:
    """Lịch mặc định của kho demo đạt cả 6 mục kiểm tra độc lập đúng thứ tự (MS14 §4.3, §5)."""
    inst = base_default()
    plan = plan_base(inst)
    assert plan.status == "solved"

    checks = base_checks(inst, plan)
    assert [c.label for c in checks] == [
        "Mọi task được giao đúng một lần",
        "Không robot nào làm hai task trong một slot",
        "Đúng cửa sổ slot và robot đủ điều kiện",
        "Robot chỉ làm việc trong slot sẵn sàng",
        "Thứ tự trước–sau được tôn trọng",
        "Đi-về vừa độ dài slot",
    ]
    assert all(c.ok for c in checks)


def test_base_checks_non_solved_plans_return_empty() -> None:
    """Kế hoạch vô nghiệm hoặc hết thời gian trả về danh sách kiểm tra rỗng."""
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
    """Mỗi phép làm sai dữ liệu phải làm hỏng đúng 1 mục tương ứng; 5 mục còn lại vẫn đạt (§5)."""
    inst = base_default()
    plan = plan_base(inst)
    assert plan.status == "solved"

    # 1. Đổi dòng C thành idle -> chỉ hỏng mục 1
    tt_missing_c = tuple(
        replace(row, activity="idle", task_id=None)
        if row.activity == "task" and row.task_id == "C"
        else row
        for row in plan.timetable
    )
    checks_1 = base_checks(inst, replace(plan, timetable=tt_missing_c))
    assert [c.ok for c in checks_1] == [False, True, True, True, True, True]
    assert "C" in checks_1[0].detail

    # 2. Đổi dòng D sang robot R1 (trùng R1 ở slot 1 với A) -> chỉ hỏng mục 2
    tt_dup_r1 = tuple(
        replace(row, robot="R1") if row.activity == "task" and row.task_id == "D" else row
        for row in plan.timetable
    )
    checks_2 = base_checks(inst, replace(plan, timetable=tt_dup_r1))
    assert [c.ok for c in checks_2] == [True, False, True, True, True, True]
    assert "R1" in checks_2[1].detail

    # 3. Đổi cửa sổ A thành (2, 3) trên instance mới cùng lịch cũ -> chỉ hỏng mục 3
    inst_win = with_task(inst, "A", window=(2, 3))
    checks_3 = base_checks(inst_win, plan)
    assert [c.ok for c in checks_3] == [True, True, False, True, True, True]
    assert "A" in checks_3[2].detail

    # 4. Đổi tính sẵn sàng R1 thành [2, 3] cùng lịch cũ -> chỉ hỏng mục 4
    inst_avail = with_robot_availability(inst, "R1", [2, 3])
    checks_4 = base_checks(inst_avail, plan)
    assert [c.ok for c in checks_4] == [True, True, True, False, True, True]
    assert "R1" in checks_4[3].detail

    # 5. Đổi D phải làm sau B (D ở slot 1, B ở slot 2) -> chỉ hỏng mục 5
    inst_after = with_task(inst, "D", after=["B"])
    checks_5 = base_checks(inst_after, plan)
    assert [c.ok for c in checks_5] == [True, True, True, True, False, True]
    assert "D" in checks_5[4].detail and "B" in checks_5[4].detail

    # 6. Đổi độ dài Slot 1 xuống 15 phút (A và D cần 16 phút) -> chỉ hỏng mục 6
    inst_slot = with_slot_length(inst, 1, 15)
    checks_6 = base_checks(inst_slot, plan)
    assert [c.ok for c in checks_6] == [True, True, True, True, True, False]
    assert "A" in checks_6[5].detail


# ---------------------------------------------------------------------------
# Part E — Vị trí robot theo thời gian (ui/timeline.py)
# ---------------------------------------------------------------------------


def test_robot_positions_demo_default_verified_timestamps() -> None:
    """Vị trí robot tại các phút 0, 8, 20, 22, 44 trên kho demo khớp đúng MS14 §5."""
    inst = base_default()
    plan = plan_base(inst)
    assert plan.status == "solved"

    assert robot_positions(inst, plan, 0) == {"R1": (3, 4), "R2": (3, 4)}
    assert robot_positions(inst, plan, 8) == {"R1": (7, 4), "R2": (7, 8)}

    pos_20 = robot_positions(inst, plan, 20)
    assert pos_20["R2"] == (4, 7)  # C

    assert robot_positions(inst, plan, 22) == {"R1": (5, 8), "R2": (4, 5)}
    assert robot_positions(inst, plan, 44) == {"R1": (3, 4), "R2": (3, 4)}
    assert robot_positions(inst, plan, 100) == {"R1": (3, 4), "R2": (3, 4)}


def test_robot_positions_slow_cell_timing_and_edge_cases() -> None:
    """Ô chậm (τ=5) giữ robot ở ô trước tới khi tích lũy đủ 5 phút; kế hoạch vô nghiệm về depot."""
    inst = base_default()
    step3 = next(s for s in BASE_STEPS if s.id == "base-3")
    infeas_inst = step3.apply(inst)
    infeas_plan = plan_base(infeas_inst)
    assert robot_positions(infeas_inst, infeas_plan, 5) == {"R1": (3, 4), "R2": (3, 4)}

    # Instance nhỏ 1 hàng đi qua 1 ô chậm '~' tại (0,1), pickup tại (0,2), depot tại (0,0)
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
    # Lộ trình: (0,0)[0] -> (0,1)[5] -> (0,2)[6] -> (0,1)[11] -> (0,0)[12]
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
