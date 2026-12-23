"""Kiểm thử cầu nối JSON ``web/bridge.py`` trên CPython (MS15 §4.2, §5)."""

from __future__ import annotations

import json
from typing import Any

import pytest

from ui.timeline import robot_positions
from warehouse import generator, instance_io
from warehouse.demo import BASE_STEPS, ENERGY_STEPS, base_default, energy_default
from warehouse.models import Instance
from warehouse.planner import plan_base
from warehouse.search import manhattan
from web import bridge


def _position_at_minute(robot_events: list[dict[str, Any]], minute: int) -> tuple[int, int]:
    """Tra cứu tọa độ của robot tại phút ``minute``: sự kiện cuối cùng có ``t ≤ minute``."""
    last_cell = robot_events[0]["cell"]
    for ev in robot_events:
        if ev["t"] <= minute:
            last_cell = ev["cell"]
        else:
            break
    return (int(last_cell[0]), int(last_cell[1]))


def _assert_events_invariants(instance: Instance, mode: str, data: dict[str, Any]) -> None:
    """Kiểm tra đủ 6 bất biến của trường ``events`` trên một kế hoạch đã giải (MS15 §4.2.1)."""
    assert data["status"] == "solved"
    assert data["horizon"] == sum(instance.slots)

    events_map: dict[str, list[dict[str, Any]]] = data["events"]
    assert set(events_map) == {r.id for r in instance.robots}

    row_by_key = {(row["robot"], row["slot"]): row for row in data["timetable"]}
    depot = [instance.depot[0], instance.depot[1]]
    mu = instance.energy.mu if (mode == "energy" and instance.energy is not None) else None
    station_cells = (
        {s.id: [s.cell[0], s.cell[1]] for s in instance.energy.stations}
        if instance.energy is not None
        else {}
    )

    for robot in instance.robots:
        evs = events_map[robot.id]
        assert evs, f"Robot {robot.id} không có sự kiện nào."

        # 1. Thời điểm không bao giờ giảm
        times = [ev["t"] for ev in evs]
        assert times == sorted(times), f"Thời điểm giảm ở robot {robot.id}: {times}"

        # 5. Mức pin luôn >= mu ở mọi sự kiện (với Base thì luôn là None)
        for ev in evs:
            if mode == "base":
                assert ev["battery"] is None
            else:
                assert ev["battery"] is not None
                assert mu is not None and ev["battery"] >= mu

        # Kiểm tra từng slot
        for slot in range(1, instance.m + 1):
            t_start = instance.slot_start(slot)
            t_end_limit = instance.slot_end(slot)
            slot_evs = [ev for ev in evs if ev["slot"] == slot]
            assert slot_evs, f"Thiếu sự kiện ở ({robot.id}, slot {slot})."

            # 3. Mọi sự kiện của slot j thỏa T_j <= t <= T_j + L_j
            for ev in slot_evs:
                assert t_start <= ev["t"] <= t_end_limit

            assert slot_evs[0]["phase"] == "start"
            assert slot_evs[0]["t"] == t_start
            assert slot_evs[0]["cell"] == depot

            row = row_by_key[(robot.id, slot)]
            if row["activity"] == "idle":
                assert len(slot_evs) == 1
                continue

            # 2. Các ô move/pickup liên tiếp là 4-láng giềng (tính từ ô start)
            prev_cell = tuple(slot_evs[0]["cell"])
            for ev in slot_evs[1:]:
                if ev["phase"] in ("move", "pickup"):
                    cur_cell = tuple(ev["cell"])
                    assert manhattan(prev_cell, cur_cell) == 1, (
                        f"Bước không phải 4-láng giềng ở ({robot.id}, slot {slot}): "
                        f"{prev_cell} -> {cur_cell}"
                    )
                    prev_cell = cur_cell

            # 4. Sự kiện "end" có t == row.end, cell == depot, battery == row.battery_end
            assert slot_evs[-1]["phase"] == "end"
            assert slot_evs[-1]["t"] == row["end"]
            assert slot_evs[-1]["cell"] == depot
            assert slot_evs[-1]["battery"] == row["battery_end"]

            # 6. Sự kiện "charge" chỉ xảy ra trên ô trạm sạc của dòng đó
            charge_evs = [ev for ev in slot_evs if ev["phase"] == "charge"]
            assert len(charge_evs) == row["charge_minutes"]
            if charge_evs:
                expected_station_cell = station_cells[row["station"]]
                for ev in charge_evs:
                    assert ev["cell"] == expected_station_cell


