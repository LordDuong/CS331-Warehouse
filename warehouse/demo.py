"""Kịch bản demo chuẩn cho Tab 1 Base và Tab 2 Base + pin (đặc tả §12, §15; ARCHITECTURE §5.7)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from warehouse.instance_io import load
from warehouse.models import Instance
from warehouse.planner import (
    with_battery,
    with_cell,
    with_refill,
    with_robot_availability,
    with_slot_length,
    with_station_active,
    with_station_cell,
)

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
    expect_no_stations: bool = False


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


# ---------------------------------------------------------------------------
# Kịch bản demo Tab 2 Base + pin và các mốc kiểm tra ngưỡng (MS09 — §12.2, §15)
# ---------------------------------------------------------------------------


def energy_default() -> Instance:
    """Nạp instance demo Base + pin mặc định từ ``data/assignment_energy.json`` (§5.7)."""
    return load(_DATA_DIR / "assignment_energy.json")


def _apply_bmax_30(instance: Instance) -> Instance:
    """Đặt B_max = b0 = 30 cho mọi robot (bước 1, lịch Base vẫn đúng)."""
    return with_battery(instance, B_max=30)


def _apply_bmax_15(instance: Instance) -> Instance:
    """Đặt B_max = b0 = 15 cho mọi robot (bước 3, A và D vượt khả năng pin)."""
    return with_battery(instance, B_max=15)


def _apply_k_off(instance: Instance) -> Instance:
    """Tắt trạm sạc K, không còn trạm sạc nào hoạt động (bước 4)."""
    return with_station_active(instance, "K", False)


def _apply_k_off_refill(instance: Instance) -> Instance:
    """Tắt trạm sạc K và bật cờ refill pin đầy lại mỗi slot (bước 5)."""
    return with_refill(with_station_active(instance, "K", False), True)


def _apply_r2_b0_22(instance: Instance) -> Instance:
    """Giảm pin đầu của R2 xuống 22 với chỉ trạm K hoạt động (bước 6a)."""
    return with_battery(instance, b0=22, robot_id="R2")


def _apply_r2_b0_22_l_on(instance: Instance) -> Instance:
    """Giảm pin đầu của R2 xuống 22 và bật thêm trạm sạc L (bước 6b)."""
    return with_station_active(with_battery(instance, b0=22, robot_id="R2"), "L", True)


ENERGY_STEPS: tuple[DemoStep, ...] = (
    DemoStep(
        id="energy-1",
        title="Bước 1: B_max = 30 (lịch Base vẫn đúng)",
        apply=_apply_bmax_30,
        expect_status="solved",
        note=(
            "Với B_max = 30, một robot làm A rồi B tốn 16 + 12 = 28 pin, robot kia làm D rồi C "
            "tốn 16 + 8 = 24 pin; lịch Base vẫn khả thi không cần sạc (Base là trường hợp riêng)."
        ),
    ),
    DemoStep(
        id="energy-2",
        title="Bước 2: B_max = 26 (sạc giữa lịch, dời B)",
        apply=_identity,
        expect_status="solved",
        note=(
            "Sau Slot 1 cả hai robot còn 10 pin nên B (12 pin, 12 phút = L_2) không thể nằm ở "
            "Slot 2. Robot làm B phải chỉ sạc ở K trong Slot 2 (10 → 8 → 16 → 14, sạc 8 phút) "
            "rồi hoàn thành B ở Slot 3 (14 → 2)."
        ),
    ),
    DemoStep(
        id="energy-3",
        title="Bước 3: B_max = 15 (A, D vượt khả năng pin)",
        apply=_apply_bmax_15,
        expect_status="infeasible",
        expect_code="task_battery",
        expect_tasks=("A", "D"),
        note=(
            "A và D đều tốn 16 pin đi-về và chỉ xếp được vào Slot 1 (16 phút); ghé trạm K dài "
            "20 phút > 16 phút nên cả A và D rỗng miền sau lọc pin U3 (chẩn đoán bước 2)."
        ),
    ),
    DemoStep(
        id="energy-4",
        title="Bước 4: B_max = 26, tắt trạm K",
        apply=_apply_k_off,
        expect_status="infeasible",
        expect_code="chain_battery",
        expect_tasks=(),
        note=(
            "Không còn trạm sạc nào bật (K = ∅). Mọi chuyến đơn lẻ đều ≤ 16 ≤ 26 nên U3 không "
            "loại được giá trị nào, nhưng tổng chuỗi cho robot làm B cần 28 pin > 26 "
            "(chẩn đoán bước 5: thiếu pin theo chuỗi slot, không có trạm sạc)."
        ),
        expect_no_stations=True,
    ),
    DemoStep(
        id="energy-5",
        title="Bước 5: Tắt trạm K + bật refill",
        apply=_apply_k_off_refill,
        expect_status="solved",
        note=(
            "Bật cờ refill đặt lại pin về 26 đầu mỗi slot; mọi chuyến đơn lẻ đều ≤ 16 ≤ 26 nên "
            "khả thi ngay không cần sạc, cho thấy độ khó đến từ ràng buộc pin mang qua slot."
        ),
    ),
    DemoStep(
        id="energy-6a",
        title="Bước 6a: b0(R2) = 22, chỉ trạm K",
        apply=_apply_r2_b0_22,
        expect_status="infeasible",
        expect_code="station_shortage",
        expect_tasks=(),
        note=(
            "Sau Slot 1, R1 còn 10 pin (cần sạc ở Slot 2 cho B tốn 12 pin) và R2 còn 6 pin "
            "(cần sạc ở Slot 2 cho C tốn 8 pin). Hai robot cùng tranh trạm K ở Slot 2; bỏ C4 "
            "thì khả thi (chẩn đoán bước 4: thiếu trạm sạc)."
        ),
    ),
    DemoStep(
        id="energy-6b",
        title="Bước 6b: b0(R2) = 22, bật thêm trạm L",
        apply=_apply_r2_b0_22_l_on,
        expect_status="solved",
        note=(
            "Bật thêm trạm L giúp giải tỏa tranh chấp trạm ở Slot 2: một robot sạc tại K, robot "
            "kia sạc tại L (về depot còn 10 pin), sau đó hoàn thành B và C ở Slot 3 (còn 2 pin)."
        ),
    ),
)


def _apply_no_station_27(instance: Instance) -> Instance:
    """Tắt trạm K và đặt B_max = b0 = 27 (mốc ngưỡng không trạm: vô nghiệm)."""
    return with_battery(with_station_active(instance, "K", False), B_max=27)


def _apply_no_station_28(instance: Instance) -> Instance:
    """Tắt trạm K và đặt B_max = b0 = 28 (mốc ngưỡng không trạm: khả thi)."""
    return with_battery(with_station_active(instance, "K", False), B_max=28)


def _apply_station_x1(instance: Instance) -> Instance:
    """Dời trạm K lại gần depot (cách 1 phút) tại ô (2, 4) với B_max = 26."""
    return with_station_cell(instance, "K", (2, 4))


def _apply_station_x3(instance: Instance) -> Instance:
    """Mở ô (0, 4) thành ô thường và dời trạm K ra đó (cách depot 3 phút) với B_max = 26."""
    return with_station_cell(with_cell(instance, (0, 4), "."), "K", (0, 4))


ENERGY_CHECKPOINTS: tuple[DemoStep, ...] = (
    DemoStep(
        id="no-station-27",
        title="Mốc ngưỡng không trạm: B_max = 27",
        apply=_apply_no_station_27,
        expect_status="infeasible",
        expect_code="chain_battery",
        expect_tasks=(),
        note="Không trạm sạc, B_max = 27 < 28 nên vô nghiệm do thiếu pin theo chuỗi slot.",
        expect_no_stations=True,
    ),
    DemoStep(
        id="no-station-28",
        title="Mốc ngưỡng không trạm: B_max = 28",
        apply=_apply_no_station_28,
        expect_status="solved",
        note="Không trạm sạc, B_max = 28 vừa đủ cho chuỗi A+B (28) và D+C (24).",
    ),
    DemoStep(
        id="station-x1",
        title="Mốc khoảng cách trạm x = 1 (K tại (2, 4))",
        apply=_apply_station_x1,
        expect_status="solved",
        note="Trạm K cách depot 1 phút (B_max = 26): sạc ở Slot 2 lãi ròng pin nên khả thi.",
    ),
    DemoStep(
        id="station-x2",
        title="Mốc khoảng cách trạm x = 2 (K mặc định tại (1, 4))",
        apply=_identity,
        expect_status="solved",
        note="Trạm K cách depot 2 phút (B_max = 26): sạc ở Slot 2 tăng pin 10 → 14 nên khả thi.",
    ),
    DemoStep(
        id="station-x3",
        title="Mốc khoảng cách trạm x = 3 (K tại (0, 4))",
        apply=_apply_station_x3,
        expect_status="infeasible",
        expect_code="chain_battery",
        expect_tasks=(),
        note=(
            "Trạm K cách depot 3 phút (B_max = 26): đi-về mất 6 phút, chỉ còn 6 phút sạc ở "
            "Slot 2 nên lãi ròng 0 pin (10 → 10), không đủ làm B ở Slot 3."
        ),
        expect_no_stations=False,
    ),
)
