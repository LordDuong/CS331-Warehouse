"""Bộ duyệt vét cạn và kiểm chứng lịch độc lập cho Base + pin (đặc tả §8.1–§8.2, ARCHITECTURE §7).

Oracle độc lập: chỉ import thư viện chuẩn Python và ``warehouse.models``; tuyệt đối KHÔNG import
``warehouse.battery``, ``warehouse.scheduling_energy`` hay ``warehouse.planner`` (được kiểm tra
bằng AST trong ``tests/test_architecture.py``). Toàn bộ công thức chi phí hoạt động và hàm chuyển
pin được cài đặt lại trực tiếp từ đặc tả §8.1–§8.2 để đối chiếu chéo với mô-đun M5.
"""

from __future__ import annotations

from collections import defaultdict

from warehouse.models import Instance, LegTable, Robot

ActivityTuple = tuple[str, str | None, str | None]  # (kind, task_id, station_id)
Schedule = dict[tuple[str, int], ActivityTuple]
_RobotSeq = tuple[tuple[ActivityTuple, ...], frozenset[str], dict[str, int]]


def _leg_cost(legs: LegTable, u: str, v: str) -> tuple[int, int] | None:
    """Tra cứu ``(T(u, v), E(u, v))`` từ bảng chặng; ``None`` nếu chặng không tới được (§6)."""
    leg = legs.get((u, v))
    if leg is None or leg.time is None or leg.energy is None:
        return None
    return leg.time, leg.energy


def _local_activity_cost(
    kind: str,
    task_id: str | None,
    station_id: str | None,
    legs: LegTable,
) -> tuple[int, int | None, int] | None:
    """Tính trực tiếp ``(τ_a, E₁, E₂)`` theo bảng đặc tả §8.1; ``None`` nếu có chặng đứt."""
    if kind == "idle":
        return 0, None, 0

    if kind == "direct":
        assert task_id is not None
        leg_out = _leg_cost(legs, "depot", task_id)
        leg_back = _leg_cost(legs, task_id, "depot")
        if leg_out is None or leg_back is None:
            return None
        return leg_out[0] + leg_back[0], None, leg_out[1] + leg_back[1]

    if kind == "pre":
        assert task_id is not None and station_id is not None
        leg1 = _leg_cost(legs, "depot", station_id)
        leg2 = _leg_cost(legs, station_id, task_id)
        leg3 = _leg_cost(legs, task_id, "depot")
        if leg1 is None or leg2 is None or leg3 is None:
            return None
        return (
            leg1[0] + leg2[0] + leg3[0],
            leg1[1],
            leg2[1] + leg3[1],
        )

    if kind == "post":
        assert task_id is not None and station_id is not None
        leg1 = _leg_cost(legs, "depot", task_id)
        leg2 = _leg_cost(legs, task_id, station_id)
        leg3 = _leg_cost(legs, station_id, "depot")
        if leg1 is None or leg2 is None or leg3 is None:
            return None
        return (
            leg1[0] + leg2[0] + leg3[0],
            leg1[1] + leg2[1],
            leg3[1],
        )

    if kind == "charge":
        assert station_id is not None
        leg1 = _leg_cost(legs, "depot", station_id)
        leg2 = _leg_cost(legs, station_id, "depot")
        if leg1 is None or leg2 is None:
            return None
        return leg1[0] + leg2[0], leg1[1], leg2[1]

    return None