def test_every_public_bridge_function_returns_valid_json_with_ok() -> None:
    """Mọi hàm công khai trong ``web/bridge.py`` trả về JSON hợp lệ có khóa ``ok``."""
    base_json = instance_io.dumps(base_default())
    energy_json = instance_io.dumps(energy_default())
    case_json = json.dumps(
        {
            "grid": list(base_default().grid),
            "terrain": dict(base_default().terrain),
            "cost": dict(base_default().cost),
            "start": [3, 4],
            "goal": [7, 4],
        }
    )

    raw_outputs = [
        bridge.demo_catalog(),
        bridge.check_instance(base_json),
        bridge.plan(base_json, "base", "astar", "bt_mrv_fc", 10.0),
        bridge.compare_search(case_json, True),
        bridge.random_search_case(10, 0.1, False, 100100, False),
        bridge.random_instance("base", 0, 10, 6, 2, 3, 0),
        bridge.energy_path(energy_json, 3, 4, 5, 7, 4, "astar", True, True, 26),
        bridge.energy_layer(energy_json),
    ]
    for raw in raw_outputs:
        assert isinstance(raw, str)
        parsed = json.loads(raw)
        assert isinstance(parsed, dict)
        assert parsed["ok"] is True

    # Lỗi trả về {"ok": false, "error": ...}, không ném ngoại lệ ra ngoài
    err_outputs = [
        bridge.check_instance("{invalid"),
        bridge.plan(base_json, "unknown_mode", "astar", "bt_mrv_fc", 10.0),
        bridge.plan(base_json, "base", "bad_algo", "bt_mrv_fc", 10.0),
        bridge.compare_search("not-json", False),
        bridge.random_instance("bad_kind", 0, 10, 4, 2, 3, 0),
        bridge.energy_path(base_json, 3, 4, 5, 7, 4, "astar", True, True, 26),
        bridge.energy_layer("{bad"),
    ]
    for raw in err_outputs:
        parsed = json.loads(raw)
        assert parsed["ok"] is False
        assert isinstance(parsed["error"], str) and parsed["error"]


def test_demo_catalog_contains_6_base_and_7_energy_steps() -> None:
    """``demo_catalog`` trả về đúng 6 bước Base và 7 bước Base + pin hợp lệ."""
    data = json.loads(bridge.demo_catalog())
    assert data["ok"] is True
    assert len(data["base"]["steps"]) == 6 == len(BASE_STEPS)
    assert len(data["energy"]["steps"]) == 7 == len(ENERGY_STEPS)

    for section in ("base", "energy"):
        assert instance_io.from_dict(data[section]["instance"]) is not None
        for step in data[section]["steps"]:
            for key in (
                "id",
                "title",
                "note",
                "expect_status",
                "expect_code",
                "expect_tasks",
                "expect_no_stations",
                "instance",
            ):
                assert key in step
            assert instance_io.from_dict(step["instance"]) is not None


@pytest.mark.parametrize("method", ["bt", "bt_mrv", "bt_mrv_fc"])
def test_plan_reproduces_all_base_demo_steps_and_invariants(method: str) -> None:
    """``plan`` tái lập đúng kỳ vọng của 6 bước Base với cả 3 phương pháp CSP và bất biến events."""
    catalog = json.loads(bridge.demo_catalog())
    for step in catalog["base"]["steps"]:
        inst_json = json.dumps(step["instance"], ensure_ascii=False)
        res = json.loads(bridge.plan(inst_json, "base", "astar", method, 10.0))
        assert res["ok"] is True
        assert res["algo"] == "astar"
        assert res["leg_quality"]["optimal"] is True
        assert "algo_fallback" not in res
        assert res["status"] == step["expect_status"]

        if step["expect_code"] is not None:
            assert res["diagnosis"] is not None
            assert res["diagnosis"]["code"] == step["expect_code"]
            assert res["diagnosis"]["tasks"] == step["expect_tasks"]
        else:
            assert res["diagnosis"] is None
            assert len(res["checks"]) == 6
            assert all(chk["ok"] for chk in res["checks"])
            inst = instance_io.from_dict(step["instance"])
            _assert_events_invariants(inst, "base", res)


