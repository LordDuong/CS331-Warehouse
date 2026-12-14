"""Đọc, ghi và kiểm tra hợp lệ file instance JSON (đặc tả §14.1, ARCHITECTURE §5.1)."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from warehouse.models import Cell, EnergyConfig, Instance, Robot, Station, Task

DEFAULT_TERRAIN: dict[str, str] = {"#": "shelf", ".": "normal", "~": "slow"}
DEFAULT_COST: dict[str, int] = {"normal": 1, "slow": 5}
_VALID_TERRAIN_KINDS = frozenset({"shelf", "normal", "slow"})


class InstanceError(ValueError):
    """Ngoại lệ khi dữ liệu instance không hợp lệ; thông điệp liệt kê mọi lỗi (đặc tả §14.1)."""


def _is_int(value: Any) -> bool:
    """Kiểm tra giá trị là số nguyên thực sự (loại trừ bool)."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_cell(
    raw_cell: Any,
    label: str,
    grid_rows: list[str] | None,
    height: int,
    width: int,
    terrain: Mapping[str, str],
    errors: list[str],
) -> Cell | None:
    """Kiểm tra một tọa độ ô [hàng, cột] hợp lệ, nằm trong lưới và là ô thường."""
    if not isinstance(raw_cell, (list, tuple)) or len(raw_cell) != 2:
        errors.append(
            f"Tọa độ {label} phải là danh sách đúng 2 số nguyên [hàng, cột], "
            f"nhận được {raw_cell!r}."
        )
        return None
    row, col = raw_cell[0], raw_cell[1]
    if not (_is_int(row) and _is_int(col)):
        errors.append(f"Tọa độ {label} phải gồm hai số nguyên [hàng, cột], nhận được {raw_cell!r}.")
        return None

    cell: Cell = (row, col)
    if grid_rows is not None:
        if not (0 <= row < height and 0 <= col < width):
            errors.append(f"Tọa độ {label} ({row}, {col}) nằm ngoài phạm vi lưới {height}x{width}.")
            return None
        ch = grid_rows[row][col]
        kind = terrain.get(ch)
        if kind != "normal":
            kind_desc = kind if kind is not None else f"ký tự '{ch}'"
            errors.append(
                f"Ô {label} tại ({row}, {col}) thuộc loại '{kind_desc}', "
                "bắt buộc phải là ô thường ('normal')."
            )
    return cell


