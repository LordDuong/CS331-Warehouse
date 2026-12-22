"""Kiểm thử plan_energy, chẩn đoán 5 bước, mode_table, activity_segments và hàm sửa pin (MS09)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from tests.schedule_validator import validate_plan
from warehouse.csp import METHODS
from warehouse.demo import ENERGY_STEPS, energy_default
from warehouse.generator import small_energy_instance
from warehouse.instance_io import InstanceError, dumps, from_dict
from warehouse.models import EnergyConfig, Instance, LegTable, TimetableRow
from warehouse.planner import (
    activity_segments,
    diagnose,
    diagnose_detail,
    mode_table,
    plan_base,
    plan_energy,
    with_battery,
    with_cell,
    with_charge_params,
    with_refill,
    with_slot_length,
    with_station_active,
    with_station_cell,
)
from warehouse.search import build_leg_table


def _as_base_equivalent(instance: Instance) -> Instance:
    """Bọc một instance Base thành Base + pin tương đương: B_max = b0 = 10**6, không có trạm."""
    new_robots = tuple(replace(r, B_max=10**6, b0=10**6) for r in instance.robots)
    return replace(
        instance,
        robots=new_robots,
        energy=EnergyConfig(enabled=True, rho=1, mu=0, refill=False, stations=()),
    )


@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("step_id", ["energy-1", "energy-2", "energy-5", "energy-6b"])
def test_solved_demo_steps_pass_validator_all_methods(step_id: str, method: str) -> None:
    """Các bước giải được trên kho mẫu đều qua validate_plan với cả 3 phương pháp CSP."""
    step = next(s for s in ENERGY_STEPS if s.id == step_id)
    inst = step.apply(energy_default())
    plan = plan_energy(inst, algo="astar", method=method)

    assert plan.status == "solved"
    assert plan.diagnosis is None
    assert validate_plan(inst, plan) == []

    # Kiểm tra các khóa thống kê chuẩn + n_x_vars, n_y_vars (MS09 §4.1).
    assert plan.stats["algo"] == "astar"
    assert plan.stats["method"] == method
    assert plan.stats["n_x_vars"] == len(inst.tasks)
    assert plan.stats["n_y_vars"] == len(inst.robots) * inst.m
    assert plan.stats["n_variables"] == plan.stats["n_x_vars"] + plan.stats["n_y_vars"]
    assert plan.stats["calls"] >= 1
    assert plan.stats["backtracks"] >= 0
    assert plan.stats["time_ms"] >= 0.0
    assert plan.stats["legs_time_ms"] >= 0.0


@pytest.mark.parametrize("method", METHODS)
def test_v1_regression_plan_energy_passes_validator(
    v1_regression_instance: Instance,
    method: str,
) -> None:
    """Instance hồi quy lỗi v1 giải ra pre/post(t, k), direct(u) và qua validate_plan."""
    plan = plan_energy(v1_regression_instance, algo="ucs", method=method)
    assert plan.status == "solved"
    assert validate_plan(v1_regression_instance, plan) == []

    row1 = next(r for r in plan.timetable if r.slot == 1)
    row2 = next(r for r in plan.timetable if r.slot == 2)
    assert row1.activity == "task" and row1.task_id == "t" and row1.mode in {"pre", "post"}
    assert row1.station == "k"
    assert row1.battery_start == 5 and row1.battery_end == 17 and row1.charge_minutes == 16
    assert row2.activity == "task" and row2.task_id == "u" and row2.mode == "direct"
    assert row2.battery_start == 17 and row2.battery_end == 3

    # Cả pre và post trên v1_regression đều có 2 phút trước trạm, sạc 16 phút, 2 phút sau trạm.
    segs = activity_segments(v1_regression_instance, plan.legs, row1)
    assert segs == [
        {"kind": "travel", "start": 0, "end": 2},
        {"kind": "charge", "start": 2, "end": 18},
        {"kind": "travel", "start": 18, "end": 20},
    ]


def test_50_small_energy_instances_solved_plans_pass_validator() -> None:
    """Mọi kế hoạch giải được trên 50 instance small_energy_instance đều qua validate_plan."""
    solved_count = 0
    infeasible_count = 0
    for seed in range(50):
        inst = small_energy_instance(seed)
        plan = plan_energy(inst, algo="astar", method="bt_mrv_fc")
        assert plan.status in {"solved", "infeasible"}
        if plan.status == "solved":
            solved_count += 1
            errors = validate_plan(inst, plan)
            assert errors == [], f"Seed {seed} không qua validate_plan: {errors}"
        else:
            infeasible_count += 1
            assert plan.diagnosis is not None
            assert plan.diagnosis.step in {1, 2, 3, 4, 5}
    assert solved_count > 0
    assert infeasible_count > 0


@pytest.mark.parametrize("method", METHODS)
def test_step_2_exact_timetable_and_activity_segments(
    energy_instance: Instance,
    method: str,
) -> None:
    """Bước 2 (B_max=26): B ở slot 3 (14→2), robot làm B sạc ở K slot 2 (10→14, Δ=8) + segments."""
    plan = plan_energy(energy_instance, algo="astar", method=method)
    assert plan.status == "solved"
    assert validate_plan(energy_instance, plan) == []

    b_rows = [r for r in plan.timetable if r.task_id == "B"]
    assert len(b_rows) == 1
    b_row = b_rows[0]
    assert b_row.slot == 3
    assert b_row.mode == "direct"
    assert b_row.station is None
    assert b_row.charge_minutes == 0
    assert b_row.battery_start == 14
    assert b_row.battery_end == 2

    charge_rows = [r for r in plan.timetable if r.robot == b_row.robot and r.slot == 2]
    assert len(charge_rows) == 1
    charge_row = charge_rows[0]
    assert charge_row.activity == "charge"
    assert charge_row.task_id is None
    assert charge_row.mode == "none"
    assert charge_row.station == "K"
    assert charge_row.battery_start == 10
    assert charge_row.battery_end == 14
    assert charge_row.charge_minutes == 8
    assert charge_row.end - charge_row.start == 12
    assert charge_row.start == 16 and charge_row.end == 28

    segs = activity_segments(energy_instance, plan.legs, charge_row)
    assert segs == [
        {"kind": "travel", "start": 16, "end": 18},
        {"kind": "charge", "start": 18, "end": 26},
        {"kind": "travel", "start": 26, "end": 28},
    ]

    # Kiểm tra thêm activity_segments cho dòng direct và idle.
    assert activity_segments(energy_instance, plan.legs, b_row) == [
        {"kind": "travel", "start": b_row.start, "end": b_row.end}
    ]
    idle_rows = [r for r in plan.timetable if r.activity == "idle"]
    assert idle_rows
    assert activity_segments(energy_instance, plan.legs, idle_rows[0]) == []


def test_activity_segments_pre_and_zero_charge_omitted(
    energy_instance: Instance,
    energy_legs: LegTable,
) -> None:
    """activity_segments hỗ trợ pre và lược bỏ đoạn sạc khi charge_minutes == 0 (MS09 §4.3)."""
    # pre(B, K) ở slot 3: T(d, K) = 2, Δ = 0 (τ = 16 = L_3), phần còn lại = 14.
    pre_zero_row = TimetableRow(
        slot=3,
        robot="R1",
        activity="task",
        task_id="B",
        mode="pre",
        station="K",
        start=28,
        end=44,
        charge_minutes=0,
        battery_start=26,
        battery_end=10,
    )
    segs_zero = activity_segments(energy_instance, energy_legs, pre_zero_row)
    assert segs_zero == [
        {"kind": "travel", "start": 28, "end": 30},
        {"kind": "travel", "start": 30, "end": 44},
    ]
    assert all(seg["kind"] != "charge" for seg in segs_zero)

    # pre(C, K) với Δ = 3: T(d, K) = 2, sạc 3, T(K, C) + T(C, d) = 6 + 4 = 10.
    pre_nonzero_row = TimetableRow(
        slot=3,
        robot="R2",
        activity="task",
        task_id="C",
        mode="pre",
        station="K",
        start=28,
        end=43,
        charge_minutes=3,
        battery_start=10,
        battery_end=1,
    )
    assert activity_segments(energy_instance, energy_legs, pre_nonzero_row) == [
        {"kind": "travel", "start": 28, "end": 30},
        {"kind": "charge", "start": 30, "end": 33},
        {"kind": "travel", "start": 33, "end": 43},
    ]

    # post(C, K) với Δ = 4: T(d, C) + T(C, K) = 4 + 6 = 10, sạc 4, T(K, d) = 2.
    post_row = TimetableRow(
        slot=3,
        robot="R2",
        activity="task",
        task_id="C",
        mode="post",
        station="K",
        start=28,
        end=44,
        charge_minutes=4,
        battery_start=12,
        battery_end=4,
    )
    assert activity_segments(energy_instance, energy_legs, post_row) == [
        {"kind": "travel", "start": 28, "end": 38},
        {"kind": "charge", "start": 38, "end": 42},
        {"kind": "travel", "start": 42, "end": 44},
    ]


def test_base_equivalence_at_plan_level(
    base_instance: Instance,
    figure2_instance: Instance,
    legacy_instance: Instance,
) -> None:
    """Base + pin (B_max=b0=10**6, không trạm) tương đương plan_base trên demo, figure-2, legacy."""
    cases = [
        ("demo", base_instance),
        ("demo_slot1_15", with_slot_length(base_instance, 1, 15)),
        ("figure2", figure2_instance),
        ("legacy", legacy_instance),
        ("legacy_shelf_9_3", with_cell(legacy_instance, (9, 3), "#")),
    ]
    for label, b_inst in cases:
        e_inst = _as_base_equivalent(b_inst)
        p_base = plan_base(b_inst, algo="astar", method="bt_mrv_fc")
        p_energy = plan_energy(e_inst, algo="astar", method="bt_mrv_fc")

        assert p_energy.status == p_base.status, f"Lệch trạng thái trên {label}"
        if p_base.status == "solved":
            assert validate_plan(b_inst, p_base) == []
            assert validate_plan(e_inst, p_energy) == []
            # Mọi task đều đi thẳng không sạc, cùng thời lượng đi-về với Base.
            base_tasks = {
                r.task_id: (r.robot, r.slot, r.end - r.start)
                for r in p_base.timetable
                if r.activity == "task"
            }
            energy_tasks = {
                r.task_id: (r.robot, r.slot, r.end - r.start)
                for r in p_energy.timetable
                if r.activity == "task"
            }
            assert energy_tasks == base_tasks
            assert all(r.activity != "charge" and r.charge_minutes == 0 for r in p_energy.timetable)


def test_plan_energy_validation_ucs_and_timeout(
    base_instance: Instance,
    energy_instance: Instance,
) -> None:
    """plan_energy chấp nhận cả 5 thuật toán (C12 sửa đổi), từ chối tên lạ và phân biệt timeout."""
    with pytest.raises(ValueError):
        plan_energy(energy_instance, algo="xyz")

    with pytest.raises(ValueError):
        plan_energy(base_instance, algo="astar")

    disabled_energy = replace(
        energy_instance,
        energy=replace(energy_instance.energy, enabled=False),  # type: ignore[arg-type]
    )
    with pytest.raises(ValueError):
        plan_energy(disabled_energy, algo="astar")

    for algo in ("bfs", "dfs", "ucs", "greedy", "astar"):
        plan = plan_energy(energy_instance, algo=algo, method="bt_mrv_fc")
        assert plan.stats["algo"] == algo
        if algo in ("ucs", "astar"):
            assert plan.status == "solved"
            assert validate_plan(energy_instance, plan) == []
        else:
            assert plan.status == "infeasible"
            assert plan.diagnosis is not None
            assert plan.diagnosis.code == "task_time_or_base"
            assert plan.diagnosis.step == 1

    timeout_plan = plan_energy(energy_instance, algo="astar", method="bt_mrv_fc", time_limit_s=0)
    assert timeout_plan.status == "timeout"
    assert timeout_plan.timetable == ()
    assert timeout_plan.routes == {}
    assert timeout_plan.diagnosis is not None
    assert timeout_plan.diagnosis.code == "inconclusive"
    assert timeout_plan.diagnosis.step is None
    assert timeout_plan.diagnosis.tasks == ()
    assert timeout_plan.diagnosis.message


def test_mode_table_on_demo_and_unreachable(
    energy_instance: Instance,
    energy_legs: LegTable,
) -> None:
    """mode_table trên kho mẫu khớp các giá trị kiểm chứng (MS09 §5) và xử lý chặng đứt."""
    table = mode_table(energy_instance, energy_legs)
    # 4 task × 3 hoạt động (direct, pre K, post K) vì chỉ K bật.
    assert len(table) == 12
    by_key = {(r["task"], r["mode"], r["station"]): r for r in table}

    assert by_key[("A", "direct", None)] == {
        "task": "A",
        "mode": "direct",
        "station": None,
        "tau": 16,
        "E1": None,
        "E2": 16,
        "fits_slots": [1],
    }
    assert by_key[("A", "pre", "K")] == {
        "task": "A",
        "mode": "pre",
        "station": "K",
        "tau": 20,
        "E1": 2,
        "E2": 18,
        "fits_slots": [],
    }
    assert by_key[("B", "pre", "K")] == {
        "task": "B",
        "mode": "pre",
        "station": "K",
        "tau": 16,
        "E1": 2,
        "E2": 14,
        "fits_slots": [1, 3],
    }
    assert by_key[("C", "post", "K")] == {
        "task": "C",
        "mode": "post",
        "station": "K",
        "tau": 12,
        "E1": 10,
        "E2": 2,
        "fits_slots": [1, 2, 3],
    }

    # Trường hợp chặng không tới được.
    unreachable_inst = from_dict(
        {
            "name": "unreachable_mode_table",
            "grid": [".#."],
            "depot": [0, 0],
            "slots": [10],
            "robots": [{"id": "R1", "available": [1], "B_max": 10, "b0": 10}],
            "tasks": [{"id": "T1", "pickup": [0, 2]}],
            "energy": {"enabled": True, "rho": 1, "mu": 0, "refill": False, "stations": []},
        }
    )
    legs_u = build_leg_table(unreachable_inst, "astar")
    assert mode_table(unreachable_inst, legs_u) == [
        {
            "task": "T1",
            "mode": "direct",
            "station": None,
            "tau": None,
            "E1": None,
            "E2": None,
            "fits_slots": [],
        }
    ]


def test_all_five_diagnosis_steps_and_timeout(energy_instance: Instance) -> None:
    """Chẩn đoán vô nghiệm dừng đúng ở từng bước 1..5 và xử lý timeout trả về inconclusive."""
    # Bước 1: Slot 1 = 15 phút -> A và D rỗng miền ngay từ U1–U2.
    step1_inst = with_slot_length(energy_instance, 1, 15)
    p1 = plan_energy(step1_inst)
    assert p1.status == "infeasible" and p1.diagnosis is not None
    assert p1.diagnosis.step == 1
    assert p1.diagnosis.code == "task_time_or_base"
    assert p1.diagnosis.tasks == ("A", "D")
    assert not p1.diagnosis.no_stations
    assert "not enough time" in p1.diagnosis.message.lower()
    assert diagnose(step1_inst, p1.legs, "bt_mrv_fc", 10) == p1.diagnosis.message

    # Bước 2: B_max = 15 -> A và D chỉ rỗng sau U3.
    step2_inst = with_battery(energy_instance, B_max=15)
    p2 = plan_energy(step2_inst)
    assert p2.status == "infeasible" and p2.diagnosis is not None
    assert p2.diagnosis.step == 2
    assert p2.diagnosis.code == "task_battery"
    assert p2.diagnosis.tasks == ("A", "D")
    assert "needs more battery than is possible" in p2.diagnosis.message.lower()

    # Bước 3: Base vô nghiệm (1 robot, 1 slot, 2 task đủ thời gian và pin).
    step3_inst = from_dict(
        {
            "name": "base_infeasible_energy",
            "grid": ["...."],
            "depot": [0, 0],
            "slots": [10],
            "robots": [{"id": "R1", "available": [1], "B_max": 100, "b0": 100}],
            "tasks": [
                {"id": "T1", "pickup": [0, 1]},
                {"id": "T2", "pickup": [0, 2]},
            ],
            "energy": {"enabled": True, "rho": 1, "mu": 0, "refill": False, "stations": []},
        }
    )
    p3 = plan_energy(step3_inst)
    assert p3.status == "infeasible" and p3.diagnosis is not None
    assert p3.diagnosis.step == 3
    assert p3.diagnosis.code == "base_infeasible"
    assert p3.diagnosis.tasks == ()
    assert "standard" in p3.diagnosis.message.lower()

    # Bước 4: thiếu trạm sạc (energy-6a).
    step4_inst = with_battery(energy_instance, b0=22, robot_id="R2")
    p4 = plan_energy(step4_inst)
    assert p4.status == "infeasible" and p4.diagnosis is not None
    assert p4.diagnosis.step == 4
    assert p4.diagnosis.code == "station_shortage"
    assert p4.diagnosis.tasks == ()
    assert "not enough charging stations" in p4.diagnosis.message.lower()

    # Bước 5 (no_stations=True): energy-4.
    step5_no_st = with_station_active(energy_instance, "K", False)
    p5a = plan_energy(step5_no_st)
    assert p5a.status == "infeasible" and p5a.diagnosis is not None
    assert p5a.diagnosis.step == 5
    assert p5a.diagnosis.code == "chain_battery"
    assert p5a.diagnosis.no_stations is True
    assert "no charging station is active" in p5a.diagnosis.message.lower()

    # Bước 5 (no_stations=False): station-x3 (K bật nhưng quá xa).
    step5_with_st = with_station_cell(with_cell(energy_instance, (0, 4), "."), "K", (0, 4))
    p5b = plan_energy(step5_with_st)
    assert p5b.status == "infeasible" and p5b.diagnosis is not None
    assert p5b.diagnosis.step == 5
    assert p5b.diagnosis.code == "chain_battery"
    assert p5b.diagnosis.no_stations is False
    assert "not enough battery across the slots" in p5b.diagnosis.message.lower()

    # Timeout trong quá trình nới lỏng (bước 3/4) trả về inconclusive.
    timeout_diag = diagnose_detail(step4_inst, p4.legs, "bt_mrv_fc", 0)
    assert timeout_diag.code == "inconclusive"
    assert timeout_diag.step is None
    assert timeout_diag.tasks == ()


def test_battery_edit_helpers_are_pure_and_revalidated(
    base_instance: Instance,
    energy_instance: Instance,
) -> None:
    """Các hàm with_battery/station/refill/charge_params thuần túy và kiểm tra lại bằng loader."""
    before = dumps(energy_instance)

    # with_battery: đặt B_max không kèm b0 sẽ đặt b0 = B_max cho mọi robot.
    e_bmax = with_battery(energy_instance, B_max=30)
    assert all(r.B_max == 30 and r.b0 == 30 for r in e_bmax.robots)

    # with_battery: chỉ đổi b0 cho một robot.
    e_r2 = with_battery(energy_instance, b0=20, robot_id="R2")
    assert e_r2.robot("R1").b0 == 26 and e_r2.robot("R2").b0 == 20
    assert e_r2.robot("R2").B_max == 26

    # with_battery: đặt cả B_max và b0 cho một robot.
    e_both = with_battery(energy_instance, B_max=32, b0=18, robot_id="R1")
    assert e_both.robot("R1").B_max == 32 and e_both.robot("R1").b0 == 18
    assert e_both.robot("R2").B_max == 26 and e_both.robot("R2").b0 == 26

    # with_station_active / with_station_cell / with_refill / with_charge_params.
    e_k_off = with_station_active(energy_instance, "K", False)
    assert e_k_off.active_stations() == ()

    e_k_move = with_station_cell(energy_instance, "K", (2, 4))
    assert e_k_move.point_cell("K") == (2, 4)

    e_refill = with_refill(energy_instance, True)
    assert e_refill.energy is not None and e_refill.energy.refill is True

    e_params = with_charge_params(energy_instance, rho=2, mu=5)
    assert e_params.energy is not None and e_params.energy.rho == 2 and e_params.energy.mu == 5

    # Các trường hợp không hợp lệ phải ném InstanceError và không làm đổi bản gốc.
    with pytest.raises(InstanceError):
        with_battery(base_instance, B_max=20)
    with pytest.raises(InstanceError):
        with_battery(energy_instance, B_max=0)
    with pytest.raises(InstanceError):
        with_battery(energy_instance, b0=99)  # b0 > B_max
    with pytest.raises(InstanceError):
        with_battery(energy_instance, b0=-1)  # b0 < mu
    with pytest.raises(InstanceError):
        with_battery(energy_instance, b0=10, robot_id="UNKNOWN")
    with pytest.raises(InstanceError):
        with_station_active(energy_instance, "NO_ST", True)
    with pytest.raises(InstanceError):
        with_station_active(base_instance, "K", True)
    with pytest.raises(InstanceError):
        with_station_active(energy_instance, "K", 1)  # type: ignore[arg-type]
    with pytest.raises(InstanceError):
        with_station_cell(energy_instance, "K", energy_instance.depot)  # trùng depot
    with pytest.raises(InstanceError):
        with_station_cell(energy_instance, "K", (0, 0))  # ô kệ
    with pytest.raises(InstanceError):
        with_station_cell(energy_instance, "K", (5, 4))  # ô chậm '~'
    with pytest.raises(InstanceError):
        with_station_cell(energy_instance, "NO_ST", (2, 4))
    with pytest.raises(InstanceError):
        with_refill(base_instance, True)
    with pytest.raises(InstanceError):
        with_refill(energy_instance, 1)  # type: ignore[arg-type]
    with pytest.raises(InstanceError):
        with_charge_params(base_instance, rho=2)
    with pytest.raises(InstanceError):
        with_charge_params(energy_instance, rho=0)
    with pytest.raises(InstanceError):
        with_charge_params(energy_instance, mu=-1)
    with pytest.raises(InstanceError):
        with_charge_params(energy_instance, mu=30)  # mu > b0

    assert dumps(energy_instance) == before
