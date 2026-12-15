"""Kiểm thử mô hình hóa CSP Base + pin trong warehouse/scheduling_energy.py (MS08 §5)."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest

from tests.brute_force import Schedule, brute_force, check_schedule
from warehouse import instance_io
from warehouse.csp import METHODS, solve
from warehouse.generator import base_instance as gen_base_instance
from warehouse.generator import small_energy_instance
from warehouse.models import Activity, EnergyConfig, Instance, LegTable
from warehouse.planner import with_cell, with_slot_length
from warehouse.scheduling import build_base_csp
from warehouse.scheduling_energy import (
    activity_of,
    battery_ok,
    build_energy_csp,
    task_domains,
    xvar,
    yvar,
)
from warehouse.search import build_leg_table


def _decode_energy_assignment(instance: Instance, assignment: dict[Any, Any]) -> Schedule:
    """Giải mã phép gán CSP Base + pin thành lịch ``schedule[(r, j)] = (kind, task, station)``."""
    schedule: Schedule = {
        (robot.id, slot): ("idle", None, None)
        for robot in instance.robots
        for slot in range(1, instance.m + 1)
    }
    occupied: set[tuple[str, int]] = set()

    for task in instance.tasks:
        r_id, slot, act = assignment[xvar(task.id)]
        assert isinstance(act, Activity)
        key = (r_id, slot)
        assert key not in occupied, f"Xung đột C1 khi giải mã: {key} bị gán hơn 1 task."
        occupied.add(key)
        schedule[key] = (act.kind, act.task, act.station)

    for robot in instance.robots:
        for slot in range(1, instance.m + 1):
            st = assignment[yvar(robot.id, slot)]
            if st is not None:
                key = (robot.id, slot)
                assert key not in occupied, f"Xung đột C3 khi giải mã: {key} vừa làm task vừa sạc."
                occupied.add(key)
                schedule[key] = ("charge", None, st)

    return schedule


def _to_unlimited_energy(instance: Instance) -> Instance:
    """Chuyển instance Base sang dạng Base + pin vô hạn không có trạm (đặc tả §3, MS08 §5)."""
    robots = tuple(replace(r, B_max=10**6, b0=10**6) for r in instance.robots)
    energy = EnergyConfig(enabled=True, rho=1, mu=0, refill=False, stations=())
    converted = replace(instance, robots=robots, energy=energy)
    assert instance_io.validate(instance_io.to_dict(converted)) == []
    return converted


def _set_all_batteries(instance: Instance, b_max: int, b0: int | None = None) -> Instance:
    """Đặt ``B_max`` và ``b0`` chung cho mọi robot rồi kiểm tra lại hợp lệ."""
    init_b = b_max if b0 is None else b0
    robots = tuple(replace(r, B_max=b_max, b0=init_b) for r in instance.robots)
    updated = replace(instance, robots=robots)
    assert instance_io.validate(instance_io.to_dict(updated)) == []
    return updated


def _set_stations_active(instance: Instance, active_ids: set[str]) -> Instance:
    """Bật đúng các trạm thuộc ``active_ids`` và tắt các trạm còn lại."""
    assert instance.energy is not None
    stations = tuple(replace(s, active=(s.id in active_ids)) for s in instance.energy.stations)
    updated = replace(instance, energy=replace(instance.energy, stations=stations))
    assert instance_io.validate(instance_io.to_dict(updated)) == []
    return updated


def _build_seven_demo_cases(energy_instance: Instance) -> list[tuple[str, Instance, str]]:
    """Dựng đúng 7 tình huống demo pin trong ARCHITECTURE §11 bằng ``dataclasses.replace``."""
    assert energy_instance.energy is not None
    step1 = _set_all_batteries(energy_instance, 30)
    step2 = energy_instance
    step3 = _set_all_batteries(energy_instance, 15)
    step4 = _set_stations_active(energy_instance, set())
    step5 = replace(step4, energy=replace(step4.energy, refill=True))  # type: ignore[arg-type]

    r1, r2 = energy_instance.robots
    step6a = replace(energy_instance, robots=(r1, replace(r2, b0=22)))
    step6b = _set_stations_active(step6a, {"K", "L"})

    cases = [
        ("step-1-bmax30", step1, "solved"),
        ("step-2-bmax26", step2, "solved"),
        ("step-3-bmax15", step3, "infeasible"),
        ("step-4-no-station", step4, "infeasible"),
        ("step-5-refill", step5, "solved"),
        ("step-6a-station-shortage", step6a, "infeasible"),
        ("step-6b-add-L", step6b, "solved"),
    ]
    for _name, inst, _expected in cases:
        assert instance_io.validate(instance_io.to_dict(inst)) == []
    return cases


# ---------------------------------------------------------------------------
# 1. Cấu trúc biến và miền trên instance demo (B_max = 26 và B_max = 15)
# ---------------------------------------------------------------------------


def test_demo_csp_shape_bmax26(energy_instance: Instance, energy_legs: LegTable) -> None:
    """Demo K bật, B_max=26: 4 X + 6 Y; |X_A|=2, |X_B|=14, |X_C|=9, |X_D|=2; Y=[None,'K']."""
    csp = build_energy_csp(energy_instance, energy_legs)

    expected_vars = [
        xvar("A"),
        xvar("B"),
        xvar("C"),
        xvar("D"),
        yvar("R1", 1),
        yvar("R1", 2),
        yvar("R1", 3),
        yvar("R2", 1),
        yvar("R2", 2),
        yvar("R2", 3),
    ]
    assert csp.variables == expected_vars

    direct_a = Activity(kind="direct", task="A")
    assert csp.domains[xvar("A")] == [("R1", 1, direct_a), ("R2", 1, direct_a)]
    assert len(csp.domains[xvar("B")]) == 14
    assert len(csp.domains[xvar("C")]) == 9
    assert len(csp.domains[xvar("D")]) == 2

    # Kiểm tra thứ tự robot-major, slot tăng dần, chế độ direct -> pre -> post cho B.
    b_dom = csp.domains[xvar("B")]
    assert b_dom[:4] == [
        ("R1", 1, Activity(kind="direct", task="B")),
        ("R1", 1, Activity(kind="pre", task="B", station="K")),
        ("R1", 1, Activity(kind="post", task="B", station="K")),
        ("R1", 2, Activity(kind="direct", task="B")),
    ]

    for robot in energy_instance.robots:
        for slot in range(1, energy_instance.m + 1):
            assert csp.domains[yvar(robot.id, slot)] == [None, "K"]

    # task_domains(battery_filter=True) khớp hoàn toàn miền X của build_energy_csp.
    td_filtered = task_domains(energy_instance, energy_legs, battery_filter=True)
    for task in energy_instance.tasks:
        assert td_filtered[task.id] == csp.domains[xvar(task.id)]

    # Phạm vi ràng buộc toàn cục C5: mỗi robot có đúng 1 global check.
    assert len(csp.global_checks) == 2
    scope_r1, _ = csp.global_checks[0]
    scope_r2, _ = csp.global_checks[1]
    assert scope_r1 == frozenset(
        {yvar("R1", 1), yvar("R1", 2), yvar("R1", 3), xvar("A"), xvar("B"), xvar("D")}
    )
    assert scope_r2 == frozenset(
        {
            yvar("R2", 1),
            yvar("R2", 2),
            yvar("R2", 3),
            xvar("A"),
            xvar("B"),
            xvar("C"),
            xvar("D"),
        }
    )


def test_demo_csp_shape_bmax15(energy_instance: Instance, energy_legs: LegTable) -> None:
    """Demo B_max=15: X_A và X_D rỗng do U3 (không rỗng sau U1–U2); |X_B|=6, |X_C|=9."""
    inst15 = _set_all_batteries(energy_instance, 15)
    csp = build_energy_csp(inst15, energy_legs)

    assert csp.domains[xvar("A")] == []
    assert csp.domains[xvar("D")] == []
    assert len(csp.domains[xvar("B")]) == 6
    assert len(csp.domains[xvar("C")]) == 9

    # Chẩn đoán bước 1 vs bước 2: U1–U2 giữ nguyên miền A, D; chỉ U3 mới làm rỗng chúng.
    td_u12 = task_domains(inst15, energy_legs, battery_filter=False)
    td_u123 = task_domains(inst15, energy_legs, battery_filter=True)
    assert len(td_u12["A"]) == 2
    assert len(td_u12["D"]) == 2
    assert td_u123["A"] == []
    assert td_u123["D"] == []


# ---------------------------------------------------------------------------
# 2. Hồi quy lỗi v1 (ARCHITECTURE §11, đặc tả §8.6)
# ---------------------------------------------------------------------------


def test_v1_bug_regression_unit(
    v1_regression_instance: Instance,
    v1_regression_legs: LegTable,
) -> None:
    """Kiểm tra trực tiếp activity_of và battery_ok trên phép gán dở dang/đầy đủ ca hồi quy v1."""
    r = "R1"
    csp = build_energy_csp(v1_regression_instance, v1_regression_legs)
    direct_t = Activity(kind="direct", task="t")
    post_tk = Activity(kind="post", task="t", station="k")
    direct_u = Activity(kind="direct", task="u")

    partial_assign = {
        yvar(r, 1): None,
        xvar("u"): (r, 2, direct_u),
    }

    # X_t chưa gán và còn giá trị trên (R1, 1) -> slot 1 là UNKNOWN -> battery_ok phải True.
    assert activity_of(v1_regression_instance, r, 1, partial_assign, csp.domains) is None
    assert (
        battery_ok(v1_regression_instance, v1_regression_legs, r, partial_assign, csp.domains)
        is True
    )

    # Miền X_t không còn giá trị nào trên (R1, 1) -> slot 1 chắc chắn idle -> battery_ok phải False.
    restricted_empty = {**csp.domains, xvar("t"): []}
    assert activity_of(v1_regression_instance, r, 1, partial_assign, restricted_empty) == Activity(
        kind="idle"
    )
    assert (
        battery_ok(v1_regression_instance, v1_regression_legs, r, partial_assign, restricted_empty)
        is False
    )

    restricted_other_slot = {**csp.domains, xvar("t"): [(r, 2, direct_t)]}
    assert activity_of(
        v1_regression_instance, r, 1, partial_assign, restricted_other_slot
    ) == Activity(kind="idle")
    assert (
        battery_ok(
            v1_regression_instance,
            v1_regression_legs,
            r,
            partial_assign,
            restricted_other_slot,
        )
        is False
    )

    # Phép gán đầy đủ dùng post(t, k) ở slot 1 -> True; dùng direct(t) -> False.
    complete_post = {
        xvar("t"): (r, 1, post_tk),
        xvar("u"): (r, 2, direct_u),
        yvar(r, 1): None,
        yvar(r, 2): None,
    }
    assert (
        battery_ok(v1_regression_instance, v1_regression_legs, r, complete_post, csp.domains)
        is True
    )

    complete_direct = {
        xvar("t"): (r, 1, direct_t),
        xvar("u"): (r, 2, direct_u),
        yvar(r, 1): None,
        yvar(r, 2): None,
    }
    assert (
        battery_ok(v1_regression_instance, v1_regression_legs, r, complete_direct, csp.domains)
        is False
    )


@pytest.mark.parametrize("method", METHODS)
def test_v1_bug_regression_end_to_end(
    v1_regression_instance: Instance,
    v1_regression_legs: LegTable,
    method: str,
) -> None:
    """Cả 3 phương pháp đều giải được ca hồi quy v1 (dùng pre/post); chỉ direct thì vô nghiệm."""
    csp_full = build_energy_csp(v1_regression_instance, v1_regression_legs)
    res_full = solve(csp_full, method, time_limit_s=10)
    assert res_full.status == "solved"
    assert res_full.assignment[xvar("t")][2].kind in ("pre", "post")

    sched = _decode_energy_assignment(v1_regression_instance, res_full.assignment)
    assert check_schedule(v1_regression_instance, v1_regression_legs, sched) == []

    bf_status, bf_sched = brute_force(v1_regression_instance, v1_regression_legs)
    assert bf_status == "solved"
    assert (
        bf_sched is not None
        and check_schedule(v1_regression_instance, v1_regression_legs, bf_sched) == []
    )

    csp_direct = build_energy_csp(v1_regression_instance, v1_regression_legs, modes=("direct",))
    res_direct = solve(csp_direct, method, time_limit_s=10)
    assert res_direct.status == "infeasible"


# ---------------------------------------------------------------------------
# 3. Tương đương Base (đặc tả §3, MS08 §5)
# ---------------------------------------------------------------------------


def test_base_equivalence_named_and_50_random_instances(
    base_instance: Instance,
    figure2_instance: Instance,
    legacy_instance: Instance,
) -> None:
    """Pin vô hạn, không trạm bật: Y=[None], X chỉ direct, trạng thái khớp Base trên mọi ca."""
    named_instances = [
        base_instance,
        with_slot_length(base_instance, 1, 15),
        figure2_instance,
        legacy_instance,
        with_cell(legacy_instance, (9, 3), "#"),
    ]
    random_instances = [gen_base_instance(seed) for seed in range(50)]

    for inst in [*named_instances, *random_instances]:
        legs = build_leg_table(inst, "astar")
        energy_inst = _to_unlimited_energy(inst)

        base_csp = build_base_csp(inst, legs)
        energy_csp = build_energy_csp(energy_inst, legs)

        for robot in energy_inst.robots:
            for slot in range(1, energy_inst.m + 1):
                assert energy_csp.domains[yvar(robot.id, slot)] == [None]

        for task in energy_inst.tasks:
            for _r, _j, act in energy_csp.domains[xvar(task.id)]:
                assert act.kind == "direct"

        for method in METHODS:
            base_res = solve(base_csp, method, time_limit_s=10)
            energy_res = solve(energy_csp, method, time_limit_s=10)
            assert base_res.status != "timeout"
            assert energy_res.status != "timeout"
            assert energy_res.status == base_res.status, (
                f"Lệch trạng thái Base vs Base+pin vô hạn ở '{inst.name}' ({method}): "
                f"base={base_res.status}, energy={energy_res.status}."
            )


# ---------------------------------------------------------------------------
# 4. 7 tình huống demo, drop_station, drop_battery và partial_check=False
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("method", METHODS)
def test_seven_demo_cases_statuses(energy_instance: Instance, method: str) -> None:
    """7 tình huống demo pin (ARCHITECTURE §11) cho đúng trạng thái trên cả 3 phương pháp."""
    legs = build_leg_table(energy_instance, "astar")
    for name, inst, expected in _build_seven_demo_cases(energy_instance):
        csp = build_energy_csp(inst, legs)
        res = solve(csp, method, time_limit_s=10)
        assert res.status == expected, f"{name} ({method}): kỳ vọng {expected}, nhận {res.status}."
        if expected == "solved":
            sched = _decode_energy_assignment(inst, res.assignment)
            assert check_schedule(inst, legs, sched) == []
            if name == "step-2-bmax26":
                # B không bao giờ nằm ở slot 2; robot làm B sạc ở K tại slot 2 rồi làm B ở slot 3.
                r_b, slot_b, _act_b = res.assignment[xvar("B")]
                assert slot_b == 3
                assert res.assignment[yvar(r_b, 2)] == "K"
        if name == "step-3-bmax15":
            assert res.calls == 0 and res.backtracks == 0


@pytest.mark.parametrize("method", METHODS)
def test_drop_station_makes_step6a_solved(energy_instance: Instance, method: str) -> None:
    """Bỏ C4 (drop_station=True) làm tình huống 6a chuyển từ vô nghiệm thành khả thi."""
    legs = build_leg_table(energy_instance, "astar")
    r1, r2 = energy_instance.robots
    step6a = replace(energy_instance, robots=(r1, replace(r2, b0=22)))

    csp_relaxed = build_energy_csp(step6a, legs, drop_station=True)
    res = solve(csp_relaxed, method, time_limit_s=10)
    assert res.status == "solved"
    sched = _decode_energy_assignment(step6a, res.assignment)
    assert check_schedule(step6a, legs, sched, drop_station=True) == []
    # Lịch nới lỏng thực sự vi phạm C4 khi kiểm tra đầy đủ (2 robot cùng sạc K ở slot 2).
    assert check_schedule(step6a, legs, sched, drop_station=False) != []


def test_drop_battery_returns_base_csp(
    energy_instance: Instance,
    energy_legs: LegTable,
) -> None:
    """drop_battery=True trả về đúng CSP Base (C2): cùng biến, miền và không có global_checks."""
    base_csp = build_base_csp(energy_instance, energy_legs)
    dropped = build_energy_csp(energy_instance, energy_legs, drop_battery=True)

    assert dropped.variables == base_csp.variables
    assert dropped.domains == base_csp.domains
    assert dropped.global_checks == []
    assert len(dropped.binary_constraints) == len(base_csp.binary_constraints)


def test_partial_check_false_agrees_on_demo_and_50_small_instances(
    energy_instance: Instance,
) -> None:
    """partial_check=False khớp trạng thái với partial_check=True trên 7 ca demo và 50 seed nhỏ."""
    legs_demo = build_leg_table(energy_instance, "astar")
    for name, inst, expected in _build_seven_demo_cases(energy_instance):
        csp_full = build_energy_csp(inst, legs_demo, partial_check=False)
        for method in METHODS:
            res = solve(csp_full, method, time_limit_s=10)
            assert res.status == expected, f"partial_check=False lệch ở {name} ({method})."
            if res.status == "solved":
                sched = _decode_energy_assignment(inst, res.assignment)
                assert check_schedule(inst, legs_demo, sched) == []

    for seed in range(50):
        inst = small_energy_instance(seed)
        legs = build_leg_table(inst, "ucs")
        csp_on = build_energy_csp(inst, legs, partial_check=True)
        csp_off = build_energy_csp(inst, legs, partial_check=False)
        for method in METHODS:
            res_on = solve(csp_on, method, time_limit_s=10)
            res_off = solve(csp_off, method, time_limit_s=10)
            assert res_on.status != "timeout" and res_off.status != "timeout"
            assert res_off.status == res_on.status, (
                f"partial_check=False lệch ở seed={seed} ({method}): "
                f"on={res_on.status}, off={res_off.status}."
            )


# ---------------------------------------------------------------------------
# 5. Kiểm tra hợp lệ đầu vào, chế độ modes, bộ sinh nhỏ và oracle check_schedule
# ---------------------------------------------------------------------------


def test_modes_always_includes_direct_and_rejects_unknown(
    energy_instance: Instance,
    energy_legs: LegTable,
) -> None:
    """modes luôn bao gồm 'direct' và ném ValueError khi gặp tên chế độ lạ."""
    csp_pre = build_energy_csp(energy_instance, energy_legs, modes=("pre",))
    kinds_b = {act.kind for _r, _j, act in csp_pre.domains[xvar("B")]}
    assert kinds_b == {"direct", "pre"}
    assert len(csp_pre.domains[xvar("A")]) == 2  # A chỉ có direct

    with pytest.raises(ValueError):
        build_energy_csp(energy_instance, energy_legs, modes=("invalid",))
    with pytest.raises(ValueError):
        build_energy_csp(energy_instance, energy_legs, modes="direct")


def test_missing_or_disabled_energy_raises_value_error(
    base_instance: Instance,
    base_legs: LegTable,
    energy_instance: Instance,
    energy_legs: LegTable,
) -> None:
    """Thiếu energy hoặc enabled=False ném ValueError ở build_energy_csp/task_domains/battery_ok."""
    assert energy_instance.energy is not None
    disabled_inst = replace(energy_instance, energy=replace(energy_instance.energy, enabled=False))

    for bad_inst, legs in ((base_instance, base_legs), (disabled_inst, energy_legs)):
        with pytest.raises(ValueError):
            build_energy_csp(bad_inst, legs)
        with pytest.raises(ValueError):
            build_energy_csp(bad_inst, legs, drop_battery=True)
        with pytest.raises(ValueError):
            task_domains(bad_inst, legs, battery_filter=True)
        with pytest.raises(ValueError):
            battery_ok(bad_inst, legs, "R1", {}, {})


def test_small_energy_instance_determinism_and_validation() -> None:
    """small_energy_instance tất định theo seed, hợp lệ theo instance_io và đúng cỡ nhỏ."""
    a = small_energy_instance(17)
    b = small_energy_instance(17)
    c = small_energy_instance(18)

    assert instance_io.dumps(a) == instance_io.dumps(b)
    assert instance_io.dumps(a) != instance_io.dumps(c)

    for seed in range(20):
        inst = small_energy_instance(seed)
        assert instance_io.validate(instance_io.to_dict(inst)) == []
        assert inst.energy is not None and inst.energy.enabled is True
        assert inst.energy.refill is False
        assert inst.energy.rho in (1, 2)
        assert inst.energy.mu in (0, 1)
        assert len(inst.grid) == 6 and all(len(row) == 6 for row in inst.grid)
        assert len(inst.robots) == 2
        assert 2 <= inst.m <= 3
        assert 2 <= len(inst.tasks) <= 3
        assert 1 <= len(inst.active_stations()) <= 2


def test_check_schedule_detects_deliberate_violations(
    energy_instance: Instance,
    energy_legs: LegTable,
) -> None:
    """check_schedule phát hiện thiếu task, trùng trạm C4, sai thứ tự C2 và cạn pin C5."""
    csp = build_energy_csp(energy_instance, energy_legs)
    res = solve(csp, "bt_mrv_fc", time_limit_s=10)
    assert res.status == "solved"
    valid_sched = _decode_energy_assignment(energy_instance, res.assignment)
    assert check_schedule(energy_instance, energy_legs, valid_sched) == []

    # 1. Bỏ mất một task (thay bằng idle) -> báo thiếu task.
    r_b, slot_b, _ = res.assignment[xvar("B")]
    missing_task_sched = dict(valid_sched)
    missing_task_sched[(r_b, slot_b)] = ("idle", None, None)
    assert check_schedule(energy_instance, energy_legs, missing_task_sched) != []

    # 2. Cả hai robot cùng sạc ở K trong slot 2 -> vi phạm C4.
    clash_sched = dict(valid_sched)
    clash_sched[("R1", 2)] = ("charge", None, "K")
    clash_sched[("R2", 2)] = ("charge", None, "K")
    assert check_schedule(energy_instance, energy_legs, clash_sched) != []

    # 3. Hạ pin đầu của robot làm B xuống rất thấp -> vi phạm chuỗi pin C5.
    low_robots = tuple(replace(r, b0=5) if r.id == r_b else r for r in energy_instance.robots)
    low_inst = replace(energy_instance, robots=low_robots)
    assert check_schedule(low_inst, energy_legs, valid_sched) != []


def test_c4_xx_and_xy_station_conflicts_and_drop_station() -> None:
    """Ràng buộc C4 chặn đúng xung đột trạm trên cả cặp X–X (pre/post) lẫn cặp X–Y."""
    # Hai robot chỉ làm được ở slot 1, cả hai task đều buộc phải ghé trạm K duy nhất (X–X C4).
    inst_xx = instance_io.from_dict(
        {
            "name": "c4_xx_conflict",
            "grid": ["....."],
            "depot": [0, 0],
            "slots": [20],
            "robots": [
                {"id": "R1", "available": [1], "B_max": 20, "b0": 3},
                {"id": "R2", "available": [1], "B_max": 20, "b0": 3},
            ],
            "tasks": [
                {"id": "T1", "pickup": [0, 3], "eligible": ["R1"], "window": [1, 1]},
                {"id": "T2", "pickup": [0, 4], "eligible": ["R2"], "window": [1, 1]},
            ],
            "energy": {
                "enabled": True,
                "rho": 1,
                "mu": 0,
                "refill": False,
                "stations": [{"id": "K", "cell": [0, 1], "active": True}],
            },
        }
    )
    legs_xx = build_leg_table(inst_xx, "ucs")
    assert brute_force(inst_xx, legs_xx)[0] == "infeasible"
    assert brute_force(inst_xx, legs_xx, drop_station=True)[0] == "solved"
    for method in METHODS:
        assert solve(build_energy_csp(inst_xx, legs_xx), method).status == "infeasible"
        res_rel = solve(build_energy_csp(inst_xx, legs_xx, drop_station=True), method)
        assert res_rel.status == "solved"
        sched = _decode_energy_assignment(inst_xx, res_rel.assignment)
        assert check_schedule(inst_xx, legs_xx, sched, drop_station=True) == []
        assert check_schedule(inst_xx, legs_xx, sched, drop_station=False) != []

    # R1 buộc làm T1 ở slot 1 bằng pre(T1, K) (b0=3, T1 cần 6); R2 buộc chỉ sạc K ở slot 1
    # để đủ pin làm T2 ở slot 2 (b0=2, T2 cần 8 và L_2=8 không đủ thời gian ghé K) -> X–Y C4.
    inst_xy = instance_io.from_dict(
        {
            "name": "c4_xy_conflict",
            "grid": ["....."],
            "depot": [0, 0],
            "slots": [20, 8],
            "robots": [
                {"id": "R1", "available": [1, 2], "B_max": 20, "b0": 3},
                {"id": "R2", "available": [1, 2], "B_max": 20, "b0": 2},
            ],
            "tasks": [
                {"id": "T1", "pickup": [0, 3], "eligible": ["R1"], "window": [1, 1]},
                {"id": "T2", "pickup": [0, 4], "eligible": ["R2"], "window": [2, 2]},
            ],
            "energy": {
                "enabled": True,
                "rho": 1,
                "mu": 0,
                "refill": False,
                "stations": [{"id": "K", "cell": [0, 1], "active": True}],
            },
        }
    )
    legs_xy = build_leg_table(inst_xy, "ucs")
    assert brute_force(inst_xy, legs_xy)[0] == "infeasible"
    assert brute_force(inst_xy, legs_xy, drop_station=True)[0] == "solved"
    for method in METHODS:
        assert solve(build_energy_csp(inst_xy, legs_xy), method).status == "infeasible"
        res_rel = solve(build_energy_csp(inst_xy, legs_xy, drop_station=True), method)
        assert res_rel.status == "solved"
        sched = _decode_energy_assignment(inst_xy, res_rel.assignment)
        assert check_schedule(inst_xy, legs_xy, sched, drop_station=True) == []
        assert check_schedule(inst_xy, legs_xy, sched, drop_station=False) != []


def test_unreachable_station_and_pickup_and_refill_agreement() -> None:
    """Trạm/task cô lập không gây lỗi (U2/U4 loại sạch) và refill=True khớp brute_force."""
    inst = instance_io.from_dict(
        {
            "name": "unreachable_station",
            "grid": ["..#.."],
            "depot": [0, 0],
            "slots": [10, 10],
            "robots": [{"id": "R1", "available": [1, 2], "B_max": 10, "b0": 2}],
            "tasks": [{"id": "T1", "pickup": [0, 1], "eligible": ["R1"], "window": [1, 2]}],
            "energy": {
                "enabled": True,
                "rho": 1,
                "mu": 0,
                "refill": True,
                "stations": [{"id": "K", "cell": [0, 4], "active": True}],
            },
        }
    )
    legs = build_leg_table(inst, "ucs")
    csp = build_energy_csp(inst, legs)
    # Trạm K không tới được -> Y chỉ còn [None], X chỉ còn direct.
    assert csp.domains[yvar("R1", 1)] == [None]
    assert csp.domains[yvar("R1", 2)] == [None]
    assert all(act.kind == "direct" for _r, _j, act in csp.domains[xvar("T1")])
    # Với refill=True, đầu slot 1 đặt b = B_max = 10 >= 2 nên khả thi và khớp brute_force.
    assert brute_force(inst, legs)[0] == "solved"
    for method in METHODS:
        res = solve(csp, method)
        assert res.status == "solved"
        assert check_schedule(inst, legs, _decode_energy_assignment(inst, res.assignment)) == []


def test_binary_constraints_omit_non_conflicting_pairs_and_do_not_mutate() -> None:
    """Chỉ thêm ràng buộc đôi khi hai miền có thể xung đột; giải CSP không biến đổi đầu vào."""
    inst = instance_io.from_dict(
        {
            "name": "non_conflicting",
            "grid": ["....."],
            "depot": [0, 0],
            "slots": [10, 10],
            "robots": [
                {"id": "R1", "available": [1], "B_max": 20, "b0": 20},
                {"id": "R2", "available": [2], "B_max": 20, "b0": 20},
            ],
            "tasks": [
                {"id": "T1", "pickup": [0, 1], "eligible": ["R1"], "window": [1, 1]},
                {
                    "id": "T2",
                    "pickup": [0, 2],
                    "eligible": ["R2"],
                    "window": [2, 2],
                    "after": ["T1"],
                },
            ],
            "energy": {"enabled": True, "rho": 1, "mu": 0, "refill": False, "stations": []},
        }
    )
    legs = build_leg_table(inst, "ucs")
    csp = build_energy_csp(inst, legs)
    # Không có trạm, miền T1 chỉ (R1, 1), miền T2 chỉ (R2, 2) -> không có cặp C1/C2/C3/C4 xung đột.
    assert csp.binary_constraints == []

    snap_domains = {k: list(v) for k, v in csp.domains.items()}
    for method in METHODS:
        res = solve(csp, method)
        assert res.status == "solved"
    assert csp.domains == snap_domains