def _parse_and_validate(data: Any) -> tuple[Instance | None, list[str]]:
    """Áp dụng mặc định và thu thập toàn bộ lỗi kiểm tra của dict instance (không sửa đầu vào)."""
    errors: list[str] = []

    if not isinstance(data, Mapping):
        return None, ["Dữ liệu instance phải là một đối tượng JSON (dict)."]

    # 1. Tên instance
    raw_name = data.get("name", "")
    if not isinstance(raw_name, str):
        errors.append(f"Trường 'name' phải là chuỗi, nhận được {type(raw_name).__name__}.")
        name = ""
    else:
        name = raw_name

    # 2. Bản đồ địa hình (terrain) và chi phí (cost)
    raw_terrain = data.get("terrain")
    if raw_terrain is None:
        terrain: dict[str, str] = dict(DEFAULT_TERRAIN)
    elif not isinstance(raw_terrain, Mapping):
        errors.append("Trường 'terrain' phải là một dict ánh xạ ký tự sang loại địa hình.")
        terrain = dict(DEFAULT_TERRAIN)
    else:
        terrain = {}
        for ch, kind in raw_terrain.items():
            if not isinstance(ch, str) or len(ch) != 1:
                errors.append(f"Khóa địa hình trong 'terrain' phải là 1 ký tự, nhận được {ch!r}.")
            elif not isinstance(kind, str) or kind not in _VALID_TERRAIN_KINDS:
                errors.append(
                    f"Loại địa hình cho ký tự '{ch}' phải thuộc {sorted(_VALID_TERRAIN_KINDS)}, "
                    f"nhận được {kind!r}."
                )
            else:
                terrain[ch] = kind

    raw_cost = data.get("cost")
    if raw_cost is None:
        cost: dict[str, int] = dict(DEFAULT_COST)
    elif not isinstance(raw_cost, Mapping):
        errors.append(
            "Trường 'cost' phải là một dict ánh xạ loại địa hình sang chi phí nguyên dương."
        )
        cost = dict(DEFAULT_COST)
    else:
        cost = {}
        for kind, val in raw_cost.items():
            if not isinstance(kind, str):
                errors.append(f"Khóa trong 'cost' phải là chuỗi, nhận được {kind!r}.")
            elif not (_is_int(val) and val >= 1):
                errors.append(
                    f"Chi phí cho loại ô '{kind}' phải là số nguyên ≥ 1, nhận được {val!r}."
                )
            else:
                cost[kind] = val

    for kind in sorted(set(terrain.values()) - {"shelf"}):
        if kind not in cost:
            errors.append(f"Thiếu chi phí trong 'cost' cho loại địa hình đi được '{kind}'.")

    # 3. Lưới 2D (grid)
    raw_grid = data.get("grid")
    grid_rows: list[str] | None = None
    height = 0
    width = 0
    if not isinstance(raw_grid, (list, tuple)) or len(raw_grid) == 0:
        errors.append("Trường 'grid' phải là danh sách không rỗng các chuỗi hàng.")
    else:
        non_str_rows = [i for i, row in enumerate(raw_grid) if not isinstance(row, str)]
        if non_str_rows:
            errors.append(f"Các hàng {non_str_rows} của 'grid' không phải kiểu chuỗi.")
        else:
            row_lengths = {len(row) for row in raw_grid}
            if 0 in row_lengths:
                errors.append("Các hàng của 'grid' không được rỗng.")
            elif len(row_lengths) > 1:
                errors.append(
                    "Lưới 'grid' không phải hình chữ nhật "
                    f"(độ dài các hàng khác nhau: {sorted(row_lengths)})."
                )
            else:
                grid_rows = list(raw_grid)
                height = len(grid_rows)
                width = len(grid_rows[0])
                unknown_chars: set[str] = set()
                for r_idx, row in enumerate(grid_rows):
                    for c_idx, ch in enumerate(row):
                        if ch not in terrain and ch not in unknown_chars:
                            unknown_chars.add(ch)
                            errors.append(
                                f"Ký tự lưới không hợp lệ '{ch}' tại ({r_idx}, {c_idx}); "
                                f"không có trong 'terrain'."
                            )

    # 4. Depot
    if "depot" not in data:
        errors.append("Thiếu trường bắt buộc 'depot'.")
        depot_cell: Cell | None = None
    else:
        depot_cell = _check_cell(data["depot"], "depot", grid_rows, height, width, terrain, errors)

    # 5. Slots
    raw_slots = data.get("slots")
    slots_list: list[int] = []
    if not isinstance(raw_slots, (list, tuple)) or len(raw_slots) == 0:
        errors.append("Trường 'slots' phải là danh sách không rỗng các độ dài slot nguyên dương.")
    else:
        for idx, val in enumerate(raw_slots, start=1):
            if not (_is_int(val) and val >= 1):
                errors.append(f"Độ dài slot {idx} phải là số nguyên ≥ 1, nhận được {val!r}.")
            else:
                slots_list.append(val)
    m = len(raw_slots) if isinstance(raw_slots, (list, tuple)) else 0

    # 6. Cấu hình pin (energy) — phân tích trước để phục vụ kiểm tra robot và trạm
    raw_energy = data.get("energy")
    energy_enabled = False
    rho = 1
    mu = 0
    refill = False
    raw_stations: list[Any] = []
    has_energy = raw_energy is not None
    mu_valid = True

    if has_energy:
        if not isinstance(raw_energy, Mapping):
            errors.append("Trường 'energy' phải là một đối tượng JSON (dict).")
            has_energy = False
        else:
            raw_enabled = raw_energy.get("enabled")
            if not isinstance(raw_enabled, bool):
                errors.append(
                    "Trường 'energy.enabled' phải là kiểu bool (true/false), "
                    f"nhận được {raw_enabled!r}."
                )
            else:
                energy_enabled = raw_enabled

            raw_refill = raw_energy.get("refill", False)
            if not isinstance(raw_refill, bool):
                errors.append(
                    f"Trường 'energy.refill' phải là kiểu bool, nhận được {raw_refill!r}."
                )
            else:
                refill = raw_refill

            raw_rho = raw_energy.get("rho", 1)
            raw_mu = raw_energy.get("mu", 0)
            if not (_is_int(raw_rho) and raw_rho >= 1):
                errors.append(f"Tốc độ sạc 'rho' phải là số nguyên ≥ 1, nhận được {raw_rho!r}.")
            else:
                rho = raw_rho

            if not (_is_int(raw_mu) and raw_mu >= 0):
                errors.append(
                    f"Pin dự trữ tối thiểu 'mu' phải là số nguyên ≥ 0, nhận được {raw_mu!r}."
                )
                mu_valid = False
            else:
                mu = raw_mu

            stations_field = raw_energy.get("stations", [])
            if not isinstance(stations_field, (list, tuple)):
                errors.append("Trường 'energy.stations' phải là một danh sách.")
            else:
                raw_stations = list(stations_field)

    # 7. Robots
    raw_robots = data.get("robots")
    robots: list[Robot] = []
    robot_ids: list[str] = []
    seen_robot_ids: set[str] = set()
    if not isinstance(raw_robots, (list, tuple)):
        errors.append("Trường 'robots' phải là một danh sách robot.")
    else:
        for idx, raw_r in enumerate(raw_robots):
            if not isinstance(raw_r, Mapping):
                errors.append(f"Phần tử robot thứ {idx} phải là một đối tượng JSON (dict).")
                continue
            rid = raw_r.get("id")
            if not isinstance(rid, str) or not rid:
                errors.append(f"Robot thứ {idx} thiếu trường 'id' chuỗi không rỗng.")
                rid_label = f"#{idx}"
            else:
                rid_label = rid
                if rid in seen_robot_ids:
                    errors.append(f"Trùng mã định danh robot '{rid}'.")
                else:
                    seen_robot_ids.add(rid)
                    robot_ids.append(rid)

            # available: mặc định mọi slot [1..m]
            if "available" not in raw_r or raw_r["available"] is None:
                avail_set = frozenset(range(1, m + 1))
            else:
                raw_avail = raw_r["available"]
                if not isinstance(raw_avail, (list, tuple, set, frozenset)):
                    errors.append(
                        f"Trường 'available' của robot '{rid_label}' phải là danh sách slot."
                    )
                    avail_set = frozenset()
                else:
                    valid_slots: set[int] = set()
                    for slot_val in raw_avail:
                        if not _is_int(slot_val):
                            errors.append(
                                f"Slot trong 'available' của robot '{rid_label}' "
                                f"phải là số nguyên, nhận được {slot_val!r}."
                            )
                        elif m > 0 and not (1 <= slot_val <= m):
                            errors.append(
                                f"Slot {slot_val} trong 'available' của robot '{rid_label}' "
                                f"nằm ngoài phạm vi [1, {m}]."
                            )
                        else:
                            valid_slots.add(slot_val)
                    avail_set = frozenset(valid_slots)

            # B_max và b0: chỉ kiểm tra khi energy được bật
            raw_b_max = raw_r.get("B_max")
            raw_b0 = raw_r.get("b0")
            b_max: int | None = None
            b0: int | None = None

            if energy_enabled:
                b_max_ok = _is_int(raw_b_max) and raw_b_max >= 1
                if not b_max_ok:
                    errors.append(
                        f"Robot '{rid_label}' cần 'B_max' là số nguyên ≥ 1 khi bật pin, "
                        f"nhận được {raw_b_max!r}."
                    )
                else:
                    b_max = raw_b_max

                b0_ok = _is_int(raw_b0)
                if not b0_ok:
                    errors.append(
                        f"Robot '{rid_label}' cần 'b0' là số nguyên khi bật pin, "
                        f"nhận được {raw_b0!r}."
                    )
                else:
                    b0 = raw_b0

                if b_max_ok and b0_ok:
                    assert b_max is not None and b0 is not None
                    if b0 > b_max:
                        errors.append(
                            f"Pin ban đầu b0 ({b0}) của robot '{rid_label}' "
                            f"lớn hơn B_max ({b_max})."
                        )
                if b0_ok and mu_valid:
                    assert b0 is not None
                    if b0 < mu:
                        errors.append(
                            f"Pin ban đầu b0 ({b0}) của robot '{rid_label}' "
                            f"nhỏ hơn mức dự trữ mu ({mu})."
                        )
            else:
                if _is_int(raw_b_max):
                    b_max = raw_b_max
                if _is_int(raw_b0):
                    b0 = raw_b0

            if isinstance(rid, str) and rid:
                robots.append(Robot(id=rid, available=avail_set, B_max=b_max, b0=b0))

    # 8. Trạm sạc (stations) — gom mã định danh và kiểm tra tọa độ
    stations: list[Station] = []
    seen_station_ids: set[str] = set()
    for idx, raw_s in enumerate(raw_stations):
        if not isinstance(raw_s, Mapping):
            errors.append(f"Trạm sạc thứ {idx} phải là một đối tượng JSON (dict).")
            continue
        sid = raw_s.get("id")
        if not isinstance(sid, str) or not sid:
            errors.append(f"Trạm sạc thứ {idx} thiếu trường 'id' chuỗi không rỗng.")
            sid_label = f"#{idx}"
        else:
            sid_label = sid
            if sid == "depot":
                errors.append("Mã định danh trạm sạc không được là 'depot'.")
            elif sid in seen_station_ids:
                errors.append(f"Trùng mã định danh trạm sạc '{sid}'.")
            else:
                seen_station_ids.add(sid)

        if "cell" not in raw_s:
            errors.append(f"Trạm sạc '{sid_label}' thiếu trường 'cell'.")
            station_cell: Cell | None = None
        else:
            station_cell = _check_cell(
                raw_s["cell"], f"trạm sạc '{sid_label}'", grid_rows, height, width, terrain, errors
            )

        if station_cell is not None and depot_cell is not None and station_cell == depot_cell:
            errors.append(
                f"Trạm sạc '{sid_label}' tại {station_cell} không được đặt trùng ô depot."
            )

        raw_active = raw_s.get("active", True)
        if not isinstance(raw_active, bool):
            errors.append(
                f"Trường 'active' của trạm sạc '{sid_label}' phải là kiểu bool, "
                f"nhận được {raw_active!r}."
            )
            active = True
        else:
            active = raw_active

        if isinstance(sid, str) and sid and station_cell is not None:
            stations.append(Station(id=sid, cell=station_cell, active=active))

    # 9. Tasks — duyệt lượt 1 để thu thập id, duyệt lượt 2 để kiểm tra chi tiết
    raw_tasks = data.get("tasks")
    tasks: list[Task] = []
    seen_task_ids: set[str] = set()

    if not isinstance(raw_tasks, (list, tuple)):
        errors.append("Trường 'tasks' phải là một danh sách task.")
    else:
        for idx, raw_t in enumerate(raw_tasks):
            if not isinstance(raw_t, Mapping):
                errors.append(f"Task thứ {idx} phải là một đối tượng JSON (dict).")
                continue
            tid = raw_t.get("id")
            if not isinstance(tid, str) or not tid:
                errors.append(f"Task thứ {idx} thiếu trường 'id' chuỗi không rỗng.")
                continue
            if tid == "depot":
                errors.append("Mã định danh task không được là 'depot'.")
            elif tid in seen_task_ids:
                errors.append(f"Trùng mã định danh task '{tid}'.")
            else:
                seen_task_ids.add(tid)
                if tid in seen_station_ids:
                    errors.append(
                        f"Mã định danh task '{tid}' bị trùng với mã định danh trạm sạc '{tid}'."
                    )

        for idx, raw_t in enumerate(raw_tasks):
            if not isinstance(raw_t, Mapping):
                continue
            tid = raw_t.get("id")
            tid_label = tid if isinstance(tid, str) and tid else f"#{idx}"

            # pickup
            if "pickup" not in raw_t:
                errors.append(f"Task '{tid_label}' thiếu trường 'pickup'.")
                pickup_cell: Cell | None = None
            else:
                pickup_cell = _check_cell(
                    raw_t["pickup"],
                    f"pickup của task '{tid_label}'",
                    grid_rows,
                    height,
                    width,
                    terrain,
                    errors,
                )

            # eligible: mặc định tất cả robot
            if "eligible" not in raw_t or raw_t["eligible"] is None:
                eligible_list = list(robot_ids)
                if not eligible_list:
                    errors.append(f"Danh sách 'eligible' của task '{tid_label}' bị rỗng.")
                eligible_set = frozenset(eligible_list)
            else:
                raw_eligible = raw_t["eligible"]
                if not isinstance(raw_eligible, (list, tuple, set, frozenset)):
                    errors.append(
                        f"Trường 'eligible' của task '{tid_label}' phải là danh sách mã robot."
                    )
                    eligible_set = frozenset()
                elif len(raw_eligible) == 0:
                    errors.append(f"Danh sách 'eligible' của task '{tid_label}' không được rỗng.")
                    eligible_set = frozenset()
                else:
                    valid_elig: set[str] = set()
                    for rid in raw_eligible:
                        if not isinstance(rid, str) or rid not in seen_robot_ids:
                            errors.append(
                                f"Robot '{rid}' trong 'eligible' của task '{tid_label}' "
                                "không tồn tại."
                            )
                        else:
                            valid_elig.add(rid)
                    eligible_set = frozenset(valid_elig)

            # window: mặc định [1, m]
            if "window" not in raw_t or raw_t["window"] is None:
                window_pair: tuple[int, int] = (1, m)
            else:
                raw_window = raw_t["window"]
                if (
                    not isinstance(raw_window, (list, tuple))
                    or len(raw_window) != 2
                    or not (_is_int(raw_window[0]) and _is_int(raw_window[1]))
                ):
                    errors.append(
                        f"Cửa sổ 'window' của task '{tid_label}' phải gồm 2 số nguyên [e_t, l_t], "
                        f"nhận được {raw_window!r}."
                    )
                    window_pair = (1, m)
                else:
                    e_t, l_t = raw_window[0], raw_window[1]
                    if e_t < 1 or (m > 0 and l_t > m) or e_t > l_t:
                        errors.append(
                            f"Cửa sổ 'window' [{e_t}, {l_t}] của task '{tid_label}' không hợp lệ "
                            f"(yêu cầu 1 ≤ e_t ≤ l_t ≤ {m})."
                        )
                    window_pair = (e_t, l_t)

            # after: mặc định []
            if "after" not in raw_t or raw_t["after"] is None:
                after_tuple: tuple[str, ...] = ()
            else:
                raw_after = raw_t["after"]
                if not isinstance(raw_after, (list, tuple)):
                    errors.append(
                        f"Trường 'after' của task '{tid_label}' phải là danh sách mã task."
                    )
                    after_tuple = ()
                else:
                    valid_after: list[str] = []
                    for dep in raw_after:
                        if not isinstance(dep, str):
                            errors.append(
                                f"Phần tử trong 'after' của task '{tid_label}' phải là chuỗi, "
                                f"nhận được {dep!r}."
                            )
                        elif dep == tid:
                            errors.append(
                                f"Task '{tid_label}' không thể tự phụ thuộc vào chính nó "
                                "trong 'after'."
                            )
                        elif dep not in seen_task_ids:
                            errors.append(
                                f"Task '{dep}' trong 'after' của task '{tid_label}' không tồn tại."
                            )
                        else:
                            valid_after.append(dep)
                    after_tuple = tuple(valid_after)

            if isinstance(tid, str) and tid and pickup_cell is not None:
                tasks.append(
                    Task(
                        id=tid,
                        pickup=pickup_cell,
                        eligible=eligible_set,
                        window=window_pair,
                        after=after_tuple,
                    )
                )

    if errors:
        return None, errors

    assert grid_rows is not None and depot_cell is not None
    energy_cfg: EnergyConfig | None = None
    if has_energy:
        energy_cfg = EnergyConfig(
            enabled=energy_enabled,
            rho=rho,
            mu=mu,
            refill=refill,
            stations=tuple(stations),
        )

    instance = Instance(
        name=name,
        grid=tuple(grid_rows),
        terrain=terrain,
        cost=cost,
        depot=depot_cell,
        slots=tuple(slots_list),
        robots=tuple(robots),
        tasks=tuple(tasks),
        energy=energy_cfg,
    )
    return instance, []


