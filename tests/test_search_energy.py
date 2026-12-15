"""Kiểm thử tìm đường có pin trên không gian trạng thái (ô, pin) — MS07 (đặc tả §7, §10)."""

from __future__ import annotations

import random
from dataclasses import replace

import pytest

from warehouse.generator import random_grid
from warehouse.grid import NEIGHBOR_ORDER, Grid
from warehouse.instance_io import from_dict
from warehouse.models import Cell, EnergyConfig, EnergySearchResult, Instance, Robot
from warehouse.search import manhattan, search
from warehouse.search_energy import energy_search

ALL_ALGOS: tuple[str, ...] = ("bfs", "dfs", "ucs", "greedy", "astar")
PRUNE_COMBOS: tuple[tuple[bool, bool], ...] = (
    (True, True),
    (True, False),
    (False, True),
    (False, False),
)


def _assert_valid_energy_result(
    instance: Instance,
    start: Cell,
    b_start: int,
    goal: Cell,
    res: EnergySearchResult,
    *,
    b_max: int | None = None,
) -> None:
    """Kiểm tra toàn bộ bất biến của một kết quả tìm thấy đường trên ``(ô, pin)``."""
    assert instance.energy is not None
    rho = instance.energy.rho
    mu = instance.energy.mu
    b_cap = b_max if b_max is not None else instance.robots[0].B_max
    assert b_cap is not None

    grid = Grid.from_instance(instance)
    active_stations = {s.cell for s in instance.active_stations()}

    assert res.found is True
    assert res.moves is not None and res.moves >= 0
    assert res.cost is not None and res.cost >= 0
    assert res.charge_minutes >= 0
    assert res.expanded >= 1
    assert res.states_generated >= res.expanded
    assert res.time_ms >= 0.0

    assert len(res.states) >= 1
    assert res.states[0] == (start, b_start)
    assert res.states[-1][0] == goal

    recomputed_cost = 0
    recomputed_moves = 0
    recomputed_charges = 0
    expected_path: list[Cell] = [res.states[0][0]]

    for cell, b in res.states:
        assert grid.passable(cell), f"Ô {cell} không đi được trên quỹ đạo."
        assert mu <= b <= b_cap, f"Pin {b} tại {cell} vi phạm [{mu}, {b_cap}]."

    for (c1, b1), (c2, b2) in zip(res.states, res.states[1:], strict=False):
        if c1 == c2:
            assert c1 in active_stations, f"Sạc tại ô {c1} không phải trạm đang hoạt động."
            assert b1 < b_cap, f"Thực hiện sạc khi pin đã đầy ({b1} == {b_cap})."
            assert b2 == min(b_cap, b1 + rho), (
                f"Sau sạc tại {c1}: kỳ vọng min({b_cap}, {b1}+{rho}), nhận {b2}."
            )
            recomputed_cost += 1
            recomputed_charges += 1
        else:
            assert manhattan(c1, c2) == 1, f"Bước {c1} -> {c2} không kề 4 hướng."
            assert b2 == b1 - grid.energy(c2), (
                f"Bước {c1} -> {c2}: pin kỳ vọng {b1 - grid.energy(c2)}, nhận {b2}."
            )
            recomputed_cost += grid.tau(c2)
            recomputed_moves += 1
            expected_path.append(c2)

    assert recomputed_cost == res.cost
    assert recomputed_moves == res.moves
    assert recomputed_charges == res.charge_minutes
    assert res.path == tuple(expected_path)
    assert len(res.path) - 1 == res.moves
    expected_outcome = "with_charge" if res.charge_minutes > 0 else "no_charge"
    assert res.outcome == expected_outcome


def _assert_not_found_shape(res: EnergySearchResult, expected_outcome: str) -> None:
    """Kiểm tra cấu trúc chuẩn của kết quả không tìm thấy đường (C6, MS07 §4)."""
    assert res.found is False
    assert res.outcome == expected_outcome
    assert res.path == ()
    assert res.moves is None
    assert res.cost is None
    assert res.charge_minutes == 0
    assert res.states == ()
    assert res.time_ms >= 0.0


