"""Hiển thị kết quả thí nghiệm và nút chạy nhanh trong giao diện Streamlit (đặc tả §15, §16.2)."""

from __future__ import annotations

import base64
from collections.abc import Callable, Sequence
from pathlib import Path
from types import ModuleType

import pandas as pd
import streamlit as st

from experiments import (
    exp1_search,
    exp1p_energy_search,
    exp2_csp,
    exp2p_energy_csp,
    exp3p_threshold,
    exp4p_ablation,
    exp5p_fleet,
)
from experiments.common import REPO_ROOT, results_dir, save_fig, write_csv

_QUICK_READY_KEY = "exp_base_quick_ready"
_ENERGY_QUICK_READY_KEY = "exp_energy_quick_ready"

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

_EXP1P_CHARTS: tuple[tuple[str, str], ...] = (
    ("expanded", "Hiệu quả cắt tỉa trên không gian (ô, pin) theo thuật toán (thang log)"),
    ("state_ratio", "Tỷ số mở rộng so với tìm đường Base M1 (state_ratio)"),
    ("outcomes", "Phân bố tỷ lệ 4 loại kết luận theo mức pin B_max / E* và số trạm"),
)

_EXP2P_CHARTS: tuple[tuple[str, str], ...] = (
    ("calls", "Trung vị số lời gọi đệ quy CSP có pin theo từng họ tham số (thang log)"),
    ("time", "Trung vị thời gian giải CSP có pin theo từng họ tham số (ms)"),
    ("status", "Phân bố trạng thái giải CSP có pin (khả thi / vô nghiệm / hết thời gian)"),
    ("diagnosis", "Phân bố nguyên nhân vô nghiệm theo chẩn đoán 5 bước (bt_mrv_fc)"),
)

_EXP3P_CHARTS: tuple[tuple[str, str], ...] = (
    ("feasible", "Tỷ lệ khả thi theo α và các mốc ngưỡng trên instance demo"),
    ("calls", "Trung vị số lời gọi đệ quy và thời gian giải theo α (vùng khó nhất)"),
)

_EXP4P_CHARTS: tuple[tuple[str, str], ...] = (
    ("solved", "Ảnh hưởng của từng ràng buộc tới tỷ lệ khả thi (% solved)"),
    ("cost", "So sánh backtrack và thời gian giải khi bật/tắt ràng buộc"),
)

_EXP5P_CHARTS: tuple[tuple[str, str], ...] = (
    (
        "fleet",
        "Phần A — Pin tối thiểu (× chuyến đi-về TB) và tỷ lệ khả thi theo số robot & số trạm",
    ),
    ("sharing", "Phần B — Dùng chung 1 trạm cho 2 robot khi khối lượng N tăng (α = 1.5 và 2.5)"),
    ("placement", "Phần C — Bản đồ vị trí đặt 1 trạm sạc (instance 0) và khả thi theo độ vòng TB"),
    ("algorithms", "Phần D — Tỷ lệ khả thi theo 5 thuật toán tìm chặng và hệ số pin α"),
)


def _file_stamp(path: Path) -> tuple[str, int, int]:
    """Trả về khóa cache ``(đường dẫn, mtime_ns, kích thước)`` cho tệp kết quả (MS11 §4.7)."""
    stat = path.stat()
    return str(path), stat.st_mtime_ns, stat.st_size


@st.cache_data(show_spinner=False)
def _cached_read_csv(path_str: str, mtime_ns: int, size: int) -> pd.DataFrame:
    """Đọc và lưu cache tệp CSV theo đường dẫn và thời điểm chỉnh sửa (MS11 §4.7)."""
    _ = (mtime_ns, size)
    return pd.read_csv(path_str)


