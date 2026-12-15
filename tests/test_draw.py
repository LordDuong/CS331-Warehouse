"""Kiểm thử các hàm vẽ thuần matplotlib trong ``ui/draw.py`` (MS04 §5)."""

from __future__ import annotations

import ast
import io
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.figure import Figure

from ui.draw import draw_battery, draw_energy_path, draw_gantt, draw_map, draw_search_case
from ui.route_panel import instance_route_case, random_route_case, run_all_algorithms
from warehouse.demo import BASE_STEPS, ENERGY_STEPS
from warehouse.energy import energy_map_matrix
from warehouse.grid import Grid
from warehouse.models import Instance
from warehouse.planner import activity_segments, plan_base, plan_energy
from warehouse.search_energy import energy_search

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_ui_draw_does_not_import_streamlit() -> None:
    """Kiểm tra bằng AST rằng ``ui/draw.py`` không import ``streamlit`` dưới bất kỳ dạng nào."""
    draw_path = REPO_ROOT / "ui" / "draw.py"
    tree = ast.parse(draw_path.read_text(encoding="utf-8"), filename=str(draw_path))

    violations: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "streamlit" or alias.name.startswith("streamlit."):
                    violations.append(f"import {alias.name}")
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if module == "streamlit" or module.startswith("streamlit."):
                violations.append(f"from {module} import ...")
            if any(alias.name == "streamlit" for alias in node.names):
                violations.append(f"from {module} import streamlit")

    assert not violations, f"ui/draw.py không được import streamlit: {violations}"


def test_draw_map_demo_solved_and_renders_png(base_instance: Instance) -> None:
    """``draw_map`` trả về ``Figure`` hợp lệ, hàng 0 ở trên cùng và xuất PNG thành công."""
    plan = plan_base(base_instance)
    assert plan.status == "solved"

    routes = {
        f"Task {row.task_id} ({row.robot}, Slot {row.slot})": plan.routes[
            (row.robot, row.slot)
        ].cells
        for row in plan.timetable
        if row.activity == "task" and row.task_id is not None
    }
    fig = draw_map(base_instance, routes, highlight=((6, 6),), title="Bản đồ demo")
    try:
        assert isinstance(fig, Figure)
        ax = fig.axes[0]
        assert ax.get_ylim() == (float(len(base_instance.grid)), 0.0)
        assert ax.get_title() == "Bản đồ demo"
        assert ax.get_legend() is not None

        buf = io.BytesIO()
        fig.savefig(buf, format="png")
        assert len(buf.getvalue()) > 0
    finally:
        plt.close(fig)


def test_draw_map_infeasible_no_routes_and_with_stations(
    base_instance: Instance,
    energy_instance: Instance,
) -> None:
    """``draw_map`` hoạt động ổn định khi vô nghiệm, không có route, hoặc có trạm sạc."""
    step3 = next(s for s in BASE_STEPS if s.id == "base-3")
    infeasible_inst = step3.apply(base_instance)
    infeasible_plan = plan_base(infeasible_inst)
    assert infeasible_plan.status == "infeasible"

    outward_routes = {
        f"Task {t.id}": infeasible_plan.legs[("depot", t.id)].path
        for t in infeasible_inst.tasks
        if infeasible_plan.legs[("depot", t.id)].found
    }

    fig_infeas = draw_map(infeasible_inst, outward_routes)
    fig_plain = draw_map(base_instance, None)
    fig_stations = draw_map(energy_instance, None, title="Có trạm sạc K và L")
    try:
        assert isinstance(fig_infeas, Figure)
        assert isinstance(fig_plain, Figure)
        assert isinstance(fig_stations, Figure)
        assert fig_plain.axes[0].get_legend() is None
        station_texts = {t.get_text() for t in fig_stations.axes[0].texts}
        assert "K" in station_texts
        assert any("L" in text for text in station_texts)
    finally:
        plt.close(fig_infeas)
        plt.close(fig_plain)
        plt.close(fig_stations)