def _with_all_stations_inactive(instance: Instance) -> Instance:
    """Trả về bản sao instance với mọi trạm sạc bị tắt."""
    assert instance.energy is not None
    inactive_stations = tuple(replace(s, active=False) for s in instance.energy.stations)
    return replace(instance, energy=replace(instance.energy, stations=inactive_stations))


def _with_walled_cell(instance: Instance, target: Cell) -> Instance:
    """Trả về bản sao instance với 4 ô kề của ``target`` bị bịt bằng kệ ``'#'``."""
    rows = [list(row) for row in instance.grid]
    height = len(rows)
    width = len(rows[0])
    tr, tc = target
    for dr, dc in NEIGHBOR_ORDER:
        nr, nc = tr + dr, tc + dc
        if 0 <= nr < height and 0 <= nc < width:
            rows[nr][nc] = "#"
    return replace(instance, grid=tuple("".join(r) for r in rows))


def _make_random_energy_case(seed: int) -> tuple[Instance, Cell, int, Cell]:
    """Sinh ca tìm đường có pin ngẫu nhiên theo seed dùng ``generator.random_grid`` (MS07 §5)."""
    rng = random.Random(202600 + seed)
    rows = rng.randint(8, 12)
    cols = rng.randint(8, 12)
    # Xen kẽ mật độ cao ở một số ca để kiểm tra tự nhiên cả trạng thái no_path.
    density = 0.36 if seed % 10 == 9 else rng.uniform(0.10, 0.28)
    slow_ratio = rng.uniform(0.05, 0.25)
    n_stations = rng.randint(1, 2)
    b_cap = rng.randint(5, 30)
    mu = rng.choice((0, 1))
    b_start = rng.randint(mu, b_cap)
    rho = rng.choice((1, 2))

    needed = 2 + n_stations
    grid_rows: tuple[str, ...] = ()
    normal_cells: list[Cell] = []
    for _ in range(200):
        candidate = random_grid(rng, rows, cols, density, slow_ratio)
        normals = [(r, c) for r in range(rows) for c in range(cols) if candidate[r][c] == "."]
        if len(normals) >= needed:
            grid_rows = candidate
            normal_cells = normals
            break
    assert grid_rows, f"Không sinh được lưới đủ ô thường cho seed={seed}."

    chosen = rng.sample(normal_cells, needed)
    depot = chosen[0]
    goal = chosen[1]
    station_cells = chosen[2:]

    # Với vài seed cố định, bọc kín đích để bảo đảm bộ test luôn có ca no_path.
    if seed in (37, 38, 39):
        mutable = [list(row) for row in grid_rows]
        gr, gc = goal
        protected = {depot, goal, *station_cells}
        can_wall = all(
            (gr + dr, gc + dc) not in protected
            for dr, dc in NEIGHBOR_ORDER
            if 0 <= gr + dr < rows and 0 <= gc + dc < cols
        )
        if can_wall:
            for dr, dc in NEIGHBOR_ORDER:
                nr, nc = gr + dr, gc + dc
                if 0 <= nr < rows and 0 <= nc < cols:
                    mutable[nr][nc] = "#"
            grid_rows = tuple("".join(r) for r in mutable)

    inst = from_dict(
        {
            "name": f"rand-energy-{seed}",
            "grid": list(grid_rows),
            "depot": [depot[0], depot[1]],
            "slots": [40],
            "robots": [{"id": "R1", "available": [1], "B_max": b_cap, "b0": b_start}],
            "tasks": [{"id": "T1", "pickup": [goal[0], goal[1]]}],
            "energy": {
                "enabled": True,
                "rho": rho,
                "mu": mu,
                "refill": False,
                "stations": [
                    {"id": f"K{i + 1}", "cell": [cell[0], cell[1]], "active": True}
                    for i, cell in enumerate(station_cells)
                ],
            },
        }
    )
    return inst, depot, b_start, goal


