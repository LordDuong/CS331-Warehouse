"""Quản lý trạng thái phiên, thanh bên dùng chung và cache tính toán (đặc tả §15, §9)."""

from __future__ import annotations

import base64
import io
from collections.abc import Callable
from dataclasses import dataclass

import matplotlib.pyplot as plt
import streamlit as st
from matplotlib.figure import Figure

from warehouse import instance_io
from warehouse.models import Cell, EnergySearchResult, Instance, Plan
from warehouse.planner import plan_base, plan_energy
from warehouse.search_energy import energy_search

ALGO_ORDER: tuple[str, ...] = ("bfs", "dfs", "ucs", "greedy", "astar")

ALGO_LABELS: dict[str, str] = {
    "bfs": "BFS",
    "dfs": "DFS",
    "ucs": "UCS",
    "greedy": "Greedy",
    "astar": "A*",
}

METHOD_LABELS: dict[str, str] = {
    "bt": "Backtracking",
    "bt_mrv": "Backtracking + MRV",
    "bt_mrv_fc": "Backtracking + MRV + FC",
}

NON_OPTIMAL_ALGOS: frozenset[str] = frozenset({"bfs", "dfs", "greedy"})
OPTIMAL_ALGOS: frozenset[str] = frozenset({"ucs", "astar"})
ENERGY_INSTANCE_KEY: str = "energy_instance"


@dataclass(frozen=True)
class Context:
    """Ngữ cảnh cấu hình chung từ thanh bên dùng cho cả hai tab (ARCHITECTURE §9)."""

    algo: str
    method: str
    time_limit_s: float


def sidebar() -> Context:
    """Hiển thị thanh bên cấu hình chung và trả về ``Context`` hiện tại (đặc tả §15)."""
    algo_keys = list(ALGO_LABELS)
    method_keys = list(METHOD_LABELS)

    with st.sidebar:
        st.header("Cấu hình chung")

        algo = st.selectbox(
            "Thuật toán tìm đường",
            options=algo_keys,
            index=algo_keys.index("astar"),
            format_func=ALGO_LABELS.__getitem__,
            key="sidebar_algo",
        )
        if algo in NON_OPTIMAL_ALGOS:
            st.warning(
                "Các thuật toán BFS, DFS và Greedy không bảo đảm tìm được đường đi rẻ nhất "
                "trên lưới có trọng số, nên chuyến đi-về có thể dài hơn và kế hoạch có thể "
                "trở thành vô nghiệm."
            )

        method = st.selectbox(
            "Phương pháp giải CSP",
            options=method_keys,
            index=method_keys.index("bt_mrv_fc"),
            format_func=METHOD_LABELS.__getitem__,
            key="sidebar_method",
        )

        time_limit_s = st.slider(
            "Giới hạn thời gian CSP (giây)",
            min_value=1,
            max_value=60,
            value=10,
            step=1,
            key="sidebar_time_limit",
        )

    return Context(algo=algo, method=method, time_limit_s=float(time_limit_s))


def get_instance(key: str, default_factory: Callable[[], Instance]) -> Instance:
    """Lấy ``Instance`` theo khóa trong ``st.session_state``; khởi tạo nếu chưa có (§9)."""
    if key not in st.session_state:
        st.session_state[key] = default_factory()
    instance: Instance = st.session_state[key]
    return instance


def set_instance(key: str, instance: Instance) -> None:
    """Lưu ``Instance`` mới vào ``st.session_state`` theo khóa chỉ định (ARCHITECTURE §9)."""
    st.session_state[key] = instance


def reset_instance(key: str, default_factory: Callable[[], Instance]) -> Instance:
    """Khôi phục ``Instance`` mặc định vào ``st.session_state`` và trả về bản mới (§9)."""
    instance = default_factory()
    st.session_state[key] = instance
    return instance


@st.cache_data(show_spinner=False)
def cached_plan_base(
    instance_json: str,
    algo: str,
    method: str,
    time_limit_s: float,
) -> Plan:
    """Chạy và lưu cache kết quả ``plan_base`` theo chuỗi JSON chuẩn hóa (ARCHITECTURE §9)."""
    instance = instance_io.loads(instance_json)
    return plan_base(instance, algo=algo, method=method, time_limit_s=time_limit_s)


def resolve_energy_algo(algo: str) -> tuple[str, bool]:
    """Giữ nguyên thuật toán bảng chặng cho Tab 2 Base + pin (đặc tả §14.3, C12 sửa đổi).

    Từ MS16 (C12 sửa đổi ngày 19/12/2026), mọi thuật toán tìm đường hợp lệ trong ``ALGO_ORDER``
    đều được chạy trực tiếp ở Base + pin (không tự đổi sang A*), nên hàm luôn trả về
    ``(algo, False)``. Giữ nguyên tên và chữ ký để tương thích các nơi gọi cũ.
    """
    if algo not in ALGO_ORDER:
        valid = ", ".join(ALGO_ORDER)
        raise ValueError(f"Thuật toán tìm đường không hợp lệ: '{algo}'. Chọn một trong: {valid}.")
    return algo, False


@st.cache_data(show_spinner=False)
def cached_plan_energy(
    instance_json: str,
    algo: str,
    method: str,
    time_limit_s: float,
) -> Plan:
    """Chạy và lưu cache kết quả ``plan_energy`` theo chuỗi JSON chuẩn hóa (ARCHITECTURE §9)."""
    instance = instance_io.loads(instance_json)
    return plan_energy(instance, algo=algo, method=method, time_limit_s=time_limit_s)


@st.cache_data(show_spinner=False)
def cached_energy_search(
    instance_json: str,
    start: Cell,
    b_start: int,
    goal: Cell,
    algo: str,
    prune_energy_map: bool,
    prune_dominance: bool,
    b_max: int | None,
) -> EnergySearchResult:
    """Chạy và lưu cache kết quả ``energy_search`` theo chuỗi JSON chuẩn hóa (đặc tả §7, §9).

    Luôn chuyển ``start`` và ``goal`` về tuple ``(row, col)`` trước khi gọi ``energy_search``
    để tránh lỗi so sánh hoặc khóa từ điển khi tọa độ lấy từ widget ở dạng list.
    """
    instance = instance_io.loads(instance_json)
    start_cell: Cell = (int(start[0]), int(start[1]))
    goal_cell: Cell = (int(goal[0]), int(goal[1]))
    return energy_search(
        instance,
        start_cell,
        int(b_start),
        goal_cell,
        algo,
        prune_energy_map=bool(prune_energy_map),
        prune_dominance=bool(prune_dominance),
        b_max=None if b_max is None else int(b_max),
    )


def figure_to_png_uri(fig: Figure) -> str:
    """Chuyển ``Figure`` matplotlib thành chuỗi PNG data URI và đóng hình ngay sau khi xuất.

    Giống ``ui/experiments_view.py``, trả về data URI để ``st.image`` đi qua nhánh URL nhanh
    và cho phép cache PNG theo khóa đầu vào mà không giải mã lại PIL ở mỗi lần rerun.
    """
    buf = io.BytesIO()
    try:
        fig.savefig(buf, format="png", bbox_inches="tight")
    finally:
        plt.close(fig)
    encoded = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"
