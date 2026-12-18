"""Trình điều khiển chạy toàn bộ 7 thí nghiệm (Exp 1, 2, 1+, 2+, 3+, 4+, 5+) và xuất README (§4.6).

Chạy toàn bộ thí nghiệm ở chế độ đầy đủ (lưu vào ``results/``) hoặc chế độ nhanh (``--quick``,
lưu vào ``results/quick/``) và ghi tệp ``README.md`` tóm tắt các file sinh ra, chỉ số chính và
thời gian chạy của từng thí nghiệm. Tùy chọn ``--reuse-base`` cho phép tái sử dụng kết quả Exp 1
và Exp 2 đã có trong ``results/``; ``--only NAME[,NAME…]`` tổng quát hóa cơ chế này bằng cách
chỉ chạy các module được liệt kê và tái sử dụng CSV hiện có của các module còn lại cho README.

Chạy dòng lệnh:
    uv run python -m experiments.run_all [--quick] [--seed 0] [--reuse-base] [--only NAME,...]
"""

from __future__ import annotations

import argparse
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType

import pandas as pd

from experiments import (
    exp1_search,
    exp1p_energy_search,
    exp2_csp,
    exp2p_energy_csp,
    exp3p_threshold,
    exp4p_ablation,
    exp5p_fleet,
)
from experiments.common import results_dir, save_fig, write_csv

_BASE_MODULES: tuple[tuple[str, ModuleType], ...] = (
    ("Exp 1 — Tìm đường Base (5 thuật toán)", exp1_search),
    ("Exp 2 — Xếp lịch CSP Base (3 phương pháp)", exp2_csp),
)

_ENERGY_MODULES: tuple[tuple[str, ModuleType], ...] = (
    ("Exp 1+ — Tìm đường trên trạng thái (ô, pin)", exp1p_energy_search),
    ("Exp 2+ — Xếp lịch CSP Base + pin", exp2p_energy_csp),
    ("Exp 3+ — Ngưỡng dung lượng pin B_max", exp3p_threshold),
    ("Exp 4+ — Bật/tắt ràng buộc (ablation)", exp4p_ablation),
    ("Exp 5+ — Quy mô đội robot, trạm sạc, dung lượng pin", exp5p_fleet),
)

ALL_MODULES: tuple[tuple[str, ModuleType], ...] = _BASE_MODULES + _ENERGY_MODULES


@dataclass(frozen=True)
class ExperimentRecord:
    """Thông tin tóm tắt sau khi chạy hoặc đọc lại một module thí nghiệm."""

    title: str
    name: str
    elapsed_s: float | None
    reused: bool
    n_rows: int
    files: tuple[str, ...]
    highlights: tuple[str, ...]


