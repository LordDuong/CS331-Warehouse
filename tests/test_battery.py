"""Kiểm thử mô hình pin thuần một slot (warehouse/battery.py; đặc tả §8.1–§8.2, §8.4)."""

from __future__ import annotations

import random
from dataclasses import replace

import pytest

from warehouse.battery import (
    ActivityCost,
    Transition,
    activity_cost,
    charge_activities,
    is_feasible,
    one_slot_upper_bound,
    start_upper_bound,
    task_activities,
    transition,
)
from warehouse.models import Activity, Instance, Leg, LegTable
from warehouse.search import build_leg_table


def test_demo_charge_k_slot2(energy_legs: LegTable) -> None:
    """charge(K) tại b=10, L=12, B=26, ρ=1, μ=0 khớp đúng số liệu kịch bản demo bước 2."""
    act = Activity(kind="charge", station="K")
    cost = activity_cost(act, energy_legs)
    assert cost == ActivityCost(tau=4, e1=2, e2=2)

    tr = transition(act, cost, b=10, L=12, B=26, rho=1, mu=0)
    assert tr == Transition(
        feasible=True,
        b_end=14,
        b_station=8,
        charge_minutes=8,
        b_after_charge=16,
        duration=12,
    )
    assert is_feasible(act, cost, b=10, L=12, B=26, rho=1, mu=0) is True


def test_demo_direct_and_station_modes(energy_legs: LegTable) -> None:
    """Kiểm tra direct(B), direct(A), pre/post(A, K) và post(B, K) trên bảng chặng demo."""
    # direct(B): tau = 12, e2 = 12
    act_db = Activity(kind="direct", task="B")
    cost_db = activity_cost(act_db, energy_legs)
    assert cost_db == ActivityCost(tau=12, e1=None, e2=12)

    tr_db_fail = transition(act_db, cost_db, b=10, L=12, B=26, rho=1, mu=0)
    assert tr_db_fail == Transition(
        feasible=False,
        b_end=-2,
        b_station=None,
        charge_minutes=0,
        b_after_charge=None,
        duration=12,
    )
    assert is_feasible(act_db, cost_db, b=10, L=12, B=26, rho=1, mu=0) is False

    tr_db_ok = transition(act_db, cost_db, b=14, L=16, B=26, rho=1, mu=0)
    assert tr_db_ok == Transition(
        feasible=True,
        b_end=2,
        b_station=None,
        charge_minutes=0,
        b_after_charge=None,
        duration=12,
    )

    # direct(A): tau = 16, e2 = 16; b=15 thiếu pin
    act_da = Activity(kind="direct", task="A")
    cost_da = activity_cost(act_da, energy_legs)
    assert cost_da == ActivityCost(tau=16, e1=None, e2=16)
    tr_da_fail = transition(act_da, cost_da, b=15, L=16, B=26, rho=1, mu=0)
    assert tr_da_fail.feasible is False
    assert tr_da_fail.b_end == -1
    assert tr_da_fail.charge_minutes == 0

    # pre(A, K) và post(A, K): tau = 20 > L = 16 => bất khả thi về thời gian
    for kind, expected_e1, expected_e2 in (("pre", 2, 18), ("post", 18, 2)):
        act = Activity(kind=kind, task="A", station="K")
        cost = activity_cost(act, energy_legs)
        assert cost == ActivityCost(tau=20, e1=expected_e1, e2=expected_e2)
        tr = transition(act, cost, b=26, L=16, B=26, rho=1, mu=0)
        assert tr == Transition(
            feasible=False,
            b_end=None,
            b_station=None,
            charge_minutes=0,
            b_after_charge=None,
            duration=20,
        )

    # post(B, K) tại b=26, L=16: tau=16, slack=0, Δ=0, b1=12, b2=12, b_end=10
    act_pbk = Activity(kind="post", task="B", station="K")
    cost_pbk = activity_cost(act_pbk, energy_legs)
    assert cost_pbk == ActivityCost(tau=16, e1=14, e2=2)
    tr_pbk = transition(act_pbk, cost_pbk, b=26, L=16, B=26, rho=1, mu=0)
    assert tr_pbk == Transition(
        feasible=True,
        b_end=10,
        b_station=12,
        charge_minutes=0,
        b_after_charge=12,
        duration=16,
    )


