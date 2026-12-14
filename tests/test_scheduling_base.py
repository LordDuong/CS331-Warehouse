"""Kiểm thử mô hình hóa CSP Base trong warehouse/scheduling.py (MS03 §5)."""

from __future__ import annotations

from dataclasses import replace

from warehouse.instance_io import from_dict
from warehouse.models import Instance, Leg, LegTable
from warehouse.scheduling import build_base_csp, round_trip
from warehouse.search import build_leg_table


def test_round_trip_demo_astar(base_legs: LegTable) -> None:
    """Bảng chặng A* trên kho mẫu cho round trip đúng 16, 12, 8, 16."""
    assert round_trip(base_legs, "A") == 16
    assert round_trip(base_legs, "B") == 12
    assert round_trip(base_legs, "C") == 8
    assert round_trip(base_legs, "D") == 16


def test_round_trip_returns_none_if_either_leg_unreachable() -> None:
    """round_trip trả về None khi chặng đi hoặc chặng về không tới được."""
    legs: LegTable = {
        ("depot", "T1"): Leg(time=None, energy=None, path=()),
        ("T1", "depot"): Leg(time=4, energy=4, path=((0, 1), (0, 0))),
        ("depot", "T2"): Leg(time=4, energy=4, path=((0, 0), (0, 1))),
        ("T2", "depot"): Leg(time=None, energy=None, path=()),
    }
    assert round_trip(legs, "T1") is None
    assert round_trip(legs, "T2") is None


def test_build_base_csp_demo_domains(base_instance: Instance, base_legs: LegTable) -> None:
    """Miền giá trị của kho mẫu với bảng chặng A* khớp đúng đặc tả MS03 §5."""
    csp = build_base_csp(base_instance, base_legs)

    assert csp.variables == ["A", "B", "C", "D"]
    assert csp.global_checks == []
    assert csp.domains["A"] == [("R1", 1), ("R2", 1)]
    assert csp.domains["B"] == [
        ("R1", 1),
        ("R1", 2),
        ("R1", 3),
        ("R2", 1),
        ("R2", 2),
        ("R2", 3),
    ]
    assert csp.domains["C"] == [("R2", 1), ("R2", 2), ("R2", 3)]
    assert csp.domains["D"] == [("R1", 1), ("R2", 1)]


def test_build_base_csp_c2_links_a_to_b(base_instance: Instance, base_legs: LegTable) -> None:
    """Ràng buộc C2 liên kết (A, B) yêu cầu slot(A) < slot(B)."""
    csp = build_base_csp(base_instance, base_legs)
    ab_constraints = [fn for x, y, fn in csp.binary_constraints if (x, y) == ("A", "B")]
    # Gồm đúng 1 ràng buộc C1 (giao miền ở slot 1) và 1 ràng buộc C2 (A trước B).
    assert len(ab_constraints) == 2

    c2_matches = [
        fn
        for fn in ab_constraints
        if fn(("R1", 1), ("R1", 2))
        and not fn(("R1", 1), ("R2", 1))
        and not fn(("R1", 2), ("R2", 1))
    ]
    assert len(c2_matches) == 1


def test_build_base_csp_c1_only_between_overlapping_domains() -> None:
    """C1 chỉ được thêm giữa những cặp task có ít nhất một cặp (robot, slot) chung."""
    inst = from_dict(
        {
            "name": "disjoint_domains",
            "grid": ["....."],
            "depot": [0, 0],
            "slots": [10, 10],
            "robots": [
                {"id": "R1", "available": [1, 2]},
                {"id": "R2", "available": [1, 2]},
            ],
            "tasks": [
                {"id": "T1", "pickup": [0, 1], "eligible": ["R1"], "window": [1, 1]},
                {"id": "T2", "pickup": [0, 2], "eligible": ["R2"], "window": [1, 1]},
                {"id": "T3", "pickup": [0, 3], "eligible": ["R1"], "window": [2, 2]},
                {"id": "T4", "pickup": [0, 4], "eligible": ["R1"], "window": [1, 2]},
            ],
        }
    )
    legs = build_leg_table(inst, "astar")
    csp = build_base_csp(inst, legs)

    pairs = {(x, y) for x, y, _fn in csp.binary_constraints}
    # T1 chỉ có (R1, 1), T2 chỉ có (R2, 1), T3 chỉ có (R1, 2) -> đôi một rời nhau.
    assert ("T1", "T2") not in pairs
    assert ("T1", "T3") not in pairs
    assert ("T2", "T3") not in pairs
    assert ("T2", "T4") not in pairs
    # T4 có {(R1, 1), (R1, 2)} nên giao với T1 và T3.
    assert ("T1", "T4") in pairs
    assert ("T3", "T4") in pairs


def test_build_base_csp_unreachable_task_has_empty_domain() -> None:
    """Task có ô lấy hàng bị cô lập hoàn toàn sẽ có miền rỗng và không sinh ràng buộc C1."""
    inst = from_dict(
        {
            "name": "blocked_pickup",
            "grid": [
                "..#..",
                "..#..",
                "..#..",
            ],
            "depot": [1, 0],
            "slots": [20],
            "robots": [{"id": "R1", "available": [1]}],
            "tasks": [
                {"id": "REACH", "pickup": [1, 1]},
                {"id": "BLOCKED", "pickup": [1, 4]},
            ],
        }
    )
    legs = build_leg_table(inst, "astar")
    assert round_trip(legs, "BLOCKED") is None

    csp = build_base_csp(inst, legs)
    assert csp.domains["REACH"] == [("R1", 1)]
    assert csp.domains["BLOCKED"] == []
    assert csp.binary_constraints == []


def test_build_base_csp_bfs_legs_empties_a_and_d_domains(base_instance: Instance) -> None:
    """Với bảng chặng BFS trên kho mẫu, round trip của A và D đều là 24 nên cả hai rỗng miền."""
    bfs_legs = build_leg_table(base_instance, "bfs")
    assert round_trip(bfs_legs, "A") == 24
    assert round_trip(bfs_legs, "D") == 24

    csp = build_base_csp(base_instance, bfs_legs)
    assert csp.domains["A"] == []
    assert csp.domains["D"] == []


def test_build_base_csp_deduplicates_after_entries(base_instance: Instance) -> None:
    """Danh sách after bị lặp phần tử không tạo thêm ràng buộc C2 trùng lặp."""
    dup_tasks = tuple(
        replace(t, after=("A", "A")) if t.id == "B" else t for t in base_instance.tasks
    )
    inst = replace(base_instance, tasks=dup_tasks)
    legs = build_leg_table(inst, "astar")
    csp = build_base_csp(inst, legs)

    ab_constraints = [(x, y) for x, y, _fn in csp.binary_constraints if (x, y) == ("A", "B")]
    assert len(ab_constraints) == 2  # 1 C1 + 1 C2