def _local_transition(
    kind: str,
    tau: int,
    e1: int | None,
    e2: int,
    b: int,
    slot_len: int,
    b_max: int,
    rho: int,
    mu: int,
) -> tuple[bool, int | None, str | None]:
    """Áp dụng trực tiếp công thức hàm chuyển pin ``F_a(b)`` của đặc tả §8.2.

    Trả về ``(feasible, b_end, reason)`` với ``reason`` mô tả lý do không khả thi nếu có.
    """
    if tau > slot_len:
        return False, None, f"thời gian di chuyển τ={tau} vượt độ dài slot L={slot_len}"

    if kind == "idle":
        return True, b, None

    if kind == "direct":
        b_end = b - e2
        if b_end < mu:
            return False, None, f"pin về depot {b_end} < μ={mu} (b={b}, E={e2})"
        return True, b_end, None

    assert e1 is not None
    b1 = b - e1
    if b1 < mu:
        return False, None, f"pin tới trạm b1={b1} < μ={mu} (b={b}, E1={e1})"

    need_full = 0 if b1 >= b_max else (b_max - b1 + rho - 1) // rho
    delta = min(need_full, slot_len - tau)
    b2 = min(b_max, b1 + rho * delta)
    b_end = b2 - e2
    if b_end < mu:
        return False, None, f"pin về depot b'={b_end} < μ={mu} (b2={b2}, E2={e2})"
    return True, b_end, None


def _enumerate_robot_sequences(
    instance: Instance,
    robot: Robot,
    active_station_ids: tuple[str, ...],
    cost_map: dict[ActivityTuple, tuple[int, int | None, int]],
) -> list[_RobotSeq]:
    """Liệt kê toàn bộ chuỗi hoạt động khả thi về pin của một robot qua slot 1..m (§8.1–§8.2)."""
    assert instance.energy is not None
    assert robot.B_max is not None and robot.b0 is not None
    b_max = robot.B_max
    b0 = robot.b0
    rho = instance.energy.rho
    mu = instance.energy.mu
    refill = instance.energy.refill
    m = instance.m

    # Tiền xử lý các hoạt động ứng viên theo từng slot (tôn trọng available, eligible, window).
    slot_candidates: list[list[ActivityTuple]] = []
    for slot in range(1, m + 1):
        if slot not in robot.available:
            slot_candidates.append([("idle", None, None)])
            continue
        cands: list[ActivityTuple] = [("idle", None, None)]
        for sid in active_station_ids:
            act_charge: ActivityTuple = ("charge", None, sid)
            if act_charge in cost_map:
                cands.append(act_charge)
        for task in instance.tasks:
            if robot.id not in task.eligible:
                continue
            if not (task.window[0] <= slot <= task.window[1]):
                continue
            act_direct: ActivityTuple = ("direct", task.id, None)
            if act_direct in cost_map:
                cands.append(act_direct)
            for sid in active_station_ids:
                act_pre: ActivityTuple = ("pre", task.id, sid)
                if act_pre in cost_map:
                    cands.append(act_pre)
                act_post: ActivityTuple = ("post", task.id, sid)
                if act_post in cost_map:
                    cands.append(act_post)
        slot_candidates.append(cands)

    sequences: list[_RobotSeq] = []
    chosen: list[ActivityTuple] = []
    used_tasks: dict[str, int] = {}

    def _dfs(slot_idx: int, battery: int) -> None:
        if slot_idx == m:
            sequences.append((tuple(chosen), frozenset(used_tasks), dict(used_tasks)))
            return
        cur_b = b_max if refill else battery
        slot = slot_idx + 1
        slot_len = instance.slots[slot_idx]
        for act in slot_candidates[slot_idx]:
            task_id = act[1]
            if task_id is not None and task_id in used_tasks:
                continue
            tau, e1, e2 = cost_map[act]
            ok, b_next, _reason = _local_transition(
                act[0], tau, e1, e2, cur_b, slot_len, b_max, rho, mu
            )
            if not ok or b_next is None:
                continue
            chosen.append(act)
            if task_id is not None:
                used_tasks[task_id] = slot
            _dfs(slot_idx + 1, b_next)
            if task_id is not None:
                del used_tasks[task_id]
            chosen.pop()

    _dfs(0, b0)
    return sequences


def _precedence_ok(instance: Instance, task_slot: dict[str, int]) -> bool:
    """Kiểm tra mọi quan hệ thứ tự ``u ∈ t.after`` đều thỏa ``slot(u) < slot(t)`` (§8.5)."""
    for task in instance.tasks:
        t_slot = task_slot[task.id]
        for pred_id in task.after:
            if task_slot[pred_id] >= t_slot:
                return False
    return True