def test_v1_regression_instance_transitions(v1_regression_instance: Instance) -> None:
    """Instance hồi quy ARCHITECTURE §11: post(t, k) và pre(t, k) đạt b_end=17, direct(t) đạt 3."""
    legs = build_leg_table(v1_regression_instance, "astar")

    act_post = Activity(kind="post", task="t", station="k")
    cost_post = activity_cost(act_post, legs)
    assert cost_post == ActivityCost(tau=4, e1=2, e2=2)
    tr_post = transition(act_post, cost_post, b=5, L=20, B=20, rho=1, mu=0)
    assert tr_post == Transition(
        feasible=True,
        b_end=17,
        b_station=3,
        charge_minutes=16,
        b_after_charge=19,
        duration=20,
    )

    act_pre = Activity(kind="pre", task="t", station="k")
    cost_pre = activity_cost(act_pre, legs)
    assert cost_pre == ActivityCost(tau=4, e1=2, e2=2)
    tr_pre = transition(act_pre, cost_pre, b=5, L=20, B=20, rho=1, mu=0)
    assert tr_pre == Transition(
        feasible=True,
        b_end=17,
        b_station=3,
        charge_minutes=16,
        b_after_charge=19,
        duration=20,
    )

    act_direct_t = Activity(kind="direct", task="t")
    cost_direct_t = activity_cost(act_direct_t, legs)
    assert cost_direct_t == ActivityCost(tau=2, e1=None, e2=2)
    tr_direct_t = transition(act_direct_t, cost_direct_t, b=5, L=20, B=20, rho=1, mu=0)
    assert tr_direct_t == Transition(
        feasible=True,
        b_end=3,
        b_station=None,
        charge_minutes=0,
        b_after_charge=None,
        duration=2,
    )

    # Tiếp nối slot 2: direct(u) từ pin 17 về còn 3 (ARCHITECTURE §11).
    act_direct_u = Activity(kind="direct", task="u")
    cost_direct_u = activity_cost(act_direct_u, legs)
    assert cost_direct_u == ActivityCost(tau=14, e1=None, e2=14)
    tr_direct_u = transition(act_direct_u, cost_direct_u, b=17, L=20, B=20, rho=1, mu=0)
    assert tr_direct_u.feasible is True
    assert tr_direct_u.b_end == 3


def test_integer_ceiling_with_rho_4() -> None:
    """Phép chia nguyên trần với ρ=4, b1=3, B=20: slack 10 => Δ=5/b2=20, slack 2 => Δ=2/b2=11."""
    act = Activity(kind="pre", task="T", station="K")
    cost = ActivityCost(tau=4, e1=2, e2=2)

    # b = 5 => b1 = 3, slack = L - tau = 14 - 4 = 10 >= ceil(17 / 4) = 5
    tr_full = transition(act, cost, b=5, L=14, B=20, rho=4, mu=0)
    assert tr_full == Transition(
        feasible=True,
        b_end=18,
        b_station=3,
        charge_minutes=5,
        b_after_charge=20,
        duration=9,
    )

    # slack = 6 - 4 = 2 < 5 => chỉ sạc 2 phút, b2 = 3 + 4*2 = 11
    tr_capped = transition(act, cost, b=5, L=6, B=20, rho=4, mu=0)
    assert tr_capped == Transition(
        feasible=True,
        b_end=9,
        b_station=3,
        charge_minutes=2,
        b_after_charge=11,
        duration=6,
    )

    # Chia hết chính xác: b1 = 4, B = 20 => ceil(16 / 4) = 4
    tr_exact = transition(act, cost, b=6, L=14, B=20, rho=4, mu=0)
    assert tr_exact.charge_minutes == 4
    assert tr_exact.b_after_charge == 20

    # Đã đầy pin tại trạm (b1 = 20 = B) => Δ = 0
    tr_already_full = transition(
        act, ActivityCost(tau=4, e1=0, e2=2), b=20, L=14, B=20, rho=4, mu=0
    )
    assert tr_already_full.charge_minutes == 0
    assert tr_already_full.b_after_charge == 20
    assert tr_already_full.b_end == 18


