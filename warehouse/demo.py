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


def _load_cross_aisle(_instance: Instance) -> Instance:
    """Thay cả kho bằng bản đồ thứ hai ``data/cross_aisle_instance.json`` (3 robot, 7 task)."""
    return load(_DATA_DIR / "cross_aisle_instance.json")


BASE_STEPS: tuple[DemoStep, ...] = (
    DemoStep(
        id="base-1",
        title="Load the sample warehouse and route every task",
        apply=_identity,
        expect_status="solved",
        note=(
            "Loads the sample warehouse and builds the round-trip table for the 4 tasks A, B, C, D "
            "(round trips of 16, 12, 8 and 16 minutes with A*/UCS)."
        ),
    ),
    DemoStep(
        id="base-2",
        title="Build a feasible schedule and draw every trip",
        apply=_identity,
        expect_status="solved",
        note=(
            "Solves the Standard CSP for a feasible timetable that respects every window, "
            "the order B after A, and the rule that only R2 may do task C."
        ),
    ),
    DemoStep(
        id="base-3",
        title="Shorten Slot 1 from 16 to 15 minutes",
        apply=_apply_slot1_15,
        expect_status="infeasible",
        expect_code="task_domain_empty",
        expect_tasks=("A", "D"),
        note=(
            "Slot 1 drops to 15 minutes while Slot 2 is 12 minutes: task A (window [1, 1]) and "
            "task D (window [1, 2]) both need 16 minutes, so their domains are empty: infeasible."
        ),
    ),
    DemoStep(
        id="base-4a",
        title="Restore Slot 1; R1 is off in Slot 2",
        apply=_apply_r1_off_slot2,
        expect_status="solved",
        note=(
            "Slot 1 is back to 16 minutes and R1 is off in Slot 2; the plan is still feasible "
            "because "
            "B can move to Slot 3 or be given to R2, depending on the assignment."
        ),
    ),
    DemoStep(
        id="base-4b",
        title="Restore Slot 1; place a shelf at (6, 6)",
        apply=_apply_shelf_6_6,
        expect_status="infeasible",
        expect_code="task_domain_empty",
        expect_tasks=("A",),
        note=(
            "A shelf at (6, 6) forces a longer route to A (its round trip grows from 16 to 20 "
            "minutes "
            "> 16 minutes of Slot 1); D keeps its 16 minutes, so only task A has an empty domain."
        ),
    ),
    DemoStep(
        id="base-5",
        title="New map: 10×12 warehouse, 3 robots, 7 tasks",
        apply=_load_cross_aisle,
        expect_status="solved",
        note=(
            "Loads a different warehouse: shelf blocks with cross aisles and a slow lane in the "
            "middle. R2 is off in Slot 2, E comes after B and G comes after A. A* takes the "
            "side aisles around the slow cells, and all 7 tasks fit in the 3 slots."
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
        title="Step 1: B_max = 30 (the Standard plan still works)",
        apply=_apply_bmax_30,
        expect_status="solved",
        note=(
            "With B_max = 30, one robot does A then B using 16 + 12 = 28 and the other does D "
            "then C "
            "using 16 + 8 = 24; the Standard plan stays feasible without charging (a special case)."
        ),
    ),
    DemoStep(
        id="energy-2",
        title="Step 2: B_max = 26 (charge mid-plan, move B)",
        apply=_identity,
        expect_status="solved",
        note=(
            "After Slot 1 both robots have 10 left, so B (12 units, 12 minutes = L_2) cannot go in "
            "Slot 2. The robot doing B must only charge at K in Slot 2 (10 → 8 → 16 → 14, 8 "
            "minutes) "
            "and then complete B in Slot 3 (14 → 2)."
        ),
    ),
    DemoStep(
        id="energy-3",
        title="Step 3: B_max = 15 (A, D exceed the battery)",
        apply=_apply_bmax_15,
        expect_status="infeasible",
        expect_code="task_battery",
        expect_tasks=("A", "D"),
        note=(
            "A and D both need 16 units per round trip and only fit in Slot 1 (16 minutes); "
            "going via K "
            "takes 20 > 16 minutes, so filter U3 empties both domains (diagnosis step 2)."
        ),
    ),
    DemoStep(
        id="energy-4",
        title="Step 4: B_max = 26, station K off",
        apply=_apply_k_off,
        expect_status="infeasible",
        expect_code="chain_battery",
        expect_tasks=(),
        note=(
            "No station is on (K = ∅). Every single trip needs ≤ 16 ≤ 26, so U3 removes no value, "
            "but the whole chain of the robot doing B needs 28 > 26 "
            "(diagnosis step 5: not enough battery across the slots, no charging station)."
        ),
        expect_no_stations=True,
    ),
    DemoStep(
        id="energy-5",
        title="Step 5: station K off + refill on",
        apply=_apply_k_off_refill,
        expect_status="solved",
        note=(
            "Refill resets the battery to 26 at each slot; every single trip needs ≤ 16 ≤ 26, so "
            "the "
            "plan is feasible without charging: the difficulty is the battery carried across slots."
        ),
    ),
    DemoStep(
        id="energy-6a",
        title="Step 6a: b0(R2) = 22, station K only",
        apply=_apply_r2_b0_22,
        expect_status="infeasible",
        expect_code="station_shortage",
        expect_tasks=(),
        note=(
            "After Slot 1, R1 has 10 left (must charge in Slot 2 for B, 12 units) and R2 has 6 "
            "left "
            "(must charge in Slot 2 for C, 8 units). Both compete for station K in Slot 2; "
            "without C4 "
            "the problem is feasible (diagnosis step 4: not enough charging stations)."
        ),
    ),
    DemoStep(
        id="energy-6b",
        title="Step 6b: b0(R2) = 22, station L also on",
        apply=_apply_r2_b0_22_l_on,
        expect_status="solved",
        note=(
            "Station L resolves the conflict in Slot 2: one robot charges at K and the other at L "
            "(back at the depot with 10 left), then both complete B and C in Slot 3 (2 left)."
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
        title="No-station threshold: B_max = 27",
        apply=_apply_no_station_27,
        expect_status="infeasible",
        expect_code="chain_battery",
        expect_tasks=(),
        note=(
            "No charging station and B_max = 27 < 28: infeasible, not enough battery across slots."
        ),
        expect_no_stations=True,
    ),
    DemoStep(
        id="no-station-28",
        title="No-station threshold: B_max = 28",
        apply=_apply_no_station_28,
        expect_status="solved",
        note="No charging station; B_max = 28 just covers the chains A+B (28) and D+C (24).",
    ),
    DemoStep(
        id="station-x1",
        title="Station distance x = 1 (K at (2, 4))",
        apply=_apply_station_x1,
        expect_status="solved",
        note=(
            "K is 1 minute from the depot (B_max = 26): charging in Slot 2 gains battery: feasible."
        ),
    ),
    DemoStep(
        id="station-x2",
        title="Station distance x = 2 (K at its default (1, 4))",
        apply=_identity,
        expect_status="solved",
        note=(
            "K is 2 minutes from the depot (B_max = 26): Slot 2 raises 10 → 14, so it is feasible."
        ),
    ),
    DemoStep(
        id="station-x3",
        title="Station distance x = 3 (K at (0, 4))",
        apply=_apply_station_x3,
        expect_status="infeasible",
        expect_code="chain_battery",
        expect_tasks=(),
        note=(
            "K is 3 minutes from the depot (B_max = 26): 6 minutes of travel leave only 6 "
            "minutes of "
            "charging in Slot 2, a net gain of 0 (10 → 10), which is not enough for B in Slot 3."
        ),
        expect_no_stations=False,
    ),
)