def test_plan_reproduces_all_energy_demo_steps_and_invariants() -> None:
    """``plan`` tái lập đúng kỳ vọng của 7 bước Base + pin với ``bt_mrv_fc`` và bất biến events."""
    catalog = json.loads(bridge.demo_catalog())
    for step in catalog["energy"]["steps"]:
        inst_json = json.dumps(step["instance"], ensure_ascii=False)
        res = json.loads(bridge.plan(inst_json, "energy", "astar", "bt_mrv_fc", 10.0))
        assert res["ok"] is True
        assert res["algo"] == "astar"
        assert res["leg_quality"]["optimal"] is True
        assert "algo_fallback" not in res
        assert res["status"] == step["expect_status"]
        assert res["checks"] == []

        if step["expect_code"] is not None:
            assert res["diagnosis"] is not None
            assert res["diagnosis"]["code"] == step["expect_code"]
            assert res["diagnosis"]["tasks"] == step["expect_tasks"]
            assert res["diagnosis"]["no_stations"] == step["expect_no_stations"]
        else:
            assert res["diagnosis"] is None
            inst = instance_io.from_dict(step["instance"])
            _assert_events_invariants(inst, "energy", res)


def test_plan_energy_keeps_requested_algo() -> None:
    """Chế độ ``energy`` luôn chạy đúng thuật toán người dùng chọn kèm ``leg_quality`` (C12/C17)."""
    catalog = json.loads(bridge.demo_catalog())
    step1_json = json.dumps(catalog["energy"]["steps"][0]["instance"], ensure_ascii=False)

    bfs_res = json.loads(bridge.plan(step1_json, "energy", "bfs", "bt_mrv_fc", 10.0))
    assert bfs_res["ok"] is True
    assert "algo_fallback" not in bfs_res
    assert bfs_res["algo"] == "bfs"
    assert bfs_res["leg_quality"]["optimal"] is False
    assert bfs_res["leg_quality"]["extra_minutes"] == 16
    assert bfs_res["status"] == "infeasible"
    assert bfs_res["diagnosis"]["code"] == "task_time_or_base"
    assert bfs_res["diagnosis"]["tasks"] == ["A", "D"]

    for opt in ("ucs", "astar"):
        res = json.loads(bridge.plan(step1_json, "energy", opt, "bt_mrv_fc", 10.0))
        assert res["ok"] is True
        assert res["algo"] == opt
        assert res["leg_quality"]["optimal"] is True
        assert res["status"] == "solved"


def test_compare_plan_algorithms_on_energy_demo() -> None:
    """compare_plan_algorithms trả về 5 dòng đúng thứ tự, đủ routes và an toàn JSON (MS16 §4.7)."""
    energy_json = instance_io.dumps(energy_default())
    raw = bridge.compare_plan_algorithms(energy_json, "energy", "bt_mrv_fc", 10.0)
    res = json.loads(raw)
    assert res["ok"] is True
    assert res["mode"] == "energy"
    assert res["method"] == "bt_mrv_fc"
    assert [r["algo"] for r in res["rows"]] == ["bfs", "dfs", "ucs", "greedy", "astar"]
    assert set(res["routes"].keys()) == {"bfs", "dfs", "ucs", "greedy", "astar"}
    assert res["optimal_round_trips"] == {"A": 16, "B": 12, "C": 8, "D": 16}

    by_algo = {r["algo"]: r for r in res["rows"]}
    assert by_algo["ucs"]["status"] == "solved"
    assert by_algo["astar"]["status"] == "solved"
    assert by_algo["bfs"]["status"] == "infeasible"
    assert by_algo["dfs"]["status"] == "infeasible"
    assert by_algo["greedy"]["status"] == "infeasible"
    assert json.loads(json.dumps(res, ensure_ascii=False)) == res


