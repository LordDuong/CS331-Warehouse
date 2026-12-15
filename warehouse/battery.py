"""Mô hình pin thuần một slot: chi phí hoạt động, hàm chuyển pin F_a và cận trên — M5 helper.

Thực hiện chính xác các công thức ở đặc tả §8.1–§8.2, §8.4 và ARCHITECTURE §5.10:
- 5 loại hoạt động trong một slot: ``direct``, ``pre``, ``post``, ``charge``, ``idle``.
- Hàm chuyển pin ``F_a(b)`` với sạc tối đa (số phút nguyên làm tròn lên).
- Ba tính chất nền tảng của mô hình (đặc tả §8.2):
  * Tính chất 1 (đơn điệu): ``F_a`` không giảm theo ``b``, và khả thi tại ``b`` kéo theo
    khả thi tại mọi ``b̃ ≥ b``.
  * Tính chất 2 (sạc tối đa là trội): sạc ít hơn mức tối đa ``Δ`` chỉ làm pin cuối slot nhỏ hơn
    mà không nới lỏng bất kỳ ràng buộc nào (vì không có ràng buộc yêu cầu pin thấp và trạm bị giữ
    cả slot theo giả định A6), nên không cần thêm biến quyết định "sạc bao nhiêu phút".
  * Tính chất 3 (cận trên một slot): với mọi hoạt động khả thi tại ``b``,
    ``F_a(b) ≤ min(B, b + ρ·L)``.
"""

from __future__ import annotations

from dataclasses import dataclass

from warehouse.models import Activity, Instance, LegTable

_STATION_KINDS = frozenset({"pre", "post", "charge"})
_ALL_KINDS = frozenset({"direct", "pre", "post", "charge", "idle"})


@dataclass(frozen=True)
class ActivityCost:
    """Chi phí thời gian và năng lượng của một hoạt động trong một slot (đặc tả §8.1).

    Thuộc tính:
        tau: Tổng thời gian di chuyển ``τ_a`` (phút).
        e1: Năng lượng ``E₁`` tiêu tốn trước khi tới trạm (``None`` nếu không ghé trạm).
        e2: Năng lượng ``E₂`` tiêu tốn sau trạm; với ``direct`` là tổng năng lượng cả chuyến;
            với ``idle`` bằng 0.
    """

    tau: int
    e1: int | None
    e2: int


@dataclass(frozen=True)
class Transition:
    """Kết quả áp dụng hàm chuyển pin ``F_a`` cho một hoạt động trong một slot (đặc tả §8.2).

    Thuộc tính:
        feasible: Hoạt động có thỏa ``τ_a ≤ L`` và mọi ngưỡng pin ``≥ μ`` hay không.
        b_end: Pin cuối slot ``F_a(b)`` (``None`` nếu không tính tới bước này).
        b_station: Pin ``b₁ = b - E₁`` khi tới trạm (``None`` nếu không ghé trạm hoặc chưa tính).
        charge_minutes: Số phút sạc nguyên ``Δ`` (0 nếu không sạc hoặc không khả thi).
        b_after_charge: Pin ``b₂ = min(B, b₁ + ρ·Δ)`` sau khi sạc (``None`` nếu chưa tính).
        duration: Tổng thời gian ``τ_a + Δ`` hoạt động chiếm trong slot (phút).
    """

    feasible: bool
    b_end: int | None
    b_station: int | None
    charge_minutes: int
    b_after_charge: int | None
    duration: int


def _require_leg(legs: LegTable, u: str, v: str) -> tuple[int, int] | None:
    """Tra cứu thời gian và năng lượng của chặng ``(u, v)``; ``None`` nếu không tới được."""
    leg = legs.get((u, v))
    if leg is None or leg.time is None or leg.energy is None:
        return None
    return leg.time, leg.energy


def _validate_non_negative(name: str, value: int) -> None:
    """Kiểm tra tham số nguyên không âm."""
    if value < 0:
        raise ValueError(f"Tham số {name} phải ≥ 0, nhận được {value}.")


def _validate_rho(rho: int) -> None:
    """Kiểm tra tốc độ sạc ρ là số nguyên dương (đặc tả §4)."""
    if rho < 1:
        raise ValueError(f"Tốc độ sạc rho phải là số nguyên ≥ 1, nhận được {rho}.")


