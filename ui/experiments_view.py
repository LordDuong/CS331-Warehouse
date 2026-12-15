"""Hiển thị kết quả thí nghiệm và nút chạy nhanh trong giao diện Streamlit (đặc tả §15, §16.2)."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path

import pandas as pd
import streamlit as st

from experiments import exp1_search, exp2_csp
from experiments.common import REPO_ROOT, results_dir, save_fig, write_csv

_QUICK_READY_KEY = "exp_base_quick_ready"

_EXP1_CHARTS: tuple[tuple[str, str], ...] = (
    ("expanded", "Số node mở rộng trung bình theo kích thước lưới (thang log)"),
    ("cost_ratio", "Tỷ số chi phí trung bình so với UCS trên bản đồ có trọng số"),
    ("time", "Thời gian chạy trung bình (ms) theo thuật toán"),
)

_EXP2_CHARTS: tuple[tuple[str, str], ...] = (
    ("calls", "Trung vị số lời gọi đệ quy theo số task (thang log)"),
    ("time", "Trung vị thời gian giải CSP theo số task"),
    ("status", "Phân bố trạng thái giải CSP (khả thi / vô nghiệm / hết thời gian)"),
)


def _exp1_check_summary(raw_df: pd.DataFrame) -> str:
    """Tạo chuỗi kiểm tra tính đúng của Exp 1 từ bảng kết quả thô."""
    mismatches = exp1_search.ucs_astar_mismatches(raw_df)
    unreach_rate = exp1_search.unreachable_detection_rate(raw_df)
    return (
        f"Kiểm tra UCS = A*: **{mismatches} sai lệch** · "
        f"Phát hiện ca không tới được: **{unreach_rate * 100:.1f}%** · "
        f"Tổng lượt chạy: **{len(raw_df)}**"
    )


def _exp2_check_summary(raw_df: pd.DataFrame) -> str:
    """Tạo chuỗi kiểm tra nhất quán kết luận của Exp 2 từ bảng kết quả thô."""
    disagreements = exp2_csp.status_disagreements(raw_df)
    n_timeout = int((raw_df["status"] == "timeout").sum())
    return (
        f"Mâu thuẫn kết luận giữa 3 phương pháp (ngoài timeout): **{disagreements}** · "
        f"Số lượt hết thời gian: **{n_timeout}** · "
        f"Tổng lượt giải: **{len(raw_df)}**"
    )


def _render_experiment_block(
    *,
    title: str,
    module_name: str,
    exp_name: str,
    chart_specs: Sequence[tuple[str, str]],
    target_dir: Path,
    check_fn: Callable[[pd.DataFrame], str] | None = None,
) -> None:
    """Hiển thị bảng tóm tắt và các biểu đồ PNG của một thí nghiệm từ ``target_dir``."""
    st.markdown(f"#### {title}")
    summary_path = target_dir / f"{exp_name}_summary.csv"
    raw_path = target_dir / f"{exp_name}_raw.csv"

    if not summary_path.exists():
        rel_dir = target_dir.relative_to(REPO_ROOT)
        st.info(
            f"Chưa có kết quả `{exp_name}` trong `{rel_dir}/`. "
            "Chạy lệnh sau từ thư mục gốc dự án để sinh bảng và biểu đồ:\n\n"
            f"```bash\nuv run python -m {module_name}\n```"
        )
        return

    summary_df = pd.read_csv(summary_path)
    if check_fn is not None and raw_path.exists():
        raw_df = pd.read_csv(raw_path)
        st.caption(check_fn(raw_df))

    st.dataframe(summary_df, hide_index=True, width="stretch")

    existing_charts = [
        (target_dir / f"{exp_name}_{slug}.png", caption)
        for slug, caption in chart_specs
        if (target_dir / f"{exp_name}_{slug}.png").exists()
    ]
    if existing_charts:
        for row_start in range(0, len(existing_charts), 2):
            chunk = existing_charts[row_start : row_start + 2]
            cols = st.columns(len(chunk))
            for col, (png_path, caption) in zip(cols, chunk, strict=True):
                with col:
                    st.image(str(png_path), caption=caption, width="stretch")


def _run_quick_base_experiments() -> None:
    """Chạy cả Exp 1 và Exp 2 ở chế độ nhanh (``quick=True``) và lưu vào ``results/quick/``."""
    raw1 = exp1_search.run(quick=True)
    sum1 = exp1_search.summarize(raw1)
    figs1 = exp1_search.plot(raw1)
    write_csv(raw1, f"{exp1_search.NAME}_raw", quick=True)
    write_csv(sum1, f"{exp1_search.NAME}_summary", quick=True)
    for chart, fig in zip(exp1_search.CHART_NAMES, figs1, strict=True):
        save_fig(fig, f"{exp1_search.NAME}_{chart}", quick=True)

    raw2 = exp2_csp.run(quick=True)
    sum2 = exp2_csp.summarize(raw2)
    figs2 = exp2_csp.plot(raw2)
    write_csv(raw2, f"{exp2_csp.NAME}_raw", quick=True)
    write_csv(sum2, f"{exp2_csp.NAME}_summary", quick=True)
    for chart, fig in zip(exp2_csp.CHART_NAMES, figs2, strict=True):
        save_fig(fig, f"{exp2_csp.NAME}_{chart}", quick=True)


def render_base_experiments() -> None:
    """Hiển thị kết quả Exp 1, Exp 2 từ ``results/`` và nút chạy bản nhanh (đặc tả §15, MS05)."""
    st.markdown(
        "Đọc bảng tổng hợp và biểu đồ từ thư mục `results/`. "
        "Bấm **Chạy bản nhanh** để tái chạy cấu hình gọn (lưu tại `results/quick/`)."
    )

    if st.button("Chạy bản nhanh", key="exp_base_quick"):
        with st.spinner("Đang chạy bản nhanh Exp 1 và Exp 2 (lưu vào results/quick/)..."):
            _run_quick_base_experiments()
        st.session_state[_QUICK_READY_KEY] = True
        st.success("Đã chạy xong bản nhanh Exp 1 và Exp 2 (kết quả lưu trong `results/quick/`).")

    if st.session_state.get(_QUICK_READY_KEY):
        quick_dir = results_dir(quick=True)
        st.markdown("### Kết quả chạy bản nhanh (`results/quick/`)")
        _render_experiment_block(
            title="Exp 1 (bản nhanh) — So sánh 5 thuật toán tìm đường",
            module_name="experiments.exp1_search --quick",
            exp_name=exp1_search.NAME,
            chart_specs=_EXP1_CHARTS,
            target_dir=quick_dir,
            check_fn=_exp1_check_summary,
        )
        _render_experiment_block(
            title="Exp 2 (bản nhanh) — So sánh 3 phương pháp giải CSP",
            module_name="experiments.exp2_csp --quick",
            exp_name=exp2_csp.NAME,
            chart_specs=_EXP2_CHARTS,
            target_dir=quick_dir,
            check_fn=_exp2_check_summary,
        )
        st.divider()

    full_dir = REPO_ROOT / "results"
    st.markdown("### Kết quả chạy đầy đủ (`results/`)")
    _render_experiment_block(
        title="Exp 1 — So sánh 5 thuật toán tìm đường (Base)",
        module_name="experiments.exp1_search",
        exp_name=exp1_search.NAME,
        chart_specs=_EXP1_CHARTS,
        target_dir=full_dir,
        check_fn=_exp1_check_summary,
    )
    _render_experiment_block(
        title="Exp 2 — So sánh 3 phương pháp giải CSP (Base)",
        module_name="experiments.exp2_csp",
        exp_name=exp2_csp.NAME,
        chart_specs=_EXP2_CHARTS,
        target_dir=full_dir,
        check_fn=_exp2_check_summary,
    )
