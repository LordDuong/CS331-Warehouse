"""Weighted warehouse grid."""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from types import MappingProxyType

from warehouse.models import Cell, Instance

NEIGHBOR_ORDER: tuple[tuple[int, int], ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))


def _is_positive_int(value: object) -> bool:
    """Return whether a value is a positive integer and not a bool."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


class Grid:
    """Immutable grid with a cost for each terrain type."""

    def __init__(
        self,
        rows: Sequence[str],
        terrain: Mapping[str, str],
        cost: Mapping[str, int],
    ) -> None:
        """Build the grid from rows of characters, a legend and costs."""
        rows_tuple = tuple(rows)
        if not rows_tuple:
            raise ValueError("The grid must not be empty.")

        width = len(rows_tuple[0])
        if width == 0:
            raise ValueError("Grid rows must not be empty.")
        for r_idx, row in enumerate(rows_tuple):
            if len(row) != width:
                raise ValueError(
                    f"The grid is not rectangular: row 0 has {width} columns, "
                    f"but row {r_idx} has {len(row)} columns."
                )

        terrain_dict = dict(terrain)
        cost_dict = dict(cost)

        passable_costs: list[int] = []
        for kind_name, val in cost_dict.items():
            if kind_name == "shelf":
                continue
            if not _is_positive_int(val):
                raise ValueError(
                    f"The cost of terrain '{kind_name}' must be an integer ≥ 1, got {val!r}."
                )
            passable_costs.append(val)

        if not passable_costs:
            raise ValueError("The 'cost' table must contain at least one passable terrain.")

        for r_idx, row in enumerate(rows_tuple):
            for c_idx, ch in enumerate(row):
                if ch not in terrain_dict:
                    raise ValueError(
                        f"Invalid grid character '{ch}' at ({r_idx}, {c_idx}); "
                        "it is not in the 'terrain' mapping."
                    )
                cell_kind = terrain_dict[ch]
                if cell_kind != "shelf" and cell_kind not in cost_dict:
                    raise ValueError(
                        f"Missing 'cost' for passable terrain '{cell_kind}' at ({r_idx}, {c_idx})."
                    )

        self.rows: tuple[str, ...] = rows_tuple
        self.height: int = len(rows_tuple)
        self.width: int = width
        self.terrain: Mapping[str, str] = MappingProxyType(terrain_dict)
        self.cost: Mapping[str, int] = MappingProxyType(cost_dict)
        self._min_tau: int = min(passable_costs)

    @classmethod
    def from_instance(cls, instance: Instance) -> Grid:
        """Build the grid of an instance."""
        return cls(instance.grid, instance.terrain, instance.cost)

    def in_bounds(self, c: Cell) -> bool:
        """Return whether a cell is inside the grid."""
        r, col = c
        return 0 <= r < self.height and 0 <= col < self.width

    def kind(self, c: Cell) -> str:
        """Return the terrain type of a cell."""
        if not self.in_bounds(c):
            raise ValueError(f"Coordinate {c} is outside the {self.height}x{self.width} grid.")
        r, col = c
        return self.terrain[self.rows[r][col]]

    def passable(self, c: Cell) -> bool:
        """Return whether a robot can enter a cell."""
        if not self.in_bounds(c):
            return False
        r, col = c
        return self.terrain[self.rows[r][col]] != "shelf"

    def tau(self, c: Cell) -> int:
        """Return the minutes needed to enter a cell."""
        cell_kind = self.kind(c)
        if cell_kind == "shelf":
            raise ValueError(f"Cell {c} is a shelf and cannot be entered.")
        return self.cost[cell_kind]

    def energy(self, c: Cell) -> int:
        """Return the energy needed to enter a cell."""
        return self.tau(c)

    def neighbors(self, c: Cell) -> Iterator[Cell]:
        """Yield the passable neighbours: up, down, left, right."""
        if not self.in_bounds(c):
            return
        r, col = c
        for dr, dc in NEIGHBOR_ORDER:
            nxt = (r + dr, col + dc)
            if self.passable(nxt):
                yield nxt

    @property
    def min_tau(self) -> int:
        """Return the lowest cost of one move."""
        return self._min_tau
