"""Kiểm thử hàm thuần của panel tìm đường (Module 1) và bộ sinh kho Exp 1 (MS14 §4.1, §5)."""

from __future__ import annotations

import io

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pytest
from matplotlib.figure import Figure

from ui.draw import draw_search_case
from ui.route_panel import (
    ROUTE_TABLE_COLUMNS,
    instance_route_case,
    random_route_case,
    results_table,
    run_all_algorithms,
)
from ui.state import ALGO_ORDER
from warehouse.demo import base_default


def _summary_triples(results: dict[str, object]) -> dict[str, tuple[int | None, int | None, int]]:
    """Trích xuất ``(moves, cost, expanded)`` cho từng thuật toán để so sánh ngắn gọn."""
    return {algo: (res.moves, res.cost, res.expanded) for algo, res in results.items()}


def test_demo_depot_to_a_numbers_and_results_table() -> None:
    """Kho demo mặc định depot (3,4) → A (7,4) khớp chính xác số liệu 5 thuật toán (MS14 §5)."""
    inst = base_default()
    case = instance_route_case(inst, inst.depot, inst.point_cell("A"))
    results = run_all_algorithms(case)

    assert tuple(results.keys()) == ALGO_ORDER
    assert _summary_triples(results) == {
        "bfs": (4, 12, 11),
        "dfs": (4, 12, 7),
        "ucs": (8, 8, 21),
        "greedy": (4, 12, 5),
        "astar": (8, 8, 14),
    }

    df = results_table(results)
    assert list(df.columns) == ROUTE_TABLE_COLUMNS
    assert list(df["Thuật toán"]) == ["BFS", "DFS", "UCS", "Greedy", "A*"]
    assert list(df["Tìm thấy"]) == ["Có"] * 5
    assert list(df["Số bước"]) == ["4", "4", "8", "4", "8"]
    assert list(df["Chi phí (phút)"]) == ["12", "12", "8", "12", "8"]
    assert list(df["Tối ưu"]) == [
        "✗ (+4 phút)",
        "✗ (+4 phút)",
        "✓",
        "✗ (+4 phút)",
        "✓",
    ]
    assert list(df["Node mở rộng"]) == [11, 7, 21, 5, 14]
    assert df["Node mở rộng"].dtype.kind in ("i", "u")
    assert df["Thời gian (ms)"].dtype.kind == "f"


def test_demo_depot_to_d_numbers() -> None:
    """Kho demo mặc định depot (3,4) → D (7,8) khớp BFS/UCS/A* (MS14 §5)."""
    inst = base_default()
    case = instance_route_case(inst, inst.depot, inst.point_cell("D"))
    results = run_all_algorithms(case)

    assert (results["bfs"].moves, results["bfs"].cost, results["bfs"].expanded) == (8, 16, 30)
    assert (results["ucs"].moves, results["ucs"].cost, results["ucs"].expanded) == (8, 8, 22)
    assert (results["astar"].moves, results["astar"].cost, results["astar"].expanded) == (8, 8, 15)


@pytest.mark.parametrize(
    ("size", "density", "weighted", "seed", "expected_start", "expected_goal", "expected"),
    [
        (
            10,
            0.1,
            False,
            100100,
            (3, 2),
            (3, 7),
            {
                "bfs": (5, 5, 44),
                "dfs": (55, 55, 65),
                "ucs": (5, 5, 44),
                "greedy": (5, 5, 6),
                "astar": (5, 5, 6),
            },
        ),
        (
            20,
            0.2,
            True,
            201200,
            (10, 0),
            (9, 18),
            {
                "bfs": (23, 27, 287),
                "dfs": (139, 199, 261),
                "ucs": (23, 27, 291),
                "greedy": (25, 33, 33),
                "astar": (23, 27, 119),
            },
        ),
        (
            50,
            0.3,
            True,
            501300,
            (19, 2),
            (2, 14),
            {
                "bfs": (35, 63, 527),
                "dfs": (65, 101, 130),
                "ucs": (39, 51, 475),
                "greedy": (35, 63, 43),
                "astar": (39, 51, 167),
            },
        ),
    ],
)
def test_random_route_case_matches_exp1_rows(
    size: int,
    density: float,
    weighted: bool,
    seed: int,
    expected_start: tuple[int, int],
    expected_goal: tuple[int, int],
    expected: dict[str, tuple[int, int, int]],
) -> None:
    """Các ca ngẫu nhiên tái lập chính xác tọa độ và số liệu Exp 1 (MS14 §5)."""
    case = random_route_case(size, density, weighted, seed)
    assert case.start == expected_start
    assert case.goal == expected_goal

    results = run_all_algorithms(case)
    assert _summary_triples(results) == expected


def test_random_walled_case_unreachable_and_table() -> None:
    """Ca đích bị vây kín seed 105000: cả 5 thuật toán đều không thấy, expanded = 68 (MS14 §5)."""
    case = random_route_case(10, 0.2, True, 105000, walled=True)
    assert "0.2" in case.label
    results = run_all_algorithms(case)

    for algo in ALGO_ORDER:
        res = results[algo]
        assert not res.found
        assert res.moves is None
        assert res.cost is None
        assert res.expanded == 68

    df = results_table(results)
    assert list(df["Tìm thấy"]) == ["Không"] * 5
    assert list(df["Số bước"]) == ["—"] * 5
    assert list(df["Chi phí (phút)"]) == ["—"] * 5
    assert list(df["Tối ưu"]) == ["—"] * 5
    assert list(df["Node mở rộng"]) == [68] * 5


def test_random_route_case_is_deterministic() -> None:
    """Cùng tham số gọi hai lần luôn trả về hai ``RouteCase`` bằng nhau (R5, MS14 §5)."""
    case1 = random_route_case(20, 0.2, True, 201200)
    case2 = random_route_case(20, 0.2, True, 201200)
    assert case1 == case2

    walled1 = random_route_case(10, 0.1, False, 105000, walled=True)
    walled2 = random_route_case(10, 0.3, True, 105000, walled=True)
    assert walled1 == walled2


def test_draw_search_case_10x10_and_50x50_large_grid_rules() -> None:
    """``draw_search_case`` vẽ được 10×10 và 50×50; 50×50 không có chữ từng ô (MS14 §4.1, §5)."""
    case10 = random_route_case(10, 0.1, False, 100100)
    res10 = run_all_algorithms(case10)
    fig10 = draw_search_case(
        case10,
        {
            f"BFS: {res10['bfs'].moves} bước / {res10['bfs'].cost} phút": res10["bfs"].path,
            f"A*: {res10['astar'].moves} bước / {res10['astar'].cost} phút": res10["astar"].path,
        },
    )

    case50 = random_route_case(50, 0.3, True, 501300)
    res50 = run_all_algorithms(case50)
    fig50 = draw_search_case(
        case50,
        {
            f"BFS: {res50['bfs'].moves} bước / {res50['bfs'].cost} phút": res50["bfs"].path,
            f"A*: {res50['astar'].moves} bước / {res50['astar'].cost} phút": res50["astar"].path,
        },
    )

    try:
        assert isinstance(fig10, Figure)
        assert isinstance(fig50, Figure)

        ax50 = fig50.axes[0]
        assert len(ax50.texts) <= len(case50.point_labels)
        assert fig50.get_figwidth() <= 8.5

        for fig in (fig10, fig50):
            buf = io.BytesIO()
            fig.savefig(buf, format="png")
            assert len(buf.getvalue()) > 0
    finally:
        plt.close(fig10)
        plt.close(fig50)
