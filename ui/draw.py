"""Hàm vẽ bản đồ lưới và biểu đồ Gantt thuần matplotlib — không phụ thuộc Streamlit (§15, §9)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from warehouse.models import Cell, Instance, Plan

ROUTE_COLORS: tuple[str, ...] = (
    "#2563EB",  # xanh dương
    "#EA580C",  # cam
    "#059669",  # xanh lá
    "#9333EA",  # tím
    "#DC2626",  # đỏ
    "#0891B2",  # xanh ngọc
    "#CA8A04",  # vàng đất
    "#DB2777",  # hồng đậm
)

_TERRAIN_FILL: dict[str, str] = {
    "shelf": "#475569",  # đá phiến tối (kệ hàng)
    "slow": "#F6C873",  # vàng hổ phách (ô chậm)
    "normal": "#FFFFFF",  # trắng (ô thường)
}

_GRID_EDGE = "#CBD5E1"


def task_color_map(instance: Instance) -> dict[str, str]:
    """Ánh xạ mỗi mã task sang một màu cố định dùng chung giữa bản đồ và Gantt."""
    return {
        task.id: ROUTE_COLORS[idx % len(ROUTE_COLORS)] for idx, task in enumerate(instance.tasks)
    }


def draw_map(
    instance: Instance,
    routes: Mapping[str, Sequence[Cell]] | None = None,
    *,
    highlight: Iterable[Cell] = (),
    title: str | None = None,
) -> Figure:
    """Vẽ lưới kho 2D cùng depot, ô lấy hàng, trạm sạc và các lộ trình (đặc tả §15, §9).

    Hàng 0 nằm ở phía trên. Hàm thuần matplotlib, luôn trả về ``Figure`` và không gọi
    ``plt.show()``.
    """
    height = len(instance.grid)
    width = len(instance.grid[0]) if height > 0 else 0

    fig_w = max(5.2, min(9.2, width * 0.68 + 1.4))
    fig_h = max(4.4, min(8.2, height * 0.66 + 1.3))
    fig = Figure(figsize=(fig_w, fig_h), dpi=120)
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)

    pickup_by_cell: dict[Cell, list[str]] = {}
    for task in instance.tasks:
        pickup_by_cell.setdefault(task.pickup, []).append(task.id)

    station_by_cell: dict[Cell, tuple[str, bool]] = {}
    if instance.energy is not None:
        for station in instance.energy.stations:
            station_by_cell[station.cell] = (station.id, station.active)

    slow_cost = instance.cost.get("slow", 5)

    # 1. Vẽ nền từng ô lưới theo loại địa hình
    for row_idx, row_str in enumerate(instance.grid):
        for col_idx, ch in enumerate(row_str):
            kind = instance.terrain.get(ch, "normal")
            cell: Cell = (row_idx, col_idx)
            facecolor = _TERRAIN_FILL.get(kind, "#FFFFFF")

            if cell == instance.depot:
                facecolor = "#DBEAFE"
            elif cell in pickup_by_cell:
                facecolor = "#DCFCE7"
            elif cell in station_by_cell:
                _, active = station_by_cell[cell]
                facecolor = "#EDE9FE" if active else "#F1F5F9"

            ax.add_patch(
                Rectangle(
                    (col_idx, row_idx),
                    1.0,
                    1.0,
                    facecolor=facecolor,
                    edgecolor=_GRID_EDGE,
                    linewidth=0.85,
                    zorder=1,
                )
            )

            if kind == "slow":
                ax.text(
                    col_idx + 0.5,
                    row_idx + 0.5,
                    str(slow_cost),
                    ha="center",
                    va="center",
                    fontsize=8.5,
                    fontweight="bold",
                    color="#92400E",
                    zorder=2,
                )

    # 2. Vẽ các lộ trình đi qua tâm ô với độ lệch nhỏ để không đè khuất nhau
    valid_routes: list[tuple[str, Sequence[Cell]]] = []
    if routes:
        for label, cells in routes.items():
            if cells:
                valid_routes.append((label, cells))

    n_routes = len(valid_routes)
    offset_step = min(0.08, 0.26 / max(n_routes - 1, 1)) if n_routes > 1 else 0.0

    for idx, (label, cells) in enumerate(valid_routes):
        delta = (idx - (n_routes - 1) / 2.0) * offset_step
        xs = [col + 0.5 + delta for (_row, col) in cells]
        ys = [row + 0.5 + delta for (row, _col) in cells]
        color = ROUTE_COLORS[idx % len(ROUTE_COLORS)]
        ax.plot(
            xs,
            ys,
            color=color,
            linewidth=2.3,
            alpha=0.88,
            marker="o",
            markersize=3.2,
            label=label,
            zorder=4,
        )

    # 3. Nhấn mạnh các ô được đánh dấu nổi bật (ví dụ ô vừa chỉnh sửa)
    for cell in highlight:
        h_row, h_col = cell
        if 0 <= h_row < height and 0 <= h_col < width:
            ax.add_patch(
                Rectangle(
                    (h_col + 0.04, h_row + 0.04),
                    0.92,
                    0.92,
                    facecolor="none",
                    edgecolor="#EF4444",
                    linewidth=2.2,
                    linestyle="--",
                    zorder=5,
                )
            )

    # 4. Nhãn depot, ô lấy hàng và trạm sạc (vẽ trên cùng để luôn đọc rõ)
    d_row, d_col = instance.depot
    ax.add_patch(
        Rectangle(
            (d_col + 0.03, d_row + 0.03),
            0.94,
            0.94,
            facecolor="none",
            edgecolor="#2563EB",
            linewidth=1.5,
            zorder=5,
        )
    )
    ax.text(
        d_col + 0.5,
        d_row + 0.5,
        "0\nDepot",
        ha="center",
        va="center",
        fontsize=7.8,
        fontweight="bold",
        color="#1E3A8A",
        bbox={
            "boxstyle": "round,pad=0.14",
            "facecolor": "#EFF6FF",
            "edgecolor": "none",
            "alpha": 0.85,
        },
        zorder=6,
    )

    for cell, task_ids in pickup_by_cell.items():
        p_row, p_col = cell
        ax.add_patch(
            Rectangle(
                (p_col + 0.03, p_row + 0.03),
                0.94,
                0.94,
                facecolor="none",
                edgecolor="#16A34A",
                linewidth=1.3,
                zorder=5,
            )
        )
        ax.text(
            p_col + 0.5,
            p_row + 0.5,
            ",".join(task_ids),
            ha="center",
            va="center",
            fontsize=9.5,
            fontweight="bold",
            color="#14532D",
            bbox={
                "boxstyle": "round,pad=0.14",
                "facecolor": "#F0FDF4",
                "edgecolor": "none",
                "alpha": 0.85,
            },
            zorder=6,
        )

    for cell, (station_id, active) in station_by_cell.items():
        s_row, s_col = cell
        edge_color = "#7C3AED" if active else "#94A3B8"
        text_color = "#5B21B6" if active else "#64748B"
        label_text = station_id if active else f"{station_id}\n(tắt)"
        ax.add_patch(
            Rectangle(
                (s_col + 0.03, s_row + 0.03),
                0.94,
                0.94,
                facecolor="none",
                edgecolor=edge_color,
                linewidth=1.4 if active else 1.1,
                linestyle="-" if active else "--",
                zorder=5,
            )
        )
        ax.text(
            s_col + 0.5,
            s_row + 0.5,
            label_text,
            ha="center",
            va="center",
            fontsize=8.2 if active else 7.2,
            fontweight="bold",
            color=text_color,
            bbox={
                "boxstyle": "round,pad=0.12",
                "facecolor": "#F5F3FF" if active else "#F8FAFC",
                "edgecolor": "none",
                "alpha": 0.85,
            },
            zorder=6,
        )

    # 5. Thiết lập hệ tọa độ: hàng 0 ở trên cùng
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    ax.set_aspect("equal")
    ax.set_xticks([c + 0.5 for c in range(width)])
    ax.set_xticklabels([str(c) for c in range(width)], fontsize=8.5, color="#334155")
    ax.set_yticks([r + 0.5 for r in range(height)])
    ax.set_yticklabels([str(r) for r in range(height)], fontsize=8.5, color="#334155")
    ax.tick_params(length=0)
    ax.set_xlabel("Cột (col)", fontsize=9, color="#334155")
    ax.set_ylabel("Hàng (row)", fontsize=9, color="#334155")

    for spine in ax.spines.values():
        spine.set_color("#94A3B8")
        spine.set_linewidth(1.0)

    if title:
        ax.set_title(title, fontsize=11, fontweight="bold", color="#0F172A", pad=10)

    if valid_routes:
        ax.legend(
            loc="upper center",
            bbox_to_anchor=(0.5, -0.12),
            ncol=min(2, n_routes),
            frameon=True,
            facecolor="#F8FAFC",
            edgecolor="#E2E8F0",
            fontsize=8.3,
        )

    fig.tight_layout()
    return fig


def draw_gantt(instance: Instance, plan: Plan) -> Figure:
    """Vẽ biểu đồ Gantt theo từng robot và mốc biên slot (đặc tả §15, ARCHITECTURE §9).

    Trục hoành là phút từ ``0`` đến ``Σ L`` với vạch đứt tại ranh giới slot, nhãn
    ``"Slot j (L phút)"``; mỗi task vẽ một thanh từ ``start`` đến ``end`` với nhãn
    ``"<task> (<minutes>′)"``; dòng ``idle`` không được vẽ.
    """
    total_minutes = sum(instance.slots)
    x_max = max(total_minutes, 1)
    robot_ids = [robot.id for robot in instance.robots]
    n_robots = max(len(robot_ids), 1)
    robot_index = {rid: idx for idx, rid in enumerate(robot_ids)}
    colors = task_color_map(instance)

    fig_h = max(2.6, 1.3 + 0.85 * n_robots)
    fig = Figure(figsize=(7.6, fig_h), dpi=120)
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)

    # 1. Tô nền xen kẽ và vẽ đường đứt tại biên các slot
    for slot_idx, length in enumerate(instance.slots, start=1):
        t_start = instance.slot_start(slot_idx)
        t_end = t_start + length
        if slot_idx % 2 == 0:
            ax.axvspan(t_start, t_end, facecolor="#F8FAFC", alpha=0.9, zorder=0)
        ax.axvline(t_start, color="#64748B", linestyle="--", linewidth=1.1, zorder=2)
        ax.text(
            t_start + length / 2.0,
            -0.72,
            f"Slot {slot_idx} ({length} phút)",
            ha="center",
            va="center",
            fontsize=8.8,
            fontweight="bold",
            color="#334155",
            zorder=4,
        )
    if total_minutes > 0:
        ax.axvline(total_minutes, color="#64748B", linestyle="--", linewidth=1.1, zorder=2)

    # 2. Vẽ các thanh hoạt động task (bỏ qua dòng idle)
    drawn_bars = 0
    for row in plan.timetable:
        if row.activity != "task" or row.task_id is None:
            continue
        yi = robot_index.get(row.robot)
        if yi is None:
            continue
        duration = row.end - row.start
        bar_color = colors.get(row.task_id, ROUTE_COLORS[0])
        ax.barh(
            yi,
            duration,
            left=row.start,
            height=0.52,
            color=bar_color,
            edgecolor="#FFFFFF",
            linewidth=1.2,
            alpha=0.93,
            zorder=3,
        )
        ax.text(
            row.start + duration / 2.0,
            yi,
            f"{row.task_id} ({duration}′)",
            ha="center",
            va="center",
            fontsize=9.2,
            fontweight="bold",
            color="#FFFFFF",
            zorder=4,
        )
        drawn_bars += 1

    if plan.status != "solved" or drawn_bars == 0:
        if plan.status == "infeasible":
            notice = "Không có lịch khả thi (vô nghiệm)"
            notice_color = "#B91C1C"
            box_bg = "#FEF2F2"
            box_edge = "#FECACA"
        elif plan.status == "timeout":
            notice = "Hết thời gian — chưa có lịch"
            notice_color = "#B45309"
            box_bg = "#FFFBEB"
            box_edge = "#FDE68A"
        else:
            notice = "Không có task nào cần thực hiện"
            notice_color = "#475569"
            box_bg = "#F8FAFC"
            box_edge = "#CBD5E1"

        ax.text(
            x_max / 2.0,
            (n_robots - 1) / 2.0,
            notice,
            ha="center",
            va="center",
            fontsize=10.5,
            fontweight="bold",
            color=notice_color,
            bbox={
                "boxstyle": "round,pad=0.4",
                "facecolor": box_bg,
                "edgecolor": box_edge,
            },
            zorder=5,
        )

    ax.set_xlim(0, x_max)
    ax.set_ylim(n_robots - 0.45, -1.05)
    ax.set_yticks(list(range(len(robot_ids))))
    ax.set_yticklabels(robot_ids, fontsize=10, fontweight="bold", color="#0F172A")
    ax.set_xlabel("Thời gian (phút)", fontsize=9.5, color="#334155")
    ax.grid(axis="x", linestyle=":", alpha=0.35, color="#94A3B8", zorder=1)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")

    fig.tight_layout()
    return fig
