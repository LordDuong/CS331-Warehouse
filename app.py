"""Điểm vào ứng dụng Streamlit hai tab Smart Warehouse (đặc tả §15, ARCHITECTURE §9)."""

from __future__ import annotations

import streamlit as st

from ui import tab_base, tab_energy
from ui.state import sidebar


def main() -> None:
    """Khởi tạo cấu hình trang, thanh bên dùng chung và hai tab chính (đặc tả §15)."""
    st.set_page_config(page_title="Smart Warehouse", layout="wide")
    st.title("Smart Warehouse Robot Simulator")

    ctx = sidebar()

    base_tab, energy_tab = st.tabs(["Standard — đề bài", "Extended"])
    with base_tab:
        tab_base.render(ctx)
    with energy_tab:
        tab_energy.render(ctx)


if __name__ == "__main__":
    main()
