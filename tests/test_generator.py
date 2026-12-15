"""Kiểm thử bộ sinh lưới và instance Base theo seed (MS05 §4.1, §5; ARCHITECTURE §5.8)."""

from __future__ import annotations

import math
import random

import pytest

from warehouse import instance_io
from warehouse.generator import (
    base_instance,
    energy_instance,
    energy_search_case,
    largest_component,
    random_grid,
    search_case,
    walled_case,
)
from warehouse.grid import NEIGHBOR_ORDER, Grid
from warehouse.planner import plan_base
from warehouse.search import ALGORITHMS, bfs, build_leg_table, manhattan, search


def test_random_grid_determinism_and_terrain_chars() -> None:
    """Cùng seed cho cùng lưới; seed khác cho lưới khác; đúng tập ký tự địa hình."""
    g1 = random_grid(random.Random(42), 12, 10, density=0.2, slow_ratio=0.15)
    g2 = random_grid(random.Random(42), 12, 10, density=0.2, slow_ratio=0.15)
    g3 = random_grid(random.Random(43), 12, 10, density=0.2, slow_ratio=0.15)

    assert g1 == g2
    assert g1 != g3
    assert len(g1) == 12
    assert all(len(row) == 10 for row in g1)
    assert set("".join(g1)) <= {"#", ".", "~"}

    unweighted = random_grid(random.Random(7), 15, 15, density=0.2, slow_ratio=0.0)
    assert "~" not in "".join(unweighted)


def test_largest_component_connectivity_and_determinism() -> None:
    """Thành phần lớn nhất gom cả ô thường và ô chậm theo 4 hướng, sắp tăng dần tất định."""
    grid = (
        ".~#..",
        "###~.",
        "..#.#",
    )
    comp = largest_component(grid)
    assert comp == [(0, 3), (0, 4), (1, 3), (1, 4), (2, 3)]

    # Phá hòa tất định: hai thành phần cùng kích thước chọn thành phần đầu theo hàng-cột.
    tie_grid = (
        "..#..",
        "#####",
    )
    assert largest_component(tie_grid) == [(0, 0), (0, 1)]
    assert largest_component(("###", "###")) == []


def test_search_case_properties_and_determinism() -> None:
    """search_case trả về cặp ô thường phân biệt, liên thông, đủ xa và tất định."""
    for size in (10, 20):
        for weighted in (False, True):
            rows, start, goal = search_case(
                seed=100 + size, size=size, density=0.2, weighted=weighted
            )
            rows2, start2, goal2 = search_case(
                seed=100 + size, size=size, density=0.2, weighted=weighted
            )
            assert (rows, start, goal) == (rows2, start2, goal2)

            assert len(rows) == size and all(len(r) == size for r in rows)
            assert start != goal
            assert rows[start[0]][start[1]] == "."
            assert rows[goal[0]][goal[1]] == "."
            assert manhattan(start, goal) >= size // 2

            comp = set(largest_component(rows))
            assert start in comp and goal in comp

            if not weighted:
                assert "~" not in "".join(rows)

            grid = Grid(rows, instance_io.DEFAULT_TERRAIN, instance_io.DEFAULT_COST)
            res = bfs(grid, start, goal)
            assert res.found


def test_walled_case_unreachable_and_start_unchanged() -> None:
    """walled_case bọc 4 ô kề đích bằng kệ, giữ ô đầu/đích là '.', mọi thuật toán báo vô nghiệm."""
    rows, start, goal = walled_case(seed=77, size=10)
    rows2, start2, goal2 = walled_case(seed=77, size=10)
    assert (rows, start, goal) == (rows2, start2, goal2)

    assert rows[start[0]][start[1]] == "."
    assert rows[goal[0]][goal[1]] == "."
    assert start != goal
    assert manhattan(start, goal) >= 2

    gr, gc = goal
    for dr, dc in NEIGHBOR_ORDER:
        nr, nc = gr + dr, gc + dc
        if 0 <= nr < 10 and 0 <= nc < 10:
            assert rows[nr][nc] == "#"

    grid = Grid(rows, instance_io.DEFAULT_TERRAIN, instance_io.DEFAULT_COST)
    for algo in ALGORITHMS:
        res = search(grid, start, goal, algo)
        assert not res.found
        assert res.path == ()
        assert res.moves is None
        assert res.cost is None


