"""Kiểm thử đọc, ghi, áp dụng mặc định và kiểm tra hợp lệ trong warehouse/instance_io.py."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import DATA_DIR
from warehouse.instance_io import (
    DEFAULT_COST,
    DEFAULT_TERRAIN,
    InstanceError,
    dumps,
    from_dict,
    load,
    save,
    to_dict,
    validate,
)
from warehouse.models import Instance


def _valid_energy_dict() -> dict[str, Any]:
    """Tạo một dict instance có pin hợp lệ nhỏ gọn để biến đổi trong các ca kiểm lỗi."""
    return {
        "name": "sample",
        "grid": [
            "....",
            ".#~.",
            "....",
        ],
        "depot": [0, 0],
        "slots": [10, 12, 14],
        "robots": [
            {"id": "R1", "available": [1, 2, 3], "B_max": 20, "b0": 20},
            {"id": "R2", "available": [1, 2, 3], "B_max": 20, "b0": 15},
        ],
        "tasks": [
            {"id": "A", "pickup": [0, 3], "eligible": ["R1", "R2"], "window": [1, 2], "after": []},
            {"id": "B", "pickup": [2, 3], "eligible": ["R1"], "window": [1, 3], "after": ["A"]},
        ],
        "energy": {
            "enabled": True,
            "rho": 2,
            "mu": 2,
            "refill": False,
            "stations": [
                {"id": "K", "cell": [2, 0], "active": True},
            ],
        },
    }


def test_load_all_four_data_files(
    energy_instance: Instance,
    base_instance: Instance,
    figure2_instance: Instance,
    legacy_instance: Instance,
) -> None:
    """Cả bốn file JSON trong data/ đọc được và có cấu trúc đúng kỳ vọng."""
    assert energy_instance.name == "assignment_energy"
    assert energy_instance.m == 3
    assert energy_instance.slots == (16, 12, 16)
    assert len(energy_instance.robots) == 2
    assert all(r.B_max == 26 and r.b0 == 26 for r in energy_instance.robots)
    assert energy_instance.energy is not None
    assert energy_instance.energy.enabled is True
    assert [(s.id, s.active) for s in energy_instance.energy.stations] == [
        ("K", True),
        ("L", False),
    ]

    assert base_instance.name == "assignment_instance"
    assert base_instance.energy is None
    assert all(r.B_max is None and r.b0 is None for r in base_instance.robots)

    assert figure2_instance.name == "figure2_instance"
    assert len(figure2_instance.grid) == 5
    assert figure2_instance.depot == (0, 0)
    assert figure2_instance.energy is None

    assert legacy_instance.name == "legacy_10x10"
    assert len(legacy_instance.grid) == 10
    assert legacy_instance.depot == (9, 0)
    assert legacy_instance.slots == (16, 20)
    assert legacy_instance.energy is None


@pytest.mark.parametrize(
    "filename",
    [
        "assignment_energy.json",
        "assignment_instance.json",
        "figure2_instance.json",
        "legacy_10x10.json",
    ],
)
def test_round_trip_and_canonical_dumps(filename: str, tmp_path: Path) -> None:
    """Kiểm tra vòng tròn from_dict(to_dict), save→load và tính ổn định của dumps."""
    path = DATA_DIR / filename
    inst1 = load(path)
    inst2 = load(path)

    assert from_dict(to_dict(inst1)) == inst1
    assert dumps(inst1) == dumps(inst2)

    out_path = tmp_path / filename
    save(inst1, out_path)
    loaded = load(out_path)
    assert loaded == inst1
    assert out_path.read_text(encoding="utf-8").endswith("\n")


def test_defaults_applied_to_minimal_dict() -> None:
    """Dict tối giản tự điền đầy đủ terrain, cost, available, eligible, window, after."""
    raw: dict[str, Any] = {
        "name": "minimal",
        "grid": ["...", "..."],
        "depot": [0, 0],
        "slots": [10, 12],
        "robots": [{"id": "R1"}, {"id": "R2"}],
        "tasks": [{"id": "T1", "pickup": [1, 2]}],
    }
    snapshot = copy.deepcopy(raw)
    assert validate(raw) == []
    inst = from_dict(raw)

    assert raw == snapshot  # không làm thay đổi dict đầu vào
    assert dict(inst.terrain) == DEFAULT_TERRAIN
    assert dict(inst.cost) == DEFAULT_COST
    assert inst.robot("R1").available == frozenset({1, 2})
    assert inst.robot("R2").available == frozenset({1, 2})
    t1 = inst.task("T1")
    assert t1.eligible == frozenset({"R1", "R2"})
    assert t1.window == (1, 2)
    assert t1.after == ()
    assert inst.energy is None
    assert from_dict(to_dict(inst)) == inst


def test_energy_disabled_without_robot_battery_loads_fine() -> None:
    """energy.enabled=false với robot không khai báo B_max/b0 vẫn nạp hợp lệ và giữ trạm."""
    data = _valid_energy_dict()
    data["energy"]["enabled"] = False
    data["robots"] = [{"id": "R1"}, {"id": "R2"}]

    inst = from_dict(data)
    assert inst.energy is not None
    assert inst.energy.enabled is False
    assert inst.energy_enabled is False
    assert len(inst.energy.stations) == 1
    assert inst.energy.stations[0].id == "K"
    assert inst.robot("R1").B_max is None
    assert inst.robot("R1").b0 is None
    assert from_dict(to_dict(inst)) == inst


def test_precedence_cycle_is_allowed_by_loader() -> None:
    """Chu trình thứ tự (A sau B, B sau A) không phải lỗi loader (ARCHITECTURE §5.1)."""
    data = _valid_energy_dict()
    data["tasks"][0]["after"] = ["B"]
    data["tasks"][1]["after"] = ["A"]
    inst = from_dict(data)
    assert inst.task("A").after == ("B",)
    assert inst.task("B").after == ("A",)


# --- Các ca kiểm thử đầu vào bị từ chối (một ca cho mỗi lỗi) ---


def test_reject_non_rectangular_grid() -> None:
    data = _valid_energy_dict()
    data["grid"] = ["....", "...", "...."]
    with pytest.raises(InstanceError, match="not rectangular"):
        from_dict(data)


def test_reject_unknown_grid_char() -> None:
    data = _valid_energy_dict()
    data["grid"] = ["....", ".#X.", "...."]
    with pytest.raises(InstanceError, match="'X'"):
        from_dict(data)


def test_reject_depot_on_shelf() -> None:
    data = _valid_energy_dict()
    data["depot"] = [1, 1]
    with pytest.raises(InstanceError, match="depot.*shelf"):
        from_dict(data)


def test_reject_pickup_on_slow_cell() -> None:
    data = _valid_energy_dict()
    data["tasks"][0]["pickup"] = [1, 2]
    with pytest.raises(InstanceError, match="pickup.*slow"):
        from_dict(data)


def test_reject_station_on_depot() -> None:
    data = _valid_energy_dict()
    data["energy"]["stations"][0]["cell"] = [0, 0]
    with pytest.raises(InstanceError, match="must not be on the depot cell"):
        from_dict(data)


def test_reject_station_on_shelf() -> None:
    data = _valid_energy_dict()
    data["energy"]["stations"][0]["cell"] = [1, 1]
    with pytest.raises(InstanceError, match="charging station.*shelf"):
        from_dict(data)


def test_reject_window_start_zero() -> None:
    data = _valid_energy_dict()
    data["tasks"][0]["window"] = [0, 1]
    with pytest.raises(InstanceError, match="window"):
        from_dict(data)


def test_reject_window_inverted() -> None:
    data = _valid_energy_dict()
    data["tasks"][0]["window"] = [2, 1]
    with pytest.raises(InstanceError, match="window"):
        from_dict(data)


def test_reject_window_exceeds_m() -> None:
    data = _valid_energy_dict()
    data["tasks"][0]["window"] = [1, 4]
    with pytest.raises(InstanceError, match="window"):
        from_dict(data)


def test_reject_unknown_robot_in_eligible() -> None:
    data = _valid_energy_dict()
    data["tasks"][0]["eligible"] = ["R1", "R9"]
    with pytest.raises(InstanceError, match="R9"):
        from_dict(data)


def test_reject_empty_eligible() -> None:
    data = _valid_energy_dict()
    data["tasks"][0]["eligible"] = []
    with pytest.raises(InstanceError, match="eligible.*empty"):
        from_dict(data)


def test_reject_unknown_task_in_after() -> None:
    data = _valid_energy_dict()
    data["tasks"][0]["after"] = ["Z"]
    with pytest.raises(InstanceError, match="Task 'Z'"):
        from_dict(data)


def test_reject_task_after_itself() -> None:
    data = _valid_energy_dict()
    data["tasks"][0]["after"] = ["A"]
    with pytest.raises(InstanceError, match="depend on itself"):
        from_dict(data)


def test_reject_duplicate_task_id() -> None:
    data = _valid_energy_dict()
    data["tasks"].append({"id": "A", "pickup": [2, 2]})
    with pytest.raises(InstanceError, match="Duplicate task id 'A'"):
        from_dict(data)


def test_reject_task_id_depot() -> None:
    data = _valid_energy_dict()
    data["tasks"][1]["id"] = "depot"
    with pytest.raises(InstanceError, match="must not be 'depot'"):
        from_dict(data)


def test_reject_task_id_equals_station_id() -> None:
    data = _valid_energy_dict()
    data["tasks"][1]["id"] = "K"
    with pytest.raises(InstanceError, match="is the same as charging station id"):
        from_dict(data)


def test_reject_duplicate_robot_id() -> None:
    data = _valid_energy_dict()
    data["robots"].append({"id": "R1", "available": [1], "B_max": 20, "b0": 20})
    with pytest.raises(InstanceError, match="Duplicate robot id 'R1'"):
        from_dict(data)


def test_reject_b0_greater_than_b_max() -> None:
    data = _valid_energy_dict()
    data["robots"][0]["b0"] = 25
    with pytest.raises(InstanceError, match="greater than B_max"):
        from_dict(data)


def test_reject_b0_less_than_mu() -> None:
    data = _valid_energy_dict()
    data["robots"][0]["b0"] = 1
    with pytest.raises(InstanceError, match="below the reserve mu"):
        from_dict(data)


def test_reject_rho_zero() -> None:
    data = _valid_energy_dict()
    data["energy"]["rho"] = 0
    with pytest.raises(InstanceError, match="rho"):
        from_dict(data)


def test_reject_mu_negative() -> None:
    data = _valid_energy_dict()
    data["energy"]["mu"] = -1
    with pytest.raises(InstanceError, match="mu"):
        from_dict(data)


def test_reject_slot_length_zero() -> None:
    data = _valid_energy_dict()
    data["slots"] = [10, 0, 14]
    with pytest.raises(InstanceError, match="length of slot 2"):
        from_dict(data)


def test_reject_available_slot_out_of_range() -> None:
    data = _valid_energy_dict()
    data["robots"][0]["available"] = [1, 4]
    with pytest.raises(InstanceError, match="Slot 4"):
        from_dict(data)


def test_reject_cell_out_of_bounds() -> None:
    data = _valid_energy_dict()
    data["tasks"][0]["pickup"] = [5, 0]
    with pytest.raises(InstanceError, match="outside the .* grid"):
        from_dict(data)


def test_reject_cell_with_three_numbers() -> None:
    data = _valid_energy_dict()
    data["depot"] = [0, 0, 1]
    with pytest.raises(InstanceError, match="2 integers"):
        from_dict(data)


def test_multiple_errors_reported_together() -> None:
    """Nhiều lỗi trong cùng một đầu vào đều được gom vào một InstanceError duy nhất."""
    data = _valid_energy_dict()
    data["depot"] = [1, 1]  # kệ
    data["slots"] = [0, 12, 14]  # slot 1 bằng 0
    data["energy"]["rho"] = 0  # rho không hợp lệ
    data["tasks"][0]["window"] = [3, 1]  # window ngược

    with pytest.raises(InstanceError) as exc_info:
        from_dict(data)

    message = str(exc_info.value)
    lines = [line for line in message.splitlines() if line.strip()]
    assert len(lines) >= 4
    assert "depot" in message
    assert "slot 1" in message.lower()
    assert "rho" in message
    assert "window" in message


# --- Hồi quy Fix round 1: kiểm tra rho và mu ngay cả khi energy.enabled=False ---


def _disabled_energy_dict() -> dict[str, Any]:
    """Tạo dict có energy.enabled=False và robot không khai báo pin."""
    data = _valid_energy_dict()
    data["energy"]["enabled"] = False
    data["robots"] = [{"id": "R1"}, {"id": "R2"}]
    return data


def test_reject_rho_zero_when_energy_disabled() -> None:
    data = _disabled_energy_dict()
    data["energy"]["rho"] = 0
    with pytest.raises(InstanceError, match="rho"):
        from_dict(data)


def test_reject_mu_negative_when_energy_disabled() -> None:
    data = _disabled_energy_dict()
    data["energy"]["mu"] = -1
    with pytest.raises(InstanceError, match="mu"):
        from_dict(data)


def test_reject_rho_non_int_when_energy_disabled() -> None:
    data = _disabled_energy_dict()
    data["energy"]["rho"] = "x"
    with pytest.raises(InstanceError, match="rho"):
        from_dict(data)


def test_valid_rho_and_mu_preserved_when_energy_disabled() -> None:
    data = _disabled_energy_dict()
    data["energy"]["rho"] = 2
    data["energy"]["mu"] = 1
    inst = from_dict(data)
    assert inst.energy is not None
    assert inst.energy.enabled is False
    assert inst.energy.rho == 2
    assert inst.energy.mu == 1