# ---------------------------------------------------------------------------
# 1. Các ca kiểm thử trên instance demo (data/assignment_energy.json)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("algo", ("ucs", "astar"))
def test_demo_b5_to_a_ucs_and_astar(energy_instance: Instance, algo: str) -> None:
    """Demo b=5 -> A với trạm K: UCS và A* ra with_charge, cost=19, charge=7, moves=12."""
    goal = energy_instance.task("A").pickup
    res = energy_search(energy_instance, energy_instance.depot, 5, goal, algo)

    _assert_valid_energy_result(energy_instance, energy_instance.depot, 5, goal, res)
    assert res.algo == algo
    assert res.outcome == "with_charge"
    assert res.cost == 19
    assert res.charge_minutes == 7
    assert res.moves == 12


def test_demo_b5_to_a_all_five_algorithms(energy_instance: Instance) -> None:
    """Cả 5 thuật toán trên ca demo b=5 -> A đều tìm thấy đường hợp lệ và nhất quán."""
    goal = energy_instance.task("A").pickup
    results = {
        algo: energy_search(energy_instance, energy_instance.depot, 5, goal, algo)
        for algo in ALL_ALGOS
    }

    for algo, res in results.items():
        assert res.algo == algo
        _assert_valid_energy_result(energy_instance, energy_instance.depot, 5, goal, res)
        assert res.outcome == "with_charge"

    assert results["astar"].expanded <= results["ucs"].expanded
    assert results["bfs"].moves is not None and results["ucs"].moves is not None
    assert (
        results["bfs"].moves + results["bfs"].charge_minutes
        <= results["ucs"].moves + results["ucs"].charge_minutes
    )


@pytest.mark.parametrize("algo", ALL_ALGOS)
def test_demo_b5_no_active_station_insufficient_battery(
    energy_instance: Instance,
    algo: str,
) -> None:
    """Tắt trạm K (không còn trạm hoạt động): depot b=5 -> A báo insufficient_battery."""
    no_station_inst = _with_all_stations_inactive(energy_instance)
    goal = no_station_inst.task("A").pickup

    res = energy_search(no_station_inst, no_station_inst.depot, 5, goal, algo)

    _assert_not_found_shape(res, "insufficient_battery")
    assert res.expanded >= 1


@pytest.mark.parametrize("algo", ("ucs", "astar"))
def test_demo_b26_to_a_no_charge(energy_instance: Instance, algo: str) -> None:
    """Demo b=26 -> A: không cần sạc, cost=8, moves=8."""
    goal = energy_instance.task("A").pickup
    res = energy_search(energy_instance, energy_instance.depot, 26, goal, algo)

    _assert_valid_energy_result(energy_instance, energy_instance.depot, 26, goal, res)
    assert res.outcome == "no_charge"
    assert res.cost == 8
    assert res.moves == 8
    assert res.charge_minutes == 0


@pytest.mark.parametrize("algo", ("ucs", "astar"))
def test_demo_b7_to_a_with_k(energy_instance: Instance, algo: str) -> None:
    """Demo b=7 -> A với trạm K: cost=17, charge_minutes=5, moves=12."""
    goal = energy_instance.task("A").pickup
    res = energy_search(energy_instance, energy_instance.depot, 7, goal, algo)

    _assert_valid_energy_result(energy_instance, energy_instance.depot, 7, goal, res)
    assert res.outcome == "with_charge"
    assert res.cost == 17
    assert res.charge_minutes == 5
    assert res.moves == 12


@pytest.mark.parametrize("algo", ALL_ALGOS)
def test_demo_goal_walled_in_no_path(energy_instance: Instance, algo: str) -> None:
    """Bọc kín đích A bằng kệ '#': cả 5 thuật toán trả về outcome='no_path'."""
    goal = energy_instance.task("A").pickup
    walled_inst = _with_walled_cell(energy_instance, goal)

    res = energy_search(walled_inst, walled_inst.depot, 26, goal, algo)

    _assert_not_found_shape(res, "no_path")