def test_base_instance_determinism_validation_and_reachability() -> None:
    """base_instance hợp lệ theo instance_io, tất định theo seed, mọi pickup liên thông depot."""
    inst_a = base_instance(123)
    inst_b = base_instance(123)
    inst_c = base_instance(124)

    assert inst_a.name == "base-s123"
    assert instance_io.dumps(inst_a) == instance_io.dumps(inst_b)
    assert instance_io.dumps(inst_a) != instance_io.dumps(inst_c)

    # Kiểm tra hợp lệ và round-trip JSON
    assert instance_io.validate(instance_io.to_dict(inst_a)) == []
    assert instance_io.loads(instance_io.dumps(inst_a)) == inst_a

    # Depot và tất cả pickup là các ô thường phân biệt trong thành phần lớn nhất
    comp = set(largest_component(inst_a.grid))
    cells = [inst_a.depot, *(task.pickup for task in inst_a.tasks)]
    assert len(set(cells)) == len(cells)
    for cell in cells:
        assert cell in comp
        assert inst_a.grid[cell[0]][cell[1]] == "."

    # Mọi pickup đều đi-về được từ depot
    legs = build_leg_table(inst_a, "ucs")
    for task in inst_a.tasks:
        assert legs[("depot", task.id)].found
        assert legs[(task.id, "depot")].found

    # Mọi robot giữ ít nhất 1 slot sẵn sàng
    for robot in inst_a.robots:
        assert len(robot.available) >= 1


@pytest.mark.parametrize(
    ("n_tasks", "n_robots", "n_slots"),
    [
        (4, 2, 3),
        (8, 2, 5),
        (12, 2, 7),
        (8, 3, 4),
    ],
)
def test_base_instance_every_task_round_trip_fits_every_slot(
    n_tasks: int,
    n_robots: int,
    n_slots: int,
) -> None:
    """Hồi quy MS05 fix 1: round trip UCS của mọi task ≤ độ dài mọi slot trên nhiều cấu hình."""
    for seed in (0, 7, 19, 42):
        inst = base_instance(seed, n_tasks=n_tasks, n_robots=n_robots, n_slots=n_slots)
        legs = build_leg_table(inst, "ucs")
        for task in inst.tasks:
            out_leg = legs[("depot", task.id)]
            back_leg = legs[(task.id, "depot")]
            assert out_leg.time is not None and back_leg.time is not None
            rt = out_leg.time + back_leg.time
            for slot_len in inst.slots:
                assert rt <= slot_len, (
                    f"Task {task.id} có round trip {rt} > độ dài slot {slot_len} "
                    f"(seed={seed}, n_tasks={n_tasks}, n_robots={n_robots})."
                )


def test_base_instance_30_seeds_yield_solved_and_infeasible() -> None:
    """Trong 30 seed mặc định, plan_base(bt_mrv_fc, 2s) có cả ca khả thi lẫn ca vô nghiệm."""
    statuses: set[str] = set()
    for seed in range(30):
        inst = base_instance(seed)
        plan = plan_base(inst, algo="astar", method="bt_mrv_fc", time_limit_s=2.0)
        statuses.add(plan.status)

    assert "solved" in statuses, f"Không tìm thấy ca khả thi nào trong 30 seed: {statuses}"
    assert "infeasible" in statuses, f"Không tìm thấy ca vô nghiệm nào trong 30 seed: {statuses}"


def test_generator_invalid_inputs_raise_value_error() -> None:
    """Tham số không hợp lệ phải ném ValueError với thông điệp tiếng Việt."""
    with pytest.raises(ValueError):
        random_grid(random.Random(0), 0, 5, 0.2, 0.1)
    with pytest.raises(ValueError):
        search_case(0, size=1, density=0.2, weighted=False)
    with pytest.raises(ValueError):
        walled_case(0, size=2)
    with pytest.raises(ValueError):
        base_instance(0, n_tasks=0)
    with pytest.raises(ValueError):
        energy_search_case(0, size=10, n_stations=-1)
    with pytest.raises(ValueError):
        energy_search_case(0, size=2, n_stations=50)
    with pytest.raises(ValueError):
        energy_instance(0, n_stations=-1)
    with pytest.raises(ValueError):
        energy_instance(0, b_max_factor=0.0)
    with pytest.raises(ValueError):
        energy_instance(0, rho=0)
    with pytest.raises(ValueError):
        energy_instance(0, mu=-1)
    with pytest.raises(ValueError):
        energy_instance(0, size=3, n_tasks=2, n_stations=50)


def test_energy_search_case_determinism_stations_and_validation() -> None:
    """energy_search_case tất định, hợp lệ, trạm trên ô thường phân biệt thuộc thành phần lớn."""
    inst1, start1, goal1 = energy_search_case(42, size=10, n_stations=2)
    inst2, start2, goal2 = energy_search_case(42, size=10, n_stations=2)
    inst4, start4, goal4 = energy_search_case(42, size=10, n_stations=4)
    inst_other, _, _ = energy_search_case(43, size=10, n_stations=2)

    assert (start1, goal1) == (start2, goal2) == (start4, goal4)
    assert instance_io.dumps(inst1) == instance_io.dumps(inst2)
    assert instance_io.dumps(inst1) != instance_io.dumps(inst_other)
    assert instance_io.validate(instance_io.to_dict(inst1)) == []
    assert inst1.energy_enabled and inst1.energy is not None
    assert len(inst1.robots) == 1
    assert inst1.grid == inst4.grid

    comp = set(largest_component(inst4.grid))
    st_cells_2 = [s.cell for s in inst1.energy.stations]
    assert inst4.energy is not None
    st_cells_4 = [s.cell for s in inst4.energy.stations]
    assert len(st_cells_2) == 2
    assert len(st_cells_4) == 4
    assert len(set(st_cells_4)) == 4
    assert st_cells_4[:2] == st_cells_2  # ghép cặp lồng nhau giữa 2 và 4 trạm
    for st in inst4.energy.stations:
        assert st.active is True
        assert st.cell in comp
        assert inst4.grid[st.cell[0]][st.cell[1]] == "."
        assert st.cell != start4 and st.cell != goal4 and st.cell != inst4.depot

    # Cặp (start, goal) và lưới khớp với search_case(42, 10, 0.2, True)
    ref_grid, ref_start, ref_goal = search_case(42, 10, 0.2, True)
    assert inst1.grid == ref_grid
    assert (start1, goal1) == (ref_start, ref_goal)