def brute_force(
    instance: Instance,
    legs: LegTable,
    *,
    drop_station: bool = False,
) -> tuple[str, Schedule | None]:
    """Duyệt vét cạn toàn bộ tổ hợp lịch hợp lệ cho instance cỡ nhỏ (đặc tả §8, MS08 §4.3).

    Chỉ chấp nhận instance nhỏ (≤ 2 robot, ≤ 3 slot, ≤ 3 task, ≤ 2 trạm đang bật) với cấu hình
    pin đang bật. Trả về ``("solved", schedule)`` cho tổ hợp hợp lệ đầu tiên với
    ``schedule[(robot_id, slot)] = (kind, task_id, station_id)``, hoặc ``("infeasible", None)``.
    """
    assert instance.energy is not None and instance.energy.enabled, (
        "brute_force yêu cầu instance đã bật cấu hình pin (energy.enabled=True)."
    )
    active_stations = instance.active_stations()
    assert len(instance.robots) <= 2, (
        f"brute_force chỉ hỗ trợ ≤ 2 robot, nhận {len(instance.robots)}."
    )
    assert instance.m <= 3, f"brute_force chỉ hỗ trợ ≤ 3 slot, nhận {instance.m}."
    assert len(instance.tasks) <= 3, f"brute_force chỉ hỗ trợ ≤ 3 task, nhận {len(instance.tasks)}."
    assert len(active_stations) <= 2, (
        f"brute_force chỉ hỗ trợ ≤ 2 trạm đang bật, nhận {len(active_stations)}."
    )
    for robot in instance.robots:
        assert robot.B_max is not None and robot.b0 is not None, (
            f"Robot '{robot.id}' thiếu B_max hoặc b0."
        )

    active_station_ids = tuple(s.id for s in active_stations)

    # Tính một lần (τ, E1, E2) cho mọi hoạt động có thể xuất hiện bằng công thức cục bộ.
    cost_map: dict[ActivityTuple, tuple[int, int | None, int]] = {}
    all_acts: list[ActivityTuple] = [("idle", None, None)]
    for sid in active_station_ids:
        all_acts.append(("charge", None, sid))
    for task in instance.tasks:
        all_acts.append(("direct", task.id, None))
        for sid in active_station_ids:
            all_acts.append(("pre", task.id, sid))
            all_acts.append(("post", task.id, sid))

    for act in all_acts:
        computed = _local_activity_cost(act[0], act[1], act[2], legs)
        if computed is not None:
            cost_map[act] = computed

    all_task_ids = frozenset(task.id for task in instance.tasks)
    n_robots = len(instance.robots)

    if n_robots == 0:
        if not all_task_ids:
            return "solved", {}
        return "infeasible", None

    robot_seqs = [
        _enumerate_robot_sequences(instance, robot, active_station_ids, cost_map)
        for robot in instance.robots
    ]

    if n_robots == 1:
        r0 = instance.robots[0]
        for acts0, tasks0, slots0 in robot_seqs[0]:
            if tasks0 != all_task_ids:
                continue
            if not _precedence_ok(instance, slots0):
                continue
            schedule: Schedule = {(r0.id, slot_idx + 1): act for slot_idx, act in enumerate(acts0)}
            return "solved", schedule
        return "infeasible", None

    # n_robots == 2: lập chỉ mục chuỗi của robot 2 theo tập task mà nó hoàn thành.
    r0, r1 = instance.robots[0], instance.robots[1]
    r1_by_tasks: dict[frozenset[str], list[_RobotSeq]] = defaultdict(list)
    for seq1 in robot_seqs[1]:
        r1_by_tasks[seq1[1]].append(seq1)

    m = instance.m
    for acts0, tasks0, slots0 in robot_seqs[0]:
        needed_tasks = all_task_ids - tasks0
        candidates1 = r1_by_tasks.get(needed_tasks)
        if not candidates1:
            continue
        for acts1, _tasks1, slots1 in candidates1:
            if not drop_station:
                clash = False
                for idx in range(m):
                    st0 = acts0[idx][2]
                    st1 = acts1[idx][2]
                    if st0 is not None and st0 == st1:
                        clash = True
                        break
                if clash:
                    continue
            combined_slots = {**slots0, **slots1}
            if not _precedence_ok(instance, combined_slots):
                continue
            schedule = {}
            for idx in range(m):
                schedule[(r0.id, idx + 1)] = acts0[idx]
                schedule[(r1.id, idx + 1)] = acts1[idx]
            return "solved", schedule

    return "infeasible", None