@pytest.mark.parametrize("algo", ALL_ALGOS)
def test_demo_b5_pruning_combinations(energy_instance: Instance, algo: str) -> None:
    """Trên demo b=5 -> A, 4 tổ hợp cắt tỉa giữ nguyên tính đúng và cắt tỉa giảm sinh nút."""
    goal = energy_instance.task("A").pickup
    by_combo = {
        combo: energy_search(
            energy_instance,
            energy_instance.depot,
            5,
            goal,
            algo,
            prune_energy_map=combo[0],
            prune_dominance=combo[1],
        )
        for combo in PRUNE_COMBOS
    }

    for res in by_combo.values():
        _assert_valid_energy_result(energy_instance, energy_instance.depot, 5, goal, res)
        if algo in ("ucs", "astar"):
            assert res.cost == 19
            assert res.charge_minutes == 7

    assert by_combo[(True, True)].states_generated <= by_combo[(False, False)].states_generated


# ---------------------------------------------------------------------------
# 2. Biên, tùy chọn b_max, trạm tắt, tính tất định và kiểm tra lỗi đầu vào
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("algo", ALL_ALGOS)
def test_start_equals_goal(energy_instance: Instance, algo: str) -> None:
    """start == goal trên ô đi được: found, cost=0, no_charge, expanded=1, states_generated=1."""
    start = energy_instance.depot
    res = energy_search(energy_instance, start, 5, start, algo)

    _assert_valid_energy_result(energy_instance, start, 5, start, res)
    assert res.path == (start,)
    assert res.states == ((start, 5),)
    assert res.moves == 0
    assert res.cost == 0
    assert res.charge_minutes == 0
    assert res.outcome == "no_charge"
    assert res.expanded == 1
    assert res.states_generated == 1


@pytest.mark.parametrize("algo", ALL_ALGOS)
@pytest.mark.parametrize(
    ("start", "goal"),
    [
        ((0, 0), (7, 4)),  # xuất phát là kệ
        ((3, 4), (0, 0)),  # đích là kệ
        ((-1, 4), (7, 4)),  # xuất phát ngoài lưới
        ((3, 4), (8, 4)),  # đích ngoài lưới
        ((0, 0), (0, 0)),  # start == goal nhưng là kệ
    ],
)
def test_impassable_or_out_of_bounds_endpoints(
    energy_instance: Instance,
    algo: str,
    start: Cell,
    goal: Cell,
) -> None:
    """Ô đầu hoặc ô đích không đi được -> no_path với expanded=0 và states_generated=0."""
    res = energy_search(energy_instance, start, 5, goal, algo)

    _assert_not_found_shape(res, "no_path")
    assert res.expanded == 0
    assert res.states_generated == 0


def test_b_max_override_and_inactive_station_ignored(energy_instance: Instance) -> None:
    """Kiểm tra ghi đè b_max (C1) và bỏ qua trạm đang tắt (L tắt trong bản mặc định)."""
    goal = energy_instance.task("A").pickup

    # Với B_max = 9 (nhỏ hơn khoảng cách K -> A = 10), ngay cả sạc đầy ở K vẫn không đủ tới A.
    res_small_cap = energy_search(energy_instance, energy_instance.depot, 5, goal, "astar", b_max=9)
    _assert_not_found_shape(res_small_cap, "insufficient_battery")

    # Với B_max = 10, sạc đầy lên 10 ở K vừa đủ tới A với pin cuối = 0.
    res_exact_cap = energy_search(
        energy_instance, energy_instance.depot, 5, goal, "astar", b_max=10
    )
    _assert_valid_energy_result(
        energy_instance, energy_instance.depot, 5, goal, res_exact_cap, b_max=10
    )
    assert res_exact_cap.cost == 19
    assert res_exact_cap.charge_minutes == 7

    # Tắt K nhưng giữ L tắt -> không sạc được tại L; bật L -> sạc được tại L với cost=19.
    assert energy_instance.energy is not None
    only_l_active = replace(
        energy_instance,
        energy=replace(
            energy_instance.energy,
            stations=tuple(
                replace(s, active=(s.id == "L")) for s in energy_instance.energy.stations
            ),
        ),
    )
    res_l = energy_search(only_l_active, only_l_active.depot, 5, goal, "astar")
    _assert_valid_energy_result(only_l_active, only_l_active.depot, 5, goal, res_l)
    assert res_l.cost == 19
    assert res_l.charge_minutes == 7
    assert (3, 2) in res_l.path


