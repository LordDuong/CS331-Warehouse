"""Kiểm thử mô hình dữ liệu dùng chung trong warehouse/models.py."""

from __future__ import annotations

from dataclasses import FrozenInstanceError, replace

import pytest

from warehouse.models import (
    DIAGNOSIS_CODES,
    Activity,
    Diagnosis,
    EnergyConfig,
    EnergySearchResult,
    Instance,
    Leg,
    Plan,
    Robot,
    Route,
    SearchResult,
    SolveResult,
    Station,
    Task,
    TimetableRow,
)


def test_slot_start_and_end_on_demo(energy_instance: Instance) -> None:
    """slot_start/slot_end trên demo khớp T = (0, 16, 28) và kết thúc (16, 28, 44)."""
    assert energy_instance.m == 3
    assert [energy_instance.slot_start(j) for j in (1, 2, 3)] == [0, 16, 28]
    assert [energy_instance.slot_end(j) for j in (1, 2, 3)] == [16, 28, 44]

    with pytest.raises(ValueError):
        energy_instance.slot_start(0)
    with pytest.raises(ValueError):
        energy_instance.slot_start(4)
    with pytest.raises(ValueError):
        energy_instance.slot_end(0)
    with pytest.raises(ValueError):
        energy_instance.slot_end(4)


def test_robot_and_task_lookup(energy_instance: Instance) -> None:
    """Tra cứu robot/task đúng đối tượng và ném KeyError tiếng Việt khi không tồn tại."""
    r1 = energy_instance.robot("R1")
    assert r1.id == "R1"
    assert r1.B_max == 26
    assert r1.b0 == 26

    task_c = energy_instance.task("C")
    assert task_c.id == "C"
    assert task_c.eligible == frozenset({"R2"})

    with pytest.raises(KeyError, match="Robot"):
        energy_instance.robot("R99")
    with pytest.raises(KeyError, match="Task"):
        energy_instance.task("Z")


def test_active_stations_and_energy_enabled(
    energy_instance: Instance,
    base_instance: Instance,
) -> None:
    """active_stations() trả về (K,) trên demo pin và không phụ thuộc cờ enabled."""
    assert energy_instance.energy_enabled is True
    active = energy_instance.active_stations()
    assert len(active) == 1
    assert active[0].id == "K"
    assert active[0].cell == (1, 4)

    assert base_instance.energy_enabled is False
    assert base_instance.active_stations() == ()

    # Khi enabled=False nhưng có energy config, active_stations() vẫn trả về trạm active
    assert energy_instance.energy is not None
    disabled_inst = replace(
        energy_instance,
        energy=replace(energy_instance.energy, enabled=False),
    )
    assert disabled_inst.energy_enabled is False
    assert [s.id for s in disabled_inst.active_stations()] == ["K"]


def test_point_cell_lookup(energy_instance: Instance) -> None:
    """point_cell tra được depot, task và cả trạm sạc không hoạt động."""
    assert energy_instance.point_cell("depot") == (3, 4)
    assert energy_instance.point_cell("A") == (7, 4)
    assert energy_instance.point_cell("K") == (1, 4)
    assert energy_instance.point_cell("L") == (3, 2)

    with pytest.raises(KeyError, match="Point 'UNKNOWN' not found"):
        energy_instance.point_cell("UNKNOWN")


def test_frozen_dataclasses_raise_frozen_error(energy_instance: Instance) -> None:
    """Các dataclass bất biến ném FrozenInstanceError khi cố tình gán thuộc tính."""
    with pytest.raises(FrozenInstanceError):
        energy_instance.name = "modified"  # type: ignore[misc]

    robot = Robot(id="R1", available=frozenset({1}))
    with pytest.raises(FrozenInstanceError):
        robot.id = "R2"  # type: ignore[misc]

    task = Task(id="A", pickup=(0, 0), eligible=frozenset({"R1"}), window=(1, 1))
    with pytest.raises(FrozenInstanceError):
        task.id = "B"  # type: ignore[misc]

    station = Station(id="K", cell=(1, 4))
    with pytest.raises(FrozenInstanceError):
        station.active = False  # type: ignore[misc]

    energy = EnergyConfig(enabled=True)
    with pytest.raises(FrozenInstanceError):
        energy.rho = 2  # type: ignore[misc]

    leg = Leg(time=4, energy=4, path=((0, 0), (0, 1)))
    with pytest.raises(FrozenInstanceError):
        leg.time = 5  # type: ignore[misc]

    sr = SearchResult(
        algo="astar",
        found=True,
        path=((0, 0),),
        moves=0,
        cost=0,
        expanded=1,
        time_ms=0.1,
    )
    with pytest.raises(FrozenInstanceError):
        sr.found = False  # type: ignore[misc]

    esr = EnergySearchResult(
        algo="astar",
        found=True,
        path=((0, 0),),
        moves=0,
        cost=0,
        expanded=1,
        time_ms=0.1,
        outcome="no_charge",
        charge_minutes=0,
        states_generated=1,
    )
    with pytest.raises(FrozenInstanceError):
        esr.outcome = "with_charge"  # type: ignore[misc]

    act = Activity(kind="idle")
    with pytest.raises(FrozenInstanceError):
        act.kind = "direct"  # type: ignore[misc]

    solve_res = SolveResult(
        method="bt",
        status="infeasible",
        assignment={},
        calls=0,
        backtracks=0,
        time_ms=0.0,
    )
    with pytest.raises(FrozenInstanceError):
        solve_res.calls = 1  # type: ignore[misc]

    row = TimetableRow(
        slot=1,
        robot="R1",
        activity="idle",
        task_id=None,
        mode="none",
        station=None,
        start=0,
        end=0,
        charge_minutes=0,
        battery_start=None,
        battery_end=None,
    )
    with pytest.raises(FrozenInstanceError):
        row.slot = 2  # type: ignore[misc]

    route = Route(cells=())
    with pytest.raises(FrozenInstanceError):
        route.charge_at = 0  # type: ignore[misc]

    diag = Diagnosis(code="base_infeasible", step=3)
    with pytest.raises(FrozenInstanceError):
        diag.step = 4  # type: ignore[misc]

    plan = Plan(
        status="infeasible",
        timetable=(),
        routes={},
        legs={},
        diagnosis=diag,
        stats={},
    )
    with pytest.raises(FrozenInstanceError):
        plan.status = "solved"  # type: ignore[misc]


def test_instance_hashable(energy_instance: Instance, base_instance: Instance) -> None:
    """hash(instance) hoạt động ổn định nhờ terrain/cost dùng field(hash=False)."""
    h1 = hash(energy_instance)
    h2 = hash(base_instance)
    assert isinstance(h1, int)
    assert isinstance(h2, int)
    assert {energy_instance, base_instance} == {energy_instance, base_instance}


def test_leg_found_property() -> None:
    """Leg.found trả về False khi time là None và True khi có đường."""
    assert Leg(None, None, ()).found is False
    assert Leg(0, 0, ((3, 4),)).found is True
    assert Leg(8, 8, ((3, 4), (4, 4))).found is True


def test_diagnosis_codes_complete() -> None:
    """DIAGNOSIS_CODES chứa đủ 8 mã chuẩn theo ARCHITECTURE §4."""
    assert DIAGNOSIS_CODES == (
        "task_domain_empty",
        "pairwise_conflict",
        "task_time_or_base",
        "task_battery",
        "base_infeasible",
        "station_shortage",
        "chain_battery",
        "inconclusive",
    )
