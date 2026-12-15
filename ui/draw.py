"""Hàm vẽ bản đồ lưới, Gantt, biểu đồ pin và đường đi có pin thuần matplotlib (§15, §9)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import TYPE_CHECKING, Any

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, Normalize, to_rgb
from matplotlib.figure import Figure
from matplotlib.patches import Patch, Rectangle

if TYPE_CHECKING:
    from ui.route_panel import RouteCase

from warehouse.battery import activity_cost, transition
from warehouse.models import (
    Activity,
    Cell,
    EnergySearchResult,
    Instance,
    LegTable,
    Plan,
    TimetableRow,
)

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

OUTCOME_LABELS_VI: dict[str, str] = {
    "no_charge": "Tới được, không cần sạc",
    "with_charge": "Tới được nhờ sạc",
    "no_path": "Không có đường",
    "insufficient_battery": "Có đường nhưng không đủ pin",
}

_ALGO_DISPLAY: dict[str, str] = {
    "bfs": "BFS",
    "dfs": "DFS",
    "ucs": "UCS",
    "greedy": "Greedy",
    "astar": "A*",
}

_TERRAIN_FILL: dict[str, str] = {
    "shelf": "#475569",  # đá phiến tối (kệ hàng)
    "slow": "#F6C873",  # vàng hổ phách (ô chậm)
    "normal": "#FFFFFF",  # trắng (ô thường)
}

_GRID_EDGE = "#CBD5E1"
_CHARGE_TRAVEL_COLOR = "#0D9488"
_CHARGE_FILL_COLOR = "#FDE68A"
_CHARGE_EDGE_COLOR = "#B45309"

# Bảng màu nhiệt dịu cho lớp energy map để số liệu và đường đi vẫn đọc rõ
_ENERGY_CMAP = LinearSegmentedColormap.from_list(
    "energy_light",
    ["#E0F2FE", "#FEF3C7", "#FECACA"],
)

_ROBOT_STYLES: tuple[tuple[str, str, float, str | tuple[int, tuple[float, ...]]], ...] = (
    ("#2563EB", "o", 2.7, "-"),
    ("#EA580C", "s", 2.1, (0, (5.5, 2.2))),
    ("#059669", "^", 2.1, "-."),
    ("#9333EA", "D", 2.0, (0, (3.0, 1.8, 1.0, 1.8))),
    ("#DC2626", "v", 2.0, "-"),
    ("#0891B2", "P", 2.0, "--"),
)


def task_color_map(instance: Instance) -> dict[str, str]:
    """Ánh xạ mỗi mã task sang một màu cố định dùng chung giữa bản đồ, Gantt và biểu đồ pin."""
    return {
        task.id: ROUTE_COLORS[idx % len(ROUTE_COLORS)] for idx, task in enumerate(instance.tasks)
    }


def draw_map(
    instance: Instance,
    routes: Mapping[str, Sequence[Cell]] | None = None,
    *,
    highlight: Iterable[Cell] = (),
    title: str | None = None,
    energy_layer: Sequence[Sequence[int | None]] | None = None,
    charge_points: Iterable[Cell] | None = None,
    robot_positions: Mapping[str, Cell] | None = None,
) -> Figure:
    """Vẽ lưới kho 2D cùng depot, ô lấy hàng, trạm sạc, lớp energy map và lộ trình (§15, §9).

    Hàng 0 nằm ở phía trên. Khi truyền ``energy_layer``, mỗi ô đi được hiển thị năng lượng tối
    thiểu tới trạm sạc gần nhất cùng nền màu nhiệt dịu; khi truyền ``charge_points``, các ô sạc
    được đánh dấu biểu tượng ``⚡``. Hàm thuần matplotlib, không gọi ``plt.show()``.
    """
    height = len(instance.grid)
    width = len(instance.grid[0]) if height > 0 else 0

    finite_energy: list[int] = []
    if energy_layer is not None:
        for row_vals in energy_layer:
            for val in row_vals:
                if val is not None:
                    finite_energy.append(val)
    has_energy_scale = bool(finite_energy)
    energy_norm = Normalize(vmin=0, vmax=max(max(finite_energy), 1)) if has_energy_scale else None

    fig_w = max(5.2, min(9.2, width * 0.68 + 1.4)) + (0.75 if has_energy_scale else 0.0)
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

    # 1. Vẽ nền từng ô lưới theo loại địa hình (và lớp energy map nếu được bật)
    for row_idx, row_str in enumerate(instance.grid):
        for col_idx, ch in enumerate(row_str):
            kind = instance.terrain.get(ch, "normal")
            cell: Cell = (row_idx, col_idx)
            is_special = cell == instance.depot or cell in pickup_by_cell or cell in station_by_cell

            e_val: int | None = None
            if (
                energy_layer is not None
                and row_idx < len(energy_layer)
                and col_idx < len(energy_layer[row_idx])
            ):
                e_val = energy_layer[row_idx][col_idx]

            facecolor: Any = _TERRAIN_FILL.get(kind, "#FFFFFF")
            if (
                energy_layer is not None
                and kind == "normal"
                and not is_special
                and e_val is not None
                and energy_norm is not None
            ):
                facecolor = _ENERGY_CMAP(energy_norm(e_val))

            if cell == instance.depot:
                facecolor = "#DBEAFE"
            elif cell in pickup_by_cell:
                facecolor = "#DCFCE7"
            elif cell in station_by_cell:
                _, active = station_by_cell[cell]
                facecolor = "#DDD6FE" if active else "#F1F5F9"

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
                slow_x = col_idx + (0.30 if energy_layer is not None else 0.5)
                slow_y = row_idx + (0.32 if energy_layer is not None else 0.5)
                ax.text(
                    slow_x,
                    slow_y,
                    str(slow_cost),
                    ha="center",
                    va="center",
                    fontsize=8.2 if energy_layer is not None else 8.5,
                    fontweight="bold",
                    color="#92400E",
                    zorder=2,
                )

            if energy_layer is not None and kind != "shelf":
                e_text = str(e_val) if e_val is not None else "∞"
                e_color = "#0F766E" if e_val is not None else "#94A3B8"
                if is_special or kind == "slow":
                    ax.text(
                        col_idx + 0.92,
                        row_idx + 0.92,
                        e_text,
                        ha="right",
                        va="bottom",
                        fontsize=6.5,
                        fontweight="bold",
                        color=e_color,
                        zorder=7,
                    )
                else:
                    ax.text(
                        col_idx + 0.5,
                        row_idx + 0.5,
                        e_text,
                        ha="center",
                        va="center",
                        fontsize=8.0,
                        fontweight="bold" if e_val is not None else "normal",
                        color=e_color,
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
                linewidth=1.8 if active else 1.1,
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
            fontsize=8.5 if active else 7.2,
            fontweight="bold",
            color=text_color,
            bbox={
                "boxstyle": "round,pad=0.12",
                "facecolor": "#F5F3FF" if active else "#F8FAFC",
                "edgecolor": "none",
                "alpha": 0.88,
            },
            zorder=6,
        )

    # 5. Đánh dấu các điểm sạc thực tế bằng biểu tượng ⚡ ở góc trên-phải ô
    if charge_points is not None:
        seen_cp: set[Cell] = set()
        for raw_cell in charge_points:
            cp: Cell = (int(raw_cell[0]), int(raw_cell[1]))
            if cp in seen_cp or not (0 <= cp[0] < height and 0 <= cp[1] < width):
                continue
            seen_cp.add(cp)
            cp_row, cp_col = cp
            ax.text(
                cp_col + 0.80,
                cp_row + 0.22,
                "⚡",
                ha="center",
                va="center",
                fontsize=8.8,
                fontweight="bold",
                color="#92400E",
                bbox={
                    "boxstyle": "circle,pad=0.10",
                    "facecolor": "#FDE68A",
                    "edgecolor": "#D97706",
                    "linewidth": 0.9,
                },
                zorder=8,
            )

    # 5b. Đánh dấu vị trí các robot tại thời điểm t theo bảng màu _ROBOT_STYLES (MS14 §4.5)
    if robot_positions:
        robot_color_map: dict[str, str] = {
            robot.id: _ROBOT_STYLES[idx % len(_ROBOT_STYLES)][0]
            for idx, robot in enumerate(instance.robots)
        }
        ordered_ids = [r.id for r in instance.robots if r.id in robot_positions]
        extra_ids = sorted(rid for rid in robot_positions if rid not in robot_color_map)
        for offset_idx, rid in enumerate(extra_ids, start=len(instance.robots)):
            robot_color_map[rid] = _ROBOT_STYLES[offset_idx % len(_ROBOT_STYLES)][0]
        ordered_ids.extend(extra_ids)

        robots_by_cell: dict[Cell, list[str]] = {}
        for rid in ordered_ids:
            raw_pos = robot_positions[rid]
            pos: Cell = (int(raw_pos[0]), int(raw_pos[1]))
            if 0 <= pos[0] < height and 0 <= pos[1] < width:
                robots_by_cell.setdefault(pos, []).append(rid)

        for (r_row, r_col), rids in robots_by_cell.items():
            count = len(rids)
            dx_step = min(0.28, 0.56 / max(count - 1, 1)) if count > 1 else 0.0
            # Nếu ô có nhãn đặc biệt (depot/pickup/trạm), đặt huy hiệu robot hơi chếch lên trên
            is_labeled_cell = (
                (r_row, r_col) == instance.depot
                or (r_row, r_col) in pickup_by_cell
                or (r_row, r_col) in station_by_cell
            )
            y_pos = r_row + (0.23 if is_labeled_cell else 0.50)
            for idx, rid in enumerate(rids):
                dx = (idx - (count - 1) / 2.0) * dx_step
                ax.text(
                    r_col + 0.5 + dx,
                    y_pos,
                    rid,
                    ha="center",
                    va="center",
                    fontsize=7.6,
                    fontweight="bold",
                    color="#FFFFFF",
                    bbox={
                        "boxstyle": "round,pad=0.18",
                        "facecolor": robot_color_map[rid],
                        "edgecolor": "#FFFFFF",
                        "linewidth": 1.1,
                    },
                    zorder=9,
                )

    # 6. Thiết lập hệ tọa độ: hàng 0 ở trên cùng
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

    if has_energy_scale and energy_norm is not None:
        sm = ScalarMappable(norm=energy_norm, cmap=_ENERGY_CMAP)
        sm.set_array([])
        cbar = fig.colorbar(sm, ax=ax, fraction=0.042, pad=0.03)
        cbar.set_label("Pin tới trạm gần nhất", fontsize=8.2, color="#334155")
        cbar.ax.tick_params(labelsize=7.8, colors="#334155")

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


def _gantt_row_label(row: TimetableRow) -> str:
    """Tạo nhãn ngắn cho một hoạt động trên biểu đồ Gantt có phân đoạn (MS10 §4.2)."""
    if row.activity == "charge":
        return f"Sạc {row.station}" if row.station else "Sạc"
    if row.task_id is None:
        return ""
    if row.station is not None and row.mode in ("pre", "post"):
        return f"{row.task_id} ({row.mode} {row.station})"
    return f"{row.task_id} ({row.mode})"


def draw_gantt(
    instance: Instance,
    plan: Plan,
    segments: Mapping[tuple[str, int], Sequence[Mapping[str, Any]]] | None = None,
) -> Figure:
    """Vẽ biểu đồ Gantt theo từng robot và mốc biên slot (đặc tả §15, ARCHITECTURE §9).

    - Khi ``segments is None``: giữ nguyên chế độ Base (mỗi task là một thanh liền mang nhãn
      ``"<task> (<minutes>′)"``; dòng ``idle`` không vẽ).
    - Khi truyền ``segments`` (``{(robot, slot): activity_segments(...)}``): vẽ đoạn di chuyển
      tô đặc, đoạn sạc gạch chéo (``///``) với nhãn ``"<task> (<mode>)"`` hoặc ``"Sạc <k>"``.
    """
    total_minutes = sum(instance.slots)
    x_max = max(total_minutes, 1)
    robot_ids = [robot.id for robot in instance.robots]
    n_robots = max(len(robot_ids), 1)
    robot_index = {rid: idx for idx, rid in enumerate(robot_ids)}
    colors = task_color_map(instance)

    fig_h = max(2.6, 1.35 + 0.85 * n_robots) + (0.35 if segments is not None else 0.0)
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

    # 2. Vẽ các thanh hoạt động (bỏ qua dòng idle)
    drawn_bars = 0
    for row in plan.timetable:
        if row.activity == "idle":
            continue
        yi = robot_index.get(row.robot)
        if yi is None:
            continue

        if segments is None:
            if row.activity == "task" and row.task_id is not None:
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
            elif row.activity == "charge":
                duration = row.end - row.start
                ax.barh(
                    yi,
                    duration,
                    left=row.start,
                    height=0.52,
                    color=_CHARGE_FILL_COLOR,
                    edgecolor=_CHARGE_EDGE_COLOR,
                    linewidth=1.3,
                    hatch="///",
                    alpha=0.95,
                    zorder=3,
                )
                ax.text(
                    row.start + duration / 2.0,
                    yi,
                    _gantt_row_label(row),
                    ha="center",
                    va="center",
                    fontsize=8.8,
                    fontweight="bold",
                    color="#0F172A",
                    bbox={
                        "boxstyle": "round,pad=0.16",
                        "facecolor": "#FFFFFF",
                        "edgecolor": "none",
                        "alpha": 0.88,
                    },
                    zorder=4,
                )
                drawn_bars += 1
            continue

        # Chế độ có phân đoạn di chuyển / sạc (MS10 §4.2)
        base_color = (
            colors.get(row.task_id, ROUTE_COLORS[0])
            if row.activity == "task" and row.task_id is not None
            else _CHARGE_TRAVEL_COLOR
        )
        row_segs = segments.get((row.robot, row.slot))
        if not row_segs:
            row_segs = (
                [{"kind": "travel", "start": row.start, "end": row.end}]
                if row.end > row.start
                else []
            )

        has_charge_seg = False
        for seg in row_segs:
            seg_start = seg["start"]
            seg_end = seg["end"]
            seg_dur = seg_end - seg_start
            if seg_dur <= 0:
                continue
            if seg["kind"] == "charge":
                has_charge_seg = True
                ax.barh(
                    yi,
                    seg_dur,
                    left=seg_start,
                    height=0.52,
                    color=_CHARGE_FILL_COLOR,
                    edgecolor=_CHARGE_EDGE_COLOR if row.activity == "charge" else base_color,
                    linewidth=1.3,
                    hatch="///",
                    alpha=0.95,
                    zorder=3,
                )
            else:
                ax.barh(
                    yi,
                    seg_dur,
                    left=seg_start,
                    height=0.52,
                    color=base_color,
                    edgecolor="#FFFFFF",
                    linewidth=1.1,
                    alpha=0.93,
                    zorder=3,
                )

        duration = row.end - row.start
        label = _gantt_row_label(row)
        if label and duration > 0:
            if has_charge_seg or row.activity == "charge":
                ax.text(
                    row.start + duration / 2.0,
                    yi,
                    label,
                    ha="center",
                    va="center",
                    fontsize=8.6,
                    fontweight="bold",
                    color="#0F172A",
                    bbox={
                        "boxstyle": "round,pad=0.16",
                        "facecolor": "#FFFFFF",
                        "edgecolor": "none",
                        "alpha": 0.90,
                    },
                    zorder=5,
                )
            else:
                ax.text(
                    row.start + duration / 2.0,
                    yi,
                    label,
                    ha="center",
                    va="center",
                    fontsize=8.8,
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

    if segments is not None and plan.status == "solved" and drawn_bars > 0:
        legend_handles = [
            Patch(facecolor="#64748B", edgecolor="#FFFFFF", label="Di chuyển"),
            Patch(
                facecolor=_CHARGE_FILL_COLOR,
                edgecolor=_CHARGE_EDGE_COLOR,
                hatch="///",
                label="Sạc pin",
            ),
        ]
        ax.legend(
            handles=legend_handles,
            loc="upper center",
            bbox_to_anchor=(0.5, -0.24),
            ncol=2,
            frameon=True,
            facecolor="#F8FAFC",
            edgecolor="#E2E8F0",
            fontsize=8.3,
        )

    fig.tight_layout()
    return fig


def _row_to_activity(row: TimetableRow) -> Activity:
    """Chuyển một ``TimetableRow`` về ``Activity`` tương ứng để tính hàm chuyển pin."""
    if row.activity == "idle":
        return Activity(kind="idle")
    if row.activity == "charge":
        return Activity(kind="charge", station=row.station)
    return Activity(kind=row.mode, task=row.task_id, station=row.station)


def _station_arrival_offset(row: TimetableRow, legs: LegTable) -> int | None:
    """Tính thời gian di chuyển từ đầu slot đến lúc tới trạm sạc (``None`` nếu không ghé trạm)."""
    if row.activity == "charge" and row.station is not None:
        leg = legs.get(("depot", row.station))
        return leg.time if leg is not None else None
    if row.activity == "task" and row.mode == "pre" and row.station is not None:
        leg = legs.get(("depot", row.station))
        return leg.time if leg is not None else None
    if (
        row.activity == "task"
        and row.mode == "post"
        and row.task_id is not None
        and row.station is not None
    ):
        leg1 = legs.get(("depot", row.task_id))
        leg2 = legs.get((row.task_id, row.station))
        if leg1 is None or leg2 is None or leg1.time is None or leg2.time is None:
            return None
        return leg1.time + leg2.time
    return None


def draw_battery(instance: Instance, plan: Plan, legs: LegTable) -> Figure:
    """Vẽ biểu đồ diễn biến pin theo thời gian của từng robot qua các slot (đặc tả §15, §9).

    Với mỗi dòng thời gian biểu, vẽ đường gấp khúc qua các mốc ``(start, battery_start)`` →
    ``(tới trạm, b_station)`` → ``(sau sạc, b_after_charge)`` → ``(end, battery_end)`` và nằm
    ngang đến cuối slot; kèm đường đứt ngang mức dự trữ ``μ``, đường chấm ngang ``B_max`` của
    từng robot và vạch dọc biên slot. Các giá trị trung gian lấy từ ``battery.transition`` và
    ``battery.activity_cost``.
    """
    total_minutes = sum(instance.slots)
    x_max = max(total_minutes, 1)
    task_colors = task_color_map(instance)
    energy = instance.energy
    mu = energy.mu if energy is not None else 0

    fig = Figure(figsize=(7.6, 3.8), dpi=120)
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)

    # 1. Nền xen kẽ và ranh giới dọc giữa các slot
    for slot_idx, length in enumerate(instance.slots, start=1):
        t_start = instance.slot_start(slot_idx)
        t_end = t_start + length
        if slot_idx % 2 == 0:
            ax.axvspan(t_start, t_end, facecolor="#F8FAFC", alpha=0.9, zorder=0)
        ax.axvline(t_start, color="#64748B", linestyle="--", linewidth=1.0, alpha=0.75, zorder=1)
        ax.text(
            t_start + length / 2.0,
            1.02,
            f"Slot {slot_idx} ({length}′)",
            transform=ax.get_xaxis_transform(),
            ha="center",
            va="bottom",
            fontsize=8.6,
            fontweight="bold",
            color="#334155",
            zorder=4,
        )
    if total_minutes > 0:
        ax.axvline(
            total_minutes, color="#64748B", linestyle="--", linewidth=1.0, alpha=0.75, zorder=1
        )

    # 2. Đường tham chiếu μ (gạch đứt) và B_max của từng robot (chấm tròn)
    ax.axhline(
        mu,
        color="#DC2626",
        linestyle="--",
        linewidth=1.3,
        label=f"Dự trữ μ = {mu}",
        zorder=2,
    )

    bmax_groups: dict[int, list[str]] = {}
    for robot in instance.robots:
        if robot.B_max is not None:
            bmax_groups.setdefault(robot.B_max, []).append(robot.id)

    robot_color_lookup = {
        robot.id: _ROBOT_STYLES[idx % len(_ROBOT_STYLES)][0]
        for idx, robot in enumerate(instance.robots)
    }
    if len(bmax_groups) == 1:
        (b_val, _rids) = next(iter(bmax_groups.items()))
        ax.axhline(
            b_val,
            color="#475569",
            linestyle=":",
            linewidth=1.4,
            label=f"B_max = {b_val}",
            zorder=2,
        )
    else:
        for b_val, rids in bmax_groups.items():
            line_color = robot_color_lookup.get(rids[0], "#475569")
            ax.axhline(
                b_val,
                color=line_color,
                linestyle=":",
                linewidth=1.4,
                label=f"B_max ({', '.join(rids)}) = {b_val}",
                zorder=2,
            )

    max_y = max([mu, *bmax_groups.keys(), 1])
    min_y = min(0, mu)

    # 3. Vẽ đường pin theo thời gian cho từng robot khi có lịch khả thi
    if plan.status == "solved" and plan.timetable:
        rows_by_robot: dict[str, list[TimetableRow]] = {r.id: [] for r in instance.robots}
        for row in plan.timetable:
            if row.robot in rows_by_robot:
                rows_by_robot[row.robot].append(row)

        n_robots = len(instance.robots)
        for r_idx, robot in enumerate(instance.robots):
            robot_rows = sorted(rows_by_robot.get(robot.id, ()), key=lambda r: r.slot)
            points: list[tuple[int, int]] = []
            task_annots: list[tuple[float, float, str]] = []
            charge_annots: list[tuple[float, float, str]] = []

            for row in robot_rows:
                if row.battery_start is None or row.battery_end is None:
                    continue
                b_start = row.battery_start
                b_end = row.battery_end
                slot_end = instance.slot_end(row.slot)

                row_pts: list[tuple[int, int]] = [(row.start, b_start)]

                # Tính mốc trung gian tại trạm bằng battery.activity_cost và battery.transition
                if (
                    energy is not None
                    and robot.B_max is not None
                    and (row.activity == "charge" or row.mode in ("pre", "post"))
                ):
                    act = _row_to_activity(row)
                    cost = activity_cost(act, legs)
                    t_before = _station_arrival_offset(row, legs)
                    if cost is not None and t_before is not None:
                        slot_len = instance.slots[row.slot - 1]
                        tr = transition(
                            act,
                            cost,
                            b_start,
                            slot_len,
                            robot.B_max,
                            energy.rho,
                            energy.mu,
                        )
                        if tr.b_station is not None and tr.b_after_charge is not None:
                            t_arrive = row.start + t_before
                            t_leave = t_arrive + tr.charge_minutes
                            row_pts.append((t_arrive, tr.b_station))
                            row_pts.append((t_leave, tr.b_after_charge))
                            if tr.charge_minutes > 0:
                                st_name = row.station or ""
                                charge_annots.append(
                                    (
                                        (t_arrive + t_leave) / 2.0,
                                        (tr.b_station + tr.b_after_charge) / 2.0,
                                        f"⚡{st_name} (+{tr.charge_minutes}′)",
                                    )
                                )

                row_pts.append((row.end, b_end))
                if row.end < slot_end:
                    row_pts.append((slot_end, b_end))

                if row.activity == "task" and row.task_id is not None and row.end > row.start:
                    mid_x = (row.start + row.end) / 2.0
                    mid_y = (b_start + b_end) / 2.0
                    task_annots.append((mid_x, mid_y, row.task_id))

                for pt in row_pts:
                    if not points or points[-1] != pt:
                        points.append(pt)

            if not points:
                continue

            xs = [pt[0] for pt in points]
            ys = [pt[1] for pt in points]
            max_y = max(max_y, *ys)
            min_y = min(min_y, *ys)

            color, marker, lw, ls = _ROBOT_STYLES[r_idx % len(_ROBOT_STYLES)]
            ax.plot(
                xs,
                ys,
                color=color,
                linestyle=ls,
                linewidth=lw,
                marker=marker,
                markersize=4.5,
                alpha=0.90,
                label=f"{robot.id} (b0={robot.b0})",
                zorder=4 + r_idx * 0.1,
            )

            # Gắn nhãn task (dùng màu task_color_map) lệch nhẹ theo robot để tránh đè nhau
            dy_sign = 1.0 if r_idx % 2 == 0 else -1.0
            y_offset = dy_sign * max(1.1, 0.055 * max_y) if n_robots > 1 else max(1.0, 0.04 * max_y)
            for tx, ty, task_id in task_annots:
                t_color = task_colors.get(task_id, color)
                ax.text(
                    tx,
                    ty + y_offset,
                    task_id,
                    ha="center",
                    va="center",
                    fontsize=7.8,
                    fontweight="bold",
                    color=t_color,
                    bbox={
                        "boxstyle": "round,pad=0.14",
                        "facecolor": "#FFFFFF",
                        "edgecolor": t_color,
                        "linewidth": 0.8,
                        "alpha": 0.90,
                    },
                    zorder=6,
                )

            for cx, cy, c_label in charge_annots:
                ax.text(
                    cx,
                    cy + max(1.2, 0.06 * max_y),
                    c_label,
                    ha="center",
                    va="bottom",
                    fontsize=7.6,
                    fontweight="bold",
                    color="#92400E",
                    bbox={
                        "boxstyle": "round,pad=0.14",
                        "facecolor": "#FEF3C7",
                        "edgecolor": "#D97706",
                        "linewidth": 0.8,
                        "alpha": 0.92,
                    },
                    zorder=6,
                )
    else:
        if plan.status == "infeasible":
            notice = "Không có lịch khả thi — chưa có diễn biến pin"
            notice_color = "#B91C1C"
            box_bg = "#FEF2F2"
            box_edge = "#FECACA"
        elif plan.status == "timeout":
            notice = "Hết thời gian — chưa có diễn biến pin"
            notice_color = "#B45309"
            box_bg = "#FFFBEB"
            box_edge = "#FDE68A"
        else:
            notice = "Không có dữ liệu diễn biến pin"
            notice_color = "#475569"
            box_bg = "#F8FAFC"
            box_edge = "#CBD5E1"

        ax.text(
            x_max / 2.0,
            (min_y + max_y) / 2.0,
            notice,
            ha="center",
            va="center",
            fontsize=10.0,
            fontweight="bold",
            color=notice_color,
            bbox={
                "boxstyle": "round,pad=0.4",
                "facecolor": box_bg,
                "edgecolor": box_edge,
            },
            zorder=5,
        )

    y_pad = max(1.2, 0.12 * max(max_y - min_y, 1))
    ax.set_xlim(0, x_max)
    ax.set_ylim(min_y - y_pad * 0.55, max_y + y_pad)
    ax.set_xlabel("Thời gian (phút)", fontsize=9.5, color="#334155")
    ax.set_ylabel("Mức pin", fontsize=9.5, color="#334155")
    ax.grid(axis="both", linestyle=":", alpha=0.35, color="#94A3B8", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.20),
        ncol=min(4, max(len(instance.robots) + 2, 2)),
        frameon=True,
        facecolor="#F8FAFC",
        edgecolor="#E2E8F0",
        fontsize=8.2,
    )

    fig.tight_layout()
    return fig


def _extract_charge_cells(instance: Instance, result: EnergySearchResult) -> list[Cell]:
    """Trích xuất danh sách ô thực hiện hành động sạc từ ``EnergySearchResult`` (đặc tả §7)."""
    charge_cells: list[Cell] = []
    seen: set[Cell] = set()
    for (c1, b1), (c2, b2) in zip(result.states, result.states[1:], strict=False):
        if c1 == c2 and b2 > b1 and c1 not in seen:
            seen.add(c1)
            charge_cells.append(c1)

    if not charge_cells and result.charge_minutes > 0 and result.path:
        active_set = {station.cell for station in instance.active_stations()}
        for cell in result.path:
            if cell in active_set and cell not in seen:
                seen.add(cell)
                charge_cells.append(cell)
    return charge_cells


def draw_energy_path(instance: Instance, result: EnergySearchResult) -> Figure:
    """Vẽ kết quả truy vấn 'Tìm đường có pin' trên bản đồ cùng điểm sạc ⚡ (đặc tả §7, §15).

    Tiêu đề nêu rõ kết luận bằng tiếng Việt, tổng số phút và số phút sạc; các ô có thực hiện
    hành động sạc được đánh dấu ``⚡``. Hàm thuần matplotlib, không gọi ``plt.show()``.
    """
    outcome_vi = OUTCOME_LABELS_VI.get(result.outcome, result.outcome)
    if result.found and result.cost is not None:
        title = f"{outcome_vi} — {result.cost} phút (sạc {result.charge_minutes} phút)"
        algo_name = _ALGO_DISPLAY.get(result.algo, result.algo.upper())
        routes: dict[str, Sequence[Cell]] | None = (
            {f"Lộ trình ({algo_name}: {result.cost}′, sạc {result.charge_minutes}′)": result.path}
            if result.path
            else None
        )
    else:
        title = f"{outcome_vi} — không có lộ trình (sạc {result.charge_minutes} phút)"
        routes = None

    charge_cells = _extract_charge_cells(instance, result)
    return draw_map(instance, routes, title=title, charge_points=charge_cells)


def draw_search_case(
    case: RouteCase,
    paths: Mapping[str, Sequence[Cell]],
    *,
    title: str | None = None,
) -> Figure:
    """Vẽ một ca tìm đường độc lập bằng ``ax.imshow`` kèm các đường đi so sánh (MS14 §4.1).

    Dùng chung bảng màu địa hình với ``draw_map``; với lưới lớn (``max(rows, cols) > 20``),
    ẩn chữ trên từng ô chậm, đặt vạch chia mỗi 5 ô, đường lưới mảnh (≤ 0.3 pt), không vẽ
    marker trên đường đi và giới hạn bề rộng hình ≤ 8.5 inch để hiển thị nhanh trên lưới 50×50.
    Hàm thuần matplotlib, không import ``streamlit`` hay ``ui.route_panel`` lúc chạy.
    """
    height = len(case.grid)
    width = len(case.grid[0]) if height > 0 else 0
    is_large = max(height, width) > 20

    start_cell: Cell = (int(case.start[0]), int(case.start[1]))
    goal_cell: Cell = (int(case.goal[0]), int(case.goal[1]))

    rgb_map = {k: to_rgb(v) for k, v in _TERRAIN_FILL.items()}
    start_rgb = to_rgb("#DBEAFE")
    goal_rgb = to_rgb("#DCFCE7")
    other_point_rgb = to_rgb("#F0FDF4")
    default_rgb = rgb_map["normal"]

    # Xây mảng RGB địa hình để vẽ bằng một lệnh imshow duy nhất (tối ưu cho 50×50).
    image: list[list[tuple[float, float, float]]] = []
    for r_idx, row_str in enumerate(case.grid):
        rgb_row: list[tuple[float, float, float]] = []
        for c_idx, ch in enumerate(row_str):
            kind = case.terrain.get(ch, "normal")
            cell: Cell = (r_idx, c_idx)
            color_rgb = rgb_map.get(kind, default_rgb)
            if kind != "shelf":
                if cell == start_cell:
                    color_rgb = start_rgb
                elif cell == goal_cell:
                    color_rgb = goal_rgb
                elif not is_large and cell in case.point_labels:
                    color_rgb = other_point_rgb
            rgb_row.append(color_rgb)
        image.append(rgb_row)

    if is_large:
        aspect = height / max(width, 1)
        fig_w = min(8.4, max(6.6, width * 0.16 + 0.8))
        fig_h = min(8.4, max(5.8, fig_w * aspect + 0.8))
    else:
        fig_w = max(5.2, min(8.5, width * 0.64 + 1.4))
        fig_h = max(4.4, min(8.0, height * 0.62 + 1.3))

    fig = Figure(figsize=(fig_w, fig_h), dpi=110)
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)

    if height > 0 and width > 0:
        ax.imshow(
            image,
            extent=(0.0, float(width), float(height), 0.0),
            origin="upper",
            interpolation="nearest",
            zorder=1,
        )

    # Đường lưới mảnh cho lưới lớn (≤ 0.3 pt) và rõ hơn cho lưới nhỏ
    ax.set_xticks(list(range(width + 1)), minor=True)
    ax.set_yticks(list(range(height + 1)), minor=True)
    ax.grid(which="minor", color=_GRID_EDGE, linewidth=0.25 if is_large else 0.75, zorder=2)
    ax.tick_params(which="minor", length=0)

    # Ghi chi phí ô chậm chỉ trên lưới nhỏ (≤ 20)
    if not is_large:
        slow_cost = str(case.cost.get("slow", 5))
        slow_fs = 8.5 if max(height, width) <= 12 else 6.6
        for r_idx, row_str in enumerate(case.grid):
            for c_idx, ch in enumerate(row_str):
                if case.terrain.get(ch) != "slow":
                    continue
                cell = (r_idx, c_idx)
                if cell in case.point_labels or cell in (start_cell, goal_cell):
                    continue
                ax.text(
                    c_idx + 0.5,
                    r_idx + 0.5,
                    slow_cost,
                    ha="center",
                    va="center",
                    fontsize=slow_fs,
                    fontweight="bold",
                    color="#92400E",
                    zorder=3,
                )

    # Vẽ các đường đi theo thứ tự màu ROUTE_COLORS
    valid_paths: list[tuple[str, Sequence[Cell]]] = [
        (label, cells) for label, cells in paths.items() if cells
    ]
    n_paths = len(valid_paths)
    if n_paths > 1:
        offset_step = (
            min(0.14, 0.32 / max(n_paths - 1, 1))
            if is_large
            else min(0.08, 0.24 / max(n_paths - 1, 1))
        )
    else:
        offset_step = 0.0

    for idx, (label, cells) in enumerate(valid_paths):
        delta = (idx - (n_paths - 1) / 2.0) * offset_step
        xs = [col + 0.5 + delta for (_row, col) in cells]
        ys = [row + 0.5 + delta for (row, _col) in cells]
        color = ROUTE_COLORS[idx % len(ROUTE_COLORS)]
        if is_large:
            ax.plot(
                xs,
                ys,
                color=color,
                linewidth=1.8,
                alpha=0.90,
                label=label,
                zorder=4,
            )
        else:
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

    # Khung nhấn mạnh điểm đầu (xanh dương) và điểm đích (xanh lá)
    if 0 <= start_cell[0] < height and 0 <= start_cell[1] < width:
        ax.add_patch(
            Rectangle(
                (start_cell[1] + 0.03, start_cell[0] + 0.03),
                0.94,
                0.94,
                facecolor="none",
                edgecolor="#2563EB",
                linewidth=1.6,
                zorder=5,
            )
        )
    if 0 <= goal_cell[0] < height and 0 <= goal_cell[1] < width:
        ax.add_patch(
            Rectangle(
                (goal_cell[1] + 0.03, goal_cell[0] + 0.03),
                0.94,
                0.94,
                facecolor="none",
                edgecolor="#16A34A",
                linewidth=1.6,
                zorder=5,
            )
        )

    # Nhãn các điểm trên bản đồ (trên lưới lớn chỉ hiển thị đúng các point_labels, vd S và G)
    labels_to_draw: dict[Cell, str] = dict(case.point_labels)
    if start_cell == goal_cell:
        labels_to_draw.setdefault(start_cell, "S/G")
    else:
        labels_to_draw.setdefault(start_cell, "S")
        labels_to_draw.setdefault(goal_cell, "G")

    point_fs = 7.6 if is_large else (8.8 if max(height, width) <= 12 else 7.0)
    for cell, text in labels_to_draw.items():
        r_idx, c_idx = cell
        if not (0 <= r_idx < height and 0 <= c_idx < width):
            continue
        if cell == start_cell:
            txt_color = "#1E3A8A"
            box_bg = "#EFF6FF"
            box_edge = "#2563EB" if is_large else "none"
        elif cell == goal_cell:
            txt_color = "#14532D"
            box_bg = "#F0FDF4"
            box_edge = "#16A34A" if is_large else "none"
        else:
            txt_color = "#14532D"
            box_bg = "#F0FDF4"
            box_edge = "none"

        ax.text(
            c_idx + 0.5,
            r_idx + 0.5,
            text,
            ha="center",
            va="center",
            fontsize=point_fs,
            fontweight="bold",
            color=txt_color,
            bbox={
                "boxstyle": "round,pad=0.14",
                "facecolor": box_bg,
                "edgecolor": box_edge,
                "linewidth": 0.9 if is_large else 0.0,
                "alpha": 0.92,
            },
            zorder=6,
        )

    # Hệ trục: hàng 0 trên cùng; lưới lớn chia vạch mỗi 5 ô
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    ax.set_aspect("equal")

    if is_large:
        x_ticks = list(range(0, width, 5))
        y_ticks = list(range(0, height, 5))
        tick_fs = 8.0
    else:
        x_ticks = list(range(width))
        y_ticks = list(range(height))
        tick_fs = 8.5 if max(height, width) <= 12 else 7.2

    ax.set_xticks([c + 0.5 for c in x_ticks])
    ax.set_xticklabels([str(c) for c in x_ticks], fontsize=tick_fs, color="#334155")
    ax.set_yticks([r + 0.5 for r in y_ticks])
    ax.set_yticklabels([str(r) for r in y_ticks], fontsize=tick_fs, color="#334155")
    ax.tick_params(which="major", length=0)
    ax.set_xlabel("Cột (col)", fontsize=9, color="#334155")
    ax.set_ylabel("Hàng (row)", fontsize=9, color="#334155")

    for spine in ax.spines.values():
        spine.set_color("#94A3B8")
        spine.set_linewidth(1.0)

    resolved_title = case.label if title is None else title
    if resolved_title:
        ax.set_title(resolved_title, fontsize=10.5, fontweight="bold", color="#0F172A", pad=10)

    if valid_paths:
        ax.legend(
            loc="upper center",
            bbox_to_anchor=(0.5, -0.10 if is_large else -0.12),
            ncol=min(2, n_paths),
            frameon=True,
            facecolor="#F8FAFC",
            edgecolor="#E2E8F0",
            fontsize=8.2,
        )

    fig.tight_layout()
    return fig