def test_invalid_inputs_raise_value_error(
    energy_instance: Instance,
    base_instance: Instance,
) -> None:
    """b_start ngoài [mu, B], instance.energy=None, B_max=None hoặc algo lạ đều ném ValueError."""
    depot = energy_instance.depot
    goal = energy_instance.task("A").pickup

    with pytest.raises(ValueError):
        energy_search(energy_instance, depot, 27, goal, "astar")  # b_start > B (26)

    with pytest.raises(ValueError):
        energy_search(energy_instance, depot, -1, goal, "astar")  # b_start < mu (0)

    assert energy_instance.energy is not None
    mu2_inst = replace(energy_instance, energy=replace(energy_instance.energy, mu=2))
    with pytest.raises(ValueError):
        energy_search(mu2_inst, depot, 1, goal, "astar")  # b_start < mu (2)

    with pytest.raises(ValueError):
        energy_search(energy_instance, depot, 11, goal, "astar", b_max=10)  # b_start > b_max

    with pytest.raises(ValueError):
        energy_search(base_instance, depot, 5, goal, "astar")  # instance.energy is None

    no_bmax_robots = tuple(Robot(id=r.id, available=r.available) for r in energy_instance.robots)
    no_bmax_inst = replace(energy_instance, robots=no_bmax_robots)
    with pytest.raises(ValueError):
        energy_search(no_bmax_inst, depot, 5, goal, "astar")

    with pytest.raises(ValueError):
        energy_search(energy_instance, depot, 5, goal, "invalid_algo")

    # Kiểm tra rho/mu bất hợp lệ nếu dựng EnergyConfig thủ công.
    bad_rho = replace(energy_instance, energy=EnergyConfig(enabled=True, rho=0, mu=0))
    with pytest.raises(ValueError):
        energy_search(bad_rho, depot, 5, goal, "astar")


@pytest.mark.parametrize("algo", ALL_ALGOS)
def test_determinism_repeated_runs(energy_instance: Instance, algo: str) -> None:
    """Chạy lặp lại cùng đầu vào cho cùng quỹ đạo, chi phí và số nút (R5)."""
    goal = energy_instance.task("A").pickup
    r1 = energy_search(energy_instance, energy_instance.depot, 5, goal, algo)
    r2 = energy_search(energy_instance, energy_instance.depot, 5, goal, algo)

    assert r1.found == r2.found
    assert r1.outcome == r2.outcome
    assert r1.path == r2.path
    assert r1.states == r2.states
    assert r1.moves == r2.moves
    assert r1.cost == r2.cost
    assert r1.charge_minutes == r2.charge_minutes
    assert r1.expanded == r2.expanded
    assert r1.states_generated == r2.states_generated


# ---------------------------------------------------------------------------
# 3. Kiểm thử ngẫu nhiên theo seed (>= 30 ca) — MS07 §5
# ---------------------------------------------------------------------------


