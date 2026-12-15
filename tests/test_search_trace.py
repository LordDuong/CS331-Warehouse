"""Kiểm thử móc theo dõi ``trace`` của 5 thuật toán tìm đường (MS15 Part A, ARCHITECTURE C16)."""

from __future__ import annotations

import pytest

from warehouse import generator, instance_io
from warehouse.demo import base_default
from warehouse.grid import Grid
from warehouse.models import Cell
from warehouse.search import ALGORITHMS, astar, bfs, dfs, greedy, search, ucs


def _record_trace(
    grid: Grid,
    start: Cell,
    goal: Cell,
    algo: str,
) -> tuple[object, list[tuple[str, Cell]]]:
    """Chạy ``search`` có ghi nhận toàn bộ sự kiện ``(kind, cell)``."""
    events: list[tuple[str, Cell]] = []

    def _cb(kind: str, cell: Cell) -> None:
        events.append((kind, cell))

    res = search(grid, start, goal, algo, trace=_cb)
    return res, events


@pytest.mark.parametrize(
    ("algo", "expected_expands", "expected_pushes", "first_three"),
    [
        ("bfs", 11, 13, [(3, 4), (2, 4), (4, 4)]),
        ("dfs", 7, 9, [(3, 4), (2, 4), (1, 4)]),
        ("ucs", 21, 23, [(3, 4), (2, 4), (4, 4)]),
        ("greedy", 5, 8, [(3, 4), (4, 4), (5, 4)]),
        ("astar", 14, 19, [(3, 4), (4, 4), (2, 4)]),
    ],
)
def test_demo_depot_to_a_trace_counts_and_prefix(
    algo: str,
    expected_expands: int,
    expected_pushes: int,
    first_three: list[Cell],
) -> None:
    """Số sự kiện expand/push và 3 ô mở rộng đầu tiên trên kho mẫu depot → A khớp số chuẩn."""
    inst = base_default()
    grid = Grid.from_instance(inst)
    start = inst.depot
    goal = inst.task("A").pickup

    res, events = _record_trace(grid, start, goal, algo)
    expands = [cell for kind, cell in events if kind == "expand"]
    pushes = [cell for kind, cell in events if kind == "push"]
    skips = [cell for kind, cell in events if kind == "skip"]

    assert res.found is True
    assert len(expands) == expected_expands == res.expanded
    assert len(pushes) == expected_pushes
    assert len(skips) == 0
    assert expands[:3] == first_three
    assert events[0] == ("push", start)
    assert expands[0] == start
    assert events[-1] == ("expand", goal)


def test_demo_depot_to_a_full_expand_order_bfs_and_astar() -> None:
    """Thứ tự mở rộng đầy đủ của BFS và A* trên kho mẫu depot → A khớp đúng từng ô."""
    inst = base_default()
    grid = Grid.from_instance(inst)
    start = inst.depot
    goal = inst.task("A").pickup

    _, bfs_events = _record_trace(grid, start, goal, "bfs")
    bfs_expands = [cell for kind, cell in bfs_events if kind == "expand"]
    assert bfs_expands == [
        (3, 4),
        (2, 4),
        (4, 4),
        (3, 3),
        (1, 4),
        (5, 4),
        (4, 5),
        (3, 2),
        (6, 4),
        (4, 6),
        (7, 4),
    ]

    _, astar_events = _record_trace(grid, start, goal, "astar")
    astar_expands = [cell for kind, cell in astar_events if kind == "expand"]
    assert astar_expands == [
        (3, 4),
        (4, 4),
        (2, 4),
        (3, 3),
        (4, 5),
        (5, 4),
        (1, 4),
        (3, 2),
        (4, 6),
        (5, 6),
        (6, 6),
        (7, 6),
        (7, 5),
        (7, 4),
    ]


def test_walled_case_105000_astar_trace() -> None:
    """Ca đích bị vây kín walled_case(105000, 10) với A*: 68 expand, 72 push, 4 skip."""
    rows, start, goal = generator.walled_case(105000, 10)
    grid = Grid(rows, instance_io.DEFAULT_TERRAIN, instance_io.DEFAULT_COST)

    events: list[tuple[str, Cell]] = []
    res = astar(grid, start, goal, trace=lambda kind, cell: events.append((kind, cell)))

    expands = [cell for kind, cell in events if kind == "expand"]
    pushes = [cell for kind, cell in events if kind == "push"]
    skips = [cell for kind, cell in events if kind == "skip"]

    assert res.found is False
    assert res.expanded == 68
    assert len(expands) == 68
    assert len(pushes) == 72
    assert len(skips) == 4
    assert len(pushes) == len(expands) + len(skips)
    assert expands[0] == start