def test_draw_gantt_demo_solved_draws_only_task_bars(base_instance: Instance) -> None:
    """``draw_gantt`` vẽ đúng thanh cho các task, không vẽ dòng idle và có nhãn biên slot."""
    plan = plan_base(base_instance)
    assert plan.status == "solved"

    fig = draw_gantt(base_instance, plan)
    try:
        assert isinstance(fig, Figure)
        ax = fig.axes[0]
        assert ax.get_xlim() == (0.0, float(sum(base_instance.slots)))

        # Đúng 4 thanh barh cho 4 task (2 dòng idle không được vẽ thành bar)
        assert len(ax.containers) == 4

        texts = {text.get_text() for text in ax.texts}
        assert "Slot 1 (16 phút)" in texts
        assert "Slot 2 (12 phút)" in texts
        assert "Slot 3 (16 phút)" in texts
        assert "A (16′)" in texts
        assert "B (12′)" in texts
        assert "C (8′)" in texts
        assert "D (16′)" in texts

        buf = io.BytesIO()
        fig.savefig(buf, format="png")
        assert len(buf.getvalue()) > 0
    finally:
        plt.close(fig)


def test_draw_gantt_infeasible_and_timeout_without_crashing(base_instance: Instance) -> None:
    """``draw_gantt`` không bị lỗi khi kế hoạch vô nghiệm hoặc hết thời gian."""
    step3 = next(s for s in BASE_STEPS if s.id == "base-3")
    infeasible_inst = step3.apply(base_instance)
    infeasible_plan = plan_base(infeasible_inst)
    timeout_plan = plan_base(base_instance, time_limit_s=0)

    fig_infeas = draw_gantt(infeasible_inst, infeasible_plan)
    fig_timeout = draw_gantt(base_instance, timeout_plan)
    try:
        assert isinstance(fig_infeas, Figure)
        assert isinstance(fig_timeout, Figure)
        assert len(fig_infeas.axes[0].containers) == 0
        assert len(fig_timeout.axes[0].containers) == 0
    finally:
        plt.close(fig_infeas)
        plt.close(fig_timeout)


def test_draw_map_energy_layer_and_charge_points_step2_and_infeasible(
    energy_instance: Instance,
) -> None:
    """``draw_map`` hỗ trợ ``energy_layer`` và ``charge_points`` cho bước 2 khả thi và vô nghiệm."""
    plan = plan_energy(energy_instance)
    assert plan.status == "solved"

    grid = Grid.from_instance(energy_instance)
    active_cells = [s.cell for s in energy_instance.active_stations()]
    energy_layer = energy_map_matrix(grid, active_cells)

    routes = {}
    charge_points = []
    task_rows = {
        r.task_id: r for r in plan.timetable if r.activity == "task" and r.task_id is not None
    }
    for task in energy_instance.tasks:
        row = task_rows[task.id]
        routes[f"Task {task.id}"] = plan.routes[(row.robot, row.slot)].cells
    for row in plan.timetable:
        if row.activity == "charge":
            rt = plan.routes[(row.robot, row.slot)]
            routes[f"Sạc {row.station}"] = rt.cells
            assert rt.charge_at is not None
            charge_points.append(rt.cells[rt.charge_at])

    fig_solved = draw_map(
        energy_instance,
        routes,
        title="Bước 2 có lớp energy map",
        energy_layer=energy_layer,
        charge_points=charge_points,
    )

    step3 = next(s for s in ENERGY_STEPS if s.id == "energy-3")
    step4 = next(s for s in ENERGY_STEPS if s.id == "energy-4")
    inst_s3 = step3.apply(energy_instance)
    inst_s4 = step4.apply(energy_instance)
    layer_s4 = energy_map_matrix(Grid.from_instance(inst_s4), [])

    fig_s3 = draw_map(inst_s3, None, energy_layer=energy_layer)
    fig_s4 = draw_map(inst_s4, None, energy_layer=layer_s4)

    try:
        assert isinstance(fig_solved, Figure)
        assert isinstance(fig_s3, Figure)
        assert isinstance(fig_s4, Figure)
        assert len(fig_solved.axes) == 2  # bản đồ + thanh màu colorbar
        assert len(fig_s4.axes) == 1  # không có trạm bật -> không có thang màu hữu hạn

        texts_solved = {t.get_text() for t in fig_solved.axes[0].texts}
        assert "⚡" in texts_solved
        assert "K" in texts_solved
        assert any("L" in t for t in texts_solved)
        assert "0" in texts_solved
        assert "2" in texts_solved

        texts_s4 = {t.get_text() for t in fig_s4.axes[0].texts}
        assert "∞" in texts_s4

        for fig in (fig_solved, fig_s3, fig_s4):
            buf = io.BytesIO()
            fig.savefig(buf, format="png")
            assert len(buf.getvalue()) > 0
    finally:
        plt.close(fig_solved)
        plt.close(fig_s3)
        plt.close(fig_s4)


