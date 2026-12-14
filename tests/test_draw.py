"""Kiểm thử các hàm vẽ thuần matplotlib trong ``ui/draw.py`` (MS04 §5)."""

from __future__ import annotations

import ast
import io
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.figure import Figure

from ui.draw import draw_gantt, draw_map
from warehouse.demo import BASE_STEPS
from warehouse.models import Instance
from warehouse.planner import plan_base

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