def activity_cost(activity: Activity, legs: LegTable) -> ActivityCost | None:
    """Tính ``(τ_a, E₁, E₂)`` của một hoạt động từ bảng chặng ``legs`` (đặc tả §8.1).

    Đặt ``d = "depot"``, ``p = activity.task``, ``k = activity.station``:
    - ``direct(t)``: ``τ = T(d,p) + T(p,d)``, ``E₁ = None``, ``E₂ = E(d,p) + E(p,d)``.
    - ``pre(t, k)``: ``τ = T(d,k) + T(k,p) + T(p,d)``, ``E₁ = E(d,k)``, ``E₂ = E(k,p) + E(p,d)``.
    - ``post(t, k)``: ``τ = T(d,p) + T(p,k) + T(k,d)``, ``E₁ = E(d,p) + E(p,k)``, ``E₂ = E(k,d)``.
    - ``charge(k)``: ``τ = T(d,k) + T(k,d)``, ``E₁ = E(d,k)``, ``E₂ = E(k,d)``.
    - ``idle``: ``τ = 0``, ``E₁ = None``, ``E₂ = 0``.

    Trả về ``None`` nếu bất kỳ chặng liên quan nào không tới được (hoặc vắng mặt trong ``legs``).
    Không giả định bảng chặng đối xứng; luôn tra đúng chiều đi của từng chặng.
    """
    kind = activity.kind
    if kind == "idle":
        if activity.task is not None or activity.station is not None:
            raise ValueError("Hoạt động 'idle' không được có task hoặc station.")
        return ActivityCost(tau=0, e1=None, e2=0)

    if kind == "direct":
        if activity.task is None or activity.station is not None:
            raise ValueError("Hoạt động 'direct' phải có task và không có station.")
        p = activity.task
        d_p = _require_leg(legs, "depot", p)
        p_d = _require_leg(legs, p, "depot")
        if d_p is None or p_d is None:
            return None
        return ActivityCost(tau=d_p[0] + p_d[0], e1=None, e2=d_p[1] + p_d[1])

    if kind == "pre":
        if activity.task is None or activity.station is None:
            raise ValueError("Hoạt động 'pre' phải có cả task và station.")
        p, k = activity.task, activity.station
        d_k = _require_leg(legs, "depot", k)
        k_p = _require_leg(legs, k, p)
        p_d = _require_leg(legs, p, "depot")
        if d_k is None or k_p is None or p_d is None:
            return None
        return ActivityCost(
            tau=d_k[0] + k_p[0] + p_d[0],
            e1=d_k[1],
            e2=k_p[1] + p_d[1],
        )

    if kind == "post":
        if activity.task is None or activity.station is None:
            raise ValueError("Hoạt động 'post' phải có cả task và station.")
        p, k = activity.task, activity.station
        d_p = _require_leg(legs, "depot", p)
        p_k = _require_leg(legs, p, k)
        k_d = _require_leg(legs, k, "depot")
        if d_p is None or p_k is None or k_d is None:
            return None
        return ActivityCost(
            tau=d_p[0] + p_k[0] + k_d[0],
            e1=d_p[1] + p_k[1],
            e2=k_d[1],
        )

    if kind == "charge":
        if activity.task is not None or activity.station is None:
            raise ValueError("Hoạt động 'charge' phải có station và không có task.")
        k = activity.station
        d_k = _require_leg(legs, "depot", k)
        k_d = _require_leg(legs, k, "depot")
        if d_k is None or k_d is None:
            return None
        return ActivityCost(tau=d_k[0] + k_d[0], e1=d_k[1], e2=k_d[1])

    raise ValueError(f"Loại hoạt động không hợp lệ: {kind!r}.")


def transition(
    activity: Activity,
    cost: ActivityCost,
    b: int,
    L: int,
    B: int,
    rho: int,
    mu: int,
) -> Transition:
    """Hàm chuyển pin ``F_a`` cho một hoạt động trong slot dài ``L`` phút (đặc tả §8.2).

    Công thức chính xác:
    - Nếu ``τ_a > L``: không khả thi.
    - Với ``idle``: khả thi, ``b' = b``, ``duration = 0``.
    - Với ``direct``: ``b' = b - E₂``, khả thi khi và chỉ khi ``b' ≥ μ``, ``duration = τ_a``.
    - Với hoạt động có trạm (``pre``, ``post``, ``charge``):
      * ``b₁ = b - E₁`` (cần ``b₁ ≥ μ``);
      * ``Δ = min(⌈(B - b₁) / ρ⌉, L - τ_a)``, dùng phép chia nguyên ``(B - b₁ + ρ - 1) // ρ``;
      * ``b₂ = min(B, b₁ + ρ·Δ)``;
      * ``b' = b₂ - E₂`` (cần ``b' ≥ μ``);
      * ``duration = τ_a + Δ``.

    Lý do chỉ cần sạc tối đa (Tính chất 2, đặc tả §8.2): sạc ít hơn ``Δ`` chỉ làm giảm pin
    cuối slot ``b'`` mà không nới lỏng ràng buộc nào (không có ràng buộc đòi pin thấp và trạm
    đã bị giữ trọn slot theo A6). Do đó không cần biến quyết định "sạc bao nhiêu phút".

    Khi không khả thi, trả về ``feasible=False`` cùng các giá trị trung gian đã tính được
    (các giá trị chưa tính là ``None``) và ``charge_minutes = 0``.
    """
    _validate_rho(rho)
    _validate_non_negative("mu", mu)
    _validate_non_negative("B", B)
    _validate_non_negative("L", L)

    kind = activity.kind
    if kind not in _ALL_KINDS:
        raise ValueError(f"Loại hoạt động không hợp lệ: {kind!r}.")
    if kind in _STATION_KINDS and cost.e1 is None:
        raise ValueError(f"Hoạt động có trạm '{kind}' yêu cầu cost.e1 khác None.")

    if cost.tau > L:
        return Transition(
            feasible=False,
            b_end=None,
            b_station=None,
            charge_minutes=0,
            b_after_charge=None,
            duration=cost.tau,
        )

    if kind == "idle":
        return Transition(
            feasible=True,
            b_end=b,
            b_station=None,
            charge_minutes=0,
            b_after_charge=None,
            duration=0,
        )

    if kind == "direct":
        b_end = b - cost.e2
        return Transition(
            feasible=b_end >= mu,
            b_end=b_end,
            b_station=None,
            charge_minutes=0,
            b_after_charge=None,
            duration=cost.tau,
        )

    # Hoạt động ghé trạm (pre / post / charge): kiểm tra pin >= mu ở hai mốc tới trạm và về depot
    # là đủ bảo đảm A7 ở mọi ô vì E >= 0 và pin chỉ giảm khi di chuyển (đặc tả §8.2).
    assert cost.e1 is not None
    b1 = b - cost.e1
    if b1 < mu:
        return Transition(
            feasible=False,
            b_end=None,
            b_station=b1,
            charge_minutes=0,
            b_after_charge=None,
            duration=cost.tau,
        )

    need_to_full = 0 if b1 >= B else (B - b1 + rho - 1) // rho
    delta = min(need_to_full, L - cost.tau)
    b2 = min(B, b1 + rho * delta)
    b_end = b2 - cost.e2
    if b_end < mu:
        return Transition(
            feasible=False,
            b_end=b_end,
            b_station=b1,
            charge_minutes=0,
            b_after_charge=b2,
            duration=cost.tau,
        )

    return Transition(
        feasible=True,
        b_end=b_end,
        b_station=b1,
        charge_minutes=delta,
        b_after_charge=b2,
        duration=cost.tau + delta,
    )


