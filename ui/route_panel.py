"""Panel 'Tìm đường — so sánh 5 thuật toán (Module 1)' trên Tab 1 (MS14 §4.1, đặc tả §6)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import pandas as pd
import streamlit as st

from ui.draw import draw_search_case
from ui.state import ALGO_LABELS, ALGO_ORDER, figure_to_png_uri
from warehouse import generator, instance_io
from warehouse.grid import Grid
from warehouse.models import Cell, Instance, SearchResult
from warehouse.search import search

_RANDOM_CASE_KEY = "route_random_case"
_RANDOM_PARAMS_KEY = "route_random_params"
_RANDOM_ERROR_KEY = "route_random_error"

_SOURCE_LABELS: dict[str, str] = {
    "current": "Kho hiện tại (tab 1)",
    "random": "Kho ngẫu nhiên (bộ sinh Exp 1)",
}

_RANDOM_SIZES: tuple[int, ...] = (10, 20, 50)
_RANDOM_DENSITIES: tuple[float, ...] = (0.1, 0.2, 0.3)

ROUTE_TABLE_COLUMNS: list[str] = [
    "Thuật toán",
    "Tìm thấy",
    "Số bước",
    "Chi phí (phút)",
    "Tối ưu",
    "Node mở rộng",
    "Thời gian (ms)",
]


@dataclass(frozen=True)
class RouteCase:
    """Một ca tìm đường độc lập (lưới, địa hình, chi phí, điểm đầu/đích và nhãn) (MS14 §4.1)."""

    grid: tuple[str, ...]
    terrain: Mapping[str, str]
    cost: Mapping[str, int]
    start: Cell
    goal: Cell
    label: str
    point_labels: Mapping[Cell, str]


def _cell_display_name(instance: Instance, cell: Cell) -> str:
    """Trả về tên dễ đọc của một tọa độ trên kho hiện tại (Depot, Task hoặc Ô)."""
    if cell == instance.depot:
        return "Depot"
    matching = [task.id for task in instance.tasks if task.pickup == cell]
    if matching:
        return f"Task {','.join(matching)}"
    return "Ô"


def instance_route_case(instance: Instance, start: Cell, goal: Cell) -> RouteCase:
    """Dựng ``RouteCase`` từ instance hiện tại của Tab 1 và cặp ô ``(start, goal)`` (MS14 §4.1)."""
    start_cell: Cell = (int(start[0]), int(start[1]))
    goal_cell: Cell = (int(goal[0]), int(goal[1]))

    labels_by_cell: dict[Cell, list[str]] = {instance.depot: ["0"]}
    for task in instance.tasks:
        labels_by_cell.setdefault(task.pickup, []).append(task.id)
    point_labels: dict[Cell, str] = {
        cell: ",".join(names) for cell, names in labels_by_cell.items()
    }

    start_name = _cell_display_name(instance, start_cell)
    goal_name = _cell_display_name(instance, goal_cell)
    warehouse_name = instance.name or "Standard"
    label = f"Kho hiện tại ({warehouse_name}): {start_name} {start_cell} → {goal_name} {goal_cell}"

    return RouteCase(
        grid=tuple(instance.grid),
        terrain=dict(instance.terrain),
        cost=dict(instance.cost),
        start=start_cell,
        goal=goal_cell,
        label=label,
        point_labels=point_labels,
    )


def random_route_case(
    size: int,
    density: float,
    weighted: bool,
    seed: int,
    *,
    walled: bool = False,
) -> RouteCase:
    """Sinh ``RouteCase`` ngẫu nhiên bằng đúng bộ sinh Exp 1 (MS14 §4.1, ARCHITECTURE §5.8).

    - ``walled=False``: gọi ``generator.search_case(seed, size, density, weighted)``.
    - ``walled=True``: gọi ``generator.walled_case(seed, size)`` (cố định mật độ 0.2 và chi phí
      không đều; bỏ qua ``density`` và ``weighted`` như ghi chú trên tiêu đề).
    """
    if walled:
        grid_rows, raw_start, raw_goal = generator.walled_case(seed, size)
        label = (
            f"Kho ngẫu nhiên {size}×{size} — đích bị vây kín "
            f"(seed={seed}, cố định mật độ=0.2, có trọng số)"
        )
    else:
        grid_rows, raw_start, raw_goal = generator.search_case(seed, size, density, weighted)
        cost_desc = "chi phí không đều (15% ô chậm)" if weighted else "chi phí đều"
        label = f"Kho ngẫu nhiên {size}×{size} (seed={seed}, mật độ={density:g}, {cost_desc})"

    start_cell: Cell = (int(raw_start[0]), int(raw_start[1]))
    goal_cell: Cell = (int(raw_goal[0]), int(raw_goal[1]))
    point_labels: dict[Cell, str] = (
        {start_cell: "S/G"} if start_cell == goal_cell else {start_cell: "S", goal_cell: "G"}
    )

    return RouteCase(
        grid=tuple(grid_rows),
        terrain=dict(instance_io.DEFAULT_TERRAIN),
        cost=dict(instance_io.DEFAULT_COST),
        start=start_cell,
        goal=goal_cell,
        label=label,
        point_labels=point_labels,
    )


def run_all_algorithms(case: RouteCase) -> dict[str, SearchResult]:
    """Chạy cả 5 thuật toán BFS, DFS, UCS, Greedy, A* trên một ``RouteCase`` (đặc tả §6, §4.1).

    Dựng ``Grid`` đúng một lần và giữ ``start``, ``goal`` dạng tuple ``(row, col)``.
    Không dùng cache vì trên lưới 50×50 cả 5 thuật toán chỉ tốn vài mili-giây.
    """
    grid = Grid(case.grid, case.terrain, case.cost)
    start_cell: Cell = (int(case.start[0]), int(case.start[1]))
    goal_cell: Cell = (int(case.goal[0]), int(case.goal[1]))
    return {algo: search(grid, start_cell, goal_cell, algo) for algo in ALGO_ORDER}


def results_table(results: Mapping[str, SearchResult]) -> pd.DataFrame:
    """Chuyển kết quả 5 thuật toán sang bảng so sánh chuẩn Arrow (MS14 §4.1, đặc tả §14.4).

    Các cột gồm đúng: ``Thuật toán``, ``Tìm thấy``, ``Số bước``, ``Chi phí (phút)``, ``Tối ưu``,
    ``Node mở rộng``, ``Thời gian (ms)``. Cột chữ và cột số tách bạch hoàn toàn.
    """
    ucs_res = results.get("ucs")
    ucs_cost = ucs_res.cost if (ucs_res is not None and ucs_res.found) else None

    records: list[dict[str, object]] = []
    for algo in ALGO_ORDER:
        if algo not in results:
            continue
        res = results[algo]
        if res.found and res.cost is not None and ucs_cost is not None:
            if res.cost == ucs_cost:
                opt_str = "✓"
            else:
                diff = res.cost - ucs_cost
                opt_str = f"✗ (+{diff} phút)"
        else:
            opt_str = "—"

        records.append(
            {
                "Thuật toán": ALGO_LABELS.get(algo, algo),
                "Tìm thấy": "Có" if res.found else "Không",
                "Số bước": str(res.moves) if (res.found and res.moves is not None) else "—",
                "Chi phí (phút)": str(res.cost) if (res.found and res.cost is not None) else "—",
                "Tối ưu": opt_str,
                "Node mở rộng": int(res.expanded),
                "Thời gian (ms)": round(float(res.time_ms), 3),
            }
        )

    return pd.DataFrame(records, columns=ROUTE_TABLE_COLUMNS)


def _effective_random_params(
    size: int,
    density: float,
    weighted: bool,
    seed: int,
    walled: bool,
) -> tuple[int, bool, int, float | None, bool | None]:
    """Chuẩn hóa bộ tham số đang chọn để phát hiện khi người dùng đổi thông số chưa bấm sinh."""
    if walled:
        return (int(size), True, int(seed), None, None)
    return (int(size), False, int(seed), float(density), bool(weighted))


def _generate_random_from_state(*, increment_seed: bool) -> None:
    """Callback sinh kho ngẫu nhiên từ các widget hiện tại (và tăng seed nếu bấm Seed kế tiếp)."""
    size = int(st.session_state.get("route_rand_size", 20))
    density = float(st.session_state.get("route_rand_density", 0.2))
    weighted = bool(st.session_state.get("route_rand_weighted", True))
    walled = bool(st.session_state.get("route_rand_walled", False))
    seed = int(st.session_state.get("route_rand_seed", 0))

    if increment_seed:
        seed += 1
        st.session_state["route_rand_seed"] = seed

    try:
        case = random_route_case(size, density, weighted, seed, walled=walled)
    except ValueError as exc:
        st.session_state[_RANDOM_ERROR_KEY] = str(exc)
        return

    st.session_state[_RANDOM_CASE_KEY] = case
    st.session_state[_RANDOM_PARAMS_KEY] = _effective_random_params(
        size, density, weighted, seed, walled
    )
    st.session_state.pop(_RANDOM_ERROR_KEY, None)


def _point_option_label(instance: Instance, option: str) -> str:
    """Định dạng nhãn cho hộp chọn điểm đầu/đích trên kho hiện tại (MS14 §4.1)."""
    if option == "depot":
        return f"Depot {instance.depot}"
    if option == "custom":
        return "Ô tuỳ chọn"
    cell = instance.point_cell(option)
    return f"Task {option} {cell}"


def _clamp_int_state(key: str, default: int, lo: int, hi: int) -> None:
    """Đảm bảo giá trị nguyên của một widget tọa độ nằm trong ``[lo, hi]`` trước khi vẽ."""
    cur = int(st.session_state.get(key, default))
    st.session_state[key] = min(max(cur, lo), hi)


@st.cache_data(show_spinner=False, max_entries=64)
def _cached_search_case_uri(
    grid: tuple[str, ...],
    terrain_items: tuple[tuple[str, str], ...],
    cost_items: tuple[tuple[str, int], ...],
    start: Cell,
    goal: Cell,
    label: str,
    point_label_items: tuple[tuple[Cell, str], ...],
    path_items: tuple[tuple[str, tuple[Cell, ...]], ...],
) -> str:
    """Lưu cache ảnh PNG cho ``draw_search_case`` theo nội dung hình (không cache thuật toán)."""
    case = RouteCase(
        grid=grid,
        terrain=dict(terrain_items),
        cost=dict(cost_items),
        start=start,
        goal=goal,
        label=label,
        point_labels=dict(point_label_items),
    )
    fig = draw_search_case(case, dict(path_items))
    return figure_to_png_uri(fig)


def render_route_panel(instance: Instance) -> None:
    """Hiển thị panel 'Tìm đường — so sánh 5 thuật toán (Module 1)' trên Tab 1 (MS14 §4.1)."""
    st.markdown("### Tìm đường — so sánh 5 thuật toán (Module 1)")

    source = st.radio(
        "Nguồn bản đồ",
        options=["current", "random"],
        index=0,
        format_func=_SOURCE_LABELS.__getitem__,
        horizontal=True,
        key="route_source",
    )

    case: RouteCase | None = None

    if source == "current":
        height = len(instance.grid)
        width = len(instance.grid[0]) if height > 0 else 0
        task_ids = [task.id for task in instance.tasks]
        point_options = ["depot", *task_ids, "custom"]
        default_goal = task_ids[0] if task_ids else "depot"

        if st.session_state.get("route_start") not in point_options:
            st.session_state["route_start"] = "depot"
        if st.session_state.get("route_goal") not in point_options:
            st.session_state["route_goal"] = default_goal

        c_start, c_goal = st.columns(2)
        with c_start:
            start_choice = st.selectbox(
                "Điểm xuất phát",
                options=point_options,
                format_func=lambda opt: _point_option_label(instance, opt),
                key="route_start",
            )
            if start_choice == "custom":
                _clamp_int_state("route_start_row", instance.depot[0], 0, max(height - 1, 0))
                _clamp_int_state("route_start_col", instance.depot[1], 0, max(width - 1, 0))
                sr_col, sc_col = st.columns(2)
                with sr_col:
                    s_row = int(
                        st.number_input(
                            "Hàng xuất phát",
                            min_value=0,
                            max_value=max(height - 1, 0),
                            step=1,
                            key="route_start_row",
                        )
                    )
                with sc_col:
                    s_col = int(
                        st.number_input(
                            "Cột xuất phát",
                            min_value=0,
                            max_value=max(width - 1, 0),
                            step=1,
                            key="route_start_col",
                        )
                    )
                start_cell: Cell = (s_row, s_col)
            else:
                raw_start = instance.point_cell(start_choice)
                start_cell = (int(raw_start[0]), int(raw_start[1]))

        with c_goal:
            goal_choice = st.selectbox(
                "Điểm đích",
                options=point_options,
                format_func=lambda opt: _point_option_label(instance, opt),
                key="route_goal",
            )
            if goal_choice == "custom":
                default_goal_cell = instance.tasks[0].pickup if instance.tasks else instance.depot
                _clamp_int_state("route_goal_row", default_goal_cell[0], 0, max(height - 1, 0))
                _clamp_int_state("route_goal_col", default_goal_cell[1], 0, max(width - 1, 0))
                gr_col, gc_col = st.columns(2)
                with gr_col:
                    g_row = int(
                        st.number_input(
                            "Hàng đích",
                            min_value=0,
                            max_value=max(height - 1, 0),
                            step=1,
                            key="route_goal_row",
                        )
                    )
                with gc_col:
                    g_col = int(
                        st.number_input(
                            "Cột đích",
                            min_value=0,
                            max_value=max(width - 1, 0),
                            step=1,
                            key="route_goal_col",
                        )
                    )
                goal_cell: Cell = (g_row, g_col)
            else:
                raw_goal = instance.point_cell(goal_choice)
                goal_cell = (int(raw_goal[0]), int(raw_goal[1]))

        case = instance_route_case(instance, start_cell, goal_cell)

        start_kind = instance.terrain.get(instance.grid[start_cell[0]][start_cell[1]])
        goal_kind = instance.terrain.get(instance.grid[goal_cell[0]][goal_cell[1]])
        if start_kind == "shelf" or goal_kind == "shelf":
            shelf_notes: list[str] = []
            if start_kind == "shelf":
                shelf_notes.append(f"ô xuất phát {start_cell}")
            if goal_kind == "shelf":
                shelf_notes.append(f"ô đích {goal_cell}")
            st.warning(
                f"Cảnh báo: {' và '.join(shelf_notes)} đang là kệ hàng (#); cả 5 thuật toán sẽ "
                "trả về không tìm thấy đường với 0 node mở rộng."
            )
    else:
        st.session_state.setdefault("route_rand_size", 20)
        st.session_state.setdefault("route_rand_density", 0.2)
        st.session_state.setdefault("route_rand_weighted", True)
        st.session_state.setdefault("route_rand_walled", False)
        st.session_state.setdefault("route_rand_seed", 0)

        r1_c1, r1_c2, r1_c3 = st.columns([1.0, 1.0, 1.4], vertical_alignment="bottom")
        with r1_c1:
            size = int(
                st.selectbox(
                    "Kích thước lưới",
                    options=list(_RANDOM_SIZES),
                    format_func=lambda s: f"{s} × {s}",
                    key="route_rand_size",
                )
            )
        with r1_c2:
            seed = int(
                st.number_input(
                    "Seed",
                    min_value=0,
                    step=1,
                    key="route_rand_seed",
                )
            )
        with r1_c3:
            walled = st.checkbox(
                "Đích bị vây kín (ca không tới được)",
                key="route_rand_walled",
            )

        r2_c1, r2_c2, r2_c3, r2_c4 = st.columns([1.0, 1.4, 1.1, 1.0], vertical_alignment="bottom")
        with r2_c1:
            density = float(
                st.selectbox(
                    "Mật độ vật cản",
                    options=list(_RANDOM_DENSITIES),
                    disabled=walled,
                    key="route_rand_density",
                )
            )
        with r2_c2:
            weighted = st.checkbox(
                "Chi phí không đều (15% ô chậm)",
                disabled=walled,
                key="route_rand_weighted",
            )
        with r2_c3:
            st.button(
                "Sinh kho ngẫu nhiên",
                key="route_rand_generate",
                type="primary",
                on_click=_generate_random_from_state,
                kwargs={"increment_seed": False},
                width="stretch",
            )
        with r2_c4:
            st.button(
                "Seed kế tiếp",
                key="route_rand_next",
                on_click=_generate_random_from_state,
                kwargs={"increment_seed": True},
                width="stretch",
            )

        st.caption(
            "Nhập đúng `seed`, kích thước, mật độ vật cản và loại chi phí từ một dòng trong "
            "`results/exp1_search_raw.csv` sẽ dựng lại chính xác ca thí nghiệm Exp 1 đó. "
            "Ví dụ: `100100` = 10 × 10, chi phí đều, mật độ 0.1. "
            "Với chế độ *đích bị vây kín*, thử `105000`."
        )

        rand_err: str | None = st.session_state.pop(_RANDOM_ERROR_KEY, None)
        if rand_err:
            st.error(rand_err)

        stored_case: RouteCase | None = st.session_state.get(_RANDOM_CASE_KEY)
        if stored_case is None:
            st.caption(
                "Bấm **Sinh kho ngẫu nhiên** (hoặc **Seed kế tiếp**) để sinh bản đồ và so sánh "
                "cả 5 thuật toán tìm đường."
            )
            return

        current_params = _effective_random_params(size, density, weighted, seed, walled)
        if st.session_state.get(_RANDOM_PARAMS_KEY) != current_params:
            st.caption("Thông số đã đổi — bấm Sinh kho ngẫu nhiên để áp dụng.")

        case = stored_case

    assert case is not None
    results = run_all_algorithms(case)
    df = results_table(results)

    # Hiển thị bảng 5 thuật toán toàn chiều rộng để cả 7 cột luôn hiện đủ ở màn hình 1440 px
    st.markdown("#### Bảng so sánh 5 thuật toán")
    st.dataframe(df, hide_index=True, width="stretch")
    st.caption(
        "• **Số bước** = số bước di chuyển (`moves`).  \n"
        "• **Chi phí (phút)** = tổng τ các ô đi vào (ô thường 1 phút, ô chậm 5 phút).  \n"
        "• **Node mở rộng** = số lần lấy trạng thái khỏi frontier không bị bỏ qua, "
        "tính cả ô đích (đặc tả §14.4).  \n"
        "• **Thời gian (ms)** chỉ đo quanh bản thân thuật toán tìm đường.  \n"
        "• **BFS/DFS** bỏ qua trọng số và **Greedy** chỉ đi theo heuristic h nên đường đi "
        "có thể đắt hơn; **UCS** và **A*** luôn cho cùng chi phí tối ưu.  \n"
        "• Bảng này luôn chạy đủ cả 5 thuật toán bất kể thuật toán đang chọn ở thanh bên."
    )

    map_col, _spacer = st.columns([1.4, 1], gap="large")
    with map_col:
        selected_algos = st.multiselect(
            "Thuật toán hiển thị đường đi trên bản đồ",
            options=list(ALGO_ORDER),
            default=["bfs", "astar"],
            format_func=ALGO_LABELS.__getitem__,
            key="route_show_algos",
        )
        paths: dict[str, tuple[Cell, ...]] = {}
        for algo in ALGO_ORDER:
            if algo in selected_algos:
                res = results[algo]
                if res.found and res.path:
                    algo_name = ALGO_LABELS.get(algo, algo)
                    paths[f"{algo_name}: {res.moves} bước / {res.cost} phút"] = res.path

        img_uri = _cached_search_case_uri(
            case.grid,
            tuple(sorted(case.terrain.items())),
            tuple(sorted(case.cost.items())),
            case.start,
            case.goal,
            case.label,
            tuple(sorted(case.point_labels.items())),
            tuple((label, tuple(cells)) for label, cells in paths.items()),
        )
        st.image(img_uri, width="stretch")
