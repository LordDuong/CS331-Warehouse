"""Giao diện Tab 2: 'Base + pin' — lập kế hoạch có pin, trạm sạc và tìm đường có pin (§15)."""

from __future__ import annotations

import hashlib
import json
from typing import Any

import pandas as pd
import streamlit as st

from ui.draw import (
    OUTCOME_LABELS_VI,
    draw_battery,
    draw_energy_path,
    draw_gantt,
    draw_map,
)
from ui.experiments_view import render_energy_experiments
from ui.leg_quality import ALGO_ORDER, compare_plans, leg_quality, plan_summary_row
from ui.state import (
    ALGO_LABELS,
    ENERGY_INSTANCE_KEY,
    Context,
    cached_energy_search,
    cached_plan_energy,
    figure_to_png_uri,
    get_instance,
    reset_instance,
    resolve_energy_algo,
    set_instance,
)
from warehouse import instance_io
from warehouse.demo import ENERGY_STEPS, DemoStep, energy_default
from warehouse.energy import energy_map_matrix
from warehouse.grid import Grid
from warehouse.instance_io import InstanceError
from warehouse.models import Cell, Instance, Plan
from warehouse.planner import (
    activity_segments,
    mode_table,
    with_battery,
    with_charge_params,
    with_refill,
    with_station_active,
    with_station_cell,
)

_ACTIVE_STEP_KEY = "energy_active_step_id"
_EDIT_ERROR_KEY = "energy_edit_error"
_STATION_EDIT_ERROR_KEY = "energy_station_edit_error"
_LAST_UPLOAD_SIG_KEY = "energy_last_upload_sig"
_PATH_QUERY_KEY = "energy_path_query"
_CUSTOM_POINT = "__custom__"

_STATUS_VI: dict[str, str] = {
    "solved": "Khả thi",
    "infeasible": "Vô nghiệm",
    "timeout": "Hết thời gian",
}

_ACTIVITY_VI: dict[str, str] = {
    "task": "Làm task",
    "charge": "Chỉ sạc",
    "idle": "Nghỉ",
}

_DIAGNOSIS_CODE_INFO: dict[str, tuple[int | None, str]] = {
    "task_time_or_base": (1, "thiếu thời gian hoặc vi phạm ràng buộc Base"),
    "task_battery": (2, "thiếu pin cho riêng task"),
    "base_infeasible": (3, "nguyên nhân thuộc Base"),
    "station_shortage": (4, "thiếu trạm sạc"),
    "chain_battery": (5, "thiếu pin theo chuỗi slot"),
    "inconclusive": (None, "hết thời gian — chưa kết luận"),
}


def _sync_editor_state(instance: Instance) -> None:
    """Đồng bộ toàn bộ khóa widget trong expander 'Thông số pin' theo ``instance``."""
    if instance.robots and instance.robots[0].B_max is not None:
        st.session_state["energy_b_max_all"] = int(instance.robots[0].B_max)
    for robot in instance.robots:
        if robot.b0 is not None:
            st.session_state[f"energy_b0_{robot.id}"] = int(robot.b0)
    if instance.energy is not None:
        st.session_state["energy_rho"] = int(instance.energy.rho)
        st.session_state["energy_mu"] = int(instance.energy.mu)
        st.session_state["energy_refill"] = bool(instance.energy.refill)
        for station in instance.energy.stations:
            st.session_state[f"energy_station_{station.id}"] = bool(station.active)
            st.session_state[f"energy_station_row_{station.id}"] = int(station.cell[0])
            st.session_state[f"energy_station_col_{station.id}"] = int(station.cell[1])


def _ensure_editor_state(instance: Instance) -> None:
    """Khởi tạo các khóa widget trong expander 'Thông số pin' nếu chưa tồn tại trong phiên."""
    height = len(instance.grid)
    width = len(instance.grid[0]) if height > 0 else 0
    if (
        "energy_b_max_all" not in st.session_state
        and instance.robots
        and instance.robots[0].B_max is not None
    ):
        st.session_state["energy_b_max_all"] = int(instance.robots[0].B_max)
    for robot in instance.robots:
        key = f"energy_b0_{robot.id}"
        if key not in st.session_state and robot.b0 is not None:
            st.session_state[key] = int(robot.b0)
    if instance.energy is not None:
        if "energy_rho" not in st.session_state:
            st.session_state["energy_rho"] = int(instance.energy.rho)
        if "energy_mu" not in st.session_state:
            st.session_state["energy_mu"] = int(instance.energy.mu)
        if "energy_refill" not in st.session_state:
            st.session_state["energy_refill"] = bool(instance.energy.refill)
        for station in instance.energy.stations:
            key = f"energy_station_{station.id}"
            if key not in st.session_state:
                st.session_state[key] = bool(station.active)
            row_key = f"energy_station_row_{station.id}"
            col_key = f"energy_station_col_{station.id}"
            if row_key not in st.session_state:
                st.session_state[row_key] = int(station.cell[0])
            elif height > 0:
                st.session_state[row_key] = min(max(int(st.session_state[row_key]), 0), height - 1)
            if col_key not in st.session_state:
                st.session_state[col_key] = int(station.cell[1])
            elif width > 0:
                st.session_state[col_key] = min(max(int(st.session_state[col_key]), 0), width - 1)


def _apply_edit(updated: Instance) -> None:
    """Lưu ``Instance`` mới sau chỉnh sửa hợp lệ và đồng bộ lại trạng thái widget."""
    set_instance(ENERGY_INSTANCE_KEY, updated)
    st.session_state[_ACTIVE_STEP_KEY] = None
    st.session_state.pop(_EDIT_ERROR_KEY, None)
    st.session_state.pop(_STATION_EDIT_ERROR_KEY, None)
    _sync_editor_state(updated)


def _reject_edit(instance: Instance, exc: Exception) -> None:
    """Ghi nhận lỗi chỉnh sửa không hợp lệ, giữ nguyên ``instance`` cũ và khôi phục widget."""
    st.session_state[_EDIT_ERROR_KEY] = str(exc)
    _sync_editor_state(instance)


