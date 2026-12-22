"""Bộ sinh lưới và instance Base / Base + pin theo seed — Module M7 (đặc tả §16.2, §5.8).

Mọi hàm sinh đều nhận một ``seed`` nguyên hoặc một đối tượng ``random.Random`` tường minh,
không dùng trạng thái toàn cục của mô-đun ``random``, bảo đảm cùng seed luôn cho cùng
``instance_io.dumps(...)``.
"""

from __future__ import annotations

import math
import random
from collections import deque
from collections.abc import Sequence

from warehouse import instance_io
from warehouse.grid import NEIGHBOR_ORDER
from warehouse.models import Cell, Instance
from warehouse.search import build_leg_table, manhattan

_PASSABLE_CHARS = frozenset({".", "~"})
_MAX_GENERATION_ATTEMPTS = 500
_WALLED_DEFAULT_DENSITY = 0.2
_ENERGY_SEARCH_DENSITY = 0.2
_STATION_SEED_MULT = 1_000_003
_SEARCH_STATION_SEED_OFFSET = 17_389
_ENERGY_STATION_SEED_OFFSET = 97_531


def _is_exact_int(value: object) -> bool:
    """Kiểm tra giá trị là số nguyên thuần (loại trừ kiểu bool)."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_probability(value: float, name: str, *, strict_upper: bool = False) -> None:
    """Kiểm tra một tham số xác suất nằm trong [0, 1] (hoặc [0, 1) nếu ``strict_upper``)."""
    if strict_upper:
        if not (0.0 <= value < 1.0):
            raise ValueError(f"Parameter '{name}' must be in [0, 1), got {value!r}.")
    elif not (0.0 <= value <= 1.0):
        raise ValueError(f"Parameter '{name}' must be in [0, 1], got {value!r}.")


def random_grid(
    rng: random.Random,
    rows: int,
    cols: int,
    density: float,
    slow_ratio: float,
) -> tuple[str, ...]:
    """Sinh lưới ngẫu nhiên ``rows × cols`` từ bộ sinh ``rng`` (ARCHITECTURE §5.8).

    Mỗi ô được gán:
    - ``'#'`` (kệ hàng) với xác suất ``density``;
    - nếu không phải kệ, gán ``'~'`` (ô chậm) với xác suất ``slow_ratio``;
    - ngược lại gán ``'.'`` (ô thường).
    """
    if rows < 1 or cols < 1:
        raise ValueError(f"The grid size must be positive, got ({rows}, {cols}).")
    _check_probability(density, "density")
    _check_probability(slow_ratio, "slow_ratio")

    slow_threshold = density + (1.0 - density) * slow_ratio
    grid_rows: list[str] = []
    for _ in range(rows):
        chars: list[str] = []
        for _ in range(cols):
            draw = rng.random()
            if draw < density:
                chars.append("#")
            elif draw < slow_threshold:
                chars.append("~")
            else:
                chars.append(".")
        grid_rows.append("".join(chars))
    return tuple(grid_rows)


def largest_component(grid_rows: Sequence[str]) -> list[Cell]:
    """Tìm thành phần liên thông 4 hướng lớn nhất gồm các ô đi được ``'.'`` và ``'~'`` (§5.8).

    Duyệt theo thứ tự hàng-cột cố định; nếu có hai thành phần bằng nhau, chọn thành phần
    xuất hiện trước. Danh sách ô trả về luôn được sắp tăng dần theo ``(row, col)``.
    """
    height = len(grid_rows)
    if height == 0:
        return []
    width = len(grid_rows[0])
    if width == 0:
        return []

    visited: set[Cell] = set()
    best: list[Cell] = []

    for r in range(height):
        row_str = grid_rows[r]
        for c in range(width):
            cell: Cell = (r, c)
            if cell in visited or row_str[c] not in _PASSABLE_CHARS:
                continue

            comp: list[Cell] = []
            queue: deque[Cell] = deque([cell])
            visited.add(cell)

            while queue:
                cr, cc = queue.popleft()
                comp.append((cr, cc))
                for dr, dc in NEIGHBOR_ORDER:
                    nr, nc = cr + dr, cc + dc
                    if 0 <= nr < height and 0 <= nc < width:
                        nxt: Cell = (nr, nc)
                        if nxt not in visited and grid_rows[nr][nc] in _PASSABLE_CHARS:
                            visited.add(nxt)
                            queue.append(nxt)

            if len(comp) > len(best):
                best = comp

    best.sort()
    return best


def _search_case_with_min_dist(
    seed: int,
    size: int,
    density: float,
    weighted: bool,
    min_dist: int,
) -> tuple[tuple[str, ...], Cell, Cell]:
    """Sinh một ca tìm đường với khoảng cách Manhattan tối thiểu ``min_dist``."""
    if size < 2:
        raise ValueError(f"The grid size must be ≥ 2, got {size}.")
    _check_probability(density, "density", strict_upper=True)

    rng = random.Random(seed)
    slow_ratio = 0.15 if weighted else 0.0

    for _ in range(_MAX_GENERATION_ATTEMPTS):
        grid_rows = random_grid(rng, size, size, density, slow_ratio)
        comp = largest_component(grid_rows)
        normal_cells = [c for c in comp if grid_rows[c[0]][c[1]] == "."]
        if len(normal_cells) < 2:
            continue

        pair_trials = min(200, len(normal_cells) * 2)
        for _ in range(pair_trials):
            start, goal = rng.sample(normal_cells, 2)
            if manhattan(start, goal) >= min_dist:
                return grid_rows, start, goal

    raise ValueError(
        f"Could not generate a valid search case after {_MAX_GENERATION_ATTEMPTS} attempts "
        f"(seed={seed}, size={size}, density={density}, weighted={weighted})."
    )


def search_case(
    seed: int,
    size: int,
    density: float,
    weighted: bool,
) -> tuple[tuple[str, ...], Cell, Cell]:
    """Sinh ca tìm đường ngẫu nhiên có lời giải cho Exp 1 (đặc tả §16.2, ARCHITECTURE §5.8).

    Lưới ``size × size`` dùng ``slow_ratio = 0.15`` khi ``weighted=True`` và ``0.0`` khi
    ``weighted=False``. Điểm xuất phát và đích là hai ô thường (``'.'``) phân biệt trong
    thành phần liên thông lớn nhất có khoảng cách Manhattan ≥ ``size // 2``.
    """
    return _search_case_with_min_dist(seed, size, density, weighted, size // 2)


def walled_case(seed: int, size: int) -> tuple[tuple[str, ...], Cell, Cell]:
    """Sinh ca tìm đường không tới được bằng cách bọc kín 4 ô kề đích bằng kệ ``'#'`` (§16.2).

    Dựa trên ca có trọng số với khoảng cách Manhattan ≥ ``max(2, size // 2)`` để bảo đảm
    ô xuất phát không kề đích và giữ nguyên là ô thường ``'.'``.
    """
    if size < 3:
        raise ValueError(f"The grid size for walled_case must be ≥ 3, got {size}.")

    grid_rows, start, goal = _search_case_with_min_dist(
        seed,
        size,
        _WALLED_DEFAULT_DENSITY,
        True,
        max(2, size // 2),
    )
    mutable_rows = [list(row) for row in grid_rows]
    gr, gc = goal
    for dr, dc in NEIGHBOR_ORDER:
        nr, nc = gr + dr, gc + dc
        if 0 <= nr < size and 0 <= nc < size:
            mutable_rows[nr][nc] = "#"

    walled_grid = tuple("".join(row) for row in mutable_rows)
    return walled_grid, start, goal


def base_instance(
    seed: int,
    *,
    size: int = 10,
    n_tasks: int = 6,
    n_robots: int = 2,
    n_slots: int = 3,
    density: float = 0.2,
    slow_ratio: float = 0.1,
    precedence_p: float = 0.2,
    window_p: float = 0.3,
    eligibility_p: float = 0.2,
    unavailable_p: float = 0.1,
) -> Instance:
    """Sinh một ``Instance`` Base hợp lệ theo seed (đặc tả §14.1, §16.2; ARCHITECTURE §5.8).

    Depot và các ô lấy hàng được chọn phân biệt trên các ô thường thuộc thành phần liên thông
    lớn nhất. Độ dài từng slot được hiệu chỉnh từ bảng chặng UCS
    (``L_j = max_rt + randint(0, 4)``, với ``max_rt`` là round trip lớn nhất) để mọi task
    đều vừa mọi slot về độ dài. Các ràng buộc cửa sổ, thứ tự phi chu trình, tập robot đủ
    điều kiện và tính sẵn sàng của robot được sinh tất định từ ``random.Random(seed)``.
    """
    if size < 2:
        raise ValueError(f"The grid size 'size' must be ≥ 2, got {size}.")
    if n_tasks < 1:
        raise ValueError(f"The number of tasks 'n_tasks' must be ≥ 1, got {n_tasks}.")
    if n_robots < 1:
        raise ValueError(f"The number of robots 'n_robots' must be ≥ 1, got {n_robots}.")
    if n_slots < 1:
        raise ValueError(f"The number of slots 'n_slots' must be ≥ 1, got {n_slots}.")
    _check_probability(density, "density", strict_upper=True)
    _check_probability(slow_ratio, "slow_ratio", strict_upper=True)
    _check_probability(precedence_p, "precedence_p")
    _check_probability(window_p, "window_p")
    _check_probability(eligibility_p, "eligibility_p")
    _check_probability(unavailable_p, "unavailable_p")

    rng = random.Random(seed)
    needed_normal = 1 + n_tasks

    grid_rows: tuple[str, ...] | None = None
    normal_cells: list[Cell] = []
    for _ in range(_MAX_GENERATION_ATTEMPTS):
        candidate_grid = random_grid(rng, size, size, density, slow_ratio)
        comp = largest_component(candidate_grid)
        candidate_normals = [c for c in comp if candidate_grid[c[0]][c[1]] == "."]
        if len(candidate_normals) >= needed_normal:
            grid_rows = candidate_grid
            normal_cells = candidate_normals
            break

    if grid_rows is None:
        raise ValueError(
            f"Could not generate a grid with at least {needed_normal} connected normal cells after "
            f"{_MAX_GENERATION_ATTEMPTS} attempts (seed={seed}, size={size}, density={density})."
        )

    chosen = rng.sample(normal_cells, needed_normal)
    depot = chosen[0]
    pickups = chosen[1:]

    robot_ids = [f"R{idx}" for idx in range(1, n_robots + 1)]
    task_ids = [f"T{idx}" for idx in range(1, n_tasks + 1)]

    # Dựng instance tạm để tính bảng chặng UCS, rồi hiệu chỉnh độ dài slot L_j.
    prelim_data = {
        "name": f"base-s{seed}",
        "grid": list(grid_rows),
        "depot": [depot[0], depot[1]],
        "slots": [1] * n_slots,
        "robots": [{"id": rid} for rid in robot_ids],
        "tasks": [
            {"id": tid, "pickup": [cell[0], cell[1]]}
            for tid, cell in zip(task_ids, pickups, strict=True)
        ],
    }
    prelim_inst = instance_io.from_dict(prelim_data)
    legs = build_leg_table(prelim_inst, "ucs")

    round_trips: list[int] = []
    for tid in task_ids:
        out_leg = legs[("depot", tid)]
        back_leg = legs[(tid, "depot")]
        if out_leg.time is None or back_leg.time is None:
            raise ValueError(
                f"Task '{tid}' is not connected to the depot in the largest component."
            )
        round_trips.append(out_leg.time + back_leg.time)

    # Mỗi slot L_j = max_rt + randint(0, 4) để mọi task vừa mọi slot về độ dài (ARCHITECTURE §5.8).
    max_rt = max(round_trips)
    slots = [max_rt + rng.randint(0, 4) for _ in range(n_slots)]

    # Sinh ràng buộc nhiệm vụ: cửa sổ [e_t, l_t], thứ tự phi chu trình (i < k), tập robot đủ ĐK.
    robot_order = {rid: idx for idx, rid in enumerate(robot_ids)}
    tasks_data: list[dict[str, object]] = []
    for k, (tid, pickup) in enumerate(zip(task_ids, pickups, strict=True)):
        if rng.random() < window_p:
            a = rng.randint(1, n_slots)
            b = rng.randint(1, n_slots)
            window = [min(a, b), max(a, b)]
        else:
            window = [1, n_slots]

        after = [task_ids[i] for i in range(k) if rng.random() < precedence_p]

        if n_robots > 1 and rng.random() < eligibility_p:
            subset_size = rng.randint(1, n_robots - 1)
            eligible = sorted(rng.sample(robot_ids, subset_size), key=robot_order.__getitem__)
        else:
            eligible = list(robot_ids)

        tasks_data.append(
            {
                "id": tid,
                "pickup": [pickup[0], pickup[1]],
                "eligible": eligible,
                "window": window,
                "after": after,
            }
        )

    # Sinh tính sẵn sàng cho từng robot; mỗi robot luôn giữ ít nhất 1 slot.
    robots_data: list[dict[str, object]] = []
    for rid in robot_ids:
        available = [slot for slot in range(1, n_slots + 1) if rng.random() >= unavailable_p]
        if not available:
            available = [rng.randint(1, n_slots)]
        robots_data.append({"id": rid, "available": available})

    data = {
        "name": f"base-s{seed}",
        "grid": list(grid_rows),
        "depot": [depot[0], depot[1]],
        "slots": slots,
        "robots": robots_data,
        "tasks": tasks_data,
    }
    return instance_io.from_dict(data)


def small_energy_instance(seed: int) -> Instance:
    """Sinh một ``Instance`` Base + pin cỡ nhỏ hợp lệ theo seed để kiểm chứng vét cạn (§5.8).

    Cấu hình tất định từ ``random.Random(seed)``:
    - Lưới 6×6 (``density=0.15``, ``slow_ratio=0.1``); depot, ô lấy hàng và trạm sạc là các ô
      thường phân biệt thuộc thành phần liên thông lớn nhất.
    - 2 robot, 2–3 slot, 2–3 task, 1–2 trạm sạc đang bật; ``rho ∈ {1, 2}``, ``mu ∈ {0, 0, 1}``,
      ``refill=False``.
    - Hiệu chỉnh từ bảng chặng UCS: ``L_j ∈ [min_rt, max_rt + 6]``,
      ``B_max ∈ [max(1, max_rt // 2), sum_rt + 4]``, ``b0 ∈ [mu, B_max]``; cửa sổ, thứ tự
      phi chu trình và tập robot đủ điều kiện đều sinh với xác suất 0.2.
    """
    rng = random.Random(seed)
    n_robots = 2
    n_slots = rng.randint(2, 3)
    n_tasks = rng.randint(2, 3)
    n_stations = rng.randint(1, 2)
    rho = rng.choice((1, 2))
    mu = rng.choice((0, 0, 1))

    needed_normal = 1 + n_tasks + n_stations
    grid_rows: tuple[str, ...] | None = None
    normal_cells: list[Cell] = []
    for _ in range(_MAX_GENERATION_ATTEMPTS):
        candidate_grid = random_grid(rng, 6, 6, 0.15, 0.1)
        comp = largest_component(candidate_grid)
        candidate_normals = [c for c in comp if candidate_grid[c[0]][c[1]] == "."]
        if len(candidate_normals) >= needed_normal:
            grid_rows = candidate_grid
            normal_cells = candidate_normals
            break

    if grid_rows is None:
        raise ValueError(
            f"Could not generate a 6×6 grid with at least {needed_normal} connected normal cells "
            "after "
            f"{_MAX_GENERATION_ATTEMPTS} attempts (seed={seed})."
        )

    chosen = rng.sample(normal_cells, needed_normal)
    depot = chosen[0]
    pickups = chosen[1 : 1 + n_tasks]
    station_cells = chosen[1 + n_tasks :]

    robot_ids = [f"R{idx}" for idx in range(1, n_robots + 1)]
    task_ids = [f"T{idx}" for idx in range(1, n_tasks + 1)]
    station_ids = [f"K{idx}" for idx in range(1, n_stations + 1)]

    # Dựng instance tạm để tính bảng chặng UCS cho toàn bộ task và trạm, rồi hiệu chỉnh L_j, B_max.
    prelim_data = {
        "name": f"small-energy-s{seed}",
        "grid": list(grid_rows),
        "depot": [depot[0], depot[1]],
        "slots": [1] * n_slots,
        "robots": [{"id": rid} for rid in robot_ids],
        "tasks": [
            {"id": tid, "pickup": [cell[0], cell[1]]}
            for tid, cell in zip(task_ids, pickups, strict=True)
        ],
    }
    prelim_inst = instance_io.from_dict(prelim_data)
    legs = build_leg_table(prelim_inst, "ucs")

    round_trips: list[int] = []
    for tid in task_ids:
        out_leg = legs[("depot", tid)]
        back_leg = legs[(tid, "depot")]
        if out_leg.time is None or back_leg.time is None:
            raise ValueError(
                f"Task '{tid}' is not connected to the depot in the largest component."
            )
        round_trips.append(out_leg.time + back_leg.time)

    min_rt = min(round_trips)
    max_rt = max(round_trips)
    sum_rt = sum(round_trips)

    slots = [rng.randint(min_rt, max_rt + 6) for _ in range(n_slots)]
    b_max_lo = max(1, max_rt // 2)
    b_max_hi = sum_rt + 4

    robots_data: list[dict[str, object]] = []
    for rid in robot_ids:
        available = [slot for slot in range(1, n_slots + 1) if rng.random() >= 0.1]
        if not available:
            available = [rng.randint(1, n_slots)]
        b_max = rng.randint(b_max_lo, b_max_hi)
        b0 = rng.randint(mu, b_max)
        robots_data.append(
            {
                "id": rid,
                "available": available,
                "B_max": b_max,
                "b0": b0,
            }
        )

    tasks_data: list[dict[str, object]] = []
    for k, (tid, pickup) in enumerate(zip(task_ids, pickups, strict=True)):
        if rng.random() < 0.2:
            a = rng.randint(1, n_slots)
            b = rng.randint(1, n_slots)
            window = [min(a, b), max(a, b)]
        else:
            window = [1, n_slots]

        after = [task_ids[i] for i in range(k) if rng.random() < 0.2]

        eligible = [rng.choice(robot_ids)] if rng.random() < 0.2 else list(robot_ids)

        tasks_data.append(
            {
                "id": tid,
                "pickup": [pickup[0], pickup[1]],
                "eligible": eligible,
                "window": window,
                "after": after,
            }
        )

    stations_data = [
        {"id": sid, "cell": [cell[0], cell[1]], "active": True}
        for sid, cell in zip(station_ids, station_cells, strict=True)
    ]

    data = {
        "name": f"small-energy-s{seed}",
        "grid": list(grid_rows),
        "depot": [depot[0], depot[1]],
        "slots": slots,
        "robots": robots_data,
        "tasks": tasks_data,
        "energy": {
            "enabled": True,
            "rho": rho,
            "mu": mu,
            "refill": False,
            "stations": stations_data,
        },
    }
    return instance_io.from_dict(data)


def energy_search_case(seed: int, size: int, n_stations: int) -> tuple[Instance, Cell, Cell]:
    """Sinh ca tìm đường có pin dùng cho kiểm thử (đặc tả §16.2, ARCHITECTURE §5.8, MS11 §4.1).

    - Lưới có trọng số (``density=0.2``, ``slow_ratio=0.15``) cùng cặp ``(start, goal)`` được
      sinh trực tiếp qua ``search_case(seed, size, 0.2, True)``.
    - ``n_stations`` trạm sạc đang bật (``K1..K{n}``) được chọn trên các ô thường phân biệt
      thuộc thành phần liên thông lớn nhất, khác ``start`` (làm ``depot``) và ``goal``.
    - Bộ sinh trạm dùng hạt giống tất định ``seed * 1_000_003 + 17_389`` và xáo danh sách ô
      thường tự do rồi lấy ``n_stations`` ô đầu, giúp tập trạm ghép cặp lồng nhau khi tăng
      ``n_stations`` trên cùng ``(seed, size)``.
    - Trả về ``(Instance, start, goal)`` với một robot ``R1`` (``B_max = b0 = 1`` mặc định để
      bên gọi tự đặt mức pin qua ``b_max`` hoặc ``with_battery``).
    """
    if not _is_exact_int(n_stations) or n_stations < 0:
        raise ValueError(
            f"The number of stations 'n_stations' must be an integer ≥ 0, got {n_stations!r}."
        )

    grid_rows, start, goal = search_case(seed, size, _ENERGY_SEARCH_DENSITY, True)
    comp = largest_component(grid_rows)
    free_normals = [
        cell
        for cell in comp
        if grid_rows[cell[0]][cell[1]] == "." and cell != start and cell != goal
    ]
    if len(free_normals) < n_stations:
        raise ValueError(
            f"Not enough free normal cells in the largest component for {n_stations} stations "
            f"(only {len(free_normals)} free cells left, seed={seed}, size={size})."
        )

    station_rng = random.Random(seed * _STATION_SEED_MULT + _SEARCH_STATION_SEED_OFFSET)
    shuffled = list(free_normals)
    station_rng.shuffle(shuffled)
    station_cells = shuffled[:n_stations]

    stations_data = [
        {"id": f"K{idx}", "cell": [cell[0], cell[1]], "active": True}
        for idx, cell in enumerate(station_cells, start=1)
    ]

    data = {
        "name": f"energy-search-s{seed}-n{size}-k{n_stations}",
        "grid": list(grid_rows),
        "depot": [start[0], start[1]],
        "slots": [1],
        "robots": [{"id": "R1", "available": [1], "B_max": 1, "b0": 1}],
        "tasks": [],
        "energy": {
            "enabled": True,
            "rho": 1,
            "mu": 0,
            "refill": False,
            "stations": stations_data,
        },
    }
    return instance_io.from_dict(data), start, goal


def energy_instance(
    seed: int,
    *,
    size: int = 10,
    n_tasks: int = 4,
    n_robots: int = 2,
    n_slots: int = 3,
    n_stations: int = 1,
    b_max_factor: float = 1.0,
    rho: int = 1,
    mu: int = 0,
    refill: bool = False,
    precedence_p: float = 0.2,
    window_p: float = 0.2,
    eligibility_p: float = 0.2,
    density: float = 0.2,
    slow_ratio: float = 0.1,
    unavailable_p: float = 0.1,
) -> Instance:
    """Sinh một ``Instance`` Base + pin hợp lệ theo seed (đặc tả §16.2, ARCHITECTURE §5.8).

    - Phần Base gọi trực tiếp ``base_instance(seed, ...)`` nên lưới, depot, task, robot và quy tắc
      hiệu chỉnh slot ``L_j = max_rt + randint(0, 4)`` khớp tuyệt đối với ``base_instance``.
    - ``n_stations`` trạm sạc đang bật (``K1..K{n}``) được rút trên các ô thường phân biệt của
      thành phần liên thông lớn nhất (khác depot và mọi ô pickup) bằng bộ sinh phụ có hạt giống
      tất định ``seed * 1_000_003 + 97_531`` (xáo danh sách ô trống rồi lấy ``n_stations`` ô đầu),
      không ảnh hưởng trạng thái RNG của phần Base.
    - Công thức dung lượng pin cho mọi robot:
      ``B_max = b0 = max(1, round(b_max_factor * mean_round_trip * ceil(n_tasks / n_robots)))``,
      trong đó ``mean_round_trip`` là năng lượng đi-về UCS trung bình của các task; hệ số ``1.0``
      xấp xỉ mức pin vừa đủ cho phần task của mỗi robot khi chưa sạc.
    """
    if not _is_exact_int(n_stations) or n_stations < 0:
        raise ValueError(
            f"The number of stations 'n_stations' must be an integer ≥ 0, got {n_stations!r}."
        )
    if (
        isinstance(b_max_factor, bool)
        or not isinstance(b_max_factor, (int, float))
        or not math.isfinite(b_max_factor)
        or b_max_factor <= 0.0
    ):
        raise ValueError(
            f"The battery factor 'b_max_factor' must be a finite number > 0, got {b_max_factor!r}."
        )
    if not _is_exact_int(rho) or rho < 1:
        raise ValueError(f"The charging rate 'rho' must be an integer ≥ 1, got {rho!r}.")
    if not _is_exact_int(mu) or mu < 0:
        raise ValueError(f"The battery reserve 'mu' must be an integer ≥ 0, got {mu!r}.")
    if not isinstance(refill, bool):
        raise ValueError(f"The 'refill' flag must be a bool, got {refill!r}.")

    base = base_instance(
        seed,
        size=size,
        n_tasks=n_tasks,
        n_robots=n_robots,
        n_slots=n_slots,
        density=density,
        slow_ratio=slow_ratio,
        precedence_p=precedence_p,
        window_p=window_p,
        eligibility_p=eligibility_p,
        unavailable_p=unavailable_p,
    )

    occupied = {base.depot, *(task.pickup for task in base.tasks)}
    comp = largest_component(base.grid)
    free_normals = [
        cell for cell in comp if base.grid[cell[0]][cell[1]] == "." and cell not in occupied
    ]
    if len(free_normals) < n_stations:
        raise ValueError(
            f"Not enough free normal cells in the largest component for {n_stations} stations "
            f"(only {len(free_normals)} free cells left, seed={seed}, size={size})."
        )

    station_rng = random.Random(seed * _STATION_SEED_MULT + _ENERGY_STATION_SEED_OFFSET)
    shuffled = list(free_normals)
    station_rng.shuffle(shuffled)
    station_cells = shuffled[:n_stations]

    legs = build_leg_table(base, "ucs")
    round_trips: list[int] = []
    for task in base.tasks:
        out_leg = legs[("depot", task.id)]
        back_leg = legs[(task.id, "depot")]
        if out_leg.energy is None or back_leg.energy is None:
            raise ValueError(
                f"Task '{task.id}' is not connected to the depot in the largest component."
            )
        round_trips.append(out_leg.energy + back_leg.energy)

    mean_rt = sum(round_trips) / len(round_trips)
    tasks_per_robot = math.ceil(n_tasks / n_robots)
    b_max = max(1, round(b_max_factor * mean_rt * tasks_per_robot))
    if b_max < mu:
        raise ValueError(
            f"The computed capacity B_max={b_max} is below the reserve mu={mu} "
            f"(seed={seed}, b_max_factor={b_max_factor})."
        )

    data = instance_io.to_dict(base)
    data["name"] = f"energy-s{seed}"
    for robot_dict in data["robots"]:
        robot_dict["B_max"] = b_max
        robot_dict["b0"] = b_max
    data["energy"] = {
        "enabled": True,
        "rho": rho,
        "mu": mu,
        "refill": refill,
        "stations": [
            {"id": f"K{idx}", "cell": [cell[0], cell[1]], "active": True}
            for idx, cell in enumerate(station_cells, start=1)
        ],
    }
    return instance_io.from_dict(data)
