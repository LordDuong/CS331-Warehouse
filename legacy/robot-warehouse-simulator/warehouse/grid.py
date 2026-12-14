"""Bản đồ lưới 2D dùng chung cho mọi module.

Ký hiệu ô:
    .  ô thường (chi phí 1)
    s  ô chậm / lối hẹp (chi phí 5)
    #  kệ hàng / vật cản (không đi được)
    D  depot (chi phí 1)
    C  trạm sạc (chi phí 1)
    P  ô đỗ (parking, chi phí 1) — chỉ dùng trong simulator

Toạ độ (x, y): x là cột (0 → width-1), y là hàng (0 → height-1).
Chi phí tính theo ô ĐI VÀO: đi từ u sang v tốn cost(v). Ô xuất phát tốn 0.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, Iterator

Cell = tuple[int, int]

NORMAL, SLOW, SHELF, DEPOT, CHARGER, PARKING = ".", "s", "#", "D", "C", "P"
PASSABLE = {NORMAL, SLOW, DEPOT, CHARGER, PARKING}
VALID = PASSABLE | {SHELF}
# Thứ tự hàng xóm cố định để kết quả tái lập được: phải, xuống, trái, lên
DIRS = ((1, 0), (0, 1), (-1, 0), (0, -1))


class Grid:
    def __init__(self, rows: Iterable[str], slow_cost: int = 5):
        rows = [r for r in rows]
        if not rows:
            raise ValueError("Bản đồ rỗng")
        width = len(rows[0])
        for r in rows:
            if len(r) != width:
                raise ValueError("Mọi hàng của bản đồ phải dài bằng nhau")
            bad = set(r) - VALID
            if bad:
                raise ValueError(f"Ký hiệu ô không hợp lệ: {bad}")
        self.cells: list[list[str]] = [list(r) for r in rows]
        self.width = width
        self.height = len(rows)
        self.slow_cost = slow_cost
        self.blocked: set[Cell] = set()  # ô bị chặn tạm thời (sự cố)
        self.version = 0  # tăng mỗi khi bản đồ đổi → các cache tự làm mới
        self._nbr_cache: tuple[int, dict] | None = None

    # ---------- tạo / lưu ----------
    @classmethod
    def from_dict(cls, data: dict) -> "Grid":
        return cls(data["rows"], data.get("slow_cost", 5))

    @classmethod
    def from_json(cls, path: str | Path) -> "Grid":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))

    def to_dict(self) -> dict:
        return {"rows": self.rows(), "slow_cost": self.slow_cost}

    def rows(self) -> list[str]:
        return ["".join(r) for r in self.cells]

    def copy(self) -> "Grid":
        g = Grid(self.rows(), self.slow_cost)
        g.blocked = set(self.blocked)
        return g

    # ---------- truy vấn ----------
    def in_bounds(self, c: Cell) -> bool:
        return 0 <= c[0] < self.width and 0 <= c[1] < self.height

    def kind(self, c: Cell) -> str:
        return self.cells[c[1]][c[0]]

    def passable(self, c: Cell) -> bool:
        return self.in_bounds(c) and self.kind(c) in PASSABLE and c not in self.blocked

    def cost(self, c: Cell) -> int:
        """Chi phí (phút / đơn vị pin) để đi VÀO ô c."""
        return self.slow_cost if self.kind(c) == SLOW else 1

    @property
    def min_step_cost(self) -> int:
        return 1

    def neighbors(self, c: Cell) -> Iterator[Cell]:
        x, y = c
        for dx, dy in DIRS:
            n = (x + dx, y + dy)
            if self.passable(n):
                yield n

    def neighbor_map(self) -> dict[Cell, list[tuple[Cell, int]]]:
        """Bảng hàng xóm + chi phí đi vào, cache theo version (dùng cho Space-Time A*)."""
        if self._nbr_cache is None or self._nbr_cache[0] != self.version:
            m = {c: [(n, self.cost(n)) for n in self.neighbors(c)] for c in self.all_passable()}
            self._nbr_cache = (self.version, m)
        return self._nbr_cache[1]

    def cells_of(self, kind: str) -> list[Cell]:
        return [(x, y) for y in range(self.height) for x in range(self.width) if self.cells[y][x] == kind]

    def all_passable(self) -> list[Cell]:
        return [(x, y) for y in range(self.height) for x in range(self.width) if self.passable((x, y))]

    def pickup_cells(self) -> list[Cell]:
        """Ô lấy hàng = ô thường nằm cạnh kệ."""
        out = []
        for y in range(self.height):
            for x in range(self.width):
                if self.cells[y][x] != NORMAL:
                    continue
                for dx, dy in DIRS:
                    n = (x + dx, y + dy)
                    if self.in_bounds(n) and self.kind(n) == SHELF:
                        out.append((x, y))
                        break
        return out

    # ---------- chỉnh sửa ----------
    def set_cell(self, c: Cell, kind: str) -> None:
        if kind not in VALID:
            raise ValueError(f"Ký hiệu ô không hợp lệ: {kind}")
        self.cells[c[1]][c[0]] = kind
        self.version += 1

    def block(self, c: Cell) -> None:
        self.blocked.add(c)
        self.version += 1

    def unblock(self, c: Cell) -> None:
        self.blocked.discard(c)
        self.version += 1

    def __repr__(self) -> str:  # pragma: no cover
        return f"Grid({self.width}x{self.height})"