def is_feasible(
    activity: Activity,
    cost: ActivityCost,
    b: int,
    L: int,
    B: int,
    rho: int,
    mu: int,
) -> bool:
    """Kiểm tra hoạt động ``a`` có khả thi tại mức pin đầu slot ``b`` hay không (đặc tả §8.2)."""
    return transition(activity, cost, b, L, B, rho, mu).feasible


def one_slot_upper_bound(b: int, L: int, B: int, rho: int) -> int:
    """Tính cận trên pin sau một slot chưa biết: ``min(B, b + ρ·L)`` (Tính chất 3, đặc tả §8.2).

    Dùng trong ``BATTERY_OK`` (đặc tả §8.6, §10) cho các slot có trạng thái ``UNKNOWN``: pin chỉ
    tăng khi sạc tối đa ``L`` phút và không vượt dung lượng ``B``, nên mọi hoạt động khả thi đều
    thỏa ``F_a(b) ≤ min(B, b + ρ·L)``.
    """
    _validate_rho(rho)
    _validate_non_negative("B", B)
    _validate_non_negative("L", L)
    return min(B, b + rho * L)


def start_upper_bound(b0: int, B: int, rho: int, T_j: int, refill: bool) -> int:
    """Tính cận trên pin đầu slot ``j``: ``min(B, b0 + ρ·T_j)`` hoặc ``B`` nếu refill (§8.4).

    Dùng để lọc miền đơn U3 và U4 trước khi giải CSP: nếu ngay cả tại cận trên lạc quan ``b̄_j(r)``
    mà hoạt động vẫn không khả thi thì chắc chắn không thể khả thi trong bất kỳ lời giải nào
    (theo Tính chất 1 và Tính chất 3, đặc tả §8.2, §8.4).
    """
    _validate_rho(rho)
    _validate_non_negative("B", B)
    _validate_non_negative("T_j", T_j)
    if refill:
        return B
    return min(B, b0 + rho * T_j)


def task_activities(instance: Instance, task_id: str) -> list[Activity]:
    """Sinh danh sách hoạt động ứng viên của một task theo thứ tự chuẩn (đặc tả §8.3).

    Thứ tự: ``[direct(t)]`` theo sau bởi ``pre(t, k), post(t, k)`` cho từng trạm ``k`` đang bật
    (``active=True``) theo đúng thứ tự khai báo trong ``instance``.
    """
    activities: list[Activity] = [Activity(kind="direct", task=task_id)]
    for station in instance.active_stations():
        activities.append(Activity(kind="pre", task=task_id, station=station.id))
        activities.append(Activity(kind="post", task=task_id, station=station.id))
    return activities


def charge_activities(instance: Instance) -> list[Activity]:
    """Sinh danh sách hoạt động chỉ sạc ``charge(k)`` cho các trạm đang bật (đặc tả §8.3).

    Giữ đúng thứ tự trạm trong ``instance.active_stations()``; trả về ``[]`` nếu không có trạm bật.
    """
    return [Activity(kind="charge", station=station.id) for station in instance.active_stations()]
