"""Bộ kiểm thử chuyên biệt cho thuật toán DFS — Base và Base + pin (TV5, MS16 §4.7)."""

from __future__ import annotations

from dataclasses import replace

from tests.schedule_validator import validate_plan
from ui.leg_quality import leg_quality
from warehouse import generator
from warehouse.demo import ENERGY_STEPS, base_default, energy_default
from warehouse.grid import Grid
from warehouse.models import Cell, Instance
from warehouse.planner import plan_base, plan_energy, with_battery, with_station_active
from warehouse.scheduling import round_trip
from warehouse.search import bfs, build_leg_table, dfs
from warehouse.search_energy import energy_search


def _relaxed_energy_demo(slot_len: int, battery_cap: int) -> Instance:
    """Tạo bản nới lỏng của kho demo Base + pin: mọi slot dài ``slot_len``, ``B_max = b0``."""
    inst = energy_default()
    inst = replace(inst, slots=tuple(slot_len for _ in inst.slots))
    return with_battery(inst, B_max=battery_cap, b0=battery_cap)


def test_dfs_base_search_completeness_demo_round_trips_and_trace() -> None:
    """DFS tìm thấy đường iff đường tồn tại, tái lập bảng đi-về demo (§11.1) và khớp trace."""
    for seed in range(20):
        rows, start, goal = generator.search_case(seed, size=10, density=0.25, weighted=True)
        grid = Grid(rows, {"#": "shelf", ".": "normal", "~": "slow"}, {"normal": 1, "slow": 5})
        bfs_res = bfs(grid, start, goal)
        dfs_res = dfs(grid, start, goal)
        assert dfs_res.found == bfs_res.found

        events: list[tuple[str, Cell]] = []
        traced = dfs(
            grid,
            start,
            goal,
            trace=lambda kind, cell, buf=events: buf.append((kind, cell)),
        )
        assert traced.found == dfs_res.found
        assert traced.path == dfs_res.path
        assert traced.moves == dfs_res.moves
        assert traced.cost == dfs_res.cost
        assert traced.expanded == dfs_res.expanded
        assert sum(1 for k, _ in events if k == "expand") == dfs_res.expanded

    # Chuyến đi-về trên kho mẫu: A=24, B=36, C=28, D=36 (ARCHITECTURE §11.1)
    demo = base_default()
    legs = build_leg_table(demo, "dfs")
    assert {t.id: round_trip(legs, t.id) for t in demo.tasks} == {
        "A": 24,
        "B": 36,
        "C": 28,
        "D": 36,
    }


def test_dfs_base_plan_infeasible_all_tasks() -> None:
    """plan_base(demo, 'dfs') vô nghiệm với cả 4 task A, B, C, D rỗng miền."""
    plan = plan_base(base_default(), algo="dfs", method="bt_mrv_fc")
    assert plan.status == "infeasible"
    assert plan.diagnosis is not None
    assert plan.diagnosis.code == "task_domain_empty"
    assert plan.diagnosis.tasks == ("A", "B", "C", "D")