def test_compare_energy_paths_reproduces_1b_table() -> None:
    """compare_energy_paths tái lập bảng 1b (§11.1) tại b0 = 5 và b0 = 12."""
    inst = energy_default()
    energy_json = instance_io.dumps(inst)
    sr, sc = inst.depot
    gr, gc = inst.task("A").pickup

    res5 = json.loads(bridge.compare_energy_paths(energy_json, sr, sc, 5, gr, gc, True, True, 26))
    assert res5["ok"] is True
    assert [r["algo"] for r in res5["rows"]] == ["bfs", "dfs", "ucs", "greedy", "astar"]
    for row in res5["rows"]:
        assert row["outcome"] == "with_charge"
        assert row["cost"] == 19
        assert row["charge_minutes"] == 7

    res12 = json.loads(bridge.compare_energy_paths(energy_json, sr, sc, 12, gr, gc, True, True, 26))
    assert res12["ok"] is True
    by_algo = {r["algo"]: r for r in res12["rows"]}
    assert (by_algo["bfs"]["outcome"], by_algo["bfs"]["cost"]) == ("no_charge", 12)
    assert (by_algo["dfs"]["outcome"], by_algo["dfs"]["cost"]) == ("with_charge", 21)
    assert (by_algo["greedy"]["outcome"], by_algo["greedy"]["cost"]) == ("no_charge", 12)
    assert (by_algo["ucs"]["outcome"], by_algo["ucs"]["cost"]) == ("no_charge", 8)
    assert (by_algo["astar"]["outcome"], by_algo["astar"]["cost"]) == ("no_charge", 8)


def test_events_spot_values_and_base_timeline_agreement() -> None:
    """Kiểm tra điểm neo Base, energy-2 và khớp ``ui.timeline.robot_positions`` phút 0..44."""
    base_inst = base_default()
    base_res = json.loads(
        bridge.plan(instance_io.dumps(base_inst), "base", "astar", "bt_mrv_fc", 10.0)
    )
    assert base_res["status"] == "solved"
    assert base_res["horizon"] == 44

    # Điểm neo Base demo: R1 tại A (7,4) ở t=8 và tại B (5,8) ở t=22
    assert _position_at_minute(base_res["events"]["R1"], 8) == (7, 4)
    assert _position_at_minute(base_res["events"]["R1"], 22) == (5, 8)

    # Đối chiếu chéo với ui.timeline.robot_positions trên mọi phút 0..44
    base_plan = plan_base(base_inst, algo="astar", method="bt_mrv_fc", time_limit_s=10.0)
    for minute in range(45):
        expected = robot_positions(base_inst, base_plan, minute)
        actual = {
            robot.id: _position_at_minute(base_res["events"][robot.id], minute)
            for robot in base_inst.robots
        }
        assert actual == expected, f"Sai lệch vị trí ở phút {minute}: {actual} != {expected}"

    # Điểm neo energy-2: R1 ở slot 2 sạc tại K (1,4)
    energy_inst = energy_default()
    energy_res = json.loads(
        bridge.plan(instance_io.dumps(energy_inst), "energy", "astar", "bt_mrv_fc", 10.0)
    )
    assert energy_res["status"] == "solved"
    r1_slot2 = [ev for ev in energy_res["events"]["R1"] if ev["slot"] == 2]

    arrive_k = next(ev for ev in r1_slot2 if ev["phase"] == "move" and ev["cell"] == [1, 4])
    assert arrive_k["t"] == 18
    assert arrive_k["battery"] == 8

    charge_evs = [ev for ev in r1_slot2 if ev["phase"] == "charge"]
    assert len(charge_evs) == 8
    assert charge_evs[-1]["t"] == 26
    assert charge_evs[-1]["battery"] == 16

    end_ev = r1_slot2[-1]
    assert end_ev["phase"] == "end"
    assert end_ev["t"] == 28
    assert end_ev["cell"] == [3, 4]
    assert end_ev["battery"] == 14


def test_events_invariants_on_random_energy_instances_seeds_0_to_29() -> None:
    """Kiểm tra đủ 6 bất biến của ``events`` trên các ca giải được của seed 0..29 (refill T/F)."""
    solved_count = 0
    for seed in range(30):
        n_stations = 1 + seed % 2
        for refill in (False, True):
            inst = generator.energy_instance(
                seed,
                n_stations=n_stations,
                b_max_factor=0.8,
                refill=refill,
            )
            res = json.loads(
                bridge.plan(instance_io.dumps(inst), "energy", "astar", "bt_mrv_fc", 5.0)
            )
            assert res["ok"] is True
            if res["status"] == "solved":
                _assert_events_invariants(inst, "energy", res)
                solved_count += 1
    assert solved_count > 0