def check_schedule(
    instance: Instance,
    legs: LegTable,
    schedule: Schedule,
    *,
    drop_station: bool = False,
) -> list[str]:
    """Kiểm tra độc lập tính hợp lệ của một lịch ``schedule[(r, j)] = (kind, task, station)``.

    Dùng đúng công thức cục bộ của đặc tả §8.1–§8.2 (không import ``battery`` hay
    ``scheduling_energy``). Trả về danh sách rỗng ``[]`` nếu lịch thỏa mọi ràng buộc, ngược lại
    liệt kê toàn bộ vi phạm tìm thấy bằng tiếng Việt.
    """
    errors: list[str] = []
    if instance.energy is None or not instance.energy.enabled:
        return ["Instance chưa bật cấu hình pin (energy.enabled=True)."]

    energy = instance.energy
    rho = energy.rho
    mu = energy.mu
    refill = energy.refill
    m = instance.m
    active_station_ids = {s.id for s in instance.active_stations()}
    task_by_id = {task.id: task for task in instance.tasks}
    robot_by_id = {robot.id: robot for robot in instance.robots}

    expected_keys = {(robot.id, slot) for robot in instance.robots for slot in range(1, m + 1)}
    actual_keys = set(schedule.keys())
    missing_keys = sorted(expected_keys - actual_keys)
    extra_keys = sorted(actual_keys - expected_keys)
    if missing_keys:
        errors.append(f"Lịch thiếu các cặp (robot, slot): {missing_keys}.")
    if extra_keys:
        errors.append(f"Lịch chứa các cặp (robot, slot) không hợp lệ: {extra_keys}.")

    task_occurrences: dict[str, list[tuple[str, int]]] = {task.id: [] for task in instance.tasks}
    station_usage_by_slot: dict[int, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))

    # Kiểm tra cấu trúc từng ô (robot, slot), tính sẵn sàng, điều kiện task, cửa sổ và dùng trạm.
    for robot in instance.robots:
        for slot in range(1, m + 1):
            key = (robot.id, slot)
            if key not in schedule:
                continue
            entry = schedule[key]
            if not isinstance(entry, tuple) or len(entry) != 3:
                errors.append(f"Mục {key} phải là bộ 3 (kind, task, station), nhận {entry!r}.")
                continue
            kind, task_id, station_id = entry

            if kind == "idle":
                if task_id is not None or station_id is not None:
                    errors.append(f"{key}: hoạt động 'idle' không được có task hoặc station.")
                continue

            if slot not in robot.available:
                errors.append(
                    f"{key}: robot '{robot.id}' không sẵn sàng ở slot {slot} nhưng làm '{kind}'."
                )

            if kind == "charge":
                if task_id is not None:
                    errors.append(f"{key}: hoạt động 'charge' không được có task ({task_id!r}).")
                if station_id not in active_station_ids:
                    errors.append(
                        f"{key}: trạm sạc '{station_id}' không hoạt động hoặc không tồn tại."
                    )
                else:
                    assert station_id is not None
                    station_usage_by_slot[slot][station_id].append(robot.id)
                continue

            if kind in ("direct", "pre", "post"):
                if task_id not in task_by_id:
                    errors.append(f"{key}: task '{task_id}' không tồn tại.")
                else:
                    assert task_id is not None
                    task = task_by_id[task_id]
                    task_occurrences[task_id].append(key)
                    if robot.id not in task.eligible:
                        errors.append(
                            f"{key}: robot '{robot.id}' không đủ điều kiện làm task '{task_id}'."
                        )
                    if not (task.window[0] <= slot <= task.window[1]):
                        errors.append(
                            f"{key}: slot {slot} nằm ngoài cửa sổ {task.window} "
                            f"của task '{task_id}'."
                        )

                if kind == "direct":
                    if station_id is not None:
                        errors.append(
                            f"{key}: chế độ 'direct' không được ghé trạm ({station_id!r})."
                        )
                else:
                    if station_id not in active_station_ids:
                        errors.append(
                            f"{key}: chế độ '{kind}' dùng trạm '{station_id}' "
                            "không hoạt động hoặc không tồn tại."
                        )
                    else:
                        assert station_id is not None
                        station_usage_by_slot[slot][station_id].append(robot.id)
                continue

            errors.append(f"{key}: loại hoạt động không hợp lệ '{kind}'.")

    # Kiểm tra mỗi task xuất hiện đúng một lần.
    task_slot: dict[str, int] = {}
    for task_id, occs in task_occurrences.items():
        if len(occs) == 0:
            errors.append(f"Task '{task_id}' chưa được gán trong lịch.")
        elif len(occs) > 1:
            errors.append(f"Task '{task_id}' bị gán trùng nhiều lần tại {occs}.")
        else:
            task_slot[task_id] = occs[0][1]

    # Kiểm tra thứ tự ưu tiên C2.
    for task in instance.tasks:
        if task.id not in task_slot:
            continue
        for pred_id in task.after:
            if pred_id in task_slot and task_slot[pred_id] >= task_slot[task.id]:
                errors.append(
                    f"Vi phạm thứ tự C2: task '{pred_id}' (slot {task_slot[pred_id]}) "
                    f"phải trước task '{task.id}' (slot {task_slot[task.id]})."
                )

    # Kiểm tra độc quyền trạm sạc C4 (trừ khi drop_station=True).
    if not drop_station:
        for slot, by_station in sorted(station_usage_by_slot.items()):
            for station_id, robots_using in sorted(by_station.items()):
                if len(robots_using) > 1:
                    errors.append(
                        f"Vi phạm C4 ở slot {slot}: trạm '{station_id}' "
                        f"bị dùng chung bởi {robots_using}."
                    )

    # Kiểm tra chuỗi pin C5 và thời gian slot U2 cho từng robot bằng công thức cục bộ.
    for robot_id, robot in robot_by_id.items():
        if robot.B_max is None or robot.b0 is None:
            errors.append(f"Robot '{robot_id}' thiếu B_max hoặc b0.")
            continue
        b_max = robot.B_max
        b = robot.b0
        for slot in range(1, m + 1):
            key = (robot_id, slot)
            if key not in schedule:
                break
            entry = schedule[key]
            if not isinstance(entry, tuple) or len(entry) != 3:
                break
            kind, task_id, station_id = entry
            if kind not in ("idle", "charge", "direct", "pre", "post"):
                break
            if kind in ("direct", "pre", "post") and task_id not in task_by_id:
                break
            if kind in ("charge", "pre", "post") and station_id not in active_station_ids:
                break

            if refill:
                b = b_max
            computed = _local_activity_cost(kind, task_id, station_id, legs)
            if computed is None:
                errors.append(f"{key}: hoạt động {entry} chứa chặng không tới được.")
                break
            tau, e1, e2 = computed
            ok, b_next, reason = _local_transition(
                kind, tau, e1, e2, b, instance.slots[slot - 1], b_max, rho, mu
            )
            if not ok or b_next is None:
                errors.append(f"{key}: vi phạm pin/thời gian ở hoạt động {entry} ({reason}).")
                break
            b = b_next

    return errors
