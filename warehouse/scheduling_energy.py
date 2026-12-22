"""Mô hình hóa bài toán xếp lịch Base + pin thành CSP — Module M5 (đặc tả §8.3–§8.6, §10, §14.3).

Mở rộng CSP Base (``warehouse/scheduling.py``) với tài nguyên pin mang qua slot và trạm sạc
tách khỏi depot:
- Biến task ``("X", task_id)`` với giá trị ``(robot_id, slot, Activity)`` gồm chế độ ``direct``,
  ``pre(t, k)``, ``post(t, k)``; lọc miền đơn theo U1 (Base), U2 (thời gian ``τ_a ≤ L_j``),
  và U3 (pin khả thi tại cận trên ``b̄_j(r)``).
- Biến sạc ``("Y", robot_id, slot)`` với giá trị ``None`` hoặc mã trạm ``k`` đang bật; lọc miền
  theo U4 (robot sẵn sàng và ``charge(k)`` khả thi tại ``b̄_j(r)``).
- Ràng buộc đôi C1 (1 task/robot/slot), C2 (thứ tự ``slot(u) < slot(t)``), C3 (slot sạc không
  làm task), C4 (mỗi trạm tối đa 1 robot mỗi slot cho X–X, X–Y, Y–Y; bỏ qua nếu ``drop_station``).
- Ràng buộc toàn cục C5 (``BATTERY_OK`` / ``ACTIVITY``, đặc tả §8.6, §10) kiểm tra pin theo
  chuỗi trên phép gán dở dang mà vẫn bảo toàn tính đầy đủ nhờ Tính chất 1 và Tính chất 3 (§8.2).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from warehouse.battery import (
    ActivityCost,
    activity_cost,
    charge_activities,
    is_feasible,
    one_slot_upper_bound,
    start_upper_bound,
    task_activities,
    transition,
)
from warehouse.models import (
    CSP,
    Activity,
    BinaryConstraint,
    EnergyConfig,
    GlobalCheck,
    Instance,
    LegTable,
    Robot,
    Var,
)
from warehouse.scheduling import build_base_csp

_VALID_TASK_MODES = frozenset({"direct", "pre", "post"})
_IDLE_ACTIVITY = Activity(kind="idle")
_XVal = tuple[str, int, Activity]


def _is_exact_int(value: object) -> bool:
    """Kiểm tra giá trị là số nguyên thuần (loại trừ kiểu bool)."""
    return isinstance(value, int) and not isinstance(value, bool)


def xvar(task_id: str) -> tuple[str, str]:
    """Trả về tên biến CSP của task ``task_id`` dạng ``("X", task_id)`` (ARCHITECTURE C14)."""
    return ("X", task_id)


def yvar(robot_id: str, slot: int) -> tuple[str, str, int]:
    """Trả về tên biến sạc CSP cho cặp ``(robot_id, slot)`` dạng ``("Y", r, j)`` (C14)."""
    return ("Y", robot_id, slot)


def _require_energy_enabled(instance: Instance) -> EnergyConfig:
    """Kiểm tra ``instance`` đã bật cấu hình pin hợp lệ trước khi dựng hoặc kiểm tra CSP (§8)."""
    if instance.energy is None or not instance.energy.enabled:
        raise ValueError(
            "The battery configuration of this instance is off (instance.energy must be set and "
            "enabled)."
        )
    energy = instance.energy
    if not _is_exact_int(energy.rho) or energy.rho < 1:
        raise ValueError(f"The charging rate rho must be an integer ≥ 1, got {energy.rho!r}.")
    if not _is_exact_int(energy.mu) or energy.mu < 0:
        raise ValueError(f"The battery reserve mu must be an integer ≥ 0, got {energy.mu!r}.")
    return energy


def _require_robot_battery(robot: Robot, mu: int) -> tuple[int, int]:
    """Kiểm tra và trích xuất ``(B_max, b0)`` hợp lệ của một robot (đặc tả §4, §14.1)."""
    if not _is_exact_int(robot.B_max) or robot.B_max is None or robot.B_max < 1:
        raise ValueError(
            f"Robot '{robot.id}' needs an integer B_max ≥ 1 when the battery is on, got "
            f"{robot.B_max!r}."
        )
    if not _is_exact_int(robot.b0) or robot.b0 is None:
        raise ValueError(
            f"Robot '{robot.id}' needs an integer b0 when the battery is on, got {robot.b0!r}."
        )
    if not (mu <= robot.b0 <= robot.B_max):
        raise ValueError(
            f"The initial battery b0={robot.b0} of robot '{robot.id}' does not satisfy "
            f"μ={mu} ≤ b0 ≤ B_max={robot.B_max}."
        )
    return robot.B_max, robot.b0


def _normalize_modes(modes: Sequence[str]) -> frozenset[str]:
    """Kiểm tra danh sách chế độ task hợp lệ và luôn bao gồm ``"direct"`` (ARCHITECTURE §5.12)."""
    if isinstance(modes, (str, bytes)):
        raise ValueError(
            "Parameter 'modes' must be a sequence of mode names (e.g. ('direct', 'pre', 'post')), "
            f"not the single string {modes!r}."
        )
    unknown = [m for m in modes if m not in _VALID_TASK_MODES]
    if unknown:
        valid = ", ".join(sorted(_VALID_TASK_MODES))
        raise ValueError(f"Invalid task mode: {unknown!r}. Supported: {valid}.")
    return frozenset(modes) | {"direct"}


def _build_task_domains_with_costs(
    instance: Instance,
    legs: LegTable,
    *,
    battery_filter: bool,
    modes: Sequence[str],
) -> tuple[dict[str, list[_XVal]], dict[Activity, ActivityCost]]:
    """Dựng miền biến task (U1–U2, thêm U3 nếu ``battery_filter=True``) và cache chi phí (§8.4)."""
    energy = _require_energy_enabled(instance)
    allowed_modes = _normalize_modes(modes)

    rho = energy.rho
    mu = energy.mu
    refill = energy.refill
    slot_starts = tuple(instance.slot_start(j) for j in range(1, instance.m + 1))

    robot_bounds: dict[str, tuple[int, int]] = {}
    if battery_filter:
        for robot in instance.robots:
            robot_bounds[robot.id] = _require_robot_battery(robot, mu)

    cost_cache: dict[Activity, ActivityCost] = {_IDLE_ACTIVITY: ActivityCost(tau=0, e1=None, e2=0)}
    result: dict[str, list[_XVal]] = {}

    for task in instance.tasks:
        candidates = [
            act for act in task_activities(instance, task.id) if act.kind in allowed_modes
        ]
        act_costs: list[tuple[Activity, ActivityCost]] = []
        for act in candidates:
            cost = activity_cost(act, legs)
            if cost is None:
                continue
            cost_cache[act] = cost
            act_costs.append((act, cost))

        e_t, l_t = task.window
        dom: list[_XVal] = []
        for robot in instance.robots:
            if robot.id not in task.eligible:
                continue
            b_max, b0 = robot_bounds[robot.id] if battery_filter else (0, 0)
            for slot in range(1, instance.m + 1):
                # U1: robot sẵn sàng ở slot và slot nằm trong cửa sổ [e_t, l_t].
                if slot not in robot.available or not (e_t <= slot <= l_t):
                    continue
                slot_len = instance.slots[slot - 1]
                b_bar = (
                    start_upper_bound(b0, b_max, rho, slot_starts[slot - 1], refill)
                    if battery_filter
                    else 0
                )
                for act, cost in act_costs:
                    # U2: thời gian di chuyển không vượt độ dài slot.
                    if cost.tau > slot_len:
                        continue
                    # U3: hoạt động phải khả thi ngay tại cận trên pin đầu slot b̄_j(r).
                    if battery_filter and not is_feasible(
                        act, cost, b_bar, slot_len, b_max, rho, mu
                    ):
                        continue
                    dom.append((robot.id, slot, act))
        result[task.id] = dom

    return result, cost_cache


def task_domains(
    instance: Instance,
    legs: LegTable,
    *,
    battery_filter: bool,
    modes: Sequence[str] = ("direct", "pre", "post"),
) -> dict[str, list[_XVal]]:
    """Trả về miền các biến task theo mã task sau lọc U1–U2 hoặc U1–U3 (đặc tả §8.4, §9).

    Dùng cho bước dựng CSP và cho chẩn đoán vô nghiệm bước 1–2 (ARCHITECTURE §5.12):
    - ``battery_filter=False``: chỉ áp dụng U1 (điều kiện/sẵn sàng/cửa sổ) và U2 (``τ_a ≤ L_j``).
    - ``battery_filter=True``: áp dụng thêm U3 (khả thi pin tại cận trên ``b̄_j(r)``).

    Giá trị trong mỗi miền có dạng ``(robot_id, slot, Activity)``, sắp theo thứ tự robot trong
    ``instance``, slot tăng dần, rồi thứ tự ``battery.task_activities`` lọc bởi ``modes``
    (luôn bao gồm ``"direct"``).
    """
    domains_by_task, _ = _build_task_domains_with_costs(
        instance,
        legs,
        battery_filter=battery_filter,
        modes=modes,
    )
    return domains_by_task


def _c1_different_robot_slot(val_a: _XVal, val_b: _XVal) -> bool:
    """Ràng buộc C1 (X–X): hai task không được gán vào cùng cặp ``(robot, slot)`` (đặc tả §8.5)."""
    return val_a[0] != val_b[0] or val_a[1] != val_b[1]


def _c2_strictly_earlier_slot(val_u: _XVal, val_t: _XVal) -> bool:
    """Ràng buộc C2 (X–X): task đứng trước ``u`` phải ở slot nhỏ hơn hẳn ``t`` (đặc tả §8.5)."""
    return val_u[1] < val_t[1]


def _make_c3(robot_id: str, slot: int) -> Callable[[str | None, _XVal], bool]:
    """Tạo C3 (Y–X): khi ``Y(r, j)`` chọn trạm thì không task nào gán vào ``(r, j)`` (§8.5)."""

    def _c3(y_val: str | None, x_val: _XVal) -> bool:
        return y_val is None or x_val[0] != robot_id or x_val[1] != slot

    return _c3


def _c4_xx_different_station(val_a: _XVal, val_b: _XVal) -> bool:
    """Ràng buộc C4 (X–X): hai robot khác nhau cùng slot không dùng chung một trạm (đặc tả §8.5)."""
    st_a = val_a[2].station
    if st_a is None or st_a != val_b[2].station:
        return True
    return val_a[1] != val_b[1] or val_a[0] == val_b[0]


def _make_c4_xy(robot_id: str, slot: int) -> Callable[[_XVal, str | None], bool]:
    """Tạo ràng buộc C4 (X–Y): task của robot khác cùng ``slot`` không dùng chung trạm (§8.5)."""

    def _c4_xy(x_val: _XVal, y_val: str | None) -> bool:
        if y_val is None:
            return True
        return x_val[1] != slot or x_val[0] == robot_id or x_val[2].station != y_val

    return _c4_xy


def _c4_yy_different_station(y_a: str | None, y_b: str | None) -> bool:
    """Ràng buộc C4 (Y–Y): hai robot khác nhau cùng slot không cùng chỉ sạc tại một trạm (§8.5)."""
    return y_a is None or y_b is None or y_a != y_b


def _activity_for_robot_slot(
    robot_id: str,
    slot: int,
    x_vars: tuple[tuple[str, str], ...],
    y_var: tuple[str, str, int],
    charge_act_by_station: Mapping[str, Activity],
    assignment: Mapping[Any, Any],
    domains: Mapping[Any, Sequence[Any]],
) -> Activity | None:
    """Hàm nội bộ phân loại hoạt động của ``(robot_id, slot)`` theo quy tắc ACTIVITY (§8.6, §10)."""
    # 1. Có task X_t đã gán vào đúng (robot_id, slot) -> hoạt động của task đó.
    for xv in x_vars:
        if xv in assignment:
            val = assignment[xv]
            if val[0] == robot_id and val[1] == slot:
                return val[2]

    # 2. Y_(robot_id, slot) đã gán một mã trạm k -> charge(k).
    if y_var in assignment:
        y_val = assignment[y_var]
        if y_val is not None:
            cached = charge_act_by_station.get(y_val)
            return cached if cached is not None else Activity(kind="charge", station=y_val)

        # 3. Y_(robot_id, slot) == None chỉ được coi là idle khi KHÔNG còn task chưa gán nào
        #    có thể rơi vào (robot_id, slot) trong miền hiện tại (quy tắc sửa lỗi v1, §8.6).
        for xv in x_vars:
            if xv in assignment:
                continue
            for val in domains.get(xv, ()):
                if val[0] == robot_id and val[1] == slot:
                    return None
        return _IDLE_ACTIVITY

    # 4. Còn lại -> UNKNOWN (None).
    return None


def activity_of(
    instance: Instance,
    robot_id: str,
    slot: int,
    assignment: Mapping[Any, Any],
    domains: Mapping[Any, Sequence[Any]],
) -> Activity | None:
    """Xác định hoạt động đã biết của ``(robot_id, slot)`` hoặc ``None`` (UNKNOWN) (§8.6, §10).

    Áp dụng đúng quy tắc ``ACTIVITY`` đã sửa lỗi của bản v1:
    1. Nếu có biến task ``X_t`` đã gán giá trị ``(robot_id, slot, a)`` -> trả về ``a``.
    2. Nếu ``Y_(robot_id, slot)`` đã gán mã trạm ``k`` -> trả về ``Activity("charge", station=k)``.
    3. Nếu ``Y_(robot_id, slot)`` đã gán ``None`` **và** không có biến ``X_t`` chưa gán nào còn
       giá trị ``(robot_id, slot, ·)`` trong ``domains`` -> trả về ``Activity("idle")``.
    4. Trong mọi trường hợp khác -> trả về ``None`` (``UNKNOWN``).

    Vì sao ``Y_(r, j) = None`` không được xem ngay là ``idle`` khi còn task chưa gán có thể rơi vào
    ``(r, j)`` (chú ý lỗi v1, đặc tả §8.6): task đó có thể được gán sau với chế độ ``pre`` hoặc
    ``post`` và rời slot với mức pin **cao hơn** pin đầu slot, nên ``idle`` không phải cận trên và
    xem sớm là ``idle`` sẽ cắt mất lời giải hợp lệ.
    """
    instance.robot(robot_id)
    if not (1 <= slot <= instance.m):
        raise ValueError(f"Slot {slot} is invalid; it must be in the range [1, {instance.m}].")

    all_x_vars = tuple(xvar(task.id) for task in instance.tasks)
    return _activity_for_robot_slot(
        robot_id,
        slot,
        all_x_vars,
        yvar(robot_id, slot),
        {},
        assignment,
        domains,
    )


def battery_ok(
    instance: Instance,
    legs: LegTable,
    robot_id: str,
    assignment: Mapping[Any, Any],
    domains: Mapping[Any, Sequence[Any]],
) -> bool:
    """Kiểm tra ràng buộc pin theo chuỗi C5 (``BATTERY_OK``) trên phép gán dở dang (§8.6, §10).

    Duyệt lần lượt ``j = 1..m`` từ ``b = b0(r)`` (nếu bật ``refill``, đặt lại ``b = B_max(r)`` đầu
    mỗi slot):
    - Nếu ``activity_of(...)`` trả về ``None`` (``UNKNOWN``): thay mức pin cuối slot bằng cận trên
      lạc quan ``one_slot_upper_bound(b, L_j, B_max, rho) = min(B_max, b + ρ·L_j)``.
    - Ngược lại, áp dụng hàm chuyển pin ``F_a(b)``; nếu hoạt động không khả thi (không đủ thời gian,
      thiếu pin hoặc chặng đứt) thì trả về ``False``, ngược lại cập nhật ``b = F_a(b)``.

    Tính đầy đủ (completeness, đặc tả §8.2 & §8.6): theo Tính chất 3, mọi hoạt động khả thi trong
    slot ``j`` đều có ``F_a(b) ≤ min(B_max, b + ρ·L_j)``; kết hợp Tính chất 1 (``F_a`` đơn điệu
    không giảm và khả thi tại ``b`` kéo theo khả thi tại mọi ``b̃ ≥ b``), nếu chuỗi bị vi phạm ngay
    cả khi các slot chưa biết dùng cận trên lạc quan thì mọi phép hoàn tất đều chắc chắn vô nghiệm.
    Do đó việc cắt nhánh không bao giờ loại bỏ lời giải hợp lệ nào, còn trên phép gán đầy đủ mọi
    slot đều đã biết nên phép kiểm tra là chính xác tuyệt đối.
    """
    energy = _require_energy_enabled(instance)
    robot = instance.robot(robot_id)
    b_max, b0 = _require_robot_battery(robot, energy.mu)

    rho = energy.rho
    mu = energy.mu
    refill = energy.refill

    b = b0
    for slot in range(1, instance.m + 1):
        if refill:
            b = b_max
        slot_len = instance.slots[slot - 1]
        act = activity_of(instance, robot_id, slot, assignment, domains)
        if act is None:
            b = one_slot_upper_bound(b, slot_len, b_max, rho)
            continue
        cost = activity_cost(act, legs)
        if cost is None:
            return False
        tr = transition(act, cost, b, slot_len, b_max, rho, mu)
        if not tr.feasible or tr.b_end is None:
            return False
        b = tr.b_end
    return True


def _make_battery_check(
    *,
    robot: Robot,
    b_max: int,
    b0: int,
    slots: tuple[int, ...],
    rho: int,
    mu: int,
    refill: bool,
    robot_x_vars: tuple[tuple[str, str], ...],
    y_vars: tuple[tuple[str, str, int], ...],
    scope: frozenset[Var],
    charge_act_by_station: Mapping[str, Activity],
    cost_cache: Mapping[Activity, ActivityCost],
    partial_check: bool,
) -> Callable[[dict[Any, Any], dict[Any, Any]], bool]:
    """Tạo hàm kiểm tra toàn cục C5 cho một robot với ``ActivityCost`` đã tính sẵn (§8.6, §10)."""
    robot_id = robot.id
    m = len(slots)

    def _check(assignment: dict[Any, Any], domains: dict[Any, Any]) -> bool:
        if not partial_check and not scope.issubset(assignment):
            return True
        b = b0
        for idx in range(m):
            if refill:
                b = b_max
            slot = idx + 1
            slot_len = slots[idx]
            act = _activity_for_robot_slot(
                robot_id,
                slot,
                robot_x_vars,
                y_vars[idx],
                charge_act_by_station,
                assignment,
                domains,
            )
            if act is None:
                b = one_slot_upper_bound(b, slot_len, b_max, rho)
                continue
            cost = cost_cache.get(act)
            if cost is None:
                return False
            tr = transition(act, cost, b, slot_len, b_max, rho, mu)
            if not tr.feasible or tr.b_end is None:
                return False
            b = tr.b_end
        return True

    return _check


def build_energy_csp(
    instance: Instance,
    legs: LegTable,
    drop_battery: bool = False,
    drop_station: bool = False,
    *,
    modes: Sequence[str] = ("direct", "pre", "post"),
    partial_check: bool = True,
) -> CSP:
    """Dựng bài toán CSP Base + pin từ bảng chặng M1 (đặc tả §8.3–§8.6, §14.3; ARCHITECTURE §5.12).

    - Yêu cầu ``instance.energy`` được bật (ném ``ValueError`` nếu không).
    - Nếu ``drop_battery=True``: trả về trực tiếp ``build_base_csp(instance, legs)`` (C2).
    - Biến: toàn bộ ``("X", t)`` theo thứ tự task trong ``instance``, tiếp theo là toàn bộ
      ``("Y", r, j)`` theo thứ tự robot và slot tăng dần.
    - Lọc miền đơn: U1–U3 cho ``X`` (chế độ lọc theo ``modes``, luôn bao gồm ``"direct"``) và U4
      cho ``Y`` (``[None]`` kèm các trạm ``k`` đang bật khả thi tại ``b̄_j(r)``).
    - Ràng buộc đôi: C1, C2, C3 và (trừ khi ``drop_station=True``) C4 trên X–X, X–Y, Y–Y; chỉ
      thêm giữa những cặp biến có miền thực sự có thể xung đột.
    - Ràng buộc toàn cục: mỗi robot một kiểm tra ``BATTERY_OK`` trên phạm vi gồm mọi ``Y(r, j)``
      và mọi ``X_t`` có giá trị thuộc robot ``r``; dùng ``ActivityCost`` tính sẵn một lần khi dựng.
      Khi ``partial_check=False``, kiểm tra chỉ kích hoạt khi toàn bộ phạm vi đã được gán.
    """
    energy = _require_energy_enabled(instance)
    if drop_battery:
        return build_base_csp(instance, legs)

    rho = energy.rho
    mu = energy.mu
    refill = energy.refill
    m = instance.m
    slot_starts = tuple(instance.slot_start(j) for j in range(1, m + 1))

    robot_bounds: dict[str, tuple[int, int]] = {
        robot.id: _require_robot_battery(robot, mu) for robot in instance.robots
    }

    x_doms_by_task, cost_cache = _build_task_domains_with_costs(
        instance,
        legs,
        battery_filter=True,
        modes=modes,
    )

    # Dựng biến và miền X, sau đó tới biến và miền Y (U4).
    variables: list[Var] = [xvar(task.id) for task in instance.tasks]
    domains: dict[Var, list[Any]] = {
        xvar(task.id): list(x_doms_by_task[task.id]) for task in instance.tasks
    }

    charge_acts = charge_activities(instance)
    charge_pairs: list[tuple[str, Activity, ActivityCost]] = []
    charge_act_by_station: dict[str, Activity] = {}
    for act in charge_acts:
        assert act.station is not None
        cost = activity_cost(act, legs)
        if cost is None:
            continue
        cost_cache[act] = cost
        charge_act_by_station[act.station] = act
        charge_pairs.append((act.station, act, cost))

    y_stations: dict[tuple[str, int], set[str]] = {}
    for robot in instance.robots:
        b_max, b0 = robot_bounds[robot.id]
        for slot in range(1, m + 1):
            yv = yvar(robot.id, slot)
            variables.append(yv)
            dom_y: list[str | None] = [None]
            st_set: set[str] = set()
            if slot in robot.available:
                slot_len = instance.slots[slot - 1]
                b_bar = start_upper_bound(b0, b_max, rho, slot_starts[slot - 1], refill)
                for st_id, act, cost in charge_pairs:
                    if cost.tau <= slot_len and is_feasible(
                        act, cost, b_bar, slot_len, b_max, rho, mu
                    ):
                        dom_y.append(st_id)
                        st_set.add(st_id)
            domains[yv] = dom_y
            y_stations[(robot.id, slot)] = st_set

    # Tiền xử lý tập (robot, slot), tập slot và mức dùng trạm để chỉ thêm ràng buộc khi có xung đột.
    task_ids = [task.id for task in instance.tasks]
    task_robot_slots: dict[str, set[tuple[str, int]]] = {}
    task_slots: dict[str, set[int]] = {}
    task_station_use: dict[str, dict[tuple[int, str], set[str]]] = {}
    task_robots: dict[str, set[str]] = {}

    for tid in task_ids:
        rslots: set[tuple[str, int]] = set()
        tslots: set[int] = set()
        trobots: set[str] = set()
        st_use: dict[tuple[int, str], set[str]] = {}
        for r_id, slot, act in x_doms_by_task[tid]:
            rslots.add((r_id, slot))
            tslots.add(slot)
            trobots.add(r_id)
            if act.station is not None:
                st_use.setdefault((slot, act.station), set()).add(r_id)
        task_robot_slots[tid] = rslots
        task_slots[tid] = tslots
        task_robots[tid] = trobots
        task_station_use[tid] = st_use

    binary_constraints: list[BinaryConstraint] = []

    # C1 (X–X): hai task không cùng cặp (robot, slot).
    for i, tid_i in enumerate(task_ids):
        rs_i = task_robot_slots[tid_i]
        if not rs_i:
            continue
        xv_i = xvar(tid_i)
        for tid_k in task_ids[i + 1 :]:
            if not rs_i.isdisjoint(task_robot_slots[tid_k]):
                binary_constraints.append((xv_i, xvar(tid_k), _c1_different_robot_slot))

    # C2 (X–X): thứ tự slot(u) < slot(t) cho mọi u thuộc t.after.
    for task in instance.tasks:
        slots_t = task_slots[task.id]
        if not slots_t:
            continue
        min_t = min(slots_t)
        xv_t = xvar(task.id)
        for pred_id in dict.fromkeys(task.after):
            slots_u = task_slots[pred_id]
            if slots_u and max(slots_u) >= min_t:
                binary_constraints.append((xvar(pred_id), xv_t, _c2_strictly_earlier_slot))

    # C3 (Y–X): nếu Y(r, j) là một trạm sạc thì không task nào gán vào (r, j).
    for robot in instance.robots:
        for slot in range(1, m + 1):
            if not y_stations[(robot.id, slot)]:
                continue
            yv = yvar(robot.id, slot)
            c3_fn = _make_c3(robot.id, slot)
            key = (robot.id, slot)
            for tid in task_ids:
                if key in task_robot_slots[tid]:
                    binary_constraints.append((yv, xvar(tid), c3_fn))

    # C4: hai robot khác nhau trong cùng slot không dùng chung một trạm (X–X, X–Y, Y–Y).
    if not drop_station:
        # C4 (X–X)
        for i, tid_i in enumerate(task_ids):
            use_i = task_station_use[tid_i]
            if not use_i:
                continue
            xv_i = xvar(tid_i)
            for tid_k in task_ids[i + 1 :]:
                use_k = task_station_use[tid_k]
                if not use_k:
                    continue
                if any(
                    len(robots_i | use_k[key]) >= 2
                    for key, robots_i in use_i.items()
                    if key in use_k
                ):
                    binary_constraints.append((xv_i, xvar(tid_k), _c4_xx_different_station))

        # C4 (X–Y)
        for tid in task_ids:
            use_t = task_station_use[tid]
            if not use_t:
                continue
            xv_t = xvar(tid)
            for robot in instance.robots:
                for slot in range(1, m + 1):
                    st_set = y_stations[(robot.id, slot)]
                    if not st_set:
                        continue
                    if any(
                        any(rx != robot.id for rx in use_t.get((slot, st), ())) for st in st_set
                    ):
                        binary_constraints.append(
                            (xv_t, yvar(robot.id, slot), _make_c4_xy(robot.id, slot))
                        )

        # C4 (Y–Y)
        robot_ids = [robot.id for robot in instance.robots]
        for slot in range(1, m + 1):
            for i, r_a in enumerate(robot_ids):
                st_a = y_stations[(r_a, slot)]
                if not st_a:
                    continue
                yv_a = yvar(r_a, slot)
                for r_b in robot_ids[i + 1 :]:
                    if not st_a.isdisjoint(y_stations[(r_b, slot)]):
                        binary_constraints.append((yv_a, yvar(r_b, slot), _c4_yy_different_station))

    # C5: mỗi robot một ràng buộc toàn cục BATTERY_OK trên toàn bộ biến liên quan robot đó.
    global_checks: list[GlobalCheck] = []
    for robot in instance.robots:
        b_max, b0 = robot_bounds[robot.id]
        y_vars = tuple(yvar(robot.id, slot) for slot in range(1, m + 1))
        robot_x_vars = tuple(xvar(tid) for tid in task_ids if robot.id in task_robots[tid])
        scope: frozenset[Var] = frozenset(y_vars) | frozenset(robot_x_vars)
        check_fn = _make_battery_check(
            robot=robot,
            b_max=b_max,
            b0=b0,
            slots=instance.slots,
            rho=rho,
            mu=mu,
            refill=refill,
            robot_x_vars=robot_x_vars,
            y_vars=y_vars,
            scope=scope,
            charge_act_by_station=charge_act_by_station,
            cost_cache=cost_cache,
            partial_check=partial_check,
        )
        global_checks.append((scope, check_fn))

    return CSP(
        variables=variables,
        domains=domains,
        binary_constraints=binary_constraints,
        global_checks=global_checks,
    )
