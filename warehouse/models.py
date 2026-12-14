"""Các kiểu dữ liệu dùng chung cho toàn bộ hệ thống (đặc tả §14.2, ARCHITECTURE §4)."""

from __future__ import annotations

from collections.abc import Callable, Hashable, Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

Cell = tuple[int, int]  # (row, col)
Algo = Literal["bfs", "dfs", "ucs", "greedy", "astar"]
Method = Literal["bt", "bt_mrv", "bt_mrv_fc", "mac"]
Status = Literal["solved", "infeasible", "timeout"]
Outcome = Literal["no_charge", "with_charge", "no_path", "insufficient_battery"]
ActivityKind = Literal["direct", "pre", "post", "charge", "idle"]


@dataclass(frozen=True)
class Robot:
    """Thông tin một robot và cấu hình pin (đặc tả §4, §14.2)."""

    id: str
    available: frozenset[int]  # các slot đánh số từ 1 mà robot sẵn sàng
    B_max: int | None = None  # None khi tắt chế độ pin
    b0: int | None = None


@dataclass(frozen=True)
class Task:
    """Thông tin một task lấy hàng và ràng buộc thời gian/thứ tự (đặc tả §4, §14.2)."""

    id: str
    pickup: Cell
    eligible: frozenset[str]  # tập id robot đủ điều kiện
    window: tuple[int, int]  # (e_t, l_t), bao gồm hai đầu, đánh số từ 1
    after: tuple[str, ...] = ()  # các task phải hoàn thành ở slot sớm hơn


@dataclass(frozen=True)
class Station:
    """Thông tin một trạm sạc đặt trên lưới (đặc tả §4, §14.1)."""

    id: str
    cell: Cell
    active: bool = True


@dataclass(frozen=True)
class EnergyConfig:
    """Cấu hình pin và danh sách trạm sạc của bài toán (đặc tả §4, §14.1)."""

    enabled: bool
    rho: int = 1  # ρ: đơn vị pin sạc mỗi phút (nguyên dương)
    mu: int = 0  # μ: mức pin dự trữ tối thiểu (nguyên ≥ 0)
    refill: bool = False
    stations: tuple[Station, ...] = ()


@dataclass(frozen=True)
class Instance:
    """Biểu diễn đầy đủ một bài toán lập kế hoạch kho hàng (đặc tả §4, §14.1–§14.2)."""

    name: str
    grid: tuple[str, ...]
    terrain: Mapping[str, str] = field(hash=False)  # ký tự -> "shelf" | "normal" | "slow"
    cost: Mapping[str, int] = field(hash=False)  # "normal"/"slow" -> phút đi vào
    depot: Cell = (0, 0)
    slots: tuple[int, ...] = ()  # L_1..L_m
    robots: tuple[Robot, ...] = ()
    tasks: tuple[Task, ...] = ()
    energy: EnergyConfig | None = None

    @property
    def m(self) -> int:
        """Trả về tổng số slot m của bài toán (đặc tả §4)."""
        return len(self.slots)

    def slot_start(self, j: int) -> int:
        """Tính thời điểm bắt đầu T_j = L_1 + ... + L_{j-1} của slot j (đặc tả §4)."""
        if j < 1 or j > self.m:
            raise ValueError(f"Slot {j} không hợp lệ; phải nằm trong khoảng [1, {self.m}].")
        return sum(self.slots[: j - 1])

    def slot_end(self, j: int) -> int:
        """Tính thời điểm kết thúc T_j + L_j của slot j (đặc tả §4)."""
        return self.slot_start(j) + self.slots[j - 1]

    def robot(self, id: str) -> Robot:
        """Tra cứu robot theo mã định danh (đặc tả §14.2)."""
        for r in self.robots:
            if r.id == id:
                return r
        raise KeyError(f"Không tìm thấy robot '{id}'.")

    def task(self, id: str) -> Task:
        """Tra cứu task theo mã định danh (đặc tả §14.2)."""
        for t in self.tasks:
            if t.id == id:
                return t
        raise KeyError(f"Không tìm thấy task '{id}'.")

    @property
    def energy_enabled(self) -> bool:
        """Kiểm tra chế độ pin có được bật hay không (đặc tả §14.1)."""
        return self.energy is not None and self.energy.enabled

    def active_stations(self) -> tuple[Station, ...]:
        """Trả về bộ các trạm sạc đang hoạt động, không phụ thuộc cờ enabled (đặc tả §14.1)."""
        if self.energy is None:
            return ()
        return tuple(s for s in self.energy.stations if s.active)

    def point_cell(self, point_id: str) -> Cell:
        """Trả về tọa độ của 'depot', một task id hoặc một station id (đặc tả §6, §14.2)."""
        if point_id == "depot":
            return self.depot
        for t in self.tasks:
            if t.id == point_id:
                return t.pickup
        if self.energy is not None:
            for s in self.energy.stations:
                if s.id == point_id:
                    return s.cell
        raise KeyError(f"Không tìm thấy điểm '{point_id}'.")


@dataclass(frozen=True)
class SearchResult:
    """Kết quả tìm đường trên lưới M1 (đặc tả §6, §14.2)."""

    algo: str
    found: bool
    path: tuple[Cell, ...]  # () nếu không tìm thấy; (start,) nếu start == goal
    moves: int | None  # len(path) - 1; None nếu không tìm thấy
    cost: int | None  # tổng τ các ô đi vào; None nếu không tìm thấy
    expanded: int
    time_ms: float


