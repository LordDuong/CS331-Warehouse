"""M4 – Pin và trạm sạc (E4).

Mô hình pin: mỗi robot có B_max. Đi vào ô tốn năng lượng = chi phí ô (1 hoặc 5).
Đứng chờ tốn `idle_cost` (mặc định 0).

Energy map: d_charge(x) = năng lượng nhỏ nhất từ ô x tới trạm sạc gần nhất.
Tính 1 lần bằng multi-source Dijkstra trên đồ thị ngược, tra cứu O(1),
chỉ tính lại khi bản đồ hoặc danh sách trạm đổi.

Quy tắc 1: chỉ nhận task khi  B_now ≥ cost(p → pickup → e) + d_charge(e) + margin
Quy tắc 2: robot rảnh có B_now ≤ d_charge(vị trí) + margin → GO_CHARGE (ngưỡng động)
Quy tắc 3: chọn trạm có (đường đi + thời gian chờ ước tính) nhỏ nhất
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

from ..grid import CHARGER, PARKING, NORMAL, Cell, Grid
from ..search import dijkstra_to

INF = 1 << 30


class EnergyMap:
    def __init__(self, grid: Grid):
        self.grid = grid
        self._version = -1
        self._d: dict[Cell, int] = {}
        self.refresh()

    def refresh(self) -> None:
        if self._version != self.grid.version:
            self._d = dijkstra_to(self.grid, self.grid.cells_of(CHARGER))
            self._version = self.grid.version

    def d(self, cell: Cell) -> int:
        self.refresh()
        return self._d.get(tuple(cell), INF)

    def as_matrix(self) -> list[list[int | None]]:
        self.refresh()
        return [[self._d.get((x, y)) for x in range(self.grid.width)] for y in range(self.grid.height)]


def can_accept(battery: float, task_cost: float, end_cell: Cell, emap: EnergyMap, margin: float) -> bool:
    """Quy tắc 1."""
    return battery >= task_cost + emap.d(end_cell) + margin


def needs_charge(battery: float, pos: Cell, emap: EnergyMap, margin: float,
                 mode: str = "dynamic", b_max: float = 100.0, fixed_ratio: float = 0.2) -> bool:
    """Quy tắc 2 (mode='dynamic') hoặc ngưỡng cố định % B_max (mode='fixed', để so sánh)."""
    if mode == "fixed":
        return battery <= fixed_ratio * b_max
    return battery <= emap.d(pos) + margin


@dataclass
class Station:
    id: str
    cell: Cell
    occupant: str | None = None  # robot đang sạc hoặc đang trên đường vào trạm
    queue: list[str] = field(default_factory=list)
    queue_spots: list[Cell] = field(default_factory=list)
    charged_ticks: int = 0

    def busy(self) -> bool:
        return self.occupant is not None


def find_queue_spots(grid: Grid, station: Cell, k: int = 4, avoid: set[Cell] | None = None) -> list[Cell]:
    """Các ô chờ gần trạm (ưu tiên ô đỗ P), dùng khi trạm bận."""
    avoid = avoid or set()
    seen = {station}
    q = deque([(station, 0)])
    cand: list[tuple[int, int, Cell]] = []
    while q:
        c, d = q.popleft()
        if d >= 4:
            continue
        for n in grid.neighbors(c):
            if n in seen:
                continue
            seen.add(n)
            q.append((n, d + 1))
            if grid.kind(n) in (PARKING, NORMAL) and n not in avoid:
                cand.append((0 if grid.kind(n) == PARKING else 1, d + 1, n))
    cand.sort()
    return [c for _, _, c in cand[:k]]


def choose_station(stations: list[Station], pos: Cell, battery: float, dist, rate: float,
                   b_max: float, full_ratio: float, robots_battery: dict[str, float]) -> Station | None:
    """Quy tắc 3: chi phí = đường đi + thời gian chờ ước tính; chỉ xét trạm với tới được."""
    best, best_cost = None, None
    for s in stations:
        d = dist(pos, s.cell)
        if d >= INF or d > battery:
            continue
        wait = 0.0
        ahead = ([s.occupant] if s.occupant else []) + list(s.queue)
        for rid in ahead:
            b = robots_battery.get(rid, 0.0)
            wait += max(0.0, full_ratio * b_max - b) / rate
        cost = d + wait
        if best_cost is None or cost < best_cost:
            best, best_cost = s, cost
    return best
