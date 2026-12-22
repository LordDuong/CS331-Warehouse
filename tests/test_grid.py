"""Kiểm thử biểu diễn lưới 2D trong warehouse/grid.py (đặc tả §4, §6; ARCHITECTURE §5.2)."""

from __future__ import annotations

import pytest

from warehouse.grid import NEIGHBOR_ORDER, Grid
from warehouse.instance_io import DEFAULT_COST, DEFAULT_TERRAIN


def test_demo_grid_kinds_passable_and_costs(demo_grid: Grid) -> None:
    """Kiểm tra kích thước, loại ô, khả năng đi vào, tau và energy trên bản đồ demo."""
    assert demo_grid.height == 8
    assert demo_grid.width == 9
    assert demo_grid.min_tau == 1

    # Kệ hàng: không đi vào được, gọi tau/energy phải ném ValueError.
    assert demo_grid.kind((0, 0)) == "shelf"
    assert demo_grid.passable((0, 0)) is False
    with pytest.raises(ValueError, match="shelf"):
        demo_grid.tau((0, 0))
    with pytest.raises(ValueError, match="shelf"):
        demo_grid.energy((0, 0))

    # Ô thường (depot, ô lấy hàng, trạm sạc đều là normal -> 1 phút, 1 năng lượng).
    for cell in ((3, 4), (7, 4), (1, 4), (3, 2)):
        assert demo_grid.kind(cell) == "normal"
        assert demo_grid.passable(cell) is True
        assert demo_grid.tau(cell) == 1
        assert demo_grid.energy(cell) == 1

    # Ô chậm ('~' tại (5, 4) và (6, 4) -> 5 phút, 5 năng lượng).
    for slow_cell in ((5, 4), (6, 4)):
        assert demo_grid.kind(slow_cell) == "slow"
        assert demo_grid.passable(slow_cell) is True
        assert demo_grid.tau(slow_cell) == 5
        assert demo_grid.energy(slow_cell) == 5


@pytest.mark.parametrize("cell", [(-1, 0), (0, -1), (8, 0), (0, 9), (10, 10)])
def test_out_of_bounds_handling(demo_grid: Grid, cell: tuple[int, int]) -> None:
    """Tọa độ ngoài biên phải báo in_bounds/passable là False và ném ValueError khi hỏi chi phí."""
    assert demo_grid.in_bounds(cell) is False
    assert demo_grid.passable(cell) is False
    assert list(demo_grid.neighbors(cell)) == []

    with pytest.raises(ValueError, match="outside the"):
        demo_grid.kind(cell)
    with pytest.raises(ValueError, match="outside the"):
        demo_grid.tau(cell)
    with pytest.raises(ValueError, match="outside the"):
        demo_grid.energy(cell)


def test_neighbors_exact_order_on_open_3x3() -> None:
    """Thứ tự ô kề của (1, 1) trên lưới mở 3x3 phải đúng lên, xuống, trái, phải."""
    assert NEIGHBOR_ORDER == ((-1, 0), (1, 0), (0, -1), (0, 1))
    grid = Grid(["...", "...", "..."], DEFAULT_TERRAIN, DEFAULT_COST)

    assert list(grid.neighbors((1, 1))) == [(0, 1), (2, 1), (1, 0), (1, 2)]
    assert list(grid.neighbors((0, 0))) == [(1, 0), (0, 1)]
    assert list(grid.neighbors((2, 2))) == [(1, 2), (2, 1)]


def test_neighbors_filters_shelves() -> None:
    """neighbors() bỏ qua các ô kệ '#' nhưng vẫn giữ nguyên thứ tự các hướng còn lại."""
    grid = Grid([".#.", "...", "#.."], DEFAULT_TERRAIN, DEFAULT_COST)
    # Từ (1, 1): lên (0, 1) là '#', nên còn xuống (2, 1), trái (1, 0), phải (1, 2).
    assert list(grid.neighbors((1, 1))) == [(2, 1), (1, 0), (1, 2)]


def test_min_tau_custom_cost_and_input_isolation() -> None:
    """min_tau lấy giá trị nhỏ nhất trên các loại ô đi được và Grid không bị sửa khi đầu vào đổi."""
    rows = ["...", ".~."]
    terrain = {"#": "shelf", ".": "normal", "~": "slow"}
    cost = {"normal": 2, "slow": 7, "shelf": 0}
    grid = Grid(rows, terrain, cost)

    assert grid.min_tau == 2
    assert grid.tau((0, 0)) == 2
    assert grid.energy((1, 1)) == 7

    # Thay đổi danh sách/dict gốc không ảnh hưởng Grid đã tạo.
    rows[0] = "###"
    cost["normal"] = 99
    assert grid.passable((0, 0)) is True
    assert grid.tau((0, 0)) == 2


def test_invalid_grid_construction_raises() -> None:
    """Khởi tạo Grid với dữ liệu lỗi (rỗng, lệch cột, ký tự lạ, chi phí sai) ném ValueError."""
    with pytest.raises(ValueError):
        Grid([], DEFAULT_TERRAIN, DEFAULT_COST)
    with pytest.raises(ValueError):
        Grid([""], DEFAULT_TERRAIN, DEFAULT_COST)
    with pytest.raises(ValueError):
        Grid(["...", ".."], DEFAULT_TERRAIN, DEFAULT_COST)
    with pytest.raises(ValueError):
        Grid(["..X"], DEFAULT_TERRAIN, DEFAULT_COST)
    with pytest.raises(ValueError):
        Grid(["..."], DEFAULT_TERRAIN, {"normal": 0, "slow": 5})
    with pytest.raises(ValueError):
        Grid(["..."], DEFAULT_TERRAIN, {})
