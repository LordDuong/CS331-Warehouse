"""Giao diện Tab 1: 'Base — đề bài' (đặc tả §15, ARCHITECTURE §9)."""

from __future__ import annotations

import hashlib
import json

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from ui.draw import draw_gantt, draw_map
from ui.experiments_view import render_base_experiments
from ui.state import (
    Context,
    cached_plan_base,
    get_instance,
    reset_instance,
    set_instance,
)
from warehouse import instance_io
from warehouse.demo import BASE_STEPS, DemoStep, base_default
from warehouse.instance_io import InstanceError
from warehouse.models import Cell, Instance, Plan
from warehouse.planner import (
    round_trip_table,
    with_cell,
    with_robot_availability,
    with_slot_length,
)

BASE_INSTANCE_KEY = "base_instance"
_ACTIVE_STEP_KEY = "base_active_step_id"
_HIGHLIGHT_KEY = "base_highlight_cells"
_EDIT_ERROR_KEY = "base_edit_error"
_LAST_UPLOAD_SIG_KEY = "base_last_upload_sig"

_STATUS_VI: dict[str, str] = {
    "solved": "Khả thi",
    "infeasible": "Vô nghiệm",
    "timeout": "Hết thời gian",
}

_TERRAIN_VI: dict[str, str] = {
    "shelf": "Kệ hàng (#)",
    "normal": "Ô thường (.)",
    "slow": "Ô chậm (~)",
}


def _find_terrain_char(instance: Instance, target_kind: str, fallback: str) -> str:
    """Tìm ký tự địa hình ứng với loại ô mong muốn trong ``instance.terrain``."""
    for ch, kind in instance.terrain.items():
        if kind == target_kind:
            return ch
    return fallback


def _diff_cells(before: Instance, after: Instance) -> tuple[Cell, ...]:
    """Liệt kê các ô lưới thay đổi giữa hai instance cùng kích thước để nhấn mạnh trên bản đồ."""
    if len(before.grid) != len(after.grid):
        return ()
    if before.grid and len(before.grid[0]) != len(after.grid[0]):
        return ()
    changed: list[Cell] = []
    for r_idx, (row_a, row_b) in enumerate(zip(before.grid, after.grid, strict=True)):
        for c_idx, (ch_a, ch_b) in enumerate(zip(row_a, row_b, strict=True)):
            if ch_a != ch_b:
                changed.append((r_idx, c_idx))
    return tuple(changed)


def _sync_editor_state(instance: Instance) -> None:
    """Đồng bộ giá trị các widget chỉnh sửa trong ``st.session_state`` theo ``instance``."""
    for slot_idx, length in enumerate(instance.slots, start=1):
        st.session_state[f"base_slot_{slot_idx}"] = int(length)
    for robot in instance.robots:
        st.session_state[f"base_avail_{robot.id}"] = sorted(robot.available)

    height = len(instance.grid)
    width = len(instance.grid[0]) if height > 0 else 0
    if height > 0:
        cur_row = int(st.session_state.get("base_cell_row", 0))
        st.session_state["base_cell_row"] = min(max(cur_row, 0), height - 1)
    if width > 0:
        cur_col = int(st.session_state.get("base_cell_col", 0))
        st.session_state["base_cell_col"] = min(max(cur_col, 0), width - 1)


def _ensure_editor_state(instance: Instance) -> None:
    """Đảm bảo khóa widget chỉnh sửa tồn tại và hợp lệ trước khi khởi tạo widget."""
    all_slots = set(range(1, instance.m + 1))
    for slot_idx, length in enumerate(instance.slots, start=1):
        key = f"base_slot_{slot_idx}"
        if key not in st.session_state:
            st.session_state[key] = int(length)
    for robot in instance.robots:
        key = f"base_avail_{robot.id}"
        if key not in st.session_state:
            st.session_state[key] = sorted(robot.available)
        else:
            st.session_state[key] = [s for s in st.session_state[key] if s in all_slots]

    height = len(instance.grid)
    width = len(instance.grid[0]) if height > 0 else 0
    if height > 0:
        cur_row = int(st.session_state.get("base_cell_row", 0))
        st.session_state["base_cell_row"] = min(max(cur_row, 0), height - 1)
    if width > 0:
        cur_col = int(st.session_state.get("base_cell_col", 0))
        st.session_state["base_cell_col"] = min(max(cur_col, 0), width - 1)


