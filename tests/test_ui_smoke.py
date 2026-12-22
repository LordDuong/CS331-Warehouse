"""Kiểm thử smoke và tương tác giao diện Streamlit bằng ``AppTest`` (MS04 & MS10 §5)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


def _all_messages(at: AppTest) -> str:
    """Gom nội dung chữ từ các khối thông báo và markdown trên trang để kiểm tra."""
    parts: list[str] = []
    for elem in (*at.success, *at.error, *at.warning, *at.info, *at.markdown):
        parts.append(elem.value)
    return "\n".join(parts)


def _find_dataframe_by_columns(at: AppTest, expected_columns: list[str]) -> pd.DataFrame:
    """Tìm bảng ``st.dataframe`` đầu tiên có danh sách cột khớp chính xác ``expected_columns``."""
    for elem in at.dataframe:
        df = elem.value
        if list(df.columns) == expected_columns:
            return df
    found = [list(elem.value.columns) for elem in at.dataframe]
    raise AssertionError(
        f"Không tìm thấy bảng có cột {expected_columns}; các bảng hiện có: {found}"
    )


def test_app_loads_with_both_tabs_solved_and_tables() -> None:
    """Ứng dụng khởi chạy không lỗi, hiển thị đủ các bảng Tab 1 Base và Tab 2 Base + pin."""
    at = AppTest.from_file(APP_PATH, default_timeout=60).run()

    assert not at.exception
    assert at.selectbox(key="sidebar_algo").value == "astar"
    assert at.selectbox(key="sidebar_method").value == "bt_mrv_fc"
    assert at.slider(key="sidebar_time_limit").value == 10
    assert not at.warning

    text = _all_messages(at)
    assert "Khả thi" in text
    assert "Standard" in text
    assert "Extended" in text
    assert "Base + pin" not in text
    assert "Có ở MS11" not in text
    assert "Exp 3" in text
    assert "Exp 4" in text

    # Tab 1: tìm bảng đi-về và thời gian biểu Robot × Slot theo danh sách cột (MS10 §5)
    df_rt = _find_dataframe_by_columns(at, ["Task", "Đi", "Về", "Đi-về", "Slot khả thi"])
    assert list(df_rt["Task"]) == ["A", "B", "C", "D"]
    assert list(df_rt["Đi-về"]) == ["16 phút", "12 phút", "8 phút", "16 phút"]
    assert list(df_rt["Slot khả thi"]) == ["1", "2, 3", "1, 2, 3", "1"]

    df_tt = _find_dataframe_by_columns(
        at,
        [
            "Robot",
            "Slot 1 (16 phút)",
            "Slot 2 (12 phút)",
            "Slot 3 (16 phút)",
        ],
    )
    assert list(df_tt["Robot"]) == ["R1", "R2"]
    assert list(df_tt["Slot 3 (16 phút)"]) == ["Idle", "Idle"]

    # Tab 2: kiểm tra thời gian biểu Base + pin (bước 2 mặc định) và bảng chế độ mode_table
    df_energy_tt = _find_dataframe_by_columns(
        at,
        [
            "Slot",
            "Robot",
            "Hoạt động",
            "Task",
            "Chế độ",
            "Trạm",
            "Bắt đầu (phút)",
            "Kết thúc (phút)",
            "Sạc (phút)",
            "Pin (đầu → cuối)",
        ],
    )
    assert len(df_energy_tt) == 6
    assert "Chỉ sạc" in list(df_energy_tt["Hoạt động"])
    assert "K" in list(df_energy_tt["Trạm"])

    df_modes = _find_dataframe_by_columns(
        at,
        ["Task", "Chế độ", "Trạm", "τ (phút)", "E1 (pin)", "E2 (pin)", "Slot vừa τ"],
    )
    direct_rows = df_modes[df_modes["Chế độ"] == "direct"]
    assert len(direct_rows) == 4
    assert all(val == "—" for val in direct_rows["E1 (pin)"])


def test_demo_steps_1_through_3_and_reset() -> None:
    """Kiểm tra bước 1, 2, 3 (Vô nghiệm kèm danh sách Task A, D) và nút Khôi phục mặc định."""
    at = AppTest.from_file(APP_PATH, default_timeout=60).run()
    assert not at.exception

    for step_key in ("base_step_base-1", "base_step_base-2"):
        at.button(key=step_key).click().run()
        assert not at.exception
        assert any("Khả thi" in msg.value for msg in at.success)
        assert any("✓" in info.value for info in at.info)

    at.button(key="base_step_base-3").click().run()
    assert not at.exception
    assert at.number_input(key="base_slot_1").value == 15

    error_text = "\n".join(err.value for err in at.error)
    assert "Vô nghiệm" in error_text
    assert "- Task A:" in error_text
    assert "- Task D:" in error_text

    info_text = "\n".join(info.value for info in at.info)
    assert "Kỳ vọng:" in info_text
    assert "Thực tế:" in info_text
    assert "✓" in info_text

    at.button(key="base_reset").click().run()
    assert not at.exception
    assert at.number_input(key="base_slot_1").value == 16
    assert any("Khả thi" in msg.value for msg in at.success)


def test_demo_steps_4a_and_4b_behave_as_expected() -> None:
    """Kiểm tra bước 4a (khả thi, R1 nghỉ Slot 2) và bước 4b (kệ tại (6, 6) làm A vô nghiệm)."""
    at = AppTest.from_file(APP_PATH, default_timeout=60).run()
    assert not at.exception

    at.button(key="base_step_base-4a").click().run()
    assert not at.exception
    assert any("Khả thi" in msg.value for msg in at.success)
    assert any("✓" in info.value for info in at.info)
    assert at.multiselect(key="base_avail_R1").value == [1, 3]
    df_tt = _find_dataframe_by_columns(
        at,
        [
            "Robot",
            "Slot 1 (16 phút)",
            "Slot 2 (12 phút)",
            "Slot 3 (16 phút)",
        ],
    )
    assert df_tt.loc[df_tt["Robot"] == "R1", "Slot 2 (12 phút)"].iloc[0] == "Idle"

    at.button(key="base_step_base-4b").click().run()
    assert not at.exception
    assert any("✓" in info.value for info in at.info)
    error_text = "\n".join(err.value for err in at.error)
    assert "Vô nghiệm" in error_text
    assert "- Task A:" in error_text
    assert "Task D" not in error_text


def test_sidebar_warnings_and_manual_edits_preserve_validity() -> None:
    """Cảnh báo thuật toán không tối ưu; chỉnh slot và vật cản (hợp lệ lẫn lỗi) hoạt động đúng."""
    at = AppTest.from_file(APP_PATH, default_timeout=60).run()
    assert not at.exception

    # BFS, DFS, Greedy đều phải hiện cảnh báo; UCS và A* thì không
    for algo in ("bfs", "dfs", "greedy"):
        at.selectbox(key="sidebar_algo").select(algo).run()
        assert not at.exception
        assert len(at.warning) >= 1

    at.selectbox(key="sidebar_algo").select("ucs").run()
    assert not at.exception
    assert not at.warning

    at.selectbox(key="sidebar_algo").select("astar").run()
    assert not at.exception
    assert not at.warning

    # Chỉnh tay Slot 1 từ 16 -> 15 rồi trả về 16
    at.number_input(key="base_slot_1").set_value(15).run()
    assert not at.exception
    assert any("Vô nghiệm" in err.value for err in at.error)
    at.number_input(key="base_slot_1").set_value(16).run()
    assert not at.exception
    assert any("Khả thi" in msg.value for msg in at.success)

    # Đặt kệ hợp lệ tại (6, 6) -> vô nghiệm; bấm lần nữa đổi lại ô thường -> khả thi
    at.number_input(key="base_cell_row").set_value(6).run()
    at.number_input(key="base_cell_col").set_value(6).run()
    at.button(key="base_toggle_cell").click().run()
    assert not at.exception
    assert any("Vô nghiệm" in err.value for err in at.error)

    at.button(key="base_toggle_cell").click().run()
    assert not at.exception
    assert any("Khả thi" in msg.value for msg in at.success)

    # Thử đặt kệ lên ô depot (3, 4) -> báo lỗi InstanceError nhưng vẫn giữ lịch Khả thi
    at.number_input(key="base_cell_row").set_value(3).run()
    at.number_input(key="base_cell_col").set_value(4).run()
    at.button(key="base_toggle_cell").click().run()
    assert not at.exception
    assert any("depot" in err.value.lower() for err in at.error)
    assert any("Khả thi" in msg.value for msg in at.success)


def test_tab2_energy_demo_steps_and_reset() -> None:
    """Kiểm tra đủ 7 tình huống kịch bản Tab 2 (energy-1 .. energy-6b) và nút khôi phục."""
    at = AppTest.from_file(APP_PATH, default_timeout=60).run()
    assert not at.exception

    # Bước 3: B_max = 15 -> Vô nghiệm, chẩn đoán bước 2 liệt kê cả A và D
    at.button(key="energy_step_energy-3").click().run()
    assert not at.exception
    assert at.number_input(key="energy_b_max_all").value == 15
    error_text = "\n".join(err.value for err in at.error)
    assert "Vô nghiệm" in error_text
    assert "A" in error_text
    assert "D" in error_text
    assert "Bước 2" in error_text
    assert any("✓" in info.value for info in at.info)

    # Bước 4: tắt trạm K -> Vô nghiệm, chẩn đoán bước 5 kèm no_stations
    at.button(key="energy_step_energy-4").click().run()
    assert not at.exception
    assert at.checkbox(key="energy_station_K").value is False
    error_text = "\n".join(err.value for err in at.error)
    info_text = "\n".join(info.value for info in at.info)
    assert "Vô nghiệm" in error_text
    assert "Bước 5" in error_text
    assert "không có trạm sạc" in info_text.lower()
    assert "✓" in info_text

    # Bước 6a: b0(R2) = 22, chỉ K -> Vô nghiệm, chẩn đoán bước 4 (thiếu trạm)
    at.button(key="energy_step_energy-6a").click().run()
    assert not at.exception
    assert at.number_input(key="energy_b0_R2").value == 22
    error_text = "\n".join(err.value for err in at.error)
    assert "Vô nghiệm" in error_text
    assert "Bước 4" in error_text
    assert any("✓" in info.value for info in at.info)

    # Bước 6b: bật thêm L -> Khả thi
    at.button(key="energy_step_energy-6b").click().run()
    assert not at.exception
    assert at.checkbox(key="energy_station_L").value is True
    assert not at.error
    assert any("Khả thi" in msg.value for msg in at.success)
    assert any("✓" in info.value for info in at.info)

    # Các bước khả thi còn lại: 1, 2, 5
    for step_key in ("energy_step_energy-1", "energy_step_energy-2", "energy_step_energy-5"):
        at.button(key=step_key).click().run()
        assert not at.exception
        assert not at.error
        assert any("Khả thi" in msg.value for msg in at.success)
        assert any("✓" in info.value for info in at.info)

    # Khôi phục mặc định
    at.button(key="energy_reset").click().run()
    assert not at.exception
    assert at.number_input(key="energy_b_max_all").value == 26
    assert at.checkbox(key="energy_station_K").value is True
    assert at.checkbox(key="energy_station_L").value is False
    assert at.checkbox(key="energy_refill").value is False
    assert not at.error


def test_tab2_energy_path_form_defaults_and_no_station() -> None:
    """Gửi form 'Tìm đường có pin' mặc định (depot -> A, pin 5, A*, K bật) ra 19 phút nhờ sạc."""
    at = AppTest.from_file(APP_PATH, default_timeout=60).run()
    assert not at.exception

    # Gửi form mặc định
    at.button(key="FormSubmitter:energy_path_form-Tìm đường có pin").click().run()
    assert not at.exception

    text = _all_messages(at)
    metric_values = [m.value for m in at.metric]
    assert "Tới được nhờ sạc" in text
    assert "19" in text
    assert any("19" in val for val in metric_values)
    assert any("7" in val for val in metric_values)

    # Tắt trạm K -> cùng truy vấn depot -> A với pin 5 trở thành 'Có đường nhưng không đủ pin'
    at.checkbox(key="energy_station_K").uncheck().run()
    assert not at.exception
    assert "Có đường nhưng không đủ pin" in _all_messages(at)


def test_tab2_battery_edits_energy_layer_and_c12_warning() -> None:
    """Kiểm tra chỉnh thông số pin hợp lệ/lỗi, bật lớp energy map và chạy thật BFS ở Tab 2."""
    at = AppTest.from_file(APP_PATH, default_timeout=60).run()
    assert not at.exception

    # Bật/tắt lớp energy map không lỗi
    at.checkbox(key="energy_show_energy_layer").check().run()
    assert not at.exception
    at.checkbox(key="energy_show_energy_layer").uncheck().run()
    assert not at.exception

    # Đổi B_max cho mọi robot -> cập nhật luôn b0 từng robot
    at.number_input(key="energy_b_max_all").set_value(30).run()
    assert not at.exception
    assert at.number_input(key="energy_b0_R1").value == 30
    assert at.number_input(key="energy_b0_R2").value == 30
    assert not at.error

    # Đặt b0 > B_max (không hợp lệ) -> hiện st.error và giữ nguyên instance trước đó
    at.number_input(key="energy_b0_R1").set_value(99).run()
    assert not at.exception
    assert len(at.error) >= 1
    assert at.number_input(key="energy_b0_R1").value == 30
    assert any("Khả thi" in msg.value for msg in at.success)

    # Đặt rho = 0 (không hợp lệ) -> hiện st.error và giữ nguyên rho = 1
    at.number_input(key="energy_rho").set_value(0).run()
    assert not at.exception
    assert len(at.error) >= 1
    assert at.number_input(key="energy_rho").value == 1

    # Chọn BFS trên sidebar -> Tab 2 chạy trực tiếp BFS (không đổi sang A*) và hiện cảnh báo
    at.selectbox(key="sidebar_algo").select("bfs").run()
    assert not at.exception
    warn_text = "\n".join(w.value for w in at.warning)
    assert "BFS" in warn_text
    assert "chặng dài hơn" in warn_text
    info_text = "\n".join(info.value for info in at.info)
    assert "đã tự động dùng" not in info_text
    caption_text = "\n".join(cap.value for cap in at.caption)
    assert "Thuật toán bảng chặng: **BFS**" in caption_text

    from ui.state import ENERGY_INSTANCE_KEY, cached_plan_energy
    from warehouse import instance_io

    inst = at.session_state[ENERGY_INSTANCE_KEY]
    bfs_plan = cached_plan_energy(instance_io.dumps(inst), "bfs", "bt_mrv_fc", 10.0)
    assert bfs_plan.stats["algo"] == "bfs"


def test_route_panel_current_and_random_cases() -> None:
    """Panel tìm đường (Module 1): bảng mặc định, kho ngẫu nhiên 10×10 Exp 1 và ca vây kín (§5)."""
    route_cols = [
        "Thuật toán",
        "Tìm thấy",
        "Số bước",
        "Chi phí (phút)",
        "Tối ưu",
        "Node mở rộng",
        "Thời gian (ms)",
    ]
    at = AppTest.from_file(APP_PATH, default_timeout=60).run()
    assert not at.exception

    # Mặc định: kho hiện tại depot -> A; A* chi phí 8, BFS chi phí 12
    df_route = _find_dataframe_by_columns(at, route_cols)
    by_algo = df_route.set_index("Thuật toán")
    assert by_algo.loc["A*", "Chi phí (phút)"] == "8"
    assert by_algo.loc["BFS", "Chi phí (phút)"] == "12"

    # Chuyển sang kho ngẫu nhiên -> sinh ca 10×10, mật độ 0.1, không trọng số, seed 100100
    at.radio(key="route_source").set_value("random").run()
    assert not at.exception

    at.selectbox(key="route_rand_size").select(10)
    at.selectbox(key="route_rand_density").select(0.1)
    at.checkbox(key="route_rand_weighted").uncheck()
    at.number_input(key="route_rand_seed").set_value(100100)
    at.button(key="route_rand_generate").click().run()
    assert not at.exception

    df_rand = _find_dataframe_by_columns(at, route_cols).set_index("Thuật toán")
    assert df_rand.loc["BFS", "Số bước"] == "5"
    assert int(df_rand.loc["BFS", "Node mở rộng"]) == 44
    assert df_rand.loc["DFS", "Số bước"] == "55"

    # Bật đích bị vây kín, seed 105000 -> cả 5 thuật toán đều 'Không'
    at.checkbox(key="route_rand_walled").check()
    at.number_input(key="route_rand_seed").set_value(105000)
    at.button(key="route_rand_generate").click().run()
    assert not at.exception

    df_walled = _find_dataframe_by_columns(at, route_cols)
    assert list(df_walled["Tìm thấy"]) == ["Không"] * 5


def test_validation_slow_toggle_and_tab2_station_move() -> None:
    """Kiểm tra 6 dòng ✅, đổi ô thường ↔ ô chậm tại (7,6) và dời trạm K ở Tab 2 (MS14 §5)."""
    at = AppTest.from_file(APP_PATH, default_timeout=60).run()
    assert not at.exception

    # Mặc định có đủ 6 dòng kiểm tra đạt ✅
    text = _all_messages(at)
    assert text.count("✅") == 6

    # Đổi ô (7,6) sang ô chậm -> vô nghiệm kèm task A; bấm lại -> khả thi
    at.number_input(key="base_cell_row").set_value(7)
    at.number_input(key="base_cell_col").set_value(6)
    at.button(key="base_toggle_slow").click().run()
    assert not at.exception
    err_text = "\n".join(err.value for err in at.error)
    assert "Vô nghiệm" in err_text
    assert "Task A" in err_text

    at.button(key="base_toggle_slow").click().run()
    assert not at.exception
    assert not at.error
    assert any("Khả thi" in msg.value for msg in at.success)

    # Tab 2: dời trạm K tới (2,4) -> K thật sự đổi tọa độ, riêng Tab 2 vẫn Khả thi
    at.number_input(key="energy_station_row_K").set_value(2)
    at.number_input(key="energy_station_col_K").set_value(4)
    at.button(key="energy_move_K").click().run()
    assert not at.exception
    assert not at.error
    assert at.session_state["energy_instance"].point_cell("K") == (2, 4)
    assert any("Khả thi" in msg.value for msg in at.tabs[1].success)

    # Thử dời trạm K trùng ô depot (3,4) -> báo lỗi nhắc depot ở Tab 2, K giữ nguyên (2,4)
    at.number_input(key="energy_station_row_K").set_value(3)
    at.number_input(key="energy_station_col_K").set_value(4)
    at.button(key="energy_move_K").click().run()
    assert not at.exception
    assert any("depot" in err.value.lower() for err in at.tabs[1].error)
    assert at.session_state["energy_instance"].point_cell("K") == (2, 4)
    assert any("Khả thi" in msg.value for msg in at.tabs[1].success)