def _on_select_demo_step(step: DemoStep) -> None:
    """Callback áp dụng một bước kịch bản demo Base + pin lên ``energy_default()`` (§12.2)."""
    updated = step.apply(energy_default())
    set_instance(ENERGY_INSTANCE_KEY, updated)
    st.session_state[_ACTIVE_STEP_KEY] = step.id
    st.session_state.pop(_EDIT_ERROR_KEY, None)
    st.session_state.pop(_STATION_EDIT_ERROR_KEY, None)
    _sync_editor_state(updated)


def _on_reset_demo() -> None:
    """Callback khôi phục instance mặc định của Tab 2 (``energy_default()``)."""
    restored = reset_instance(ENERGY_INSTANCE_KEY, energy_default)
    st.session_state[_ACTIVE_STEP_KEY] = None
    st.session_state.pop(_EDIT_ERROR_KEY, None)
    st.session_state.pop(_STATION_EDIT_ERROR_KEY, None)
    _sync_editor_state(restored)


def _on_change_b_max_all() -> None:
    """Callback cập nhật ``B_max`` (đồng thời đặt ``b0 = B_max``) cho mọi robot (MS10 §4.3)."""
    instance = get_instance(ENERGY_INSTANCE_KEY, energy_default)
    new_bmax = int(st.session_state.get("energy_b_max_all", 1))
    try:
        updated = with_battery(instance, B_max=new_bmax)
    except InstanceError as exc:
        _reject_edit(instance, exc)
        return
    _apply_edit(updated)


def _on_change_b0(robot_id: str) -> None:
    """Callback cập nhật pin khởi đầu ``b0`` của riêng một robot (MS10 §4.3)."""
    instance = get_instance(ENERGY_INSTANCE_KEY, energy_default)
    new_b0 = int(st.session_state.get(f"energy_b0_{robot_id}", 0))
    try:
        updated = with_battery(instance, b0=new_b0, robot_id=robot_id)
    except InstanceError as exc:
        _reject_edit(instance, exc)
        return
    _apply_edit(updated)


def _on_change_rho() -> None:
    """Callback cập nhật tốc độ sạc ``ρ`` (đơn vị pin mỗi phút sạc) (MS10 §4.3)."""
    instance = get_instance(ENERGY_INSTANCE_KEY, energy_default)
    new_rho = int(st.session_state.get("energy_rho", 1))
    try:
        updated = with_charge_params(instance, rho=new_rho)
    except InstanceError as exc:
        _reject_edit(instance, exc)
        return
    _apply_edit(updated)


def _on_change_mu() -> None:
    """Callback cập nhật mức pin dự trữ tối thiểu ``μ`` (MS10 §4.3)."""
    instance = get_instance(ENERGY_INSTANCE_KEY, energy_default)
    new_mu = int(st.session_state.get("energy_mu", 0))
    try:
        updated = with_charge_params(instance, mu=new_mu)
    except InstanceError as exc:
        _reject_edit(instance, exc)
        return
    _apply_edit(updated)


def _on_toggle_station(station_id: str) -> None:
    """Callback bật/tắt một trạm sạc trên bản đồ (MS10 §4.3)."""
    instance = get_instance(ENERGY_INSTANCE_KEY, energy_default)
    active = bool(st.session_state.get(f"energy_station_{station_id}", False))
    try:
        updated = with_station_active(instance, station_id, active)
    except InstanceError as exc:
        _reject_edit(instance, exc)
        return
    _apply_edit(updated)


def _on_toggle_refill() -> None:
    """Callback bật/tắt cờ ``refill`` (sạc đầy pin về ``B_max`` ở đầu mỗi slot) (MS10 §4.3)."""
    instance = get_instance(ENERGY_INSTANCE_KEY, energy_default)
    refill = bool(st.session_state.get("energy_refill", False))
    try:
        updated = with_refill(instance, refill)
    except InstanceError as exc:
        _reject_edit(instance, exc)
        return
    _apply_edit(updated)


def _on_move_station(station_id: str) -> None:
    """Callback dời trạm sạc ``station_id`` tới tọa độ mới qua ``with_station_cell`` (MS14 §4.4)."""
    instance = get_instance(ENERGY_INSTANCE_KEY, energy_default)
    row = int(st.session_state.get(f"energy_station_row_{station_id}", 0))
    col = int(st.session_state.get(f"energy_station_col_{station_id}", 0))
    try:
        updated = with_station_cell(instance, station_id, (row, col))
    except InstanceError as exc:
        st.session_state[_STATION_EDIT_ERROR_KEY] = str(exc)
        _sync_editor_state(instance)
        return
    _apply_edit(updated)


def _format_diag_summary(
    code: str | None,
    step_num: int | None,
    tasks: tuple[str, ...],
    no_stations: bool,
) -> str:
    """Định dạng phần chi tiết chẩn đoán (bước, nguyên nhân, task, không trạm) để đối chiếu."""
    details: list[str] = []
    if code is not None:
        default_step, desc = _DIAGNOSIS_CODE_INFO.get(code, (None, code))
        shown_step = step_num if step_num is not None else default_step
        if shown_step is not None:
            details.append(f"bước {shown_step} — {desc}")
        else:
            details.append(desc)
    if tasks:
        details.append(f"task {', '.join(tasks)}")
    if no_stations:
        details.append("không có trạm sạc")
    return "; ".join(details)