def _on_select_demo_step(step: DemoStep) -> None:
    """Callback áp dụng một bước demo lên instance mặc định và lưu vào phiên."""
    default_inst = base_default()
    updated = step.apply(default_inst)
    set_instance(BASE_INSTANCE_KEY, updated)
    st.session_state[_ACTIVE_STEP_KEY] = step.id
    st.session_state[_HIGHLIGHT_KEY] = _diff_cells(default_inst, updated)
    st.session_state.pop(_EDIT_ERROR_KEY, None)
    _sync_editor_state(updated)


def _on_reset_demo() -> None:
    """Callback khôi phục instance mặc định của Tab 1."""
    restored = reset_instance(BASE_INSTANCE_KEY, base_default)
    st.session_state[_ACTIVE_STEP_KEY] = None
    st.session_state[_HIGHLIGHT_KEY] = ()
    st.session_state.pop(_EDIT_ERROR_KEY, None)
    _sync_editor_state(restored)


def _on_toggle_cell() -> None:
    """Callback bật/tắt kệ hàng tại ô (row, col); giữ nguyên instance cũ nếu có lỗi."""
    instance = get_instance(BASE_INSTANCE_KEY, base_default)
    row = int(st.session_state.get("base_cell_row", 0))
    col = int(st.session_state.get("base_cell_col", 0))

    shelf_char = _find_terrain_char(instance, "shelf", "#")
    normal_char = _find_terrain_char(instance, "normal", ".")
    cur_char = instance.grid[row][col]
    target_char = normal_char if instance.terrain.get(cur_char) == "shelf" else shelf_char

    try:
        updated = with_cell(instance, (row, col), target_char)
    except InstanceError as exc:
        st.session_state[_EDIT_ERROR_KEY] = str(exc)
        return

    set_instance(BASE_INSTANCE_KEY, updated)
    st.session_state[_ACTIVE_STEP_KEY] = None
    st.session_state[_HIGHLIGHT_KEY] = ((row, col),)
    st.session_state.pop(_EDIT_ERROR_KEY, None)
    _sync_editor_state(updated)


def _format_step_comparison(step: DemoStep, plan: Plan) -> tuple[str, bool]:
    """Tạo chuỗi đối chiếu 'Kỳ vọng: … • Thực tế: … ✓/✗' cho bước demo đang chọn."""
    expected = _STATUS_VI.get(step.expect_status, step.expect_status)
    if step.expect_tasks:
        expected = f"{expected} (task {', '.join(step.expect_tasks)})"

    actual = _STATUS_VI.get(plan.status, plan.status)
    if plan.status == "infeasible" and plan.diagnosis is not None and plan.diagnosis.tasks:
        actual = f"{actual} (task {', '.join(plan.diagnosis.tasks)})"

    matched = plan.status == step.expect_status
    if matched and step.expect_code is not None:
        matched = plan.diagnosis is not None and plan.diagnosis.code == step.expect_code
    if matched and step.expect_tasks:
        matched = plan.diagnosis is not None and plan.diagnosis.tasks == step.expect_tasks

    mark = "✓" if matched else "✗"
    return f"Kỳ vọng: {expected}  •  Thực tế: {actual}  {mark}", matched


def _build_map_routes(instance: Instance, plan: Plan) -> dict[str, tuple[Cell, ...]]:
    """Chuẩn bị tập lộ trình vẽ trên bản đồ (chuyến đi-về khi giải được, hoặc chiều đi)."""
    routes: dict[str, tuple[Cell, ...]] = {}
    if plan.status == "solved":
        task_rows = {
            row.task_id: row
            for row in plan.timetable
            if row.activity == "task" and row.task_id is not None
        }
        for task in instance.tasks:
            row = task_rows.get(task.id)
            if row is None:
                continue
            route = plan.routes.get((row.robot, row.slot))
            if route is not None and route.cells:
                routes[f"Task {task.id} ({row.robot}, Slot {row.slot})"] = route.cells
        return routes

    for task in instance.tasks:
        leg = plan.legs.get(("depot", task.id))
        if leg is not None and leg.found and leg.path:
            routes[f"Task {task.id} (chiều đi: {leg.time}′)"] = leg.path
    return routes