@dataclass(frozen=True)
class Leg:
    """Một chặng đi giữa hai điểm trong bảng chặng (đặc tả §6, §14.2)."""

    time: int | None  # None = không tới được
    energy: int | None
    path: tuple[Cell, ...]

    @property
    def found(self) -> bool:
        """Cho biết chặng có đường đi hợp lệ hay không (đặc tả §14.2)."""
        return self.time is not None


LegTable = dict[tuple[str, str], Leg]  # khóa: ("depot"|task_id|station_id, tương tự)


@dataclass(frozen=True)
class EnergySearchResult:
    """Kết quả tìm đường trên không gian trạng thái (ô, pin) M2 (đặc tả §7, §14.2)."""

    algo: str
    found: bool
    path: tuple[Cell, ...]  # các ô đã đi qua, bỏ lặp liên tiếp do sạc
    moves: int | None  # số hành động MOVE
    cost: int | None  # tổng phút = tổng τ(ô đi vào) + số phút sạc
    expanded: int
    time_ms: float
    outcome: Outcome
    charge_minutes: int  # số hành động sạc trên đường trả về
    states_generated: int  # số trạng thái đẩy vào frontier (tính cả trạng thái đầu)
    states: tuple[tuple[Cell, int], ...] = ()  # quỹ đạo đầy đủ (ô, pin) từ đầu tới đích


@dataclass(frozen=True)
class Activity:
    """Một hoạt động của robot trong một slot (đặc tả §8.1)."""

    kind: ActivityKind
    task: str | None = None  # direct / pre / post
    station: str | None = None  # pre / post / charge


Var = Hashable
BinaryConstraint = tuple[Var, Var, Callable[[Any, Any], bool]]  # fn(val_x, val_y)
GlobalCheck = tuple[frozenset[Var], Callable[[dict[Any, Any], dict[Any, Any]], bool]]


@dataclass  # không frozen: đối tượng trung gian; bộ giải không được sửa trực tiếp
class CSP:
    """Biểu diễn bài toán thỏa mãn ràng buộc CSP (đặc tả §8.3–§8.6, §14.2)."""

    variables: list[Var]
    domains: dict[Var, list[Any]]
    binary_constraints: list[BinaryConstraint] = field(default_factory=list)
    global_checks: list[GlobalCheck] = field(default_factory=list)


@dataclass(frozen=True)
class SolveResult:
    """Kết quả giải CSP từ bộ giải M3 (đặc tả §14.2, §14.4)."""

    method: str
    status: Status
    assignment: dict[Any, Any]  # {} trừ khi status == "solved"
    calls: int
    backtracks: int
    time_ms: float


@dataclass(frozen=True)
class TimetableRow:
    """Một dòng trong thời gian biểu cho từng cặp (robot, slot) (đặc tả §9, §14.2)."""

    slot: int
    robot: str
    activity: Literal["task", "charge", "idle"]
    task_id: str | None
    mode: Literal["direct", "pre", "post", "none"]
    station: str | None
    start: int  # T_j
    end: int  # T_j + τ_a + Δ (bằng start nếu idle)
    charge_minutes: int
    battery_start: int | None  # None với lịch Base
    battery_end: int | None


@dataclass(frozen=True)
class Route:
    """Lộ trình ô lưới cho một cặp (robot, slot) (đặc tả §14.2, ARCHITECTURE C4)."""

    cells: tuple[Cell, ...]  # depot ... depot; () nếu idle
    charge_at: int | None = None  # chỉ số trong cells nơi diễn ra hành động sạc


@dataclass(frozen=True)
class Diagnosis:
    """Kết quả chẩn đoán nguyên nhân vô nghiệm có cấu trúc (đặc tả §9, ARCHITECTURE C3)."""

    code: str  # thuộc DIAGNOSIS_CODES
    step: int | None  # 1..5 với chẩn đoán pin (§9); None với Base
    tasks: tuple[str, ...] = ()
    message: str = ""  # thông báo tiếng Việt hiển thị trên UI
    no_stations: bool = False


DIAGNOSIS_CODES = (
    "task_domain_empty",  # Base: có task rỗng miền sau lọc đơn
    "pairwise_conflict",  # Base: miền khác rỗng nhưng C1/C2 không đồng thời thỏa
    "task_time_or_base",  # chẩn đoán pin bước 1
    "task_battery",  # chẩn đoán pin bước 2
    "base_infeasible",  # chẩn đoán pin bước 3
    "station_shortage",  # chẩn đoán pin bước 4
    "chain_battery",  # chẩn đoán pin bước 5 (no_stations=True khi K rỗng)
    "inconclusive",  # bước giải hoặc nới lỏng bị timeout
)


@dataclass(frozen=True)
class Plan:
    """Kế hoạch hoàn chỉnh do planner M6 trả về (đặc tả §9, §14.2)."""

    status: Status
    timetable: tuple[TimetableRow, ...]
    routes: dict[tuple[str, int], Route]  # (robot_id, slot) -> Route
    legs: LegTable
    diagnosis: Diagnosis | None
    stats: dict[str, Any]  # calls, backtracks, time_ms, legs_time_ms, algo, method, ...
