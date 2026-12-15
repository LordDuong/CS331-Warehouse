"""Kiểm thử khung thí nghiệm Exp 1, Exp 2 và mục thí nghiệm trên Tab 1 (MS05 §4.2–§4.5, §5)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from matplotlib.figure import Figure
from streamlit.testing.v1 import AppTest

from experiments import exp1_search, exp2_csp
from experiments.common import COMMON_COLUMNS, REPO_ROOT, ordered, results_dir


def test_common_ordered_places_common_columns_first_and_fills_missing() -> None:
    """ordered() đặt COMMON_COLUMNS lên đầu, giữ cột riêng và để rỗng cột không áp dụng."""
    src = pd.DataFrame([{"exp": "exp1", "instance_id": "m1", "extra_col": 7}])
    out = ordered(src, ["extra_col"])

    assert list(out.columns) == [*COMMON_COLUMNS, "extra_col"]
    assert out.loc[0, "calls"] == ""
    assert out.loc[0, "backtracks"] == ""
    assert out.loc[0, "extra_col"] == 7
    # Không làm thay đổi DataFrame đầu vào
    assert list(src.columns) == ["exp", "instance_id", "extra_col"]


def test_exp1_quick_schema_determinism_optimality_and_plots() -> None:
    """Exp 1 nhanh đúng cột chuẩn, tất định (trừ time_ms), UCS = A* và bắt đủ ca bị chặn."""
    df1 = exp1_search.run(quick=True, seed=0)
    df2 = exp1_search.run(quick=True, seed=0)

    assert not df1.empty
    assert set(COMMON_COLUMNS).issubset(df1.columns)
    assert list(df1.columns[: len(COMMON_COLUMNS)]) == COMMON_COLUMNS
    assert {"density", "weighted", "case"}.issubset(df1.columns)

    # Cột không áp dụng ở Exp 1 phải để trống
    assert (df1["calls"] == "").all()
    assert (df1["backtracks"] == "").all()

    pd.testing.assert_frame_equal(
        df1.drop(columns=["time_ms"]),
        df2.drop(columns=["time_ms"]),
    )

    summary = exp1_search.summarize(df1)
    assert not summary.empty
    assert summary.attrs["ucs_astar_mismatches"] == 0
    assert exp1_search.ucs_astar_mismatches(df1) == 0
    assert summary.attrs["unreachable_detection_rate"] == 1.0

    # UCS và A* có tỷ số chi phí vs UCS đúng bằng 1.0
    opt_rows = summary[summary["algo_or_method"].isin(["ucs", "astar"])]
    assert (opt_rows["mean_cost_ratio_vs_ucs"] == 1.0).all()

    figs = exp1_search.plot(df1)
    assert len(figs) == len(exp1_search.CHART_NAMES)
    assert all(isinstance(fig, Figure) for fig in figs)


def test_exp2_quick_schema_determinism_agreement_and_plots() -> None:
    """Exp 2 bản nhanh đúng cột chuẩn, tất định (trừ time_ms), 3 phương pháp nhất quán kết luận."""
    df1 = exp2_csp.run(quick=True, seed=0)
    df2 = exp2_csp.run(quick=True, seed=0)

    assert not df1.empty
    assert set(COMMON_COLUMNS).issubset(df1.columns)
    assert list(df1.columns[: len(COMMON_COLUMNS)]) == COMMON_COLUMNS
    assert {
        "family",
        "n_tasks",
        "n_robots",
        "n_slots",
        "level",
        "n_constraints",
        "empty_domains",
    }.issubset(df1.columns)
    assert (df1["empty_domains"] >= 0).all()
    assert exp2_csp.LEVEL_PARAMS["high"] == (0.25, 0.4, 0.3)

    # Cột không áp dụng ở Exp 2 phải để trống
    assert (df1["moves"] == "").all()
    assert (df1["cost"] == "").all()
    assert (df1["expanded"] == "").all()

    pd.testing.assert_frame_equal(
        df1.drop(columns=["time_ms"]),
        df2.drop(columns=["time_ms"]),
    )

    summary = exp2_csp.summarize(df1)
    assert not summary.empty
    assert {"share_trivial", "mean_calls", "max_calls"}.issubset(summary.columns)
    assert summary.attrs["status_disagreements"] == 0
    assert exp2_csp.status_disagreements(df1) == 0

    figs = exp2_csp.plot(df1)
    assert len(figs) == len(exp2_csp.CHART_NAMES)
    assert all(isinstance(fig, Figure) for fig in figs)


def test_cli_quick_writes_csv_and_png_into_results_quick() -> None:
    """Chạy main(['--quick']) của Exp 1 và Exp 2 tạo đủ file CSV và PNG trong results/quick/."""
    exp1_search.main(["--quick", "--seed", "0"])
    exp2_csp.main(["--quick", "--seed", "0"])

    quick_dir = results_dir(quick=True)
    expected_files = [
        f"{exp1_search.NAME}_raw.csv",
        f"{exp1_search.NAME}_summary.csv",
        *(f"{exp1_search.NAME}_{chart}.png" for chart in exp1_search.CHART_NAMES),
        f"{exp2_csp.NAME}_raw.csv",
        f"{exp2_csp.NAME}_summary.csv",
        *(f"{exp2_csp.NAME}_{chart}.png" for chart in exp2_csp.CHART_NAMES),
    ]
    for filename in expected_files:
        path = quick_dir / filename
        assert path.exists() and path.stat().st_size > 0, f"Thiếu hoặc rỗng file {path}"


def test_tab1_experiments_quick_button_smoke() -> None:
    """Nút 'Chạy bản nhanh' (key='exp_base_quick') trong expander Tab 1 chạy không lỗi."""
    app_path = str(Path(REPO_ROOT) / "app.py")
    at = AppTest.from_file(app_path, default_timeout=60).run()
    assert not at.exception

    at.button(key="exp_base_quick").click().run()
    assert not at.exception
    assert any("bản nhanh" in msg.value for msg in at.success)
    quick_dir = results_dir(quick=True)
    assert (quick_dir / "exp1_search_summary.csv").exists()
    assert (quick_dir / "exp2_csp_summary.csv").exists()