def _format_step_comparison(step: DemoStep, plan: Plan) -> tuple[str, bool]:
    """Tạo chuỗi đối chiếu 'Kỳ vọng: … • Thực tế: … ✓/✗' gồm bước chẩn đoán, task và no_stations."""
    expected = _STATUS_VI.get(step.expect_status, step.expect_status)
    exp_detail = _format_diag_summary(
        step.expect_code,
        None,
        step.expect_tasks,
        step.expect_no_stations,
    )
    if exp_detail:
        expected = f"{expected} ({exp_detail})"

    actual = _STATUS_VI.get(plan.status, plan.status)
    if plan.status != "solved" and plan.diagnosis is not None:
        act_detail = _format_diag_summary(
            plan.diagnosis.code,
            plan.diagnosis.step,
            plan.diagnosis.tasks,
            plan.diagnosis.no_stations,
        )
        if act_detail:
            actual = f"{actual} ({act_detail})"

    matched = plan.status == step.expect_status
    if matched and step.expect_code is not None:
        matched = (
            plan.diagnosis is not None
            and plan.diagnosis.code == step.expect_code
            and plan.diagnosis.no_stations == step.expect_no_stations
        )
    if matched and step.expect_tasks:
        matched = plan.diagnosis is not None and plan.diagnosis.tasks == step.expect_tasks

    mark = "✓" if matched else "✗"
    return f"Kỳ vọng: {expected}  •  Thực tế: {actual}  {mark}", matched


def _build_map_routes_and_charges(
    instance: Instance,
    plan: Plan,
) -> tuple[dict[str, tuple[Cell, ...]], list[Cell]]:
    """Chuẩn bị lộ trình theo đúng thứ tự task (khớp màu với Gantt/pin) và các ô sạc ⚡."""
    routes: dict[str, tuple[Cell, ...]] = {}
    charge_points: list[Cell] = []

    if plan.status == "solved":
        task_rows = {
            row.task_id: row
            for row in plan.timetable
            if row.activity == "task" and row.task_id is not None
        }
        # Luôn duyệt task theo thứ tự instance.tasks để giữ đồng bộ màu với task_color_map (§4.2)
        for task in instance.tasks:
            row = task_rows.get(task.id)
            if row is None:
                continue
            route = plan.routes.get((row.robot, row.slot))
            if route is not None and route.cells:
                mode_desc = (
                    f"{row.mode} {row.station}"
                    if row.station is not None and row.mode in ("pre", "post")
                    else row.mode
                )
                routes[f"Task {task.id} ({row.robot}, Slot {row.slot}, {mode_desc})"] = route.cells
                if route.charge_at is not None and 0 <= route.charge_at < len(route.cells):
                    charge_points.append(route.cells[route.charge_at])

        for row in plan.timetable:
            if row.activity != "charge":
                continue
            route = plan.routes.get((row.robot, row.slot))
            if route is not None and route.cells:
                routes[f"Sạc {row.station} ({row.robot}, Slot {row.slot})"] = route.cells
                if route.charge_at is not None and 0 <= route.charge_at < len(route.cells):
                    charge_points.append(route.cells[route.charge_at])
        return routes, charge_points

    for task in instance.tasks:
        leg = plan.legs.get(("depot", task.id))
        if leg is not None and leg.found and leg.path:
            routes[f"Task {task.id} (chiều đi: {leg.time}′)"] = leg.path
    return routes, charge_points


@st.cache_data(show_spinner=False, max_entries=64)
def _cached_energy_map_uri(
    instance_json: str,
    algo: str,
    method: str,
    time_limit_s: float,
    show_energy_layer: bool,
) -> str:
    """Vẽ và lưu cache ảnh PNG bản đồ Tab 2 theo instance, kế hoạch và lớp energy map."""
    instance = instance_io.loads(instance_json)
    plan = cached_plan_energy(instance_json, algo, method, time_limit_s)
    energy_layer: list[list[int | None]] | None = None
    if show_energy_layer:
        active_cells = [s.cell for s in instance.active_stations()]
        energy_layer = energy_map_matrix(Grid.from_instance(instance), active_cells)
    map_routes, charge_points = _build_map_routes_and_charges(instance, plan)
    map_title = (
        "Lộ trình theo lịch (có trạm sạc)"
        if plan.status == "solved"
        else "Đường đi chiều đi từ depot (kế hoạch chưa khả thi)"
    )
    fig = draw_map(
        instance,
        map_routes,
        title=map_title,
        energy_layer=energy_layer,
        charge_points=charge_points,
    )
    return figure_to_png_uri(fig)


@st.cache_data(show_spinner=False, max_entries=64)
def _cached_energy_gantt_uri(
    instance_json: str,
    algo: str,
    method: str,
    time_limit_s: float,
) -> str:
    """Vẽ và lưu cache ảnh PNG biểu đồ Gantt có đoạn sạc trên Tab 2."""
    instance = instance_io.loads(instance_json)
    plan = cached_plan_energy(instance_json, algo, method, time_limit_s)
    segments = (
        {
            (row.robot, row.slot): activity_segments(instance, plan.legs, row)
            for row in plan.timetable
            if row.activity != "idle"
        }
        if plan.status == "solved"
        else {}
    )
    fig = draw_gantt(instance, plan, segments=segments)
    return figure_to_png_uri(fig)


@st.cache_data(show_spinner=False, max_entries=64)
def _cached_energy_battery_uri(
    instance_json: str,
    algo: str,
    method: str,
    time_limit_s: float,
) -> str:
    """Vẽ và lưu cache ảnh PNG biểu đồ pin theo robot trên Tab 2."""
    instance = instance_io.loads(instance_json)
    plan = cached_plan_energy(instance_json, algo, method, time_limit_s)
    fig = draw_battery(instance, plan, plan.legs)
    return figure_to_png_uri(fig)


@st.cache_data(show_spinner=False, max_entries=64)
def _cached_energy_path_uri(
    instance_json: str,
    start: Cell,
    b_start: int,
    goal: Cell,
    algo: str,
    prune_energy_map: bool,
    prune_dominance: bool,
    b_max: int | None,
) -> str:
    """Vẽ và lưu cache ảnh PNG lộ trình truy vấn 'Tìm đường có pin' (M2)."""
    instance = instance_io.loads(instance_json)
    res = cached_energy_search(
        instance_json,
        start,
        b_start,
        goal,
        algo,
        prune_energy_map,
        prune_dominance,
        b_max,
    )
    fig = draw_energy_path(instance, res)
    return figure_to_png_uri(fig)