def test_reserve_mu_2_and_infeasible_intermediate_fields() -> None:
    """Ngưỡng dự trữ μ=2 cho direct và các nhánh bất khả thi (b1 < μ, b_end < μ) của trạm."""
    act_direct = Activity(kind="direct", task="T")
    cost_direct = ActivityCost(tau=6, e1=None, e2=8)

    tr_below = transition(act_direct, cost_direct, b=9, L=10, B=20, rho=1, mu=2)
    assert tr_below == Transition(
        feasible=False,
        b_end=1,
        b_station=None,
        charge_minutes=0,
        b_after_charge=None,
        duration=6,
    )

    tr_exact = transition(act_direct, cost_direct, b=10, L=10, B=20, rho=1, mu=2)
    assert tr_exact == Transition(
        feasible=True,
        b_end=2,
        b_station=None,
        charge_minutes=0,
        b_after_charge=None,
        duration=6,
    )

    # Nhánh trạm 1: tới trạm còn b1 = 1 < μ = 2 => b_after_charge và b_end chưa tính (None).
    act_st = Activity(kind="charge", station="K")
    tr_low_b1 = transition(
        act_st,
        ActivityCost(tau=4, e1=5, e2=2),
        b=6,
        L=10,
        B=20,
        rho=1,
        mu=2,
    )
    assert tr_low_b1 == Transition(
        feasible=False,
        b_end=None,
        b_station=1,
        charge_minutes=0,
        b_after_charge=None,
        duration=4,
    )

    # Nhánh trạm 2: tới trạm đủ (b1 = 2 >= 2), sạc tối đa 2 phút lên b2 = 4, nhưng về còn 1 < 2.
    tr_low_bend = transition(
        act_st,
        ActivityCost(tau=4, e1=4, e2=3),
        b=6,
        L=6,
        B=20,
        rho=1,
        mu=2,
    )
    assert tr_low_bend == Transition(
        feasible=False,
        b_end=1,
        b_station=2,
        charge_minutes=0,
        b_after_charge=4,
        duration=4,
    )


def test_idle_always_feasible_and_unreachable_legs(energy_legs: LegTable) -> None:
    """idle luôn khả thi và giữ nguyên pin; chặng không tới được làm activity_cost trả về None."""
    idle = Activity(kind="idle")
    idle_cost = activity_cost(idle, energy_legs)
    assert idle_cost == ActivityCost(tau=0, e1=None, e2=0)

    for b in (0, 2, 10, 26):
        tr = transition(idle, idle_cost, b=b, L=12, B=26, rho=1, mu=0)
        assert tr == Transition(
            feasible=True,
            b_end=b,
            b_station=None,
            charge_minutes=0,
            b_after_charge=None,
            duration=0,
        )

    # Kiểm tra chặng không tới được (Leg(None, None, ())) cho từng loại hoạt động.
    unreachable = Leg(time=None, energy=None, path=())
    broken_task = dict(energy_legs)
    broken_task[("depot", "A")] = unreachable
    assert activity_cost(Activity(kind="direct", task="A"), broken_task) is None
    assert activity_cost(Activity(kind="post", task="A", station="K"), broken_task) is None

    broken_return = dict(energy_legs)
    broken_return[("A", "depot")] = unreachable
    assert activity_cost(Activity(kind="direct", task="A"), broken_return) is None
    assert activity_cost(Activity(kind="pre", task="A", station="K"), broken_return) is None

    broken_station = dict(energy_legs)
    broken_station[("K", "depot")] = unreachable
    assert activity_cost(Activity(kind="charge", station="K"), broken_station) is None
    assert activity_cost(Activity(kind="post", task="A", station="K"), broken_station) is None

    # Chặng vắng mặt trong bảng chặng cũng trả về None.
    assert activity_cost(Activity(kind="direct", task="MISSING"), energy_legs) is None


