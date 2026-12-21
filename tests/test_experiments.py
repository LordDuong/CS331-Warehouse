"""Kiểm thử khung thí nghiệm Exp 1, 2, 2+, 3+, run_all và giao diện thí nghiệm (MS05 & MS11)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
from matplotlib.figure import Figure
from streamlit.testing.v1 import AppTest

from experiments import (
    exp1_search,
    exp2_csp,
    exp2p_energy_csp,
    exp3p_battery,
    run_all,
)
from experiments.common import COMMON_COLUMNS, REPO_ROOT, ordered, results_dir
from warehouse.csp import solve
from warehouse.generator import energy_instance
from warehouse.models import DIAGNOSIS_CODES
from warehouse.scheduling import build_base_csp
from warehouse.search import build_leg_table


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


@pytest.fixture(scope="module")
def exp3p_quick() -> pd.DataFrame:
    """Một lần chạy nhanh Exp 3+ (seed 0) dùng chung cho các kiểm thử bên dưới."""
    return exp3p_battery.run(quick=True, seed=0)


def test_exp2p_quick_schema_determinism_agreement_and_diagnosis() -> None:
    """Exp 2+ nhanh đúng cột chuẩn, tất định, status_disagreements == 0 và đủ mã chẩn đoán."""
    df1 = exp2p_energy_csp.run(quick=True, seed=0)
    df2 = exp2p_energy_csp.run(quick=True, seed=0)

    assert not df1.empty
    assert list(df1.columns[: len(COMMON_COLUMNS)]) == COMMON_COLUMNS
    assert {
        "family",
        "n_tasks",
        "n_robots",
        "n_slots",
        "n_stations",
        "B_max",
        "empty_domains",
        "diagnosis",
    }.issubset(df1.columns)
    assert (df1["empty_domains"] >= 0).all()
    assert (df1["moves"] == "").all()
    assert (df1["cost"] == "").all()
    assert (df1["expanded"] == "").all()

    infeas_diags = df1.loc[df1["status"] == "infeasible", "diagnosis"]
    assert all(code in DIAGNOSIS_CODES for code in infeas_diags)
    solved_diags = df1.loc[df1["status"] == "solved", "diagnosis"]
    assert (solved_diags == "").all()

    pd.testing.assert_frame_equal(
        df1.drop(columns=["time_ms"]),
        df2.drop(columns=["time_ms"]),
    )

    summary = exp2p_energy_csp.summarize(df1)
    assert not summary.empty
    assert {"share_trivial", "mean_calls", "max_calls"}.issubset(summary.columns)
    assert summary.attrs["status_disagreements"] == 0
    assert exp2p_energy_csp.status_disagreements(df1) == 0

    figs = exp2p_energy_csp.plot(df1)
    assert len(figs) == len(exp2p_energy_csp.CHART_NAMES)
    assert all(isinstance(fig, Figure) for fig in figs)


def test_exp3p_part_a_schema_determinism_and_demo_checkpoints(
    exp3p_quick: pd.DataFrame,
) -> None:
    """Exp 3+ Phần A: đúng cột chuẩn, tất định và khớp tuyệt đối các mốc demo (MS11 §5)."""
    df1 = exp3p_quick
    df2 = exp3p_battery.run(quick=True, seed=0)

    assert not df1.empty
    assert list(df1.columns[: len(COMMON_COLUMNS)]) == COMMON_COLUMNS
    assert {"alpha", "B_max", "case"}.issubset(df1.columns)

    pd.testing.assert_frame_equal(
        df1.drop(columns=["time_ms"]),
        df2.drop(columns=["time_ms"]),
    )
    df_a = df1[df1["part"] == "A"]
    assert not df_a.empty

    # Kiểm tra các mốc demo bắt buộc trên mọi phương pháp (MS11 §5)
    expected_demo = {
        "demo-no-station-24": "infeasible",
        "demo-no-station-25": "infeasible",
        "demo-no-station-26": "infeasible",
        "demo-no-station-27": "infeasible",
        "demo-no-station-28": "solved",
        "demo-no-station-29": "solved",
        "demo-no-station-30": "solved",
        "demo-station-x1": "solved",
        "demo-station-x2": "solved",
        "demo-station-x3": "infeasible",
    }
    for inst_id, exp_status in expected_demo.items():
        sub = df_a[df_a["instance_id"] == inst_id]
        assert not sub.empty, f"Thiếu dòng mốc demo '{inst_id}' trong Exp 3+."
        assert (sub["status"] == exp_status).all(), (
            f"Mốc '{inst_id}' kỳ vọng {exp_status}, nhận {list(sub['status'])}."
        )

    summary = exp3p_battery.summarize(df1)
    assert not summary.empty
    assert set(summary["part"].unique()) == set(exp3p_battery.PARTS)
    assert summary.attrs["status_disagreements"] == 0
    assert summary.attrs["hardest_alpha"] is not None

    assert exp3p_battery.status_disagreements(df1) == 0


def test_exp3p_part_a_instances_are_base_feasible_and_track_skipped(
    exp3p_quick: pd.DataFrame,
) -> None:
    """Mọi instance ngẫu nhiên của Exp 3+ Phần A đều Base-feasible; ghi nhận lượt bỏ qua."""
    df3 = exp3p_quick
    rand3 = df3[(df3["part"] == "A") & (df3["case"] == "random")]
    assert not rand3.empty
    for raw_seed in sorted({int(s) for s in rand3["seed"].unique()}):
        inst = energy_instance(raw_seed, size=10, n_tasks=4, n_robots=2, n_slots=3, n_stations=1)
        legs = build_leg_table(inst, "astar")
        base_res = solve(build_base_csp(inst, legs), "bt_mrv_fc", time_limit_s=2.0)
        assert base_res.status == "solved", (
            f"Exp 3+ giữ lại instance không Base-feasible (seed={raw_seed})."
        )

    sum3 = exp3p_battery.summarize(df3)
    skipped = sum3.attrs["skipped_base_infeasible"]
    assert set(skipped) == set(exp3p_battery.PARTS)
    assert all(v >= 0 for v in skipped.values())
    # Kiểm tra suy luận lại từ bảng không có attrs (như khi đọc lại từ CSV).
    df3_no_attrs = df3.copy()
    df3_no_attrs.attrs.clear()
    assert (
        exp3p_battery.summarize(df3_no_attrs).attrs["skipped_base_infeasible"]
        == sum3.attrs["skipped_base_infeasible"]
    )


def test_exp3p_parts_b_to_e_schema_invariants_and_plots(exp3p_quick: pd.DataFrame) -> None:
    """Exp 3+ nhanh: đúng cột, 0 timeout, thỏa bất biến Phần B–E và đủ 6 biểu đồ."""
    df1 = exp3p_quick

    assert not df1.empty
    assert list(df1.columns) == [*COMMON_COLUMNS, *exp3p_battery.EXTRA_COLUMNS]
    assert set(df1["part"].unique()) == set(exp3p_battery.PARTS)
    assert (df1["status"] != "timeout").all(), "Exp 3+ bản nhanh không được có timeout."

    # Phần B: dừng ở lần solved đầu tiên, α tăng dần, base_infeasible không có α, s=1 >= s=0
    df_b = df1[df1["part"] == "B"]
    assert not df_b.empty
    base_infeas_b = df_b[df_b["status"] == "base_infeasible"]
    assert (base_infeas_b["alpha"] == "").all()

    min_alpha_by_inst_k_s: dict[tuple[int, int, int], float | None] = {}
    for (sd, k, s), grp in df_b.groupby(["seed", "robots", "stations"], sort=True):
        if (grp["status"] == "base_infeasible").any():
            assert len(grp) == 1
            continue
        alphas = [float(a) for a in grp["alpha"]]
        assert alphas == sorted(alphas) and len(alphas) == len(set(alphas))
        statuses = list(grp["status"])
        if "solved" in statuses:
            first_idx = statuses.index("solved")
            assert first_idx == len(statuses) - 1, "Quét Phần B phải dừng ngay ở lần solved đầu."
            min_alpha_by_inst_k_s[(int(sd), int(k), int(s))] = alphas[first_idx]
        else:
            min_alpha_by_inst_k_s[(int(sd), int(k), int(s))] = None

    for (sd, k, s), val0 in list(min_alpha_by_inst_k_s.items()):
        if s != 0 or (sd, k, 1) not in min_alpha_by_inst_k_s:
            continue
        val1 = min_alpha_by_inst_k_s[(sd, k, 1)]
        if val0 is not None:
            assert val1 is not None and val1 <= val0, (
                f"Vi phạm đơn điệu số trạm (seed={sd}, k={k}): s=0 solved ở α={val0}, s=1 ở {val1}."
            )

    # Phần C: B_max cố định theo mọi N của cùng (instance, alpha); N=2 có đủ 4 cấu hình trạm
    df_c = df1[df1["part"] == "C"]
    assert not df_c.empty
    for (_sd, _alpha), grp in df_c.groupby(["seed", "alpha"], sort=True):
        assert grp["B_max"].nunique() == 1
    c_n2 = df_c[df_c["n_tasks"] == 2]
    assert set(zip(c_n2["stations"], c_n2["rho"], strict=True)) == {
        (0, 1),
        (1, 1),
        (2, 1),
        (1, 2),
    }

    # Phần D: không có station_cell là depot, pickup hay ô không phải '.'; có dòng cơ sở stations=0
    df_d = df1[df1["part"] == "D"]
    assert not df_d.empty
    for sd, grp in df_d.groupby("seed", sort=True):
        assert (grp["stations"] == 0).sum() == 1
        inst = energy_instance(
            int(sd),
            size=10,
            n_tasks=4,
            n_robots=2,
            n_slots=3,
            n_stations=1,
            eligibility_p=0.0,
            window_p=0.0,
            precedence_p=0.0,
            unavailable_p=0.0,
        )
        forbidden = {inst.depot, *(t.pickup for t in inst.tasks)}
        for cell_str in grp.loc[grp["stations"] == 1, "station_cell"]:
            rr, cc = (int(x) for x in str(cell_str).split(","))
            assert (rr, cc) not in forbidden
            assert inst.grid[rr][cc] == "."

    # Phần E: UCS == A* về status và extra_minutes == 0; BFS/DFS/Greedy extra_minutes >= 0
    df_e = df1[df1["part"] == "E"]
    assert not df_e.empty
    for (_sd, _alpha), grp in df_e.groupby(["seed", "alpha"], sort=True):
        by_algo = grp.set_index("algo_or_method")
        assert by_algo.loc["ucs", "status"] == by_algo.loc["astar", "status"]
        assert int(by_algo.loc["ucs", "extra_minutes"]) == 0
        assert int(by_algo.loc["astar", "extra_minutes"]) == 0
        for sub_algo in ("bfs", "dfs", "greedy"):
            assert int(by_algo.loc[sub_algo, "extra_minutes"]) >= 0

    figs = exp3p_battery.plot(df1)
    assert len(figs) == len(exp3p_battery.CHART_NAMES)
    assert all(isinstance(fig, Figure) for fig in figs)


def test_run_all_quick_writes_all_outputs_and_readme() -> None:
    """run_all.main(['--quick']) sinh đủ CSV, PNG và results/quick/README.md cho cả 4 Exp."""
    records = run_all.main(["--quick", "--seed", "0"])
    assert len(records) == 4

    quick_dir = results_dir(quick=True)
    readme_path = quick_dir / "README.md"
    assert readme_path.exists() and readme_path.stat().st_size > 0
    readme_text = readme_path.read_text(encoding="utf-8")

    for title, mod in run_all.ALL_MODULES:
        assert title in readme_text
        for fname in (
            f"{mod.NAME}_raw.csv",
            f"{mod.NAME}_summary.csv",
            *(f"{mod.NAME}_{chart}.png" for chart in mod.CHART_NAMES),
        ):
            fpath = quick_dir / fname
            assert fpath.exists() and fpath.stat().st_size > 0, f"Thiếu file {fpath}"


def test_tab2_experiments_quick_button_smoke() -> None:
    """Nút 'Chạy bản nhanh' (key='exp_energy_quick') trong expander Tab 2 chạy không lỗi."""
    app_path = str(Path(REPO_ROOT) / "app.py")
    at = AppTest.from_file(app_path, default_timeout=60).run()
    assert not at.exception

    at.button(key="exp_energy_quick").click().run()
    assert not at.exception
    assert any("Exp 3+" in msg.value for msg in at.success)
    quick_dir = results_dir(quick=True)
    for mod in (exp2p_energy_csp, exp3p_battery):
        assert (quick_dir / f"{mod.NAME}_summary.csv").exists()


def test_run_all_only_exp3p_quick_does_not_rewrite_other_csvs() -> None:
    """run_all --only exp3p_battery --quick ghi README có Exp 3+ và không đụng CSV các Exp khác."""
    quick_dir = results_dir(quick=True)
    # Bảo đảm có ít nhất một CSV của module khác để kiểm chứng mtime không đổi.
    exp1_raw = quick_dir / f"{exp1_search.NAME}_raw.csv"
    if not exp1_raw.exists():
        exp1_search.main(["--quick", "--seed", "0"])
    other_csvs = [
        p for p in quick_dir.glob("*_raw.csv") if not p.name.startswith(f"{exp3p_battery.NAME}_")
    ]
    assert other_csvs
    mtimes_before = {p: p.stat().st_mtime_ns for p in other_csvs}

    run_all.main(["--only", exp3p_battery.NAME, "--quick", "--seed", "0"])

    for p, before in mtimes_before.items():
        assert p.stat().st_mtime_ns == before, f"--only đã ghi đè ngoài phạm vi lên {p.name}."

    readme_text = (quick_dir / "README.md").read_text(encoding="utf-8")
    assert "Exp 3+" in readme_text
    assert (quick_dir / f"{exp3p_battery.NAME}_summary.csv").exists()


def test_exp3p_extract_highlights_upper_bound_and_dynamic_params() -> None:
    """Kiểm thử hồi quy MS17-fix-1 (#3, #4): đánh dấu ≤ cho cận trên và không hard-code số liệu."""
    raw_df = pd.DataFrame(
        [
            {"part": "B", "n_tasks": 5, "n_slots": 3, "robots": 2, "stations": 0, "alpha": 3.0},
            {"part": "B", "n_tasks": 5, "n_slots": 3, "robots": 2, "stations": 1, "alpha": 2.5},
            {"part": "D", "n_tasks": 4, "n_slots": 3, "robots": 2, "stations": 1, "alpha": 2.0},
        ]
    )
    summary_df = pd.DataFrame()
    summary_df.attrs["skipped_base_infeasible"] = {"A": 0, "B": 0, "C": 0, "D": 0, "E": 0}
    summary_df.attrs["part_b"] = pd.DataFrame(
        [
            {
                "robots": 2,
                "stations": 0,
                "share_base_infeasible": 0.0,
                "median_min_alpha": 3.0,
                "n_upper_bound": 0,
            },
            {
                "robots": 2,
                "stations": 1,
                "share_base_infeasible": 0.0,
                "median_min_alpha": 2.5,
                "n_upper_bound": 2,
            },
        ]
    )
    summary_df.attrs["part_c"] = pd.DataFrame()
    summary_df.attrs["part_d_detour"] = pd.DataFrame(
        [
            {"group": "detour: [0.00, 3.00]", "share_solved": 0.5, "_hi": 3.0},
            {"group": "detour: [3.50, 9.00]", "share_solved": 0.0, "_hi": 9.0},
        ]
    )
    summary_df.attrs["part_e"] = pd.DataFrame()

    highlights = run_all._extract_highlights(exp3p_battery.NAME, raw_df, summary_df)
    part_b_line = next(line for line in highlights if "task /" in line)
    part_d_line = next(line for line in highlights if line.startswith("Phần D"))

    assert "5 task / 3 slot" in part_b_line
    assert "`3.00×` (0 trạm)" in part_b_line
    assert "`≤2.50×` (1 trạm)" in part_b_line
    assert "α=2" in part_d_line