def _build_round_trip_df(instance: Instance, plan: Plan) -> pd.DataFrame:
    """Dựng bảng đi-về (Task, Đi, Về, Đi-về, Slot khả thi) từ ``round_trip_table``."""
    rows = round_trip_table(instance, plan.legs)
    records = [
        {
            "Task": row["task"],
            "Đi": f"{row['outward']} phút" if row["outward"] is not None else "Không có đường",
            "Về": f"{row['return']} phút" if row["return"] is not None else "Không có đường",
            "Đi-về": (
                f"{row['round_trip']} phút" if row["round_trip"] is not None else "Không có đường"
            ),
            "Slot khả thi": (
                ", ".join(str(slot) for slot in row["feasible_slots"])
                if row["feasible_slots"]
                else "—"
            ),
        }
        for row in rows
    ]
    return pd.DataFrame(records)


def _build_timetable_df(instance: Instance, plan: Plan) -> pd.DataFrame:
    """Dựng bảng thời gian biểu dạng Robot × Slot (ô trống hiển thị ``Idle``)."""
    lookup = {(row.robot, row.slot): row for row in plan.timetable}
    records: list[dict[str, str]] = []
    for robot in instance.robots:
        record: dict[str, str] = {"Robot": robot.id}
        for slot_idx, length in enumerate(instance.slots, start=1):
            col_label = f"Slot {slot_idx} ({length} phút)"
            cell_row = lookup.get((robot.id, slot_idx))
            if cell_row is not None and cell_row.activity == "task" and cell_row.task_id:
                duration = cell_row.end - cell_row.start
                record[col_label] = f"{cell_row.task_id} ({duration} phút)"
            else:
                record[col_label] = "Idle"
        records.append(record)
    return pd.DataFrame(records)


