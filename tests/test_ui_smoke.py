"""Kiểm thử smoke và tương tác giao diện Streamlit bằng ``AppTest`` (MS04 §5)."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


def _all_messages(at: AppTest) -> str:
    """Gom nội dung chữ từ các khối thông báo và markdown trên trang để kiểm tra."""
    parts: list[str] = []
    for elem in (*at.success, *at.error, *at.warning, *at.info, *at.markdown):
        parts.append(elem.value)
    return "\n".join(parts)


def test_app_loads_with_demo_solved_tables_and_tab2_placeholder() -> None:
    """Ứng dụng khởi chạy không lỗi, hiển thị bảng đi-về, thời gian biểu và Tab 2 giữ chỗ."""
    at = AppTest.from_file(APP_PATH, default_timeout=60).run()

    assert not at.exception
    assert at.selectbox(key="sidebar_algo").value == "astar"
    assert at.selectbox(key="sidebar_method").value == "bt_mrv_fc"
    assert at.slider(key="sidebar_time_limit").value == 10
    assert not at.warning

    text = _all_messages(at)
    assert "Khả thi" in text
    assert "Tab Base + pin sẽ có ở milestone MS10." in text

    # Kiểm tra 2 bảng lõi đầu tiên (bảng đi-về và thời gian biểu Robot × Slot);
    # nếu đã có CSV kết quả Exp 1/Exp 2 trong results/, expander thí nghiệm thêm tối đa 2 bảng.
    results_root = Path(__file__).resolve().parent.parent / "results"
    exp_tables = sum(
        (results_root / name).exists()
        for name in ("exp1_search_summary.csv", "exp2_csp_summary.csv")
    )
    assert len(at.dataframe) == 2 + exp_tables
    df_rt = at.dataframe[0].value
    assert list(df_rt.columns) == ["Task", "Đi", "Về", "Đi-về", "Slot khả thi"]
    assert list(df_rt["Task"]) == ["A", "B", "C", "D"]
    assert list(df_rt["Đi-về"]) == ["16 phút", "12 phút", "8 phút", "16 phút"]
    assert list(df_rt["Slot khả thi"]) == ["1", "2, 3", "1, 2, 3", "1"]

    df_tt = at.dataframe[1].value
    assert list(df_tt.columns) == [
        "Robot",
        "Slot 1 (16 phút)",
        "Slot 2 (12 phút)",
        "Slot 3 (16 phút)",
    ]
    assert list(df_tt["Robot"]) == ["R1", "R2"]
    assert list(df_tt["Slot 3 (16 phút)"]) == ["Idle", "Idle"]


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
    df_tt = at.dataframe[1].value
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
