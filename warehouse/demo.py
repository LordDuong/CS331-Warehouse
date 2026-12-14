"""Kịch bản demo chuẩn cho Tab 1 Base (đặc tả §12.1, §15; ARCHITECTURE §5.7)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from warehouse.instance_io import load
from warehouse.models import Instance
from warehouse.planner import with_cell, with_robot_availability, with_slot_length

_DATA_DIR = Path(__file__).resolve().parent.parent / "data"


@dataclass(frozen=True)
class DemoStep:
    """Một bước trong kịch bản demo cùng phép biến đổi và kết quả kỳ vọng (ARCHITECTURE §5.7)."""

    id: str
    title: str
    apply: Callable[[Instance], Instance]
    expect_status: str
    expect_code: str | None = None
    expect_tasks: tuple[str, ...] = ()
    note: str = ""


def base_default() -> Instance:
    """Nạp instance demo Base mặc định từ ``data/assignment_instance.json`` (ARCHITECTURE §5.7)."""
    return load(_DATA_DIR / "assignment_instance.json")


def _identity(instance: Instance) -> Instance:
    """Giữ nguyên instance mặc định không chỉnh sửa."""
    return instance


def _apply_slot1_15(instance: Instance) -> Instance:
    """Giảm độ dài Slot 1 từ 16 phút xuống 15 phút (kịch bản bước 3 của đề)."""
    return with_slot_length(instance, 1, 15)


def _apply_r1_off_slot2(instance: Instance) -> Instance:
    """Cho robot R1 chỉ sẵn sàng ở Slot 1 và Slot 3, nghỉ ở Slot 2 (kịch bản bước 4a)."""
    return with_robot_availability(instance, "R1", [1, 3])


def _apply_shelf_6_6(instance: Instance) -> Instance:
    """Đặt thêm kệ hàng tại ô (6, 6) để chặn đường vòng ngắn nhất tới A (kịch bản bước 4b)."""
    return with_cell(instance, (6, 6), "#")


BASE_STEPS: tuple[DemoStep, ...] = (
    DemoStep(
        id="base-1",
        title="Nạp kho mẫu, tính đường cho mọi task",
        apply=_identity,
        expect_status="solved",
        note=(
            "Nạp kho mẫu chuẩn và tính bảng chặng đi-về cho 4 task A, B, C, D "
            "(round trip lần lượt 16, 12, 8, 16 phút bằng A*/UCS)."
        ),
    ),
    DemoStep(
        id="base-2",
        title="Xếp lịch khả thi, vẽ từng chuyến trong slot",
        apply=_identity,
        expect_status="solved",
        note=(
            "Giải CSP Base ra thời gian biểu khả thi thỏa mọi ràng buộc cửa sổ, "
            "thứ tự B sau A và quyền làm task C của R2."
        ),
    ),
    DemoStep(
        id="base-3",
        title="Đổi Slot 1 từ 16 xuống 15 phút",
        apply=_apply_slot1_15,
        expect_status="infeasible",
        expect_code="task_domain_empty",
        expect_tasks=("A", "D"),
        note=(
            "Slot 1 rút còn 15 phút trong khi Slot 2 dài 12 phút: cả task A (cửa sổ [1, 1]) "
            "và task D (cửa sổ [1, 2]) đều cần 16 phút đi-về nên rỗng miền, bài toán vô nghiệm."
        ),
    ),
    DemoStep(
        id="base-4a",
        title="Khôi phục Slot 1; R1 nghỉ Slot 2",
        apply=_apply_r1_off_slot2,
        expect_status="solved",
        note=(
            "Khôi phục Slot 1 về 16 phút và cho R1 nghỉ ở Slot 2; lịch vẫn khả thi vì "
            "B có thể chuyển sang Slot 3 hoặc giao cho R2 tùy phép gán."
        ),
    ),
    DemoStep(
        id="base-4b",
        title="Khôi phục Slot 1; đặt kệ tại (6, 6)",
        apply=_apply_shelf_6_6,
        expect_status="infeasible",
        expect_code="task_domain_empty",
        expect_tasks=("A",),
        note=(
            "Đặt kệ tại (6, 6) buộc đường tới A phải vòng xa hơn (chuyến đi-về tăng từ 16 "
            "lên 20 phút > 16 phút của Slot 1); D giữ nguyên 16 phút nên chỉ task A rỗng miền."
        ),
    ),
)