@st.cache_data(show_spinner=False)
def _cached_png_data_uri(path_str: str, mtime_ns: int, size: int) -> str:
    """Đọc và lưu cache ảnh PNG dạng ``data:image/png;base64,...`` theo mtime (MS11 §4.7).

    Trả về data URI để ``st.image`` đi qua nhánh URL nhanh thay vì giải mã lại PNG qua PIL ở mỗi
    lần rerun Streamlit.
    """
    _ = (mtime_ns, size)
    encoded = base64.b64encode(Path(path_str).read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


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


def _exp1p_check_summary(raw_df: pd.DataFrame) -> str:
    """Tạo chuỗi kiểm tra tính đúng của Exp 1+ từ bảng kết quả thô."""
    mismatches = exp1p_energy_search.ucs_astar_mismatches(raw_df)
    ast_both = raw_df[(raw_df["algo_or_method"] == "astar") & (raw_df["pruning"] == "both")]
    ratio_str = (
        f"{float(ast_both['state_ratio'].astype(float).mean()):.2f}×" if not ast_both.empty else "—"
    )
    return (
        f"Kiểm tra UCS = A* trên (ô, pin): **{mismatches} sai lệch** · "
        f"`state_ratio` TB của A* (cả hai cắt tỉa): **{ratio_str}** · "
        f"Tổng lượt chạy: **{len(raw_df)}**"
    )


def _exp2p_check_summary(raw_df: pd.DataFrame) -> str:
    """Tạo chuỗi kiểm tra nhất quán kết luận của Exp 2+ từ bảng kết quả thô."""
    disagreements = exp2p_energy_csp.status_disagreements(raw_df)
    n_timeout = int((raw_df["status"] == "timeout").sum())
    return (
        f"Mâu thuẫn kết luận giữa các phương pháp (ngoài timeout): **{disagreements}** · "
        f"Số lượt hết thời gian: **{n_timeout}** · "
        f"Tổng lượt giải: **{len(raw_df)}**"
    )


def _exp3p_check_summary(raw_df: pd.DataFrame) -> str:
    """Tạo chuỗi kiểm tra nhất quán và vùng khó nhất của Exp 3+ từ bảng kết quả thô."""
    summary = exp3p_threshold.summarize(raw_df)
    disagreements = summary.attrs["status_disagreements"]
    hardest = summary.attrs.get("hardest_alpha")
    skipped = summary.attrs.get("skipped_base_infeasible", 0)
    hardest_str = f"α = {hardest:g}" if hardest is not None else "—"
    return (
        f"Mâu thuẫn kết luận (ngoài timeout): **{disagreements}** · "
        f"Vùng khó nhất (`bt_mrv_fc`): **{hardest_str}** · "
        f"Bỏ qua Base-infeasible: **{skipped}** · "
        f"Tổng lượt giải: **{len(raw_df)}**"
    )


def _exp4p_check_summary(raw_df: pd.DataFrame) -> str:
    """Tạo chuỗi tóm tắt bật/tắt ràng buộc của Exp 4+ từ bảng kết quả thô."""
    summary = exp4p_ablation.summarize(raw_df)
    hardest = summary.attrs.get("hardest_constraint", {})
    effort = summary.attrs.get("effort_toggles", {})
    skipped = summary.attrs.get("skipped_base_infeasible", 0)
    n_timeout = int((raw_df["status"] == "timeout").sum())
    if hardest:
        top_desc = (
            f"`{hardest['toggle']}={hardest['toggle_value']}` "
            f"(Δ% khả thi {hardest['delta_pct_solved']:+.1f} điểm %, "
            f"Δbt TB {hardest['delta_mean_backtracks']:+.1f}, "
            f"tỷ số thời gian {hardest['time_ratio_vs_default']:.2f}×)"
        )
    else:
        top_desc = "—"
    effort_desc = ""
    if effort:
        eff_parts = [
            f"`{v['toggle']}={v['toggle_value']}` "
            f"({v['delta_pct_solved']:+.1f} điểm %, {v['time_ratio_vs_default']:.2f}×)"
            for v in effort.values()
        ]
        effort_desc = " · Biến thể mô hình/bộ giải: " + ", ".join(eff_parts)
    return (
        f"Ràng buộc khó nhất: **{top_desc}**{effort_desc} · "
        f"Bỏ qua Base-infeasible: **{skipped}** · "
        f"Hết thời gian: **{n_timeout}** · "
        f"Tổng lượt giải: **{len(raw_df)}**"
    )


def _exp5p_check_summary(raw_df: pd.DataFrame) -> str:
    """Tạo chuỗi tóm tắt Phần A (min α theo số robot × số trạm) của Exp 5+ từ CSV thô."""
    summary = exp5p_fleet.summarize(raw_df)
    part_a = summary.attrs.get("part_a", pd.DataFrame())
    skipped = summary.attrs.get("skipped_base_infeasible", {})
    n_timeout = int((raw_df["status"] == "timeout").sum())
    if not part_a.empty:
        cells: list[str] = []
        for _, r in part_a.sort_values(["robots", "stations"]).iterrows():
            k = int(r["robots"])
            s = int(r["stations"])
            if float(r["share_base_infeasible"]) >= 1.0:
                cells.append(f"{k}R/{s}K: Base-infeas")
            elif pd.notna(r["median_min_alpha"]):
                cells.append(
                    f"{k}R/{s}K: α={float(r['median_min_alpha']):.2f} "
                    f"({float(r['share_solved_by_4']) * 100:.0f}%)"
                )
            else:
                cells.append(f"{k}R/{s}K: 0%")
        part_a_str = " | ".join(cells)
    else:
        part_a_str = "—"
    return (
        f"Phần A (trung vị min α & % khả thi ≤ 4.0): **{part_a_str}** · "
        f"Bỏ qua Base-infeasible: `{skipped}` · "
        f"Hết thời gian: **{n_timeout}** · "
        f"Tổng lượt giải: **{len(raw_df)}**"
    )


_CHECK_FUNCTIONS: dict[str, Callable[[pd.DataFrame], str]] = {
    exp1_search.NAME: _exp1_check_summary,
    exp2_csp.NAME: _exp2_check_summary,
    exp1p_energy_search.NAME: _exp1p_check_summary,
    exp2p_energy_csp.NAME: _exp2p_check_summary,
    exp3p_threshold.NAME: _exp3p_check_summary,
    exp4p_ablation.NAME: _exp4p_check_summary,
    exp5p_fleet.NAME: _exp5p_check_summary,
}


@st.cache_data(show_spinner=False)
def _cached_check_text(exp_name: str, raw_path_str: str, mtime_ns: int, size: int) -> str:
    """Tính và lưu cache chuỗi kiểm tra tóm tắt từ CSV thô theo đường dẫn và mtime (MS11 §4.7)."""
    fn = _CHECK_FUNCTIONS.get(exp_name)
    if fn is None:
        return ""
    raw_df = _cached_read_csv(raw_path_str, mtime_ns, size)
    return fn(raw_df)


def _render_experiment_block(
    *,
    title: str,
    module_name: str,
    exp_name: str,
    chart_specs: Sequence[tuple[str, str]],
    target_dir: Path,
    show_check: bool = True,
) -> None:
    """Hiển thị bảng tóm tắt và các biểu đồ PNG của một thí nghiệm từ ``target_dir`` (có cache)."""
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

    summary_df = _cached_read_csv(*_file_stamp(summary_path))
    if show_check and exp_name in _CHECK_FUNCTIONS and raw_path.exists():
        caption_text = _cached_check_text(exp_name, *_file_stamp(raw_path))
        if caption_text:
            st.caption(caption_text)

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
                    img_uri = _cached_png_data_uri(*_file_stamp(png_path))
                    st.image(img_uri, caption=caption, width="stretch")


def _run_quick_modules(modules: Sequence[ModuleType]) -> None:
    """Chạy danh sách module thí nghiệm ở chế độ nhanh (``quick=True``) vào ``results/quick/``."""
    for mod in modules:
        raw_df = mod.run(quick=True)
        summary_df = mod.summarize(raw_df)
        figs = mod.plot(raw_df)
        write_csv(raw_df, f"{mod.NAME}_raw", quick=True)
        write_csv(summary_df, f"{mod.NAME}_summary", quick=True)
        for chart, fig in zip(mod.CHART_NAMES, figs, strict=True):
            save_fig(fig, f"{mod.NAME}_{chart}", quick=True)


def _run_quick_base_experiments() -> None:
    """Chạy cả Exp 1 và Exp 2 ở chế độ nhanh (``quick=True``) và lưu vào ``results/quick/``."""
    _run_quick_modules((exp1_search, exp2_csp))


def _run_quick_energy_experiments() -> None:
    """Chạy Exp 1+ … 5+ ở chế độ nhanh (``quick=True``) và lưu vào ``results/quick/``."""
    _run_quick_modules(
        (exp1p_energy_search, exp2p_energy_csp, exp3p_threshold, exp4p_ablation, exp5p_fleet)
    )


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
        )
        _render_experiment_block(
            title="Exp 2 (bản nhanh) — So sánh 3 phương pháp giải CSP",
            module_name="experiments.exp2_csp --quick",
            exp_name=exp2_csp.NAME,
            chart_specs=_EXP2_CHARTS,
            target_dir=quick_dir,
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
    )
    _render_experiment_block(
        title="Exp 2 — So sánh 3 phương pháp giải CSP (Base)",
        module_name="experiments.exp2_csp",
        exp_name=exp2_csp.NAME,
        chart_specs=_EXP2_CHARTS,
        target_dir=full_dir,
    )