@pytest.mark.parametrize(
    ("algo", "expected_push", "expected_expand", "expected_skip"),
    [
        ("bfs", 68, 68, 0),
        ("dfs", 101, 68, 33),
        ("ucs", 68, 68, 0),
        ("greedy", 68, 68, 0),
        ("astar", 72, 68, 4),
    ],
)
def test_walled_case_105000_all_algos_exhaust_frontier(
    algo: str,
    expected_push: int,
    expected_expand: int,
    expected_skip: int,
) -> None:
    """Khi tìm kiếm cạn kiệt (không có đường), mọi thuật toán thỏa push == expand + skip."""
    rows, start, goal = generator.walled_case(105000, 10)
    grid = Grid(rows, instance_io.DEFAULT_TERRAIN, instance_io.DEFAULT_COST)

    res, events = _record_trace(grid, start, goal, algo)
    pushes = sum(1 for k, _ in events if k == "push")
    expands = sum(1 for k, _ in events if k == "expand")
    skips = sum(1 for k, _ in events if k == "skip")

    assert res.found is False
    assert (pushes, expands, skips) == (expected_push, expected_expand, expected_skip)
    assert pushes == expands + skips


@pytest.mark.parametrize(
    ("seed", "size", "density", "algo", "expected_counts"),
    [
        (201200, 20, 0.2, "dfs", (423, 261, 31)),
        (201200, 20, 0.2, "astar", (150, 119, 4)),
        (201200, 20, 0.2, "ucs", (300, 291, 0)),
        (501300, 50, 0.3, "dfs", (191, 130, 11)),
        (501300, 50, 0.3, "astar", (211, 167, 4)),
    ],
)
def test_skip_counts_on_reference_exp1_seeds(
    seed: int,
    size: int,
    density: float,
    algo: str,
    expected_counts: tuple[int, int, int],
) -> None:
    """Số sự kiện (push, expand, skip) trên các seed Exp 1 (201200, 501300) khớp số chuẩn."""
    rows, start, goal = generator.search_case(seed, size, density, True)
    grid = Grid(rows, instance_io.DEFAULT_TERRAIN, instance_io.DEFAULT_COST)

    res, events = _record_trace(grid, start, goal, algo)
    pushes = sum(1 for k, _ in events if k == "push")
    expands = sum(1 for k, _ in events if k == "expand")
    skips = sum(1 for k, _ in events if k == "skip")

    assert res.found is True
    assert (pushes, expands, skips) == expected_counts
    assert pushes - expands - skips >= 0


def test_impassable_start_and_goal_emit_no_events() -> None:
    """Ô xuất phát hoặc đích là kệ hàng (#) trả về không tìm thấy và không phát sự kiện nào."""
    inst = base_default()
    grid = Grid.from_instance(inst)
    shelf_cell: Cell = (0, 0)
    normal_cell: Cell = inst.depot

    for fn in (bfs, dfs, ucs, greedy, astar):
        events_start: list[tuple[str, Cell]] = []
        res_start = fn(
            grid,
            shelf_cell,
            normal_cell,
            trace=lambda kind, cell, buf=events_start: buf.append((kind, cell)),
        )
        assert res_start.found is False
        assert res_start.expanded == 0
        assert events_start == []

        events_goal: list[tuple[str, Cell]] = []
        res_goal = fn(
            grid,
            normal_cell,
            shelf_cell,
            trace=lambda kind, cell, buf=events_goal: buf.append((kind, cell)),
        )
        assert res_goal.found is False
        assert res_goal.expanded == 0
        assert events_goal == []


def test_trace_parameter_is_keyword_only() -> None:
    """Tham số ``trace`` phải là keyword-only trên cả 5 thuật toán và hàm điều phối ``search``."""
    inst = base_default()
    grid = Grid.from_instance(inst)
    start = inst.depot
    goal = inst.task("A").pickup

    for fn in (bfs, dfs, ucs, greedy, astar):
        with pytest.raises(TypeError):
            fn(grid, start, goal, None)  # type: ignore[misc]

    with pytest.raises(TypeError):
        search(grid, start, goal, "astar", None)  # type: ignore[misc]


def test_trace_agrees_with_plain_run_on_2000_random_cases() -> None:
    """Trên 200 seed × 2 cỡ × 5 thuật toán (2.000 lượt), kết quả có/không trace khớp tuyệt đối."""
    checked = 0
    for size in (10, 20):
        for seed in range(200):
            rows, start, goal = generator.search_case(seed, size, 0.2, True)
            grid = Grid(rows, instance_io.DEFAULT_TERRAIN, instance_io.DEFAULT_COST)
            for algo in ALGORITHMS:
                plain = search(grid, start, goal, algo)
                events: list[tuple[str, Cell]] = []
                traced = search(
                    grid,
                    start,
                    goal,
                    algo,
                    trace=lambda kind, cell, buf=events: buf.append((kind, cell)),
                )

                assert traced.found == plain.found is True
                assert traced.path == plain.path
                assert traced.moves == plain.moves
                assert traced.cost == plain.cost
                assert traced.expanded == plain.expanded

                expands = [cell for kind, cell in events if kind == "expand"]
                pushes = sum(1 for kind, _ in events if kind == "push")
                skips = sum(1 for kind, _ in events if kind == "skip")
                assert len(expands) == traced.expanded
                assert pushes - len(expands) - skips >= 0
                if algo == "bfs":
                    assert skips == 0
                assert expands[0] == start
                assert events[0] == ("push", start)
                assert events[-1] == ("expand", goal)
                checked += 1

    assert checked == 2000