def test_activity_cost_respects_directed_asymmetric_legs() -> None:
    """activity_cost không giả định đối xứng và đọc tách biệt trường time và energy."""
    legs: LegTable = {
        ("depot", "T"): Leg(time=2, energy=3, path=()),
        ("T", "depot"): Leg(time=5, energy=7, path=()),
        ("depot", "K"): Leg(time=1, energy=2, path=()),
        ("K", "depot"): Leg(time=4, energy=6, path=()),
        ("K", "T"): Leg(time=3, energy=4, path=()),
        ("T", "K"): Leg(time=8, energy=9, path=()),
    }
    assert activity_cost(Activity("direct", task="T"), legs) == ActivityCost(tau=7, e1=None, e2=10)
    assert activity_cost(Activity("pre", task="T", station="K"), legs) == ActivityCost(
        tau=1 + 3 + 5, e1=2, e2=4 + 7
    )
    assert activity_cost(Activity("post", task="T", station="K"), legs) == ActivityCost(
        tau=2 + 8 + 4, e1=3 + 9, e2=6
    )
    assert activity_cost(Activity("charge", station="K"), legs) == ActivityCost(
        tau=1 + 4, e1=2, e2=6
    )


def test_upper_bounds() -> None:
    """Kiểm tra start_upper_bound (b̄_j, §8.4) và one_slot_upper_bound (Tính chất 3, §8.2)."""
    assert start_upper_bound(10, 26, 1, 16, False) == 26
    assert start_upper_bound(10, 26, 1, 0, False) == 10
    assert start_upper_bound(10, 26, 1, 0, True) == 26
    assert start_upper_bound(10, 26, 1, 16, True) == 26
    assert start_upper_bound(10, 26, 2, 5, False) == 20

    assert one_slot_upper_bound(10, 12, 26, 1) == 22
    assert one_slot_upper_bound(20, 12, 26, 1) == 26
    assert one_slot_upper_bound(5, 3, 20, 4) == 17


def test_task_and_charge_activities_use_active_stations_in_order(
    energy_instance: Instance,
    base_instance: Instance,
) -> None:
    """task_activities và charge_activities chỉ lấy trạm đang active theo thứ tự trong instance."""
    # Mặc định trên demo pin: chỉ K bật, L tắt.
    assert task_activities(energy_instance, "A") == [
        Activity(kind="direct", task="A"),
        Activity(kind="pre", task="A", station="K"),
        Activity(kind="post", task="A", station="K"),
    ]
    assert charge_activities(energy_instance) == [Activity(kind="charge", station="K")]

    # Bật cả K và L: thứ tự phải là direct, pre(K), post(K), pre(L), post(L).
    assert energy_instance.energy is not None
    both_active = replace(
        energy_instance,
        energy=replace(
            energy_instance.energy,
            stations=tuple(replace(s, active=True) for s in energy_instance.energy.stations),
        ),
    )
    assert task_activities(both_active, "B") == [
        Activity(kind="direct", task="B"),
        Activity(kind="pre", task="B", station="K"),
        Activity(kind="post", task="B", station="K"),
        Activity(kind="pre", task="B", station="L"),
        Activity(kind="post", task="B", station="L"),
    ]
    assert charge_activities(both_active) == [
        Activity(kind="charge", station="K"),
        Activity(kind="charge", station="L"),
    ]

    # Instance Base (energy=None): không có trạm nào.
    assert task_activities(base_instance, "A") == [Activity(kind="direct", task="A")]
    assert charge_activities(base_instance) == []


def test_validation_errors(energy_legs: LegTable) -> None:
    """Các tham số không hợp lệ hoặc Activity sai cấu trúc phải phát sinh ValueError."""
    with pytest.raises(ValueError):
        activity_cost(Activity(kind="direct", task=None), energy_legs)
    with pytest.raises(ValueError):
        activity_cost(Activity(kind="pre", task="A", station=None), energy_legs)
    with pytest.raises(ValueError):
        activity_cost(Activity(kind="post", task=None, station="K"), energy_legs)
    with pytest.raises(ValueError):
        activity_cost(Activity(kind="charge", station=None), energy_legs)
    with pytest.raises(ValueError):
        activity_cost(Activity(kind="idle", task="A"), energy_legs)

    valid_cost = ActivityCost(tau=4, e1=2, e2=2)
    with pytest.raises(ValueError):
        transition(Activity("charge", station="K"), valid_cost, 10, 12, 26, rho=0, mu=0)
    with pytest.raises(ValueError):
        transition(Activity("charge", station="K"), valid_cost, 10, 12, 26, rho=1, mu=-1)
    with pytest.raises(ValueError):
        transition(
            Activity("charge", station="K"),
            ActivityCost(tau=4, e1=None, e2=2),
            10,
            12,
            26,
            rho=1,
            mu=0,
        )
    with pytest.raises(ValueError):
        one_slot_upper_bound(10, 12, 26, rho=0)
    with pytest.raises(ValueError):
        start_upper_bound(10, 26, 1, T_j=-1, refill=False)