def _render_energy_blocks(target_dir: Path, *, quick: bool) -> None:
    """Hiển thị đủ 5 khối kết quả Exp 1+ … 5+ từ ``target_dir``."""
    suffix = " (bản nhanh)" if quick else ""
    flag = " --quick" if quick else ""
    _render_experiment_block(
        title=f"Exp 1+{suffix} — Tìm đường trên trạng thái (ô, pin) và cắt tỉa",
        module_name=f"experiments.exp1p_energy_search{flag}",
        exp_name=exp1p_energy_search.NAME,
        chart_specs=_EXP1P_CHARTS,
        target_dir=target_dir,
    )
    _render_experiment_block(
        title=f"Exp 2+{suffix} — So sánh các phương pháp giải CSP Base + pin",
        module_name=f"experiments.exp2p_energy_csp{flag}",
        exp_name=exp2p_energy_csp.NAME,
        chart_specs=_EXP2P_CHARTS,
        target_dir=target_dir,
    )
    _render_experiment_block(
        title=f"Exp 3+{suffix} — Quét ngưỡng dung lượng pin B_max và vùng khó nhất",
        module_name=f"experiments.exp3p_threshold{flag}",
        exp_name=exp3p_threshold.NAME,
        chart_specs=_EXP3P_CHARTS,
        target_dir=target_dir,
    )
    _render_experiment_block(
        title=f"Exp 4+{suffix} — Bật/tắt từng ràng buộc (ablation)",
        module_name=f"experiments.exp4p_ablation{flag}",
        exp_name=exp4p_ablation.NAME,
        chart_specs=_EXP4P_CHARTS,
        target_dir=target_dir,
    )
    _render_experiment_block(
        title=f"Exp 5+{suffix} — Quy mô đội robot, dùng chung trạm, vị trí trạm & thuật toán chặng",
        module_name=f"experiments.exp5p_fleet{flag}",
        exp_name=exp5p_fleet.NAME,
        chart_specs=_EXP5P_CHARTS,
        target_dir=target_dir,
    )


