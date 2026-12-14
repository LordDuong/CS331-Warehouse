"""Biểu diễn lưới 2D kho hàng, loại địa hình, chi phí và ô kề (đặc tả §4, §6; ARCHITECTURE §5.2)."""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from types import MappingProxyType

from warehouse.models import Cell, Instance

# Thứ tự duyệt 4 hướng cố định: lên, xuống, trái, phải (ARCHITECTURE §3, C9).
NEIGHBOR_ORDER: tuple[tuple[int, int], ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))


def _is_positive_int(value: object) -> bool:
    """Kiểm tra giá trị là số nguyên dương (loại trừ kiểu bool)."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


class Grid:
    """Lưới 2D bất biến dùng cho tìm đường trên bản đồ kho hàng (đặc tả §4, §6)."""

    def __init__(
        self,
        rows: Sequence[str],
        terrain: Mapping[str, str],
        cost: Mapping[str, int],
    ) -> None:
        """Khởi tạo lưới từ các hàng ký tự, ánh xạ địa hình và bảng chi phí (đặc tả §4, §14.1)."""
        rows_tuple = tuple(rows)
        if not rows_tuple:
            raise ValueError("Lưới không được rỗng.")

        width = len(rows_tuple[0])
        if width == 0:
            raise ValueError("Các hàng của lưới không được rỗng.")
        for r_idx, row in enumerate(rows_tuple):
            if len(row) != width:
                raise ValueError(
                    f"Lưới không phải hình chữ nhật: hàng 0 có {width} cột, "
                    f"nhưng hàng {r_idx} có {len(row)} cột."
                )

        terrain_dict = dict(terrain)
        cost_dict = dict(cost)

        # Kiểm tra mọi chi phí của các loại ô đi được phải là số nguyên dương.
        passable_costs: list[int] = []
        for kind_name, val in cost_dict.items():
            if kind_name == "shelf":
                continue
            if not _is_positive_int(val):
                raise ValueError(
                    f"Chi phí cho loại địa hình '{kind_name}' phải là số nguyên ≥ 1, "
                    f"nhận được {val!r}."
                )
            passable_costs.append(val)

        if not passable_costs:
            raise ValueError("Bảng chi phí 'cost' phải chứa ít nhất một loại địa hình đi được.")

        # Kiểm tra mọi ký tự xuất hiện trên lưới đều có trong terrain và có chi phí nếu đi được.
        for r_idx, row in enumerate(rows_tuple):
            for c_idx, ch in enumerate(row):
                if ch not in terrain_dict:
                    raise ValueError(
                        f"Ký tự lưới không hợp lệ '{ch}' tại ({r_idx}, {c_idx}); "
                        "không có trong ánh xạ 'terrain'."
                    )
                cell_kind = terrain_dict[ch]
                if cell_kind != "shelf" and cell_kind not in cost_dict:
                    raise ValueError(
                        f"Thiếu chi phí trong 'cost' cho loại địa hình đi được '{cell_kind}' "
                        f"tại ({r_idx}, {c_idx})."
                    )

        self.rows: tuple[str, ...] = rows_tuple
        self.height: int = len(rows_tuple)
        self.width: int = width
        self.terrain: Mapping[str, str] = MappingProxyType(terrain_dict)
        self.cost: Mapping[str, int] = MappingProxyType(cost_dict)
        self._min_tau: int = min(passable_costs)

    @classmethod
    def from_instance(cls, instance: Instance) -> Grid:
        """Tạo đối tượng Grid từ một Instance đã đọc (ARCHITECTURE §5.2)."""
        return cls(instance.grid, instance.terrain, instance.cost)

    def in_bounds(self, c: Cell) -> bool:
        """Kiểm tra tọa độ (row, col) có nằm trong phạm vi lưới hay không (đặc tả §14.1)."""
        r, col = c
        return 0 <= r < self.height and 0 <= col < self.width

    def kind(self, c: Cell) -> str:
        """Trả về loại địa hình ('shelf', 'normal', 'slow') của ô c (đặc tả §4, §14.1)."""
        if not self.in_bounds(c):
            raise ValueError(f"Tọa độ {c} nằm ngoài phạm vi lưới {self.height}x{self.width}.")
        r, col = c
        return self.terrain[self.rows[r][col]]

    def passable(self, c: Cell) -> bool:
        """Kiểm tra ô c có nằm trong lưới và đi vào được (không phải kệ) hay không (đặc tả §6)."""
        if not self.in_bounds(c):
            return False
        r, col = c
        return self.terrain[self.rows[r][col]] != "shelf"

    def tau(self, c: Cell) -> int:
        """Trả về thời gian τ(c) (phút) khi đi vào ô c; kệ không đi vào được (đặc tả §4, §6)."""
        cell_kind = self.kind(c)
        if cell_kind == "shelf":
            raise ValueError(f"Ô {c} là kệ hàng ('shelf'), không thể đi vào.")
        return self.cost[cell_kind]

    def energy(self, c: Cell) -> int:
        """Trả về năng lượng e(c) tiêu tốn khi đi vào ô c; theo đặc tả §4 thì e(c) = τ(c)."""
        # Tách riêng khỏi tau(c) có chủ đích để có thể phân tách chi phí thời gian và pin sau này.
        return self.tau(c)

    def neighbors(self, c: Cell) -> Iterator[Cell]:
        """Sinh các ô kề 4 hướng đi được theo thứ tự lên, xuống, trái, phải (đặc tả §6, C9)."""
        if not self.in_bounds(c):
            return
        r, col = c
        for dr, dc in NEIGHBOR_ORDER:
            nxt = (r + dr, col + dc)
            if self.passable(nxt):
                yield nxt

    @property
    def min_tau(self) -> int:
        """Chi phí nhỏ nhất mỗi bước trong các loại ô đi được; dùng cho heuristic A* (đặc tả §6)."""
        return self._min_tau