def validate(data: dict[str, Any]) -> list[str]:
    """Kiểm tra tính hợp lệ của dict instance và trả về danh sách lỗi tiếng Việt (đặc tả §14.1)."""
    _, errors = _parse_and_validate(data)
    return errors


def from_dict(data: dict[str, Any]) -> Instance:
    """Chuyển dict JSON sang Instance sau khi điền mặc định và kiểm tra (đặc tả §14.1)."""
    instance, errors = _parse_and_validate(data)
    if errors or instance is None:
        raise InstanceError("\n".join(errors))
    return instance


def to_dict(instance: Instance) -> dict[str, Any]:
    """Chuyển đối tượng Instance sang dict chuẩn hóa với đầy đủ trường mặc định (đặc tả §14.1)."""
    robots_out: list[dict[str, Any]] = []
    for r in instance.robots:
        r_dict: dict[str, Any] = {
            "id": r.id,
            "available": sorted(r.available),
        }
        if r.B_max is not None:
            r_dict["B_max"] = r.B_max
        if r.b0 is not None:
            r_dict["b0"] = r.b0
        robots_out.append(r_dict)

    tasks_out: list[dict[str, Any]] = [
        {
            "id": t.id,
            "pickup": [t.pickup[0], t.pickup[1]],
            "eligible": sorted(t.eligible),
            "window": [t.window[0], t.window[1]],
            "after": list(t.after),
        }
        for t in instance.tasks
    ]

    result: dict[str, Any] = {
        "name": instance.name,
        "grid": list(instance.grid),
        "terrain": dict(instance.terrain),
        "cost": dict(instance.cost),
        "depot": [instance.depot[0], instance.depot[1]],
        "slots": list(instance.slots),
        "robots": robots_out,
        "tasks": tasks_out,
    }

    if instance.energy is not None:
        result["energy"] = {
            "enabled": instance.energy.enabled,
            "rho": instance.energy.rho,
            "mu": instance.energy.mu,
            "refill": instance.energy.refill,
            "stations": [
                {
                    "id": s.id,
                    "cell": [s.cell[0], s.cell[1]],
                    "active": s.active,
                }
                for s in instance.energy.stations
            ],
        }

    return result


def loads(text: str) -> Instance:
    """Đọc chuỗi JSON thành đối tượng Instance đã kiểm tra hợp lệ (đặc tả §14.1)."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise InstanceError(f"Chuỗi JSON không hợp lệ: {exc}") from exc
    return from_dict(data)


def load(path: str | Path) -> Instance:
    """Đọc file JSON UTF-8 thành đối tượng Instance đã kiểm tra hợp lệ (đặc tả §14.1)."""
    text = Path(path).read_text(encoding="utf-8")
    return loads(text)


def dumps(instance: Instance) -> str:
    """Xuất chuỗi JSON chuẩn hóa ổn định, dùng làm khóa cache (ARCHITECTURE §5.1)."""
    return json.dumps(to_dict(instance), ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def save(instance: Instance, path: str | Path) -> None:
    """Ghi đối tượng Instance ra file JSON UTF-8 định dạng dễ đọc (đặc tả §14.1)."""
    text = json.dumps(to_dict(instance), indent=2, ensure_ascii=False) + "\n"
    Path(path).write_text(text, encoding="utf-8")