def _build_timetable_df(plan: Plan) -> pd.DataFrame:
    """Dựng bảng thời gian biểu chi tiết 10 cột cho kế hoạch Base + pin (MS10 §4.3)."""
    records: list[dict[str, Any]] = []
    for row in plan.timetable:
        battery_str = (
            f"{row.battery_start} → {row.battery_end}"
            if row.battery_start is not None and row.battery_end is not None
            else "—"
        )
        records.append(
            {
                "Slot": row.slot,
                "Robot": row.robot,
                "Hoạt động": _ACTIVITY_VI.get(row.activity, row.activity),
                "Task": row.task_id if row.task_id is not None else "—",
                "Chế độ": row.mode if row.mode != "none" else "—",
                "Trạm": row.station if row.station is not None else "—",
                "Bắt đầu (phút)": row.start,
                "Kết thúc (phút)": row.end,
                "Sạc (phút)": row.charge_minutes,
                "Pin (đầu → cuối)": battery_str,
            }
        )
    return pd.DataFrame(records)


def _build_leg_matrix_df(instance: Instance, plan: Plan) -> pd.DataFrame:
    """Dựng ma trận bảng chặng (thời gian và pin) giữa depot, các task và mọi trạm sạc (§12.1)."""
    stations = instance.energy.stations if instance.energy is not None else ()
    points = ["depot", *[t.id for t in instance.tasks], *[s.id for s in stations]]

    records: list[dict[str, str]] = []
    for u in points:
        rec: dict[str, str] = {"Từ \\ Đến": u}
        for v in points:
            leg = plan.legs.get((u, v))
            if leg is None or not leg.found or leg.time is None or leg.energy is None:
                rec[v] = "—"
            else:
                rec[v] = f"{leg.time}′ / {leg.energy}p"
        records.append(rec)
    return pd.DataFrame(records)


def _build_mode_table_df(instance: Instance, plan: Plan) -> pd.DataFrame:
    """Dựng bảng chế độ hoạt động từ ``mode_table``, hiển thị mọi giá trị ``None`` là ``—``."""
    rows = mode_table(instance, plan.legs)
    records = [
        {
            "Task": row["task"],
            "Chế độ": row["mode"],
            "Trạm": row["station"] if row["station"] is not None else "—",
            "τ (phút)": str(row["tau"]) if row["tau"] is not None else "—",
            "E1 (pin)": str(row["E1"]) if row["E1"] is not None else "—",
            "E2 (pin)": str(row["E2"]) if row["E2"] is not None else "—",
            "Slot vừa τ": (
                ", ".join(str(slot) for slot in row["fits_slots"]) if row["fits_slots"] else "—"
            ),
        }
        for row in rows
    ]
    return pd.DataFrame(records)


def _render_battery_editor(instance: Instance) -> None:
    """Hiển thị expander 'Thông số pin' với đầy đủ kiểm tra ``InstanceError`` (MS10 §4.3)."""
    _ensure_editor_state(instance)
    pending_error: str | None = st.session_state.pop(_EDIT_ERROR_KEY, None)

    with st.expander("Thông số pin", expanded=bool(pending_error)):
        if pending_error:
            st.error(pending_error)

        c_bmax, c_rho, c_mu = st.columns(3)
        with c_bmax:
            st.number_input(
                "B_max cho mọi robot (đồng thời đặt b0)",
                min_value=0,
                step=1,
                key="energy_b_max_all",
                on_change=_on_change_b_max_all,
            )
        with c_rho:
            st.number_input(
                "Tốc độ sạc ρ (pin/phút)",
                min_value=0,
                step=1,
                key="energy_rho",
                on_change=_on_change_rho,
            )
        with c_mu:
            st.number_input(
                "Pin dự trữ tối thiểu μ",
                min_value=0,
                step=1,
                key="energy_mu",
                on_change=_on_change_mu,
            )

        st.markdown("**Pin khởi đầu b0 của từng robot**")
        robot_cols = st.columns(max(len(instance.robots), 1))
        for idx, robot in enumerate(instance.robots):
            with robot_cols[idx]:
                st.number_input(
                    f"b0 ({robot.id}, B_max = {robot.B_max})",
                    min_value=0,
                    step=1,
                    key=f"energy_b0_{robot.id}",
                    on_change=_on_change_b0,
                    args=(robot.id,),
                )

        if instance.energy is not None:
            st.markdown("**Trạm sạc và chế độ refill**")
            stations = instance.energy.stations
            toggle_cols = st.columns(len(stations) + 1)
            for idx, station in enumerate(stations):
                with toggle_cols[idx]:
                    st.checkbox(
                        f"Bật trạm {station.id} tại {station.cell}",
                        key=f"energy_station_{station.id}",
                        on_change=_on_toggle_station,
                        args=(station.id,),
                    )
            with toggle_cols[len(stations)]:
                st.checkbox(
                    "Refill (sạc đầy B_max đầu mỗi slot)",
                    key="energy_refill",
                    on_change=_on_toggle_refill,
                )