def _render_editor(instance: Instance) -> None:
    """Hiển thị khu vực 'Chỉnh dữ liệu' bên trong expander và xử lý cập nhật thuần."""
    _ensure_editor_state(instance)
    pending_error: str | None = st.session_state.pop(_EDIT_ERROR_KEY, None)

    with st.expander("Chỉnh dữ liệu", expanded=bool(pending_error)):
        if pending_error:
            st.error(pending_error)

        # 1. Độ dài từng slot
        st.markdown("**Độ dài các slot (phút)**")
        slot_cols = st.columns(max(len(instance.slots), 1))
        for slot_idx, current_len in enumerate(instance.slots, start=1):
            with slot_cols[slot_idx - 1]:
                new_len = int(
                    st.number_input(
                        f"Slot {slot_idx} (phút)",
                        min_value=1,
                        step=1,
                        key=f"base_slot_{slot_idx}",
                    )
                )
            if new_len != current_len:
                try:
                    updated = with_slot_length(instance, slot_idx, new_len)
                except InstanceError as exc:
                    st.error(str(exc))
                else:
                    set_instance(BASE_INSTANCE_KEY, updated)
                    st.session_state[_ACTIVE_STEP_KEY] = None
                    st.session_state[_HIGHLIGHT_KEY] = ()
                    st.rerun()

        # 2. Slot sẵn sàng của từng robot
        st.markdown("**Slot sẵn sàng của từng robot**")
        all_slots = list(range(1, instance.m + 1))
        robot_cols = st.columns(max(len(instance.robots), 1))
        for idx, robot in enumerate(instance.robots):
            with robot_cols[idx]:
                selected = st.multiselect(
                    f"Robot {robot.id}",
                    options=all_slots,
                    format_func=lambda slot_num: f"Slot {slot_num}",
                    key=f"base_avail_{robot.id}",
                )
            if frozenset(selected) != robot.available:
                try:
                    updated = with_robot_availability(instance, robot.id, selected)
                except InstanceError as exc:
                    st.error(str(exc))
                else:
                    set_instance(BASE_INSTANCE_KEY, updated)
                    st.session_state[_ACTIVE_STEP_KEY] = None
                    st.session_state[_HIGHLIGHT_KEY] = ()
                    st.rerun()

        # 3. Đổi kệ hàng ↔ ô thường
        st.markdown("**Đổi vật cản trên bản đồ**")
        height = len(instance.grid)
        width = len(instance.grid[0]) if height > 0 else 0
        c_row, c_col, c_btn = st.columns([1, 1, 1.4], vertical_alignment="bottom")
        with c_row:
            sel_row = int(
                st.number_input(
                    "Hàng (row)",
                    min_value=0,
                    max_value=max(height - 1, 0),
                    step=1,
                    key="base_cell_row",
                )
            )
        with c_col:
            sel_col = int(
                st.number_input(
                    "Cột (col)",
                    min_value=0,
                    max_value=max(width - 1, 0),
                    step=1,
                    key="base_cell_col",
                )
            )
        with c_btn:
            st.button(
                "Đổi kệ ↔ ô thường",
                key="base_toggle_cell",
                on_click=_on_toggle_cell,
                width="stretch",
            )
        if height > 0 and width > 0:
            cur_ch = instance.grid[sel_row][sel_col]
            cur_kind = instance.terrain.get(cur_ch, "normal")
            st.caption(f"Ô ({sel_row}, {sel_col}) hiện tại: {_TERRAIN_VI.get(cur_kind, cur_kind)}.")

        # 4. Tải xuống / tải lên JSON
        st.markdown("**Nhập / xuất dữ liệu JSON**")
        dl_col, ul_col = st.columns(2)
        pretty_json = json.dumps(instance_io.to_dict(instance), indent=2, ensure_ascii=False) + "\n"
        with dl_col:
            st.download_button(
                "Tải xuống instance JSON",
                data=pretty_json.encode("utf-8"),
                file_name=f"{instance.name or 'warehouse_base'}.json",
                mime="application/json",
                key="base_download_json",
                width="stretch",
            )
        with ul_col:
            uploaded = st.file_uploader(
                "Tải lên instance JSON",
                type=["json"],
                key="base_upload_json",
            )
            if uploaded is not None:
                raw_bytes = uploaded.getvalue()
                sig = (
                    uploaded.name,
                    len(raw_bytes),
                    hashlib.sha256(raw_bytes).hexdigest(),
                )
                if st.session_state.get(_LAST_UPLOAD_SIG_KEY) != sig:
                    st.session_state[_LAST_UPLOAD_SIG_KEY] = sig
                    try:
                        text = raw_bytes.decode("utf-8")
                        loaded = instance_io.loads(text)
                    except UnicodeDecodeError:
                        st.error("Tệp tải lên không phải mã hóa UTF-8 hợp lệ.")
                    except InstanceError as exc:
                        st.error(str(exc))
                    else:
                        set_instance(BASE_INSTANCE_KEY, loaded)
                        st.session_state[_ACTIVE_STEP_KEY] = None
                        st.session_state[_HIGHLIGHT_KEY] = ()
                        _sync_editor_state(loaded)
                        st.rerun()