def test_dfs_energy_steps_relaxed_table_and_r9() -> None:
    """DFS trên 7 bước demo pin, bảng nới lỏng L×B (§11.1) và bất biến R9."""
    default_energy = energy_default()
    for step in ENERGY_STEPS:
        inst = step.apply(default_energy)
        plan = plan_energy(inst, algo="dfs", method="bt_mrv_fc")
        assert plan.status == "infeasible"
        assert plan.diagnosis is not None
        assert plan.diagnosis.step == 1
        assert plan.diagnosis.code == "task_time_or_base"
        assert plan.diagnosis.tasks == ("A", "B", "C", "D")

    # Bảng nới lỏng §11.1 (cột DFS)
    p_24_26 = plan_energy(_relaxed_energy_demo(24, 26), algo="dfs", method="bt_mrv_fc")
    assert p_24_26.status == "infeasible"
    assert p_24_26.diagnosis is not None
    assert p_24_26.diagnosis.code == "task_time_or_base"
    assert p_24_26.diagnosis.tasks == ("B", "C", "D")

    p_24_40 = plan_energy(_relaxed_energy_demo(24, 40), algo="dfs", method="bt_mrv_fc")
    assert p_24_40.status == "infeasible"
    assert p_24_40.diagnosis is not None
    assert p_24_40.diagnosis.code == "task_time_or_base"
    assert p_24_40.diagnosis.tasks == ("B", "C", "D")

    p_36_26 = plan_energy(_relaxed_energy_demo(36, 26), algo="dfs", method="bt_mrv_fc")
    assert p_36_26.status == "infeasible"
    assert p_36_26.diagnosis is not None
    assert p_36_26.diagnosis.code == "task_battery"
    assert p_36_26.diagnosis.tasks == ("B", "C", "D")

    p_36_40 = plan_energy(_relaxed_energy_demo(36, 40), algo="dfs", method="bt_mrv_fc")
    assert p_36_40.status == "infeasible"
    assert p_36_40.diagnosis is not None
    assert p_36_40.diagnosis.code == "station_shortage"

    # R9 cho DFS: pin vô hạn và tắt mọi trạm ⇒ cùng trạng thái với plan_base(..., "dfs")
    unlimited = with_battery(default_energy, B_max=10_000, b0=10_000)
    assert unlimited.energy is not None
    for st in unlimited.energy.stations:
        unlimited = with_station_active(unlimited, st.id, False)
    assert plan_energy(unlimited, algo="dfs").status == plan_base(unlimited, algo="dfs").status

    relaxed_unlim = _relaxed_energy_demo(36, 10_000)
    assert relaxed_unlim.energy is not None
    for st in relaxed_unlim.energy.stations:
        relaxed_unlim = with_station_active(relaxed_unlim, st.id, False)
    assert (
        plan_energy(relaxed_unlim, algo="dfs").status == plan_base(relaxed_unlim, algo="dfs").status
    )


def test_dfs_energy_plans_pass_validator_on_seeds_0_19() -> None:
    """Mọi kế hoạch DFS giải được trên seed 0–19 đều vượt qua schedule_validator."""
    for seed in range(20):
        inst = generator.energy_instance(seed, n_stations=1 + seed % 2)
        plan = plan_energy(inst, algo="dfs", method="bt_mrv_fc", time_limit_s=5.0)
        if plan.status == "solved":
            assert validate_plan(inst, plan) == []


def test_dfs_energy_search_1b_demo_table() -> None:
    """Tìm đường có pin (1b) bằng DFS trên demo depot → A, K bật, B_max=26 (§11.1)."""
    inst = energy_default()
    start = inst.depot
    goal = inst.task("A").pickup

    r5 = energy_search(inst, start, 5, goal, "dfs", b_max=26)
    assert r5.outcome == "with_charge"
    assert r5.cost == 19
    assert r5.charge_minutes == 7

    for b0 in (8, 10):
        rb = energy_search(inst, start, b0, goal, "dfs", b_max=26)
        assert rb.outcome == "with_charge"
        assert rb.cost == 17
        assert rb.charge_minutes == 5

    r12 = energy_search(inst, start, 12, goal, "dfs", b_max=26)
    assert r12.outcome == "with_charge"
    assert r12.cost == 21

    r26 = energy_search(inst, start, 26, goal, "dfs", b_max=26)
    assert r26.outcome == "no_charge"
    assert r26.cost == 12


def test_dfs_leg_quality_on_demo() -> None:
    """leg_quality của DFS trên demo: extra_minutes == 72 (8+24+20+20), 0 vi phạm tam giác."""
    inst = energy_default()
    legs = build_leg_table(inst, "dfs")
    q = leg_quality(inst, legs, "dfs")
    assert q["algo"] == "dfs"
    assert q["optimal"] is False
    assert q["extra_minutes"] == 72
    assert q["n_triangle_violations"] == 0
    assert q["triangle_violations"] == []

    by_task = {rt["task"]: rt for rt in q["round_trips"]}
    assert by_task["A"] == {"task": "A", "algo_minutes": 24, "optimal_minutes": 16}
    assert by_task["B"] == {"task": "B", "algo_minutes": 36, "optimal_minutes": 12}
    assert by_task["C"] == {"task": "C", "algo_minutes": 28, "optimal_minutes": 8}
    assert by_task["D"] == {"task": "D", "algo_minutes": 36, "optimal_minutes": 16}