def test_draw_gantt_with_segments_step2_pre_post_and_infeasible(
    energy_instance: Instance,
    v1_regression_instance: Instance,
) -> None:
    """``draw_gantt(..., segments=...)`` vẽ đoạn sạc gạch chéo cho bước 2, pre/post và vô nghiệm."""
    plan = plan_energy(energy_instance)
    assert plan.status == "solved"
    segments = {
        (row.robot, row.slot): activity_segments(energy_instance, plan.legs, row)
        for row in plan.timetable
        if row.activity != "idle"
    }

    fig_step2 = draw_gantt(energy_instance, plan, segments=segments)

    plan_v1 = plan_energy(v1_regression_instance)
    assert plan_v1.status == "solved"
    segs_v1 = {
        (row.robot, row.slot): activity_segments(v1_regression_instance, plan_v1.legs, row)
        for row in plan_v1.timetable
        if row.activity != "idle"
    }
    fig_v1 = draw_gantt(v1_regression_instance, plan_v1, segments=segs_v1)

    step3 = next(s for s in ENERGY_STEPS if s.id == "energy-3")
    inst_infeas = step3.apply(energy_instance)
    plan_infeas = plan_energy(inst_infeas)
    assert plan_infeas.status == "infeasible"
    fig_infeas = draw_gantt(inst_infeas, plan_infeas, segments={})

    try:
        assert isinstance(fig_step2, Figure)
        ax2 = fig_step2.axes[0]
        texts2 = {t.get_text() for t in ax2.texts}
        assert "A (direct)" in texts2
        assert "B (direct)" in texts2
        assert "C (direct)" in texts2
        assert "D (direct)" in texts2
        assert "Sạc K" in texts2
        assert ax2.get_legend() is not None
        assert any(p.get_hatch() for p in ax2.patches)

        assert isinstance(fig_v1, Figure)
        assert any(p.get_hatch() for p in fig_v1.axes[0].patches)

        assert isinstance(fig_infeas, Figure)
        assert len(fig_infeas.axes[0].containers) == 0

        for fig in (fig_step2, fig_v1, fig_infeas):
            buf = io.BytesIO()
            fig.savefig(buf, format="png")
            assert len(buf.getvalue()) > 0
    finally:
        plt.close(fig_step2)
        plt.close(fig_v1)
        plt.close(fig_infeas)