def render(ctx: Context) -> None:
    """Hiển thị toàn bộ nội dung Tab 1 'Base — đề bài' (đặc tả §15, ARCHITECTURE §9)."""
    instance = get_instance(BASE_INSTANCE_KEY, base_default)
    active_step_id: str | None = st.session_state.get(_ACTIVE_STEP_KEY)
    highlight_cells: tuple[Cell, ...] = st.session_state.get(_HIGHLIGHT_KEY, ())

    # 1. Tiêu đề và giới thiệu ngắn (2 câu)
    st.subheader("Base — Lập kế hoạch kho hàng (Đề bài)")
    st.markdown(
        "Bài toán Base kết hợp tìm đường đi ngắn nhất trên lưới kho có kệ hàng và ô chậm "
        "với bài toán thỏa mãn ràng buộc (CSP) để phân công từng task lấy hàng cho một cặp "
        "(robot, slot). "
        "Mọi thời gian đi-về đều được tính trực tiếp từ bộ tìm đường và hệ thống chứng minh "
        "rõ vô nghiệm cũng như phân biệt với trạng thái hết thời gian."
    )

    # 2. Kịch bản demo (xếp thành các hàng 3 cột để canh thẳng hàng)
    st.markdown("### Kịch bản demo")
    demo_items: list[DemoStep | None] = [*BASE_STEPS, None]
    for row_start in range(0, len(demo_items), 3):
        row_cols = st.columns(3)
        for col_idx, item in enumerate(demo_items[row_start : row_start + 3]):
            with row_cols[col_idx]:
                if item is not None:
                    st.button(
                        item.title,
                        key=f"base_step_{item.id}",
                        on_click=_on_select_demo_step,
                        args=(item,),
                        type="primary" if active_step_id == item.id else "secondary",
                        width="stretch",
                    )
                else:
                    st.button(
                        "Khôi phục mặc định",
                        key="base_reset",
                        on_click=_on_reset_demo,
                        width="stretch",
                    )

    # Tính kế hoạch hiện tại (dùng cache theo chuỗi JSON chuẩn hóa)
    instance_json = instance_io.dumps(instance)
    plan = cached_plan_base(instance_json, ctx.algo, ctx.method, ctx.time_limit_s)

    active_step = next((step for step in BASE_STEPS if step.id == active_step_id), None)
    if active_step is not None:
        comparison, matched = _format_step_comparison(active_step, plan)
        banner_md = f"**Đang chạy:** {active_step.title}\n\n{active_step.note}\n\n**{comparison}**"
        if matched:
            st.info(banner_md)
        else:
            st.warning(banner_md)

    # 3. Chỉnh dữ liệu (expander)
    _render_editor(instance)

    # 4. Kết quả: nhãn trạng thái, thông điệp chẩn đoán và thống kê
    st.markdown("### Kết quả")
    if plan.status == "solved":
        st.success("**Khả thi** — Đã tìm thấy thời gian biểu thỏa mãn toàn bộ ràng buộc Base.")
    elif plan.status == "infeasible":
        if plan.diagnosis is not None and plan.diagnosis.message:
            st.error(f"**Vô nghiệm (đã chứng minh)**\n\n{plan.diagnosis.message}")
        else:
            st.error("**Vô nghiệm (đã chứng minh)**")
    else:
        if plan.diagnosis is not None and plan.diagnosis.message:
            st.warning(f"**Hết thời gian — chưa kết luận**\n\n{plan.diagnosis.message}")
        else:
            st.warning("**Hết thời gian — chưa kết luận**")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Lời gọi CSP", f"{plan.stats['calls']}")
    m2.metric("Số backtrack", f"{plan.stats['backtracks']}")
    m3.metric("Thời gian giải CSP", f"{plan.stats['time_ms']:.2f} ms")
    m4.metric("Thời gian bảng chặng", f"{plan.stats['legs_time_ms']:.2f} ms")

    # 5. Bản đồ lộ trình, bảng chặng đi-về, thời gian biểu và biểu đồ Gantt
    left_col, right_col = st.columns([1.05, 1.25], gap="large")

    with left_col:
        st.markdown("#### Bản đồ kho và lộ trình")
        map_routes = _build_map_routes(instance, plan)
        map_title = (
            "Lộ trình đi-về theo lịch"
            if plan.status == "solved"
            else "Đường đi chiều đi từ depot (kế hoạch chưa khả thi)"
        )
        fig_map = draw_map(instance, map_routes, highlight=highlight_cells, title=map_title)
        st.pyplot(fig_map)
        plt.close(fig_map)
        st.caption(
            "Ô xám đậm = kệ hàng (#) · Ô vàng cam = ô chậm (~, 5 phút) · "
            "Ô trắng = ô thường (., 1 phút) · 0/Depot = trạm xuất phát · "
            "Ô xanh lá = ô lấy hàng của các task."
        )

    with right_col:
        st.markdown("#### Bảng chặng đi-về")
        st.dataframe(_build_round_trip_df(instance, plan), hide_index=True, width="stretch")

        st.markdown("#### Thời gian biểu (Robot × Slot)")
        if plan.status == "solved":
            st.dataframe(_build_timetable_df(instance, plan), hide_index=True, width="stretch")
        else:
            st.caption("Không có thời gian biểu khả thi để hiển thị.")

        st.markdown("#### Biểu đồ Gantt")
        fig_gantt = draw_gantt(instance, plan)
        st.pyplot(fig_gantt)
        plt.close(fig_gantt)

    # 6. Mục thí nghiệm Exp 1, Exp 2 (MS05)
    with st.expander("Thí nghiệm (Exp 1, Exp 2)", expanded=False):
        render_base_experiments()