def test_compare_search_numbers_and_trace_counts() -> None:
    """``compare_search`` khớp số bảng MS14, số sự kiện trace §4.1 và thứ tự 5 thuật toán."""
    inst = base_default()
    demo_case = json.dumps(
        {
            "grid": list(inst.grid),
            "terrain": dict(inst.terrain),
            "cost": dict(inst.cost),
            "start": [3, 4],
            "goal": [7, 4],
        }
    )
    plain = json.loads(bridge.compare_search(demo_case, False))
    traced = json.loads(bridge.compare_search(demo_case, True))

    assert plain["ok"] is True and traced["ok"] is True
    assert list(plain["results"].keys()) == ["bfs", "dfs", "ucs", "greedy", "astar"]
    assert list(traced["results"].keys()) == ["bfs", "dfs", "ucs", "greedy", "astar"]

    # Số chuẩn MS14 cho depot -> A: BFS 4/12/11, A* 8/8/14
    bfs_r = traced["results"]["bfs"]
    assert (bfs_r["moves"], bfs_r["cost"], bfs_r["expanded"]) == (4, 12, 11)
    astar_r = traced["results"]["astar"]
    assert (astar_r["moves"], astar_r["cost"], astar_r["expanded"]) == (8, 8, 14)

    # Số sự kiện expand/push chuẩn §4.1
    expected_counts = {
        "bfs": (11, 13),
        "dfs": (7, 9),
        "ucs": (21, 23),
        "greedy": (5, 8),
        "astar": (14, 19),
    }
    for algo, (exp_e, exp_p) in expected_counts.items():
        p_res = plain["results"][algo]
        t_res = traced["results"][algo]
        assert "trace" not in p_res
        assert t_res["found"] == p_res["found"]
        assert t_res["path"] == p_res["path"]
        assert t_res["moves"] == p_res["moves"]
        assert t_res["cost"] == p_res["cost"]
        assert t_res["expanded"] == p_res["expanded"]
        expands = [ev for ev in t_res["trace"] if ev[0] == "expand"]
        pushes = [ev for ev in t_res["trace"] if ev[0] == "push"]
        assert (len(expands), len(pushes)) == (exp_e, exp_p)

    # Seed 100100 (Exp 1): BFS 5/5/44
    rand_case = json.loads(bridge.random_search_case(10, 0.1, False, 100100, False))
    assert rand_case["ok"] is True
    assert rand_case["case"]["start"] == [3, 2]
    assert rand_case["case"]["goal"] == [3, 7]
    rand_res = json.loads(bridge.compare_search(json.dumps(rand_case["case"]), False))
    assert rand_res["ok"] is True
    rand_bfs = rand_res["results"]["bfs"]
    assert (rand_bfs["moves"], rand_bfs["cost"], rand_bfs["expanded"]) == (5, 5, 44)


def test_compare_search_seed_201200_passes_skip_events() -> None:
    """``compare_search(..., True)`` trên seed 201200 truyền đúng 31 skip cho DFS và 4 cho A*."""
    case_resp = json.loads(bridge.random_search_case(20, 0.2, True, 201200, False))
    assert case_resp["ok"] is True

    res = json.loads(bridge.compare_search(json.dumps(case_resp["case"]), True))
    assert res["ok"] is True

    dfs_skips = sum(1 for ev in res["results"]["dfs"]["trace"] if ev[0] == "skip")
    astar_skips = sum(1 for ev in res["results"]["astar"]["trace"] if ev[0] == "skip")
    ucs_skips = sum(1 for ev in res["results"]["ucs"]["trace"] if ev[0] == "skip")
    bfs_skips = sum(1 for ev in res["results"]["bfs"]["trace"] if ev[0] == "skip")

    assert dfs_skips == 31
    assert astar_skips == 4
    assert ucs_skips == 0
    assert bfs_skips == 0