def render_energy_experiments() -> None:
    """Hiển thị kết quả Exp 1+ … 5+ từ ``results/`` và nút chạy bản nhanh (đặc tả §15, MS17)."""
    st.markdown(
        "Đọc bảng tổng hợp và biểu đồ Base + pin (Exp 1+ … 5+) từ thư mục `results/`. "
        "Bấm **Chạy bản nhanh** để tái chạy cấu hình gọn (lưu tại `results/quick/`)."
    )

    if st.button("Chạy bản nhanh", key="exp_energy_quick"):
        with st.spinner("Đang chạy bản nhanh Exp 1+ … 5+ (lưu vào results/quick/)..."):
            _run_quick_energy_experiments()
        st.session_state[_ENERGY_QUICK_READY_KEY] = True
        st.success("Đã chạy xong bản nhanh Exp 1+ … 5+ (kết quả lưu trong `results/quick/`).")

    if st.session_state.get(_ENERGY_QUICK_READY_KEY):
        quick_dir = results_dir(quick=True)
        st.markdown("### Kết quả chạy bản nhanh (`results/quick/`)")
        _render_energy_blocks(quick_dir, quick=True)
        st.divider()

    full_dir = REPO_ROOT / "results"
    st.markdown("### Kết quả chạy đầy đủ (`results/`)")
    _render_energy_blocks(full_dir, quick=False)