def test_draw_battery_step2_refill_pre_post_and_infeasible(
    energy_instance: Instance,
    v1_regression_instance: Instance,
) -> None:
    """``draw_battery`` vẽ đúng mốc pin trung gian, μ, B_max, refill và không lỗi khi vô nghiệm."""
    plan = plan_energy(energy_instance)
    assert plan.status == "solved"
    fig_step2 = draw_battery(energy_instance, plan, plan.legs)

    step5 = next(s for s in ENERGY_STEPS if s.id == "energy-5")
    inst_refill = step5.apply(energy_instance)
    plan_refill = plan_energy(inst_refill)
    assert plan_refill.status == "solved"
    fig_refill = draw_battery(inst_refill, plan_refill, plan_refill.legs)

    plan_v1 = plan_energy(v1_regression_instance)
    assert plan_v1.status == "solved"
    fig_v1 = draw_battery(v1_regression_instance, plan_v1, plan_v1.legs)

    step3 = next(s for s in ENERGY_STEPS if s.id == "energy-3")
    inst_infeas = step3.apply(energy_instance)
    plan_infeas = plan_energy(inst_infeas)
    assert plan_infeas.status == "infeasible"
    fig_infeas = draw_battery(inst_infeas, plan_infeas, plan_infeas.legs)

    try:
        assert isinstance(fig_step2, Figure)
        ax = fig_step2.axes[0]
        assert ax.get_xlim() == (0.0, float(sum(energy_instance.slots)))
        robot_lines = [line for line in ax.lines if line.get_label().startswith(("R1", "R2"))]
        assert len(robot_lines) == 2

        # Kiểm tra robot sạc ở K trong Slot 2 đi qua các mốc (16,10) -> (18,8) -> (26,16) -> (28,14)
        all_line_points = [
            list(zip(line.get_xdata(), line.get_ydata(), strict=True)) for line in robot_lines
        ]
        assert any(
            (16, 10) in pts and (18, 8) in pts and (26, 16) in pts and (28, 14) in pts
            for pts in all_line_points
        )

        # Kiểm tra bước nhảy refill về 26 tại biên Slot 2 (t = 16)
        refill_lines = [
            line for line in fig_refill.axes[0].lines if line.get_label().startswith(("R1", "R2"))
        ]
        assert any(
            (16, 10) in list(zip(ln.get_xdata(), ln.get_ydata(), strict=True))
            and (16, 26) in list(zip(ln.get_xdata(), ln.get_ydata(), strict=True))
            for ln in refill_lines
        )

        assert isinstance(fig_v1, Figure)
        assert isinstance(fig_infeas, Figure)

        for fig in (fig_step2, fig_refill, fig_v1, fig_infeas):
            buf = io.BytesIO()
            fig.savefig(buf, format="png")
            assert len(buf.getvalue()) > 0
    finally:
        plt.close(fig_step2)
        plt.close(fig_refill)
        plt.close(fig_v1)
        plt.close(fig_infeas)


def test_draw_energy_path_all_four_outcomes(energy_instance: Instance) -> None:
    """``draw_energy_path`` trả về ``Figure`` hợp lệ với tiêu đề đúng cho cả 4 loại kết luận."""
    goal_a = energy_instance.point_cell("A")
    res_charge = energy_search(energy_instance, energy_instance.depot, 5, goal_a, "astar")
    assert res_charge.outcome == "with_charge"
    assert res_charge.cost == 19
    assert res_charge.charge_minutes == 7

    res_direct = energy_search(energy_instance, energy_instance.depot, 26, goal_a, "astar")
    assert res_direct.outcome == "no_charge"

    step4 = next(s for s in ENERGY_STEPS if s.id == "energy-4")
    inst_no_st = step4.apply(energy_instance)
    res_insuff = energy_search(inst_no_st, inst_no_st.depot, 5, goal_a, "astar")
    assert res_insuff.outcome == "insufficient_battery"

    res_no_path = energy_search(energy_instance, energy_instance.depot, 26, (0, 0), "astar")
    assert res_no_path.outcome == "no_path"

    fig_charge = draw_energy_path(energy_instance, res_charge)
    fig_direct = draw_energy_path(energy_instance, res_direct)
    fig_insuff = draw_energy_path(inst_no_st, res_insuff)
    fig_no_path = draw_energy_path(energy_instance, res_no_path)

    try:
        assert "Tới được nhờ sạc" in fig_charge.axes[0].get_title()
        assert "19" in fig_charge.axes[0].get_title()
        assert "7" in fig_charge.axes[0].get_title()
        assert "⚡" in {t.get_text() for t in fig_charge.axes[0].texts}

        assert "Tới được, không cần sạc" in fig_direct.axes[0].get_title()
        assert "8" in fig_direct.axes[0].get_title()
        assert "⚡" not in {t.get_text() for t in fig_direct.axes[0].texts}

        assert "Có đường nhưng không đủ pin" in fig_insuff.axes[0].get_title()
        assert "Không có đường" in fig_no_path.axes[0].get_title()

        for fig in (fig_charge, fig_direct, fig_insuff, fig_no_path):
            buf = io.BytesIO()
            fig.savefig(buf, format="png")
            assert len(buf.getvalue()) > 0
    finally:
        plt.close(fig_charge)
        plt.close(fig_direct)
        plt.close(fig_insuff)
        plt.close(fig_no_path)


