"""Giao diện Tab 2: 'Base + pin' — giữ chỗ tới milestone MS10 (đặc tả §15)."""

from __future__ import annotations

import streamlit as st

from ui.state import Context


def render(ctx: Context) -> None:
    """Hiển thị thông báo giữ chỗ cho Tab 2 Base + pin (sẽ hoàn thiện ở MS10)."""
    _ = ctx
    st.info("Tab Base + pin sẽ có ở milestone MS10.")
