"""Test M2 + tích hợp B3 + kịch bản demo B4."""
import pytest

from warehouse.csp import CSP, METHODS, Constraint, solve
from warehouse.planner import load_instance, plan, with_cell, with_slot_duration


def queens(n):
    vs = list(range(n))
    cons = [Constraint(i, j, lambda a, b, d=j - i: a != b and abs(a - b) != d) for i in vs for j in vs if i < j]
    return CSP(vs, {v: list(range(n)) for v in vs}, cons)


@pytest.mark.parametrize("method", METHODS)
def test_queens_solved(method):
    r = solve(queens(6), method)
    assert r.status == "solved"
    a = r.assignment
    assert len(set(a.values())) == 6


@pytest.mark.parametrize("method", METHODS)
def test_infeasible_is_proved(method):
    assert solve(queens(3), method).status == "infeasible"


def test_timeout_is_not_infeasible():
    r = solve(queens(30), "bt", time_limit=0.0001)
    assert r.status in ("timeout", "solved")
    if r.status == "timeout":
        assert r.assignment == {}


def test_methods_agree():
    for n in range(1, 8):
        statuses = {solve(queens(n), m).status for m in METHODS}
        assert len(statuses) == 1


def test_demo_step1_2_feasible_schedule():
    inst = load_instance()
    res = plan(inst)
    assert res.status == "solved"
    assert res.trips["A"].duration == 16
    by = {r["task"]: r for r in res.schedule}
    assert by["A"]["slot"] == "Slot 1"
    assert by["D"]["slot_index"] > by["B"]["slot_index"]
    for r in res.schedule:  # chuyến đi về nằm gọn trong slot
        assert r["end"] <= r["slot_end"]
    pairs = [(r["robot"], r["slot"]) for r in res.schedule]
    assert len(pairs) == len(set(pairs))  # mỗi robot tối đa 1 task / slot


@pytest.mark.parametrize("method", METHODS)
def test_demo_step3_slot1_15_is_infeasible(method):
    inst = with_slot_duration(load_instance(), "Slot 1", 15)
    res = plan(inst, csp_method=method)
    assert res.status == "infeasible"
    assert "A" in res.message


def test_demo_step4_recompute_after_change():
    inst = with_cell(load_instance(), (3, 9), "#")  # đặt vật cản trên đường tới C
    res = plan(inst)
    assert res.trips["C"].duration == 22  # đường vòng dài hơn → C không vừa Slot 2 (20 phút)
    assert res.status == "infeasible" and "C" in res.message
    res2 = plan(with_slot_duration(inst, "Slot 2", 22))  # nới slot rồi tính lại
    assert res2.status == "solved"


def test_scheduler_uses_planner_durations():
    inst = load_instance()
    for algo in ("ucs", "astar"):
        res = plan(inst, algorithm=algo)
        for r in res.schedule:
            assert r["duration"] == res.trips[r["task"]].duration