def test_transition_properties_p1_p2_p3_and_duration() -> None:
    """Kiểm chứng Tính chất 1 (đơn điệu), 2 (sạc tối đa trội), 3 (cận trên) và duration ≤ L.

    Quét đầy đủ B ∈ {10, 20}, ρ ∈ {1, 2, 3}, μ ∈ {0, 2}, L ∈ [1, 20], b ∈ [μ, B]
    trên cả 5 loại hoạt động với tập chi phí biên kết hợp lấy mẫu tất định trong
    tau ∈ [0, 20], e1, e2 ∈ [0, 15].
    """
    rng = random.Random(2026)

    idle_act = Activity(kind="idle")
    direct_act = Activity(kind="direct", task="T")
    station_acts = (
        Activity(kind="pre", task="T", station="K"),
        Activity(kind="post", task="T", station="K"),
        Activity(kind="charge", station="K"),
    )

    def _check_all_b(
        act: Activity,
        cost: ActivityCost,
        L: int,
        B: int,
        rho: int,
        mu: int,
    ) -> None:
        prev_tr: Transition | None = None
        for b in range(mu, B + 1):
            tr = transition(act, cost, b, L, B, rho, mu)
            if tr.feasible:
                assert tr.b_end is not None
                # A7 + giới hạn dung lượng + Tính chất 3 (cận trên một slot)
                assert mu <= tr.b_end <= B
                assert tr.b_end <= one_slot_upper_bound(b, L, B, rho)
                # Gọn trong slot
                assert 0 <= tr.duration <= L
                # Tính chất 2: sạc ít hơn Δ không bao giờ cho pin cuối lớn hơn
                if act.kind in ("pre", "post", "charge") and tr.charge_minutes > 0:
                    assert tr.b_station is not None
                    less_b2 = min(B, tr.b_station + rho * (tr.charge_minutes - 1))
                    assert less_b2 - cost.e2 <= tr.b_end
            # Tính chất 1 (đơn điệu theo b): khả thi tại b => khả thi tại b+1 và F(b+1) >= F(b)
            if prev_tr is not None and prev_tr.feasible:
                assert tr.feasible
                assert prev_tr.b_end is not None and tr.b_end is not None
                assert tr.b_end >= prev_tr.b_end
            prev_tr = tr

    for B in (10, 20):
        for rho in (1, 2, 3):
            for mu in (0, 2):
                for L in range(1, 21):
                    # 1. idle: quét đủ tau ∈ [0, 20]
                    for tau in range(0, 21):
                        _check_all_b(idle_act, ActivityCost(tau=tau, e1=None, e2=0), L, B, rho, mu)

                    # 2. direct: các mốc biên tau quanh L + mẫu tất định, đầy đủ e2 ∈ [0, 15]
                    boundary_taus = sorted({0, 1, max(0, L - 1), L, min(20, L + 1), 20})
                    for tau in boundary_taus:
                        for e2 in range(0, 16):
                            _check_all_b(
                                direct_act,
                                ActivityCost(tau=tau, e1=None, e2=e2),
                                L,
                                B,
                                rho,
                                mu,
                            )

                    # 3. pre / post / charge: lưới biên (gồm slack=1 tại L-1) + mẫu tất định
                    station_costs: list[ActivityCost] = []
                    for tau in sorted({0, max(0, L - 1), L, min(20, L + 1)}):
                        for e1 in (0, 5, 15):
                            for e2 in (0, 5, 15):
                                station_costs.append(ActivityCost(tau=tau, e1=e1, e2=e2))
                    for _ in range(12):
                        station_costs.append(
                            ActivityCost(
                                tau=rng.randint(0, 20),
                                e1=rng.randint(0, 15),
                                e2=rng.randint(0, 15),
                            )
                        )
                    for idx, cost in enumerate(station_costs):
                        # Bảo đảm cả 3 loại trạm (pre, post, charge) đều được kiểm.
                        act = station_acts[idx % len(station_acts)]
                        _check_all_b(act, cost, L, B, rho, mu)