def _render_station_and_data_editor(instance: Instance) -> None:
    """Hiển thị expander 'Chỉnh trạm và dữ liệu': dời trạm sạc và nhập/xuất JSON (MS14 §4.4)."""
    pending_error: str | None = st.session_state.pop(_STATION_EDIT_ERROR_KEY, None)
    height = len(instance.grid)
    width = len(instance.grid[0]) if height > 0 else 0

    with st.expander("Chỉnh trạm và dữ liệu", expanded=bool(pending_error)):
        if pending_error:
            st.error(pending_error)

        st.markdown("**Dời vị trí trạm sạc**")
        stations = instance.energy.stations if instance.energy is not None else ()
        if not stations:
            st.caption("Instance hiện không khai báo trạm sạc nào.")
        else:
            for station in stations:
                state_desc = "đang bật" if station.active else "đang tắt"
                c_lbl, c_row, c_col, c_btn = st.columns(
                    [1.3, 1.0, 1.0, 1.1], vertical_alignment="bottom"
                )
                with c_lbl:
                    st.markdown(f"**Trạm {station.id}** hiện tại `{station.cell}` ({state_desc})")
                with c_row:
                    st.number_input(
                        f"Hàng trạm {station.id}",
                        min_value=0,
                        max_value=max(height - 1, 0),
                        step=1,
                        key=f"energy_station_row_{station.id}",
                    )
                with c_col:
                    st.number_input(
                        f"Cột trạm {station.id}",
                        min_value=0,
                        max_value=max(width - 1, 0),
                        step=1,
                        key=f"energy_station_col_{station.id}",
                    )
                with c_btn:
                    st.button(
                        "Dời trạm",
                        key=f"energy_move_{station.id}",
                        on_click=_on_move_station,
                        args=(station.id,),
                        width="stretch",
                    )
            st.caption("Trạm sạc phải nằm trên ô thường (.) và không được đặt trùng ô depot.")

        st.markdown("**Nhập / xuất dữ liệu JSON**")
        dl_col, ul_col = st.columns(2)
        pretty_json = json.dumps(instance_io.to_dict(instance), indent=2, ensure_ascii=False) + "\n"
        with dl_col:
            st.download_button(
                "Tải xuống instance JSON",
                data=pretty_json.encode("utf-8"),
                file_name=f"{instance.name or 'warehouse_energy'}.json",
                mime="application/json",
                key="energy_download_json",
                width="stretch",
            )
        with ul_col:
            uploaded = st.file_uploader(
                "Tải lên instance JSON",
                type=["json"],
                key="energy_upload_json",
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
                        if loaded.energy is None or not loaded.energy.enabled:
                            st.error(
                                "Tab Base + pin yêu cầu instance có khối 'energy' đang bật "
                                "(enabled: true) cho phần pin và trạm sạc. Instance cũ được giữ "
                                "nguyên."
                            )
                        else:
                            set_instance(ENERGY_INSTANCE_KEY, loaded)
                            st.session_state[_ACTIVE_STEP_KEY] = None
                            st.session_state.pop(_EDIT_ERROR_KEY, None)
                            st.session_state.pop(_STATION_EDIT_ERROR_KEY, None)
                            st.session_state.pop(_PATH_QUERY_KEY, None)
                            _sync_editor_state(loaded)
                            st.rerun()


def _point_label(instance: Instance, key: str) -> str:
    """Định dạng tên hiển thị cho lựa chọn điểm đầu/đích trong form 'Tìm đường có pin'."""
    if key == _CUSTOM_POINT:
        return "Tọa độ tùy chọn (row, col)"
    if key == "depot":
        return f"Depot {instance.depot}"
    cell = instance.point_cell(key)
    if instance.energy is not None:
        for station in instance.energy.stations:
            if station.id == key:
                state_str = "bật" if station.active else "tắt"
                return f"Trạm {station.id} {cell} ({state_str})"
    return f"Task {key} {cell}"


def _render_energy_path_query(instance: Instance, instance_json: str) -> None:
    """Hiển thị ô truy vấn độc lập 'Tìm đường có pin' (bài toán con 1b, M2 — đặc tả §7, §15)."""
    st.markdown("### Tìm đường có pin (truy vấn độc lập M2)")
    st.caption(
        "Truy vấn này giải bài toán con 1b trên không gian trạng thái `(ô, pin)` (module M2), "
        "hoàn toàn độc lập với bộ lập lịch và quy trình chẩn đoán vô nghiệm 5 bước (đặc tả §7, §9)."
    )

    stations = instance.energy.stations if instance.energy is not None else ()
    point_options = [
        "depot",
        *[t.id for t in instance.tasks],
        *[s.id for s in stations],
        _CUSTOM_POINT,
    ]
    default_goal_idx = 1 if instance.tasks else 0

    height = len(instance.grid)
    width = len(instance.grid[0]) if height > 0 else 0
    default_start_cell = instance.depot
    default_goal_cell = instance.tasks[0].pickup if instance.tasks else instance.depot

    robot_ids = [r.id for r in instance.robots]
    robot_bmax_label = {r.id: f"{r.id} (B_max = {r.B_max})" for r in instance.robots}
    algo_keys = list(ALGO_LABELS)

    # Tránh lỗi khóa phiên cũ nếu vừa tải lên JSON có tập task/trạm/robot hoặc kích thước lưới khác
    if (
        "energy_path_start_select" in st.session_state
        and st.session_state["energy_path_start_select"] not in point_options
    ):
        st.session_state["energy_path_start_select"] = "depot"
    if (
        "energy_path_goal_select" in st.session_state
        and st.session_state["energy_path_goal_select"] not in point_options
    ):
        st.session_state["energy_path_goal_select"] = point_options[default_goal_idx]
    if (
        robot_ids
        and "energy_path_robot" in st.session_state
        and st.session_state["energy_path_robot"] not in robot_ids
    ):
        st.session_state["energy_path_robot"] = robot_ids[0]
    for row_key in ("energy_path_start_row", "energy_path_goal_row"):
        if row_key in st.session_state and height > 0:
            val = int(st.session_state[row_key])
            if not (0 <= val < height):
                st.session_state[row_key] = min(max(val, 0), height - 1)
    for col_key in ("energy_path_start_col", "energy_path_goal_col"):
        if col_key in st.session_state and width > 0:
            val = int(st.session_state[col_key])
            if not (0 <= val < width):
                st.session_state[col_key] = min(max(val, 0), width - 1)

    with st.form(key="energy_path_form"):
        r1_c1, r1_c2, r1_c3 = st.columns([1.2, 1.2, 1.0])
        with r1_c1:
            start_choice = st.selectbox(
                "Điểm xuất phát",
                options=point_options,
                index=0,
                format_func=lambda k: _point_label(instance, k),
                key="energy_path_start_select",
            )
        with r1_c2:
            goal_choice = st.selectbox(
                "Điểm đích",
                options=point_options,
                index=default_goal_idx,
                format_func=lambda k: _point_label(instance, k),
                key="energy_path_goal_select",
            )
        with r1_c3:
            robot_id = st.selectbox(
                "Robot (lấy B_max)",
                options=robot_ids,
                index=0,
                format_func=robot_bmax_label.__getitem__,
                key="energy_path_robot",
            )

        r2_c1, r2_c2, r2_c3, r2_c4 = st.columns([1.0, 1.0, 1.1, 1.1])
        with r2_c1:
            b_start = int(
                st.number_input(
                    "Pin xuất phát",
                    min_value=0,
                    value=5,
                    step=1,
                    key="energy_path_b_start",
                )
            )
        with r2_c2:
            path_algo = st.selectbox(
                "Thuật toán tìm đường",
                options=algo_keys,
                index=algo_keys.index("astar"),
                format_func=ALGO_LABELS.__getitem__,
                key="energy_path_algo",
            )
        with r2_c3:
            prune_map = st.checkbox(
                "Cắt tỉa energy map",
                value=True,
                key="energy_path_prune_map",
            )
        with r2_c4:
            prune_dom = st.checkbox(
                "Cắt tỉa trội (dominance)",
                value=True,
                key="energy_path_prune_dom",
            )

        with st.expander("Tọa độ tùy chọn (dùng khi chọn 'Tọa độ tùy chọn')", expanded=False):
            cc1, cc2, cc3, cc4 = st.columns(4)
            with cc1:
                start_row = int(
                    st.number_input(
                        "Hàng xuất phát",
                        min_value=0,
                        max_value=max(height - 1, 0),
                        value=default_start_cell[0],
                        step=1,
                        key="energy_path_start_row",
                    )
                )
            with cc2:
                start_col = int(
                    st.number_input(
                        "Cột xuất phát",
                        min_value=0,
                        max_value=max(width - 1, 0),
                        value=default_start_cell[1],
                        step=1,
                        key="energy_path_start_col",
                    )
                )
            with cc3:
                goal_row = int(
                    st.number_input(
                        "Hàng đích",
                        min_value=0,
                        max_value=max(height - 1, 0),
                        value=default_goal_cell[0],
                        step=1,
                        key="energy_path_goal_row",
                    )
                )
            with cc4:
                goal_col = int(
                    st.number_input(
                        "Cột đích",
                        min_value=0,
                        max_value=max(width - 1, 0),
                        value=default_goal_cell[1],
                        step=1,
                        key="energy_path_goal_col",
                    )
                )

        submitted = st.form_submit_button("Tìm đường có pin", type="primary")

    if submitted:
        # Luôn ép tọa độ thành tuple (row, col) trước khi truyền vào energy_search (MS10 §4.1)
        if start_choice == _CUSTOM_POINT:
            start_cell: Cell = (int(start_row), int(start_col))
        else:
            raw_start = instance.point_cell(start_choice)
            start_cell = (int(raw_start[0]), int(raw_start[1]))

        if goal_choice == _CUSTOM_POINT:
            goal_cell: Cell = (int(goal_row), int(goal_col))
        else:
            raw_goal = instance.point_cell(goal_choice)
            goal_cell = (int(raw_goal[0]), int(raw_goal[1]))

        st.session_state[_PATH_QUERY_KEY] = {
            "start": start_cell,
            "goal": goal_cell,
            "robot_id": robot_id,
            "b_start": int(b_start),
            "algo": path_algo,
            "prune_map": bool(prune_map),
            "prune_dom": bool(prune_dom),
        }

    saved_query: dict[str, Any] | None = st.session_state.get(_PATH_QUERY_KEY)
    if saved_query is None:
        st.caption(
            "Chọn tham số và bấm **Tìm đường có pin** để chạy truy vấn (mặc định: "
            "depot → A, pin đầu 5, A*, trạm K bật → *Tới được nhờ sạc*, 19 phút, sạc 7 phút)."
        )
        return

    q_start: Cell = (int(saved_query["start"][0]), int(saved_query["start"][1]))
    q_goal: Cell = (int(saved_query["goal"][0]), int(saved_query["goal"][1]))
    q_robot_id = str(saved_query["robot_id"])
    q_b_max = (
        instance.robot(q_robot_id).B_max
        if any(r.id == q_robot_id for r in instance.robots)
        else (instance.robots[0].B_max if instance.robots else None)
    )

    try:
        res = cached_energy_search(
            instance_json,
            q_start,
            int(saved_query["b_start"]),
            q_goal,
            str(saved_query["algo"]),
            bool(saved_query["prune_map"]),
            bool(saved_query["prune_dom"]),
            q_b_max,
        )
    except ValueError as exc:
        st.error(str(exc))
        return

    outcome_vi = OUTCOME_LABELS_VI.get(res.outcome, res.outcome)
    algo_name = ALGO_LABELS.get(res.algo, res.algo)
    if res.found and res.cost is not None:
        st.success(
            f"**{outcome_vi}** — Tổng thời gian: **{res.cost} phút** "
            f"(sạc **{res.charge_minutes} phút**, {res.moves} bước, thuật toán {algo_name})."
        )
    else:
        st.error(
            f"**{outcome_vi}** — Không tìm thấy lộ trình từ `{q_start}` tới `{q_goal}` "
            f"với pin xuất phát {saved_query['b_start']} (thuật toán {algo_name})."
        )

    pm1, pm2, pm3, pm4, pm5, pm6 = st.columns(6)
    pm1.metric("Tổng thời gian", f"{res.cost} phút" if res.cost is not None else "—")
    pm2.metric("Thời gian sạc", f"{res.charge_minutes} phút")
    pm3.metric("Số bước đi", str(res.moves) if res.moves is not None else "—")
    pm4.metric("Node mở rộng", str(res.expanded))
    pm5.metric("Trạng thái sinh", str(res.states_generated))
    pm6.metric("Thời gian chạy", f"{res.time_ms:.2f} ms")

    path_uri = _cached_energy_path_uri(
        instance_json,
        q_start,
        int(saved_query["b_start"]),
        q_goal,
        str(saved_query["algo"]),
        bool(saved_query["prune_map"]),
        bool(saved_query["prune_dom"]),
        q_b_max,
    )
    st.image(path_uri, width="stretch")


_ALGO_NON_OPTIMAL_DESC: dict[str, str] = {
    "bfs": "đường ít bước nhất, không phải nhanh nhất",
    "dfs": "không tối ưu số bước lẫn thời gian và thường đi vòng rất dài",
    "greedy": "chỉ bám theo heuristic h, không bảo đảm đường nhanh nhất",
}


@st.cache_data(show_spinner=False, max_entries=64)
def _cached_compare_energy_rows(
    instance_json: str,
    method: str,
    time_limit_s: float,
) -> list[dict[str, Any]]:
    """Chạy và lưu cache bảng so sánh 5 thuật toán trên Tab 2 theo JSON kho (MS16 §4.6)."""
    instance = instance_io.loads(instance_json)
    plans = compare_plans(instance, "energy", method, time_limit_s)
    opt_legs = plans["astar"].legs
    rows: list[dict[str, Any]] = []
    for algo in ALGO_ORDER:
        p = plans[algo]
        q = leg_quality(instance, p.legs, algo, optimal_legs=opt_legs)
        rows.append(plan_summary_row(instance, "energy", algo, p, q))
    return rows


def _build_compare_df(rows: list[dict[str, Any]]) -> pd.DataFrame:
    """Chuyển danh sách ``plan_summary_row`` sang DataFrame tiếng Việt cho expander so sánh."""
    records: list[dict[str, Any]] = []
    for row in rows:
        diag_str = "—"
        if row["diagnosis_code"]:
            tasks_part = f" ({', '.join(row['diagnosis_tasks'])})" if row["diagnosis_tasks"] else ""
            diag_str = f"{row['diagnosis_code']}{tasks_part}"
        records.append(
            {
                "Thuật toán": ALGO_LABELS.get(row["algo"], row["algo"]),
                "Tối ưu": "Có" if row["optimal"] else "Không",
                "Trạng thái": _STATUS_VI.get(row["status"], row["status"]),
                "Chẩn đoán": diag_str,
                "Di chuyển (= pin)": (
                    f"{row['travel_minutes']}′" if row["travel_minutes"] is not None else "—"
                ),
                "Sạc": f"{row['charge_minutes']}′" if row["charge_minutes"] is not None else "—",
                "Lần sạc": str(row["n_charges"]) if row["n_charges"] is not None else "—",
                "Dư so với A*": f"+{row['extra_minutes']}′" if row["extra_minutes"] > 0 else "0′",
                "Vi phạm Δ": row["n_triangle_violations"],
                "Lời gọi": row["calls"],
                "Thời gian (ms)": round(float(row["time_ms"]), 2),
            }
        )
    return pd.DataFrame(records)


def render(ctx: Context) -> None:
    """Hiển thị toàn bộ nội dung Tab 2 'Base + pin' (đặc tả §12.2, §15; ARCHITECTURE §9)."""
    instance = get_instance(ENERGY_INSTANCE_KEY, energy_default)
    active_step_id: str | None = st.session_state.get(_ACTIVE_STEP_KEY)

    # 1. Tiêu đề và giải thích ngắn mô hình pin
    st.subheader("Base + pin — Lập kế hoạch có pin và trạm sạc")
    st.markdown(
        "Mở rộng **Base + pin** gán dung lượng pin hữu hạn cho từng robot: pin **mang qua các "
        "slot** (trừ khi bật *refill*), các **trạm sạc đặt tách khỏi depot** (mỗi trạm chỉ phục vụ "
        "tối đa 1 robot trong cùng một slot), và thời gian đi tới trạm cộng với số phút sạc được "
        "tính trực tiếp vào độ dài slot."
    )

    effective_algo, _ = resolve_energy_algo(ctx.algo)

    # 2. Kịch bản demo (7 tình huống + Khôi phục mặc định xếp thành 2 hàng × 4 cột)
    st.markdown("### Kịch bản demo")
    demo_items: list[DemoStep | None] = [*ENERGY_STEPS, None]
    for row_start in range(0, len(demo_items), 4):
        row_cols = st.columns(4)
        for col_idx, item in enumerate(demo_items[row_start : row_start + 4]):
            with row_cols[col_idx]:
                if item is not None:
                    st.button(
                        item.title,
                        key=f"energy_step_{item.id}",
                        on_click=_on_select_demo_step,
                        args=(item,),
                        type="primary" if active_step_id == item.id else "secondary",
                        width="stretch",
                    )
                else:
                    st.button(
                        "Khôi phục mặc định",
                        key="energy_reset",
                        on_click=_on_reset_demo,
                        width="stretch",
                    )

    # Tính kế hoạch hiện tại (dùng cache theo chuỗi JSON chuẩn hóa)
    instance_json = instance_io.dumps(instance)
    plan = cached_plan_energy(instance_json, effective_algo, ctx.method, ctx.time_limit_s)

    quality = leg_quality(instance, plan.legs, effective_algo)
    if not quality["optimal"]:
        algo_name = ALGO_LABELS.get(effective_algo, effective_algo)
        desc = _ALGO_NON_OPTIMAL_DESC.get(
            effective_algo, "không bảo đảm đường nhanh nhất theo chi phí phút"
        )
        st.warning(
            f"Bảng chặng dùng **{algo_name}**: {desc}. Vì `e = τ`, chặng dài hơn cũng tốn pin "
            'hơn. Kết quả đúng với bảng chặng này; "vô nghiệm" ở đây chưa chắc kho vô nghiệm thật.'
        )
        diffs = [
            {
                "Task": rt["task"],
                f"Đi-về ({algo_name})": f"{rt['algo_minutes']}′",
                "Đi-về nhanh nhất (A*)": f"{rt['optimal_minutes']}′",
                "Chênh lệch": f"+{rt['algo_minutes'] - rt['optimal_minutes']}′",
            }
            for rt in quality["round_trips"]
            if rt["algo_minutes"] is not None
            and rt["optimal_minutes"] is not None
            and rt["algo_minutes"] - rt["optimal_minutes"] > 0
        ]
        if diffs:
            st.dataframe(pd.DataFrame(diffs), hide_index=True, width="stretch")
        else:
            st.caption("Mọi chuyến đi-về đều bằng tối ưu.")

    active_step = next((step for step in ENERGY_STEPS if step.id == active_step_id), None)
    if active_step is not None:
        comparison, matched = _format_step_comparison(active_step, plan)
        banner_md = f"**Đang chạy:** {active_step.title}\n\n{active_step.note}\n\n**{comparison}**"
        if matched:
            st.info(banner_md)
        else:
            st.warning(banner_md)

    # 3. Thông số pin & Chỉnh trạm/dữ liệu (expanders)
    _render_battery_editor(instance)
    _render_station_and_data_editor(instance)

    # 4. Kết quả lịch: trạng thái, chẩn đoán 5 bước, thống kê, bảng thời gian biểu, Gantt, pin
    st.markdown("### Kết quả lịch")
    if plan.status == "solved":
        st.success(
            "**Khả thi** — Đã tìm thấy thời gian biểu thỏa mãn toàn bộ ràng buộc Base + pin."
        )
    elif plan.status == "infeasible":
        if plan.diagnosis is not None:
            diag = plan.diagnosis
            lines = ["**Vô nghiệm (đã chứng minh)**"]
            if diag.step is not None:
                lines.append(f"**Chẩn đoán (Bước {diag.step}/5):** {diag.message}")
            elif diag.message:
                lines.append(diag.message)
            if diag.tasks:
                lines.append(f"**Task liên quan:** {', '.join(diag.tasks)}")
            if diag.no_stations:
                lines.append("**Trạm sạc:** Không có trạm sạc nào đang hoạt động.")
            st.error("\n\n".join(lines))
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
    st.caption(
        f"Biến CSP: **{plan.stats['n_variables']}** "
        f"({plan.stats['n_x_vars']} biến task X + {plan.stats['n_y_vars']} biến sạc Y) · "
        f"Thuật toán bảng chặng: **{ALGO_LABELS.get(plan.stats['algo'], plan.stats['algo'])}**."
    )

    st.markdown("#### Thời gian biểu chi tiết")
    if plan.status == "solved":
        st.dataframe(_build_timetable_df(plan), hide_index=True, width="stretch")
    else:
        st.caption("Không có thời gian biểu khả thi để hiển thị.")

    # 5. Bản đồ + (Gantt có đoạn sạc & Biểu đồ pin) cạnh nhau để dễ đối chiếu
    left_col, right_col = st.columns([1.05, 1.25], gap="large")

    with left_col:
        st.markdown("#### Bản đồ")
        show_energy_layer = st.checkbox(
            "Lớp energy map",
            value=False,
            key="energy_show_energy_layer",
            help=(
                "Hiển thị năng lượng tối thiểu từ từng ô tới trạm sạc đang bật gần nhất "
                "(Dijkstra ngược)."
            ),
        )
        if show_energy_layer and not instance.active_stations():
            st.caption("Hiện không có trạm sạc nào đang bật (mọi ô hiển thị ∞).")

        map_uri = _cached_energy_map_uri(
            instance_json, effective_algo, ctx.method, ctx.time_limit_s, show_energy_layer
        )
        st.image(map_uri, width="stretch")
        st.caption(
            "Ô tím đậm = trạm sạc đang bật · Ô xám nhạt nét đứt = trạm đang tắt · "
            "⚡ = điểm sạc trong lịch · Màu lộ trình task đồng bộ với Gantt và biểu đồ pin."
        )

    with right_col:
        st.markdown("#### Biểu đồ Gantt (có đoạn sạc)")
        gantt_uri = _cached_energy_gantt_uri(
            instance_json, effective_algo, ctx.method, ctx.time_limit_s
        )
        st.image(gantt_uri, width="stretch")

        st.markdown("#### Biểu đồ pin theo robot")
        battery_uri = _cached_energy_battery_uri(
            instance_json, effective_algo, ctx.method, ctx.time_limit_s
        )
        st.image(battery_uri, width="stretch")

    # 6. Bảng chặng và bảng chế độ hoạt động
    st.markdown("### Bảng chặng")
    leg_col, mode_col = st.columns([1.0, 1.15], gap="large")
    with leg_col:
        st.markdown("#### Ma trận chặng (thời gian / năng lượng)")
        st.dataframe(_build_leg_matrix_df(instance, plan), hide_index=True, width="stretch")
        st.caption("Mỗi ô ghi thời gian (′) / năng lượng (p) giữa depot, các task và các trạm sạc.")
    with mode_col:
        st.markdown("#### Bảng chế độ hoạt động (mode_table)")
        st.dataframe(_build_mode_table_df(instance, plan), hide_index=True, width="stretch")
        st.caption(
            "Giá trị '—' biểu thị không có trạm/chặng trước trạm (direct) "
            "hoặc chặng không tới được."
        )

    # 7. So sánh 5 thuật toán trên kho hiện tại (MS16 §4.6)
    with st.expander("So sánh 5 thuật toán", expanded=False):
        cmp_rows = _cached_compare_energy_rows(instance_json, ctx.method, ctx.time_limit_s)
        st.dataframe(_build_compare_df(cmp_rows), hide_index=True, width="stretch")

    # 8. Ô truy vấn độc lập 'Tìm đường có pin'
    st.divider()
    _render_energy_path_query(instance, instance_json)

    # 9. Mục Thí nghiệm Exp 2+, Exp 3+ (đặc tả §15, §16.2)
    with st.expander("Thí nghiệm (Exp 2+, Exp 3+)", expanded=False):
        render_energy_experiments()