def test_energy_instance_determinism_base_part_stations_and_battery_formula() -> None:
    """energy_instance tất định, phần Base bằng base_instance, trạm tự do và đúng công thức pin."""
    kwargs = {
        "size": 10,
        "n_tasks": 5,
        "n_robots": 2,
        "n_slots": 4,
        "precedence_p": 0.2,
        "window_p": 0.2,
        "eligibility_p": 0.2,
    }
    e1 = energy_instance(77, n_stations=2, b_max_factor=1.0, rho=2, mu=1, refill=False, **kwargs)
    e2 = energy_instance(77, n_stations=2, b_max_factor=1.0, rho=2, mu=1, refill=False, **kwargs)
    e_other = energy_instance(78, n_stations=2, b_max_factor=1.0, **kwargs)
    b_ref = base_instance(77, **kwargs)

    assert instance_io.dumps(e1) == instance_io.dumps(e2)
    assert instance_io.dumps(e1) != instance_io.dumps(e_other)
    assert instance_io.validate(instance_io.to_dict(e1)) == []
    assert instance_io.loads(instance_io.dumps(e1)) == e1

    # Phần Base khớp hoàn toàn với base_instance(seed, ...)
    assert e1.grid == b_ref.grid
    assert e1.terrain == b_ref.terrain
    assert e1.cost == b_ref.cost
    assert e1.depot == b_ref.depot
    assert e1.slots == b_ref.slots
    assert e1.tasks == b_ref.tasks
    assert [(r.id, r.available) for r in e1.robots] == [(r.id, r.available) for r in b_ref.robots]

    # Trạm sạc nằm trên các ô thường phân biệt thuộc thành phần lớn nhất, khác depot và pickup
    assert e1.energy_enabled and e1.energy is not None
    assert e1.energy.rho == 2 and e1.energy.mu == 1 and e1.energy.refill is False
    comp = set(largest_component(e1.grid))
    occupied = {e1.depot, *(task.pickup for task in e1.tasks)}
    station_cells = [s.cell for s in e1.energy.stations]
    assert len(station_cells) == 2
    assert len(set(station_cells)) == 2
    for st in e1.energy.stations:
        assert st.active is True
        assert st.cell in comp
        assert e1.grid[st.cell[0]][st.cell[1]] == "."
        assert st.cell not in occupied

    # Kiểm tra công thức B_max = b0 = max(1, round(b_max_factor * mean_rt * ceil(n_tasks/n_robots)))
    legs = build_leg_table(b_ref, "ucs")
    rts = [legs[("depot", t.id)].energy + legs[(t.id, "depot")].energy for t in b_ref.tasks]
    mean_rt = sum(rts) / len(rts)
    expected_b = max(1, round(1.0 * mean_rt * math.ceil(5 / 2)))
    for robot in e1.robots:
        assert robot.B_max == expected_b
        assert robot.b0 == expected_b


@pytest.mark.parametrize(
    ("n_tasks", "n_robots", "n_slots", "n_stations"),
    [
        (3, 2, 3, 1),
        (5, 2, 4, 2),
        (8, 2, 5, 1),
        (5, 3, 3, 2),
    ],
)
def test_energy_instance_every_task_round_trip_fits_every_slot(
    n_tasks: int,
    n_robots: int,
    n_slots: int,
    n_stations: int,
) -> None:
    """Round trip UCS của mọi task trong energy_instance luôn ≤ độ dài mọi slot (MS11 §5)."""
    for seed in (0, 11, 29):
        inst = energy_instance(
            seed,
            n_tasks=n_tasks,
            n_robots=n_robots,
            n_slots=n_slots,
            n_stations=n_stations,
        )
        legs = build_leg_table(inst, "ucs")
        for task in inst.tasks:
            out_leg = legs[("depot", task.id)]
            back_leg = legs[(task.id, "depot")]
            assert out_leg.time is not None and back_leg.time is not None
            rt = out_leg.time + back_leg.time
            for slot_len in inst.slots:
                assert rt <= slot_len
