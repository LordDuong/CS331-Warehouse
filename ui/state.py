"""Quản lý trạng thái phiên, thanh bên dùng chung và cache tính toán (đặc tả §15, §9)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import streamlit as st

from warehouse import instance_io
from warehouse.models import Instance, Plan
from warehouse.planner import plan_base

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