def test_draw_search_case_small_and_large_styling(base_instance: Instance) -> None:
    """``draw_search_case`` vẽ đúng kiểu lưới nhỏ (có số 5, marker) và lưới 50×50 (MS14 §4.1)."""
    small_case = instance_route_case(
        base_instance, base_instance.depot, base_instance.point_cell("A")
    )
    small_res = run_all_algorithms(small_case)
    fig_small = draw_search_case(
        small_case,
        {
            "BFS: 4 bước / 12 phút": small_res["bfs"].path,
            "A*: 8 bước / 8 phút": small_res["astar"].path,
        },
    )

    large_case = random_route_case(50, 0.3, True, 501300)
    large_res = run_all_algorithms(large_case)
    fig_large = draw_search_case(
        large_case,
        {
            "BFS: 35 bước / 63 phút": large_res["bfs"].path,
            "A*: 39 bước / 51 phút": large_res["astar"].path,
        },
    )

    try:
        ax_small = fig_small.axes[0]
        assert ax_small.get_ylim() == (float(len(base_instance.grid)), 0.0)
        assert "5" in {t.get_text() for t in ax_small.texts}
        assert ax_small.get_legend() is not None
        assert all(line.get_marker() == "o" for line in ax_small.lines)

        ax_large = fig_large.axes[0]
        assert ax_large.get_ylim() == (50.0, 0.0)
        assert len(ax_large.texts) <= len(large_case.point_labels)
        assert fig_large.get_figwidth() <= 8.5
        assert len(ax_large.get_xticks()) == 10  # 0, 5, ..., 45
        assert all(line.get_marker() in ("None", "none", "", None) for line in ax_large.lines)

        for fig in (fig_small, fig_large):
            buf = io.BytesIO()
            fig.savefig(buf, format="png")
            assert len(buf.getvalue()) > 0
    finally:
        plt.close(fig_small)
        plt.close(fig_large)


def test_draw_map_with_robot_positions_overlapping_and_separate(base_instance: Instance) -> None:
    """``draw_map(..., robot_positions=...)`` vẽ đủ nhãn robot khi trùng ô và khi tách ô (§4.5)."""
    fig_same = draw_map(
        base_instance,
        None,
        robot_positions={"R1": (3, 4), "R2": (3, 4)},
        title="Phút 0",
    )
    fig_split = draw_map(
        base_instance,
        None,
        robot_positions={"R1": (7, 4), "R2": (7, 8)},
        title="Phút 8",
    )
    try:
        for fig in (fig_same, fig_split):
            texts = {t.get_text() for t in fig.axes[0].texts}
            assert "R1" in texts
            assert "R2" in texts
            buf = io.BytesIO()
            fig.savefig(buf, format="png")
            assert len(buf.getvalue()) > 0
    finally:
        plt.close(fig_same)
        plt.close(fig_split)
