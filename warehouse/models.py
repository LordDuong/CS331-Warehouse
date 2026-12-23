"""Data classes shared by all modules."""

from __future__ import annotations

from collections.abc import Callable, Hashable, Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

Cell = tuple[int, int]
Algo = Literal["bfs", "dfs", "ucs", "greedy", "astar"]
Method = Literal["bt", "bt_mrv", "bt_mrv_fc"]
Status = Literal["solved", "infeasible", "timeout"]
Outcome = Literal["no_charge", "with_charge", "no_path", "insufficient_battery"]
ActivityKind = Literal["direct", "pre", "post", "charge", "idle"]


@dataclass(frozen=True)
class Robot:
    """Robot with its available slots and battery."""

    id: str
    available: frozenset[int]
    B_max: int | None = None
    b0: int | None = None


@dataclass(frozen=True)
class Task:
    """Pickup task with its time window, eligible robots and predecessors."""

    id: str
    pickup: Cell
    eligible: frozenset[str]
    window: tuple[int, int]
    after: tuple[str, ...] = ()


@dataclass(frozen=True)
class Station:
    """Charging station."""

    id: str
    cell: Cell
    active: bool = True


@dataclass(frozen=True)
class EnergyConfig:
    """Battery settings and charging stations."""

    enabled: bool
    rho: int = 1
    mu: int = 0
    refill: bool = False
    stations: tuple[Station, ...] = ()


@dataclass(frozen=True)
class Instance:
    """Complete planning problem."""

    name: str
    grid: tuple[str, ...]
    terrain: Mapping[str, str] = field(hash=False)
    cost: Mapping[str, int] = field(hash=False)
    depot: Cell = (0, 0)
    slots: tuple[int, ...] = ()
    robots: tuple[Robot, ...] = ()
    tasks: tuple[Task, ...] = ()
    energy: EnergyConfig | None = None

    @property
    def m(self) -> int:
        """Number of slots."""
        return len(self.slots)

    def slot_start(self, j: int) -> int:
        """Return the minute at which a slot starts."""
        if j < 1 or j > self.m:
            raise ValueError(f"Slot {j} is invalid; it must be in the range [1, {self.m}].")
        return sum(self.slots[: j - 1])

    def slot_end(self, j: int) -> int:
        """Return the minute at which a slot ends."""
        return self.slot_start(j) + self.slots[j - 1]

    def robot(self, id: str) -> Robot:
        """Return a robot by id."""
        for r in self.robots:
            if r.id == id:
                return r
        raise KeyError(f"Robot '{id}' not found.")

    def task(self, id: str) -> Task:
        """Return a task by id."""
        for t in self.tasks:
            if t.id == id:
                return t
        raise KeyError(f"Task '{id}' not found.")

    @property
    def energy_enabled(self) -> bool:
        """Whether batteries are used."""
        return self.energy is not None and self.energy.enabled

    def active_stations(self) -> tuple[Station, ...]:
        """Stations that are turned on."""
        if self.energy is None:
            return ()
        return tuple(s for s in self.energy.stations if s.active)

    def point_cell(self, point_id: str) -> Cell:
        """Return the cell of the depot, a task or a station."""
        if point_id == "depot":
            return self.depot
        for t in self.tasks:
            if t.id == point_id:
                return t.pickup
        if self.energy is not None:
            for s in self.energy.stations:
                if s.id == point_id:
                    return s.cell
        raise KeyError(f"Point '{point_id}' not found.")


@dataclass(frozen=True)
class SearchResult:
    """Result of a grid search."""

    algo: str
    found: bool
    path: tuple[Cell, ...]
    moves: int | None
    cost: int | None
    expanded: int
    time_ms: float


@dataclass(frozen=True)
class Leg:
    """Trip between two points."""

    time: int | None
    energy: int | None
    path: tuple[Cell, ...]

    @property
    def found(self) -> bool:
        """Whether the leg has a path."""
        return self.time is not None


LegTable = dict[tuple[str, str], Leg]


@dataclass(frozen=True)
class EnergySearchResult:
    """Result of a search on (cell, battery) states."""

    algo: str
    found: bool
    path: tuple[Cell, ...]
    moves: int | None
    cost: int | None
    expanded: int
    time_ms: float
    outcome: Outcome
    charge_minutes: int
    states_generated: int
    states: tuple[tuple[Cell, int], ...] = ()


@dataclass(frozen=True)
class Activity:
    """What a robot does in one slot."""

    kind: ActivityKind
    task: str | None = None
    station: str | None = None


Var = Hashable
BinaryConstraint = tuple[Var, Var, Callable[[Any, Any], bool]]
GlobalCheck = tuple[frozenset[Var], Callable[[dict[Any, Any], dict[Any, Any]], bool]]


@dataclass
class CSP:
    """Variables, domains and constraints of a CSP."""

    variables: list[Var]
    domains: dict[Var, list[Any]]
    binary_constraints: list[BinaryConstraint] = field(default_factory=list)
    global_checks: list[GlobalCheck] = field(default_factory=list)


@dataclass(frozen=True)
class SolveResult:
    """Result of the CSP solver."""

    method: str
    status: Status
    assignment: dict[Any, Any]
    calls: int
    backtracks: int
    time_ms: float


@dataclass(frozen=True)
class TimetableRow:
    """One (robot, slot) row of the timetable."""

    slot: int
    robot: str
    activity: Literal["task", "charge", "idle"]
    task_id: str | None
    mode: Literal["direct", "pre", "post", "none"]
    station: str | None
    start: int
    end: int
    charge_minutes: int
    battery_start: int | None
    battery_end: int | None


@dataclass(frozen=True)
class Route:
    """Cells visited by a robot in one slot."""

    cells: tuple[Cell, ...]
    charge_at: int | None = None


@dataclass(frozen=True)
class Diagnosis:
    """Reason why a problem has no solution."""

    code: str
    step: int | None
    tasks: tuple[str, ...] = ()
    message: str = ""
    no_stations: bool = False


DIAGNOSIS_CODES = (
    "task_domain_empty",
    "pairwise_conflict",
    "task_time_or_base",
    "task_battery",
    "base_infeasible",
    "station_shortage",
    "chain_battery",
    "inconclusive",
)


@dataclass(frozen=True)
class Plan:
    """Complete result of the planner."""

    status: Status
    timetable: tuple[TimetableRow, ...]
    routes: dict[tuple[str, int], Route]
    legs: LegTable
    diagnosis: Diagnosis | None
    stats: dict[str, Any]