def test_random_instance_matches_generator() -> None:
    """``random_instance`` gọi đúng bộ sinh và khớp ``instance_io.to_dict``."""
    res = json.loads(bridge.random_instance("base", 0, 10, 6, 2, 3, 0))
    assert res["ok"] is True
    expected = instance_io.to_dict(generator.base_instance(0, size=10))
    assert res["instance"] == expected

    res_e = json.loads(bridge.random_instance("energy", 3, 10, 4, 2, 3, 2))
    assert res_e["ok"] is True
    expected_e = instance_io.to_dict(
        generator.energy_instance(3, size=10, n_tasks=4, n_robots=2, n_slots=3, n_stations=2)
    )
    assert res_e["instance"] == expected_e


def test_energy_path_defaults_on_energy_demo() -> None:
    """``energy_path`` mặc định trên kho pin (depot, pin 5 → A, A*, 2 cắt tỉa): 19 phút, sạc 7."""
    energy_json = instance_io.dumps(energy_default())
    res = json.loads(bridge.energy_path(energy_json, 3, 4, 5, 7, 4, "astar", True, True, 26))
    assert res["ok"] is True
    assert res["found"] is True
    assert res["outcome"] == "with_charge"
    assert res["cost"] == 19
    assert res["charge_minutes"] == 7
    assert res["path"][0] == [3, 4]
    assert res["path"][-1] == [7, 4]
    assert res["states"][0] == [[3, 4], 5]


def test_energy_layer_returns_matrix() -> None:
    """``energy_layer`` trả về ma trận năng lượng khớp kích thước lưới và 0 tại trạm K bật."""
    inst = energy_default()
    res = json.loads(bridge.energy_layer(instance_io.dumps(inst)))
    assert res["ok"] is True
    matrix = res["matrix"]
    assert len(matrix) == len(inst.grid)
    assert len(matrix[0]) == len(inst.grid[0])
    assert matrix[1][4] == 0  # trạm K đang bật tại (1, 4)
    assert matrix[0][0] is None  # kệ hàng


def test_check_instance_rejects_pickup_on_shelf() -> None:
    """``check_instance`` trả về đúng thông điệp của bộ nạp khi ô pickup đặt lên kệ."""
    bad = instance_io.to_dict(base_default())
    bad["tasks"][0]["pickup"] = [0, 0]  # (0, 0) là kệ '#'
    res = json.loads(bridge.check_instance(json.dumps(bad)))
    assert res["ok"] is False
    expected_errors = instance_io.validate(bad)
    assert expected_errors
    assert res["error"] == "\n".join(expected_errors)


def test_explain_sentences_for_base_default_base3_and_energy6a() -> None:
    """``explain`` sinh đúng câu giải thích cho Base mặc định, bước base-3 và bước energy-6a."""
    catalog = json.loads(bridge.demo_catalog())

    # 1. Base mặc định: 4 dòng assignment, dòng cho A chứa "16"
    base_res = json.loads(
        bridge.plan(
            json.dumps(catalog["base"]["instance"]),
            "base",
            "astar",
            "bt_mrv_fc",
            10.0,
        )
    )
    assignments = [item["text"] for item in base_res["explain"] if item["kind"] == "assignment"]
    assert len(assignments) == 4
    line_a = next(text for text in assignments if text.startswith("A "))
    assert "16" in line_a
    summaries = [item["text"] for item in base_res["explain"] if item["kind"] == "summary"]
    assert len(summaries) == 1
    assert "Feasible" in summaries[0]

    # 2. Bước base-3 (Slot 1 = 15): có dòng reason chứa "A" và "15"
    step_base3 = next(s for s in catalog["base"]["steps"] if s["id"] == "base-3")
    res_base3 = json.loads(
        bridge.plan(json.dumps(step_base3["instance"]), "base", "astar", "bt_mrv_fc", 10.0)
    )
    reasons_base3 = [item["text"] for item in res_base3["explain"] if item["kind"] == "reason"]
    assert any("A" in text and "15" in text for text in reasons_base3)

    # 3. Bước energy-6a: dòng reason nhắc tới chẩn đoán bước 4
    step_6a = next(s for s in catalog["energy"]["steps"] if s["id"] == "energy-6a")
    res_6a = json.loads(
        bridge.plan(json.dumps(step_6a["instance"]), "energy", "astar", "bt_mrv_fc", 10.0)
    )
    reasons_6a = [item["text"] for item in res_6a["explain"] if item["kind"] == "reason"]
    assert any("Step 4" in text for text in reasons_6a)
