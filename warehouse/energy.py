"""Bản đồ năng lượng bằng multi-source Dijkstra trên đồ thị ngược — M2 (đặc tả §7; ARCH §5.9).

Cung cấp hai hàm năng lượng tối thiểu ``e_g`` (tới ô đích) và ``e_K`` (tới trạm sạc gần nhất)
trong mô hình chi phí đi vào ô, cùng dạng ma trận 2D để hiển thị lớp energy map trên giao diện.
"""

from __future__ import annotations

import heapq
from collections.abc import Iterable
from itertools import count

from warehouse.grid import Grid
from warehouse.models import Cell


def reverse_dijkstra(grid: Grid, targets: Iterable[Cell]) -> dict[Cell, int]:
    """Tính năng lượng nhỏ nhất từ mọi ô đi được tới ô gần nhất trong ``targets`` (đặc tả §7).

    Chạy multi-source Dijkstra trên đồ thị ngược theo mô hình chi phí đi vào: mỗi bước đi xuôi
    ``u -> v`` tốn ``grid.energy(v)``, nên trên đồ thị ngược cạnh ``v -> u`` có trọng số
    ``grid.energy(v)`` và ``d(u) = min_v (d(v) + grid.energy(v))``.
    Khởi tạo mọi ô đích đi được với khoảng cách 0; bỏ qua kệ hoặc tọa độ ngoài lưới.
    Hàng đợi ưu tiên phá hòa FIFO bằng bộ đếm chèn; các ô không tới được bất kỳ đích nào
    sẽ không xuất hiện trong từ điển trả về.
    """
    dist: dict[Cell, int] = {}
    heap: list[tuple[int, int, Cell]] = []
    tie = count()

    for target in targets:
        if grid.passable(target) and target not in dist:
            dist[target] = 0
            heap.append((0, next(tie), target))

    if not heap:
        return dist

    heapq.heapify(heap)
    done: set[Cell] = set()

    while heap:
        cur_d, _, v = heapq.heappop(heap)
        if v in done:
            continue
        done.add(v)
        # Đi xuôi u -> v phải trả chi phí đi vào v là grid.energy(v).
        ev = grid.energy(v)
        for u in grid.neighbors(v):
            if u in done:
                continue
            nd = cur_d + ev
            prev = dist.get(u)
            if prev is None or nd < prev:
                dist[u] = nd
                heapq.heappush(heap, (nd, next(tie), u))

    return dist


def energy_to_goal(grid: Grid, goal: Cell) -> dict[Cell, int]:
    """Tính bản đồ năng lượng ``e_g(c)`` từ mọi ô tới đích ``goal`` (đặc tả §7)."""
    return reverse_dijkstra(grid, (goal,))


def energy_to_stations(grid: Grid, cells: Iterable[Cell]) -> dict[Cell, int]:
    """Tính bản đồ năng lượng ``e_K(c)`` từ mọi ô tới trạm gần nhất trong ``cells`` (đặc tả §7).

    Trả về từ điển rỗng ``{}`` khi không có trạm nào (hoặc không có ô trạm đi được nào).
    """
    return reverse_dijkstra(grid, cells)


def energy_map_matrix(grid: Grid, cells: Iterable[Cell]) -> list[list[int | None]]:
    """Trả về ma trận 2D (hàng × cột) năng lượng tối thiểu tới trạm gần nhất (đặc tả §7, §15).

    Mỗi phần tử ``matrix[r][c]`` là ``e_K((r, c))``; ô kệ hàng và ô không thể đi tới bất kỳ
    trạm nào nhận giá trị ``None``. Dùng cho lớp "pin cần để tới trạm gần nhất" trên UI.
    """
    dist = energy_to_stations(grid, cells)
    return [[dist.get((r, c)) for c in range(grid.width)] for r in range(grid.height)]
