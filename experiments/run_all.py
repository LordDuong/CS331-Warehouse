"""Trình điều khiển chạy toàn bộ 6 thí nghiệm (Exp 1, 2, 1+, 2+, 3+, 4+) và xuất README (§4.6).

Chạy toàn bộ thí nghiệm ở chế độ đầy đủ (lưu vào ``results/``) hoặc chế độ nhanh (``--quick``,
lưu vào ``results/quick/``) và ghi tệp ``README.md`` tóm tắt các file sinh ra, chỉ số chính và
thời gian chạy của từng thí nghiệm. Tùy chọn ``--reuse-base`` cho phép tái sử dụng kết quả Exp 1
và Exp 2 đã có trong ``results/`` mà không ghi đè hai bộ kết quả đã đóng băng ở MS05.

Chạy dòng lệnh:
    uv run python -m experiments.run_all [--quick] [--seed 0] [--reuse-base]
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
    """Phân tích đối số dòng lệnh ``--quick``, ``--seed`` và ``--reuse-base``."""
    parser = argparse.ArgumentParser(
        description="Chạy toàn bộ 6 thí nghiệm (Exp 1, 2, 1+, 2+, 3+, 4+) và ghi README.md."
    )
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Chạy cấu hình nhanh cho cả 6 thí nghiệm và lưu vào results/quick/.",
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
            "results/ mà không ghi đè, chỉ chạy lại Exp 1+ … 4+."
        ),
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
                f"- **Thời gian chạy:** tái sử dụng kết quả từ MS05 (`{rec.n_rows}` dòng)."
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


def main(argv: Sequence[str] | None = None) -> list[ExperimentRecord]:
    """Điểm vào dòng lệnh: chạy toàn bộ 6 thí nghiệm và ghi tệp ``README.md`` (§4.6)."""
    args = _parse_run_all_args(argv)
    target_dir = results_dir(quick=args.quick)
    t_all0 = time.perf_counter()

    records: list[ExperimentRecord] = []
    base_names = {mod.NAME for _, mod in _BASE_MODULES}

    for title, mod in ALL_MODULES:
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