def _parse_run_all_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Phân tích đối số dòng lệnh ``--quick``, ``--seed``, ``--reuse-base`` và ``--only``."""
    parser = argparse.ArgumentParser(
        description="Chạy toàn bộ 7 thí nghiệm (Exp 1, 2, 1+, 2+, 3+, 4+, 5+) và ghi README.md."
    )
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Chạy cấu hình nhanh cho các thí nghiệm và lưu vào results/quick/.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=0,
        help="Seed gốc cho mọi thí nghiệm (mặc định: 0).",
    )
    parser.add_argument(
        "--reuse-base",
        action="store_true",
        help=(
            "Chỉ áp dụng khi chạy đầy đủ: tái sử dụng kết quả Exp 1 và Exp 2 hiện có trong "
            "results/ mà không ghi đè, chỉ chạy lại Exp 1+ … 5+."
        ),
    )
    parser.add_argument(
        "--only",
        type=str,
        default=None,
        help=(
            "Chỉ chạy các module được liệt kê (phân tách bằng dấu phẩy, ví dụ "
            "`exp5p_fleet` hoặc `exp3p_threshold,exp5p_fleet`) và tái sử dụng CSV hiện có "
            "của các module còn lại khi sinh README.md."
        ),
    )
    parser.add_argument(
        "--readme-only",
        action="store_true",
        help="Chỉ đọc lại các CSV hiện có để tái tạo README.md, không chạy lại thí nghiệm nào.",
    )
    return parser.parse_args(list(argv) if argv is not None else None)


def _extract_highlights(
    name: str, raw_df: pd.DataFrame, summary_df: pd.DataFrame
) -> tuple[str, ...]:
    """Trích xuất các chỉ số tóm tắt chính của từng thí nghiệm cho tệp ``README.md``."""
    if name == exp1_search.NAME:
        mismatches = summary_df.attrs["ucs_astar_mismatches"]
        unreach = summary_df.attrs["unreachable_detection_rate"] * 100.0
        weighted = summary_df[summary_df["weighted"] == True]  # noqa: E712
        max_size = int(weighted["size"].max()) if not weighted.empty else 0
        sub = weighted[weighted["size"] == max_size].set_index("algo_or_method")
        lines = [
            f"Kiểm tra UCS = A*: `{mismatches}` sai lệch; "
            f"nhận diện ca không tới được: `{unreach:.1f}%`.",
        ]
        if "ucs" in sub.index and "astar" in sub.index:
            ucs_exp = float(sub.loc["ucs", "mean_expanded"])
            ast_exp = float(sub.loc["astar", "mean_expanded"])
            ratio = ucs_exp / ast_exp if ast_exp > 0 else 0.0
            lines.append(
                f"Lưới có trọng số lớn nhất ({max_size}×{max_size}): A* mở rộng TB `{ast_exp:.2f}` "
                f"so với UCS `{ucs_exp:.2f}` (giảm `{ratio:.2f}×`)."
            )
        return tuple(lines)

    if name == exp2_csp.NAME:
        disag = summary_df.attrs["status_disagreements"]
        n_to = int((raw_df["status"] == "timeout").sum())
        min_solved = float(summary_df["share_solved"].min()) if not summary_df.empty else 0.0
        max_bt = int(raw_df[raw_df["algo_or_method"] == "bt"]["calls"].max())
        max_fc = int(raw_df[raw_df["algo_or_method"] == "bt_mrv_fc"]["calls"].max())
        return (
            f"Mâu thuẫn kết luận giữa các phương pháp: `{disag}`; số lượt timeout: `{n_to}`.",
            f"Tỷ lệ khả thi nhỏ nhất trên mọi điểm dữ liệu: `{min_solved * 100:.1f}%`.",
            f"Số lời gọi đệ quy cực đại: `bt` = `{max_bt}` vs `bt_mrv_fc` = `{max_fc}`.",
        )

    if name == exp1p_energy_search.NAME:
        mismatches = summary_df.attrs["ucs_astar_mismatches"]
        outcomes = summary_df.attrs.get("outcome_shares_by_level", {})
        ast_none = raw_df[(raw_df["algo_or_method"] == "astar") & (raw_df["pruning"] == "none")]
        ast_both = raw_df[(raw_df["algo_or_method"] == "astar") & (raw_df["pruning"] == "both")]
        lines = [f"Kiểm tra UCS = A* trên `(ô, pin)`: `{mismatches}` sai lệch."]
        if not ast_none.empty and not ast_both.empty:
            e_none = float(ast_none["expanded"].astype(float).mean())
            e_both = float(ast_both["expanded"].astype(float).mean())
            r_both = float(ast_both["state_ratio"].astype(float).mean())
            red = e_none / e_both if e_both > 0 else 0.0
            lines.append(
                f"A* mở rộng TB: không cắt tỉa `{e_none:.2f}` → cả hai cắt tỉa `{e_both:.2f}` "
                f"(giảm `{red:.2f}×`; `state_ratio` TB với cả hai cắt tỉa = `{r_both:.2f}×` M1)."
            )
        if outcomes:
            parts = [
                f"`{lv:g}×E*`: sạc {sh['with_charge'] * 100:.1f}% / "
                f"không sạc {sh['no_charge'] * 100:.1f}% / "
                f"thiếu pin {sh['insufficient_battery'] * 100:.1f}%"
                for lv, sh in sorted(outcomes.items())
            ]
            lines.append("Tỷ lệ kết luận A* theo mức pin: " + "; ".join(parts) + ".")
        return tuple(lines)

    if name == exp2p_energy_csp.NAME:
        disag = summary_df.attrs["status_disagreements"]
        diag_dist = summary_df.attrs.get("diagnosis_distribution", {})
        non_mixed = summary_df.attrs.get("non_mixed_family_values", [])
        n_to = int((raw_df["status"] == "timeout").sum())
        fc_rows = raw_df[raw_df["algo_or_method"] == "bt_mrv_fc"]
        bt_rows = raw_df[raw_df["algo_or_method"] == "bt"]
        bt_med = float(bt_rows["calls"].astype(float).median())
        fc_med = float(fc_rows["calls"].astype(float).median())
        bt_mean = float(bt_rows["calls"].astype(float).mean())
        fc_mean = float(fc_rows["calls"].astype(float).mean())
        lines = [
            f"Mâu thuẫn kết luận giữa các phương pháp: `{disag}`; tổng lượt timeout: `{n_to}`.",
            f"Trung vị lời gọi toàn bộ: `bt` = `{bt_med:.1f}`, `bt_mrv_fc` = `{fc_med:.1f}` "
            f"(trung bình: `{bt_mean:.1f}` vs `{fc_mean:.1f}`).",
            f"Phân bố chẩn đoán vô nghiệm (`bt_mrv_fc`): `{diag_dist}`.",
        ]
        if non_mixed:
            lines.append(f"Cảnh báo điểm họ chưa có đủ cả solved và infeasible: `{non_mixed}`.")
        return tuple(lines)

    if name == exp3p_threshold.NAME:
        disag = summary_df.attrs["status_disagreements"]
        hardest = summary_df.attrs.get("hardest_alpha")
        hardest_map = summary_df.attrs.get("hardest_alpha_by_method", {})
        demo_cp = summary_df.attrs.get("demo_checkpoints", {})
        skipped = summary_df.attrs.get("skipped_base_infeasible", 0)
        n_kept = int(raw_df[raw_df["case"] == "random"]["seed"].nunique())
        cp_keys = (
            "demo-no-station-27",
            "demo-no-station-28",
            "demo-station-x1",
            "demo-station-x2",
            "demo-station-x3",
        )
        cp_desc = ", ".join(f"`{k}`={demo_cp.get(k, '?')}" for k in cp_keys)
        return (
            f"Lọc Base-feasible: giữ `{n_kept}` instance (bỏ qua `{skipped}` lượt rút "
            f"Base-infeasible trong tổng `{n_kept + skipped}` lượt rút).",
            f"Mâu thuẫn kết luận: `{disag}`; vùng khó nhất (`bt_mrv_fc`): `α = {hardest}` "
            f"(theo phương pháp: `{hardest_map}`).",
            f"Mốc kiểm chứng demo: {cp_desc}.",
        )

    if name == exp4p_ablation.NAME:
        hardest = summary_df.attrs.get("hardest_constraint", {})
        effort = summary_df.attrs.get("effort_toggles", {})
        skipped = summary_df.attrs.get("skipped_base_infeasible", 0)
        n_kept = int(raw_df["seed"].nunique())
        ref_rows = summary_df[summary_df["algo_or_method"] == "bt_mrv_fc"]
        if ref_rows.empty:
            ref_rows = summary_df
        parts = [
            f"`{r['toggle']}={r['toggle_value']}`: solved `{r['pct_solved']:.1f}%` "
            f"({r['delta_pct_solved']:+.1f} điểm %), med bt `{r['median_backtracks']:.1f}`, "
            f"med ms `{r['median_time_ms']:.3f}`"
            for _, r in ref_rows.iterrows()
        ]
        lines = [
            f"Lọc Base-feasible (`b_max_factor = 0.7`): giữ `{n_kept}` instance "
            f"(bỏ qua `{skipped}` lượt rút Base-infeasible trong tổng `{n_kept + skipped}` lượt).",
            "So sánh các biến thể (`bt_mrv_fc`): " + "; ".join(parts) + ".",
        ]
        if hardest:
            h_lbl = f"`{hardest['toggle']}={hardest['toggle_value']}`"
            lines.append(
                f"Ràng buộc khó nhất (bỏ ràng buộc): {h_lbl} "
                f"(Δ% khả thi `{hardest['delta_pct_solved']:+.1f} điểm %`, "
                f"Δbacktrack TB `{hardest['delta_mean_backtracks']:+.2f}`, "
                f"tỷ số thời gian trung vị `{hardest['time_ratio_vs_default']:.3f}×`)."
            )
        if effort:
            eff_parts = [
                f"`{v['toggle']}={v['toggle_value']}` "
                f"(Δ% khả thi `{v['delta_pct_solved']:+.1f} điểm %`, "
                f"Δbacktrack TB `{v['delta_mean_backtracks']:+.2f}`, "
                f"tỷ số thời gian `{v['time_ratio_vs_default']:.3f}×`)"
                for v in effort.values()
            ]
            lines.append("Biến thể mô hình / bộ giải: " + "; ".join(eff_parts) + ".")
        return tuple(lines)

    if name == exp5p_fleet.NAME:
        lines_5p: list[str] = []
        skipped = summary_df.attrs.get("skipped_base_infeasible", {})
        if skipped:
            skip_desc = ", ".join(f"{p}={skipped.get(p, 0)}" for p in ("A", "B", "C", "D"))
            lines_5p.append(f"Lọc Base-feasible — số lượt bỏ qua theo phần: `{skip_desc}`.")

        def _fmt_min_alpha(row: pd.Series) -> str:
            if pd.isna(row["median_min_alpha"]):
                return "—"
            val = float(row["median_min_alpha"])
            ub = int(row["n_upper_bound"]) if pd.notna(row.get("n_upper_bound", 0)) else 0
            return f"≤{val:.2f}×" if ub > 0 else f"{val:.2f}×"

        part_a = summary_df.attrs.get("part_a", pd.DataFrame())
        if not part_a.empty:
            raw_a = raw_df[raw_df["part"] == "A"]
            a_tasks = (
                int(pd.to_numeric(raw_a["n_tasks"], errors="coerce").dropna().iloc[0])
                if not raw_a.empty
                and not pd.to_numeric(raw_a["n_tasks"], errors="coerce").dropna().empty
                else 0
            )
            a_slots = (
                int(pd.to_numeric(raw_a["n_slots"], errors="coerce").dropna().iloc[0])
                if not raw_a.empty
                and not pd.to_numeric(raw_a["n_slots"], errors="coerce").dropna().empty
                else 0
            )
            a_fragments: list[str] = []
            r1 = part_a[part_a["robots"] == 1]
            if not r1.empty:
                bi_pct = float(r1["share_base_infeasible"].mean()) * 100.0
                a_fragments.append(f"1 robot vô nghiệm Base `{bi_pct:.0f}%`")
            r2 = part_a[part_a["robots"] == 2].sort_values("stations")
            if not r2.empty:
                s0 = r2[r2["stations"] == 0]
                s_max = r2.iloc[-1]
                s_max_n = int(s_max["stations"])
                s0_val = _fmt_min_alpha(s0.iloc[0]) if not s0.empty else "—"
                smax_val = _fmt_min_alpha(s_max)
                a_fragments.append(
                    f"2 robot cần pin trung vị `{s0_val}` (0 trạm) và `{smax_val}` ({s_max_n} trạm)"
                )
            r3 = part_a[part_a["robots"] == 3].sort_values("stations")
            if not r3.empty:
                r3_0 = r3.iloc[0]
                r3_val = _fmt_min_alpha(r3_0)
                a_fragments.append(f"3 robot cần `{r3_val}` ({int(r3_0['stations'])} trạm)")
            if a_fragments:
                lines_5p.append(
                    f"Với {a_tasks} task / {a_slots} slot: " + "; ".join(a_fragments) + "."
                )

        part_b = summary_df.attrs.get("part_b", pd.DataFrame())
        if not part_b.empty:
            raw_b = raw_df[raw_df["part"] == "B"]
            b_robots = (
                int(pd.to_numeric(raw_b["robots"], errors="coerce").dropna().iloc[0])
                if not raw_b.empty
                and not pd.to_numeric(raw_b["robots"], errors="coerce").dropna().empty
                else 2
            )
            ref_alpha = float(part_b["alpha"].min())
            sub_b = part_b[part_b["alpha"] == ref_alpha]
            n_min = int(sub_b["n_tasks"].min())
            n_max = int(sub_b["n_tasks"].max())
            s11 = sub_b[(sub_b["stations"] == 1) & (sub_b["rho"] == 1)].set_index("n_tasks")
            s21 = sub_b[(sub_b["stations"] == 2) & (sub_b["rho"] == 1)].set_index("n_tasks")
            s12 = sub_b[(sub_b["stations"] == 1) & (sub_b["rho"] == 2)].set_index("n_tasks")
            if n_min in s11.index and n_max in s11.index:
                p_lo = float(s11.loc[n_min, "share_solved"]) * 100.0
                p_hi = float(s11.loc[n_max, "share_solved"]) * 100.0
                mean_11 = float(s11["share_solved"].mean()) * 100.0
                mean_21 = float(s21["share_solved"].mean()) * 100.0 if not s21.empty else 0.0
                mean_12 = float(s12["share_solved"].mean()) * 100.0 if not s12.empty else 0.0
                lines_5p.append(
                    f"1 trạm cho {b_robots} robot (`α={ref_alpha:g}`): tỷ lệ khả thi từ "
                    f"`{p_lo:.1f}%` (`N={n_min}`) đến `{p_hi:.1f}%` (`N={n_max}`); "
                    f"TB qua các mức `N`: 1 trạm `{mean_11:.1f}%`, thêm trạm thứ 2 "
                    f"`{mean_21:.1f}%`, sạc nhanh `ρ=2` `{mean_12:.1f}%`."
                )

        part_c_det = summary_df.attrs.get("part_c_detour", pd.DataFrame())
        if not part_c_det.empty:
            raw_c = raw_df[raw_df["part"] == "C"]
            c_alphas = pd.to_numeric(raw_c["alpha"], errors="coerce").dropna()
            c_alpha_str = f"`α={float(c_alphas.iloc[0]):g}`" if not c_alphas.empty else ""
            c_alpha_hdr = f" ({c_alpha_str})" if c_alpha_str else ""
            first_b = part_c_det.iloc[0]
            last_b = part_c_det.iloc[-1]
            hi_first = float(first_b["_hi"]) if "_hi" in first_b else 0.0
            p_first = float(first_b["share_solved"]) * 100.0
            p_last = float(last_b["share_solved"]) * 100.0
            lines_5p.append(
                f"Đặt trạm{c_alpha_hdr}: các ô có độ vòng TB `≤ {hi_first:.2f}` phút khả thi "
                f"`{p_first:.1f}%`, nhóm xa nhất khả thi `{p_last:.1f}%`."
            )

        part_d = summary_df.attrs.get("part_d", pd.DataFrame())
        if not part_d.empty:
            dfs_rows = part_d[part_d["algo_or_method"] == "dfs"]
            ast_rows = part_d[part_d["algo_or_method"] == "astar"]
            if not dfs_rows.empty and not ast_rows.empty:
                dfs_extra = float(dfs_rows["mean_extra_minutes"].mean())
                dfs_solved = float(dfs_rows["share_solved"].mean()) * 100.0
                ast_solved = float(ast_rows["share_solved"].mean()) * 100.0
                lines_5p.append(
                    f"Thuật toán tìm chặng: DFS làm chặng dài thêm TB `{dfs_extra:.1f}` phút "
                    f"và giảm tỷ lệ khả thi từ `{ast_solved:.1f}%` (A*) xuống `{dfs_solved:.1f}%`."
                )

        return tuple(lines_5p)

    return ()


def _run_module(
    title: str,
    mod: ModuleType,
    *,
    quick: bool,
    seed: int,
) -> ExperimentRecord:
    """Chạy một module thí nghiệm, lưu CSV/PNG và trả về ``ExperimentRecord``."""
    t0 = time.perf_counter()
    raw_df = mod.run(quick=quick, seed=seed)
    summary_df = mod.summarize(raw_df)
    figs = mod.plot(raw_df)

    raw_path = write_csv(raw_df, f"{mod.NAME}_raw", quick=quick)
    sum_path = write_csv(summary_df, f"{mod.NAME}_summary", quick=quick)
    fig_paths = [
        save_fig(fig, f"{mod.NAME}_{chart}", quick=quick)
        for chart, fig in zip(mod.CHART_NAMES, figs, strict=True)
    ]
    elapsed_s = time.perf_counter() - t0
    files = (raw_path.name, sum_path.name, *(p.name for p in fig_paths))
    highlights = _extract_highlights(mod.NAME, raw_df, summary_df)
    print(f"[{mod.NAME}] Xong sau {elapsed_s:.2f}s ({len(raw_df)} dòng).")
    if "part_elapsed_s" in raw_df.attrs:
        print(f"[{mod.NAME}] Thời gian theo phần (s): {raw_df.attrs['part_elapsed_s']}")
    return ExperimentRecord(
        title=title,
        name=mod.NAME,
        elapsed_s=elapsed_s,
        reused=False,
        n_rows=len(raw_df),
        files=files,
        highlights=highlights,
    )


def _reuse_existing_module(
    title: str,
    mod: ModuleType,
    target_dir: Path,
) -> ExperimentRecord | None:
    """Đọc lại CSV hiện có trong ``target_dir`` để tóm tắt vào README mà không ghi đè file."""
    raw_path = target_dir / f"{mod.NAME}_raw.csv"
    sum_path = target_dir / f"{mod.NAME}_summary.csv"
    if not (raw_path.exists() and sum_path.exists()):
        return None
    raw_df = pd.read_csv(raw_path)
    summary_df = mod.summarize(raw_df)
    files = (
        raw_path.name,
        sum_path.name,
        *(
            f"{mod.NAME}_{chart}.png"
            for chart in mod.CHART_NAMES
            if (target_dir / f"{mod.NAME}_{chart}.png").exists()
        ),
    )
    highlights = _extract_highlights(mod.NAME, raw_df, summary_df)
    print(f"[{mod.NAME}] Tái sử dụng kết quả hiện có ({len(raw_df)} dòng).")
    return ExperimentRecord(
        title=title,
        name=mod.NAME,
        elapsed_s=None,
        reused=True,
        n_rows=len(raw_df),
        files=files,
        highlights=highlights,
    )


def write_results_readme(
    records: Sequence[ExperimentRecord],
    *,
    quick: bool,
    seed: int,
    total_elapsed_s: float,
) -> Path:
    """Ghi ``results/README.md`` (hoặc ``results/quick/README.md``) tổng hợp mọi thí nghiệm."""
    target_dir = results_dir(quick=quick)
    readme_path = target_dir / "README.md"
    mode_desc = "bản nhanh (`--quick`)" if quick else "bản đầy đủ (`full`)"
    cmd = (
        f"uv run python -m experiments.run_all --quick --seed {seed}"
        if quick
        else f"uv run python -m experiments.run_all --seed {seed}"
    )

    lines: list[str] = [
        "# Kết quả thí nghiệm — Smart Warehouse Robot Simulator (Base + pin)",
        "",
        f"- **Chế độ:** {mode_desc}",
        f"- **Seed gốc:** `{seed}`",
        f"- **Tổng thời gian chạy:** `{total_elapsed_s:.2f} s`",
        f"- **Lệnh tái lập:** `{cmd}`",
        "",
    ]

    for rec in records:
        lines.append(f"## {rec.title}")
        lines.append("")
        if rec.reused or rec.elapsed_s is None:
            lines.append(
                f"- **Thời gian chạy:** tái sử dụng kết quả hiện có (`{rec.n_rows}` dòng)."
            )
        else:
            lines.append(f"- **Thời gian chạy:** `{rec.elapsed_s:.2f} s` (`{rec.n_rows}` dòng).")
        files_md = ", ".join(f"`{fname}`" for fname in rec.files)
        lines.append(f"- **Tệp sinh ra:** {files_md}")
        for hl in rec.highlights:
            lines.append(f"- {hl}")
        lines.append("")

    readme_path.write_text("\n".join(lines), encoding="utf-8")
    return readme_path


def _parse_only_names(only_arg: str | None) -> set[str] | None:
    """Phân tích và kiểm tra danh sách tên module truyền qua ``--only``."""
    if only_arg is None:
        return None
    valid_names = {mod.NAME for _, mod in ALL_MODULES}
    selected = {item.strip() for item in only_arg.split(",") if item.strip()}
    if not selected:
        raise ValueError("Tham số --only không được rỗng.")
    unknown = sorted(selected - valid_names)
    if unknown:
        raise ValueError(
            f"Tên module không hợp lệ trong --only: {unknown}. "
            f"Giá trị hợp lệ: {sorted(valid_names)}."
        )
    return selected


def main(argv: Sequence[str] | None = None) -> list[ExperimentRecord]:
    """Điểm vào dòng lệnh: chạy toàn bộ 7 thí nghiệm (hoặc tập con ``--only``) và ghi README."""
    args = _parse_run_all_args(argv)
    only_names = _parse_only_names(args.only)
    target_dir = results_dir(quick=args.quick)
    t_all0 = time.perf_counter()

    records: list[ExperimentRecord] = []
    base_names = {mod.NAME for _, mod in _BASE_MODULES}

    for title, mod in ALL_MODULES:
        if args.readme_only:
            reused = _reuse_existing_module(title, mod, target_dir)
            if reused is not None:
                records.append(reused)
            continue

        if only_names is not None:
            if mod.NAME in only_names:
                records.append(_run_module(title, mod, quick=args.quick, seed=args.seed))
            else:
                reused = _reuse_existing_module(title, mod, target_dir)
                if reused is not None:
                    records.append(reused)
            continue

        if args.reuse_base and not args.quick and mod.NAME in base_names:
            reused = _reuse_existing_module(title, mod, target_dir)
            if reused is not None:
                records.append(reused)
                continue
        records.append(_run_module(title, mod, quick=args.quick, seed=args.seed))

    total_elapsed_s = time.perf_counter() - t_all0
    readme_path = write_results_readme(
        records,
        quick=args.quick,
        seed=args.seed,
        total_elapsed_s=total_elapsed_s,
    )
    print(f"[run_all] Hoàn thành sau {total_elapsed_s:.2f}s. Đã ghi {readme_path}.")
    return records


if __name__ == "__main__":
    main()