def test_random_seeded_cases_properties() -> None:
    """Trên 40 ca ngẫu nhiên (8x8..12x12): đối chiếu 5 thuật toán và 4 tổ hợp cắt tỉa."""
    observed_outcomes: set[str] = set()

    for seed in range(40):
        inst, start, b_start, goal = _make_random_energy_case(seed)
        grid = Grid.from_instance(inst)
        plain_reachable = search(grid, start, goal, "bfs").found

        # Chạy cả 5 thuật toán trên cả 4 tổ hợp (prune_energy_map, prune_dominance).
        results: dict[tuple[str, bool, bool], EnergySearchResult] = {}
        for algo in ALL_ALGOS:
            for pm, pd in PRUNE_COMBOS:
                res = energy_search(
                    inst,
                    start,
                    b_start,
                    goal,
                    algo,
                    prune_energy_map=pm,
                    prune_dominance=pd,
                )
                results[(algo, pm, pd)] = res
                if res.found:
                    _assert_valid_energy_result(inst, start, b_start, goal, res)
                else:
                    expected_fail = "insufficient_battery" if plain_reachable else "no_path"
                    _assert_not_found_shape(res, expected_fail)

                # outcome == "no_path" khi và chỉ khi BFS thuần không có đường trên lưới.
                assert (res.outcome == "no_path") == (not plain_reachable), (
                    f"Seed {seed}, algo={algo}, prune=({pm},{pd}): "
                    f"outcome={res.outcome}, plain_reachable={plain_reachable}"
                )

        # UCS và A* đồng nhất (found, cost) trên cả 4 tổ hợp; astar.expanded <= ucs.expanded.
        ref_ucs = results[("ucs", True, True)]
        observed_outcomes.add(ref_ucs.outcome)

        for pm, pd in PRUNE_COMBOS:
            r_ucs = results[("ucs", pm, pd)]
            r_astar = results[("astar", pm, pd)]
            assert (r_ucs.found, r_ucs.cost) == (ref_ucs.found, ref_ucs.cost), (
                f"Seed {seed}: UCS prune=({pm},{pd}) lệch ({r_ucs.found}, {r_ucs.cost}) "
                f"so với ({ref_ucs.found}, {ref_ucs.cost})"
            )
            assert (r_astar.found, r_astar.cost) == (ref_ucs.found, ref_ucs.cost), (
                f"Seed {seed}: A* prune=({pm},{pd}) lệch ({r_astar.found}, {r_astar.cost}) "
                f"so với UCS ({ref_ucs.found}, {ref_ucs.cost})"
            )
            assert r_astar.expanded <= r_ucs.expanded, (
                f"Seed {seed}, prune=({pm},{pd}): "
                f"A* expanded ({r_astar.expanded}) > UCS ({r_ucs.expanded})"
            )

        # BFS, DFS, Greedy đồng nhất found across all 4 combos và đồng nhất với UCS.
        for algo in ("bfs", "dfs", "greedy"):
            for pm, pd in PRUNE_COMBOS:
                assert results[(algo, pm, pd)].found == ref_ucs.found, (
                    f"Seed {seed}: {algo} prune=({pm},{pd}) lệch found so với UCS."
                )

        # states_generated với cả hai cắt tỉa <= không cắt tỉa cho các thuật toán có thứ tự duyệt
        # đơn điệu (BFS, UCS, Greedy, A*). Với DFS, cắt tỉa trội có thể đổi nhánh quay lui trên
        # chu trình (ví dụ seed 15) nên chỉ kiểm tra tính đúng/found trên cả 4 tổ hợp.
        for algo in ("bfs", "ucs", "greedy", "astar"):
            gen_pruned = results[(algo, True, True)].states_generated
            gen_unpruned = results[(algo, False, False)].states_generated
            assert gen_pruned <= gen_unpruned, (
                f"Seed {seed}, algo={algo}: states_generated(True,True)={gen_pruned} "
                f"> states_generated(False,False)={gen_unpruned}"
            )

        # Khi có lời giải, BFS không dùng nhiều hành động (moves + charges) hơn UCS.
        if ref_ucs.found:
            for pm, pd in PRUNE_COMBOS:
                r_bfs = results[("bfs", pm, pd)]
                r_ucs = results[("ucs", pm, pd)]
                assert r_bfs.moves is not None and r_ucs.moves is not None
                bfs_actions = r_bfs.moves + r_bfs.charge_minutes
                ucs_actions = r_ucs.moves + r_ucs.charge_minutes
                assert bfs_actions <= ucs_actions, (
                    f"Seed {seed}, prune=({pm},{pd}): BFS actions ({bfs_actions}) "
                    f"> UCS actions ({ucs_actions})"
                )

    # Bảo đảm tập 40 ca ngẫu nhiên thực sự bao phủ đủ cả 4 loại outcome.
    assert observed_outcomes == {
        "no_charge",
        "with_charge",
        "insufficient_battery",
        "no_path",
    }, f"Tập outcome quan sát được chưa đủ 4 loại: {observed_outcomes}"
