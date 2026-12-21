"""Chuyển các file CSV tóm tắt thí nghiệm thành bảng Markdown cho báo cáo (MS12 §4.3, MS17).

Đọc 4 file ``results/exp*_summary.csv`` (cùng ``raw.csv`` nếu có để trích số liệu kiểm tra
chéo và các mốc kiểm chứng demo của Exp 3+) rồi xuất 4 tệp Markdown tương ứng vào
``docs/report/tables/``. Chỉ tạo bảng số liệu và ghi chú nguồn/cấu hình, không viết văn bản
phân tích (phần phân tích do nhóm thực hiện theo đặc tả §16.3 và §19).

Chạy dòng lệnh:
    uv run python -m experiments.make_report_tables [--results-dir results]
                                                    [--out-dir docs/report/tables]
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from experiments import (
    exp1_search,
    exp2_csp,
    exp2p_energy_csp,
    exp3p_battery,
)
from experiments.common import REPO_ROOT

DEFAULT_RESULTS_DIR: Path = REPO_ROOT / "results"
DEFAULT_OUT_DIR: Path = REPO_ROOT / "docs" / "report" / "tables"

_ALGO_LABELS: dict[str, str] = {
    "bfs": "BFS",
    "dfs": "DFS",
    "ucs": "UCS",
    "greedy": "Greedy",
    "astar": "A*",
}

_METHOD_LABELS: dict[str, str] = {
    "bt": "Backtracking",
    "bt_mrv": "Backtracking + MRV",
    "bt_mrv_fc": "Backtracking + MRV + FC",
    "mac": "MAC (AC-3)",
}

_PRUNING_LABELS: dict[str, str] = {
    "none": "Không cắt tỉa",
    "energy_map": "Energy map",
    "dominance": "Cắt tỉa trội",
    "both": "Cả hai",
}

_LEVEL_LABELS: dict[str, str] = {
    "low": "Thấp (`low`)",
    "high": "Cao (`high`)",
}

_FAMILY_LABELS: dict[str, str] = {
    "tasks": "Số task",
    "robots": "Số robot",
    "slots": "Số slot",
    "stations": "Số trạm",
}

_TOGGLE_LABELS: dict[tuple[str, str], str] = {
    ("default", "default"): "Mặc định (`default`)",
    ("refill", "on"): "Pin đầy lại mỗi slot (`refill=on`)",
    ("c4_station", "off"): "Bỏ ràng buộc trạm (`c4_station=off`)",
    ("modes", "charge_only"): "Chỉ sạc riêng slot (`modes=charge_only`)",
    ("partial_check", "off"): "Tắt kiểm tra dở dang (`partial_check=off`)",
}

_DEMO_CASE_LABELS: dict[str, str] = {
    "demo_checkpoint": "Mốc kiểm chứng",
    "demo_sweep": "Quét demo",
}


def _md_table(
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    alignments: Sequence[str] | None = None,
) -> str:
    """Dựng bảng Markdown chuẩn GFM với căn lề trái/phải rõ ràng."""
    if alignments is None:
        alignments = ("left",) * len(headers)
    sep_map = {"left": "---", "right": "---:", "center": ":---:"}
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(sep_map[a] for a in alignments) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def _fmt_float(val: object, digits: int = 2) -> str:
    """Định dạng số thực gọn hoặc trả về ``—`` khi giá trị thiếu."""
    if pd.isna(val):
        return "—"
    return f"{float(val):.{digits}f}"


def _fmt_pct(share: object, digits: int = 1) -> str:
    """Chuyển tỷ lệ trong ``[0, 1]`` sang phần trăm định dạng cố định."""
    if pd.isna(share):
        return "—"
    return f"{float(share) * 100.0:.{digits}f}%"


def _fmt_int(val: object) -> str:
    """Định dạng số nguyên có dấu phẩy phân tách hàng nghìn."""
    if pd.isna(val):
        return "—"
    return f"{int(round(float(val))):,}"


def _fmt_calls_triple(med: object, mean: object, max_val: object) -> str:
    """Định dạng cụm ``med / mean / max`` cho số lời gọi đệ quy CSP."""
    return f"{_fmt_float(med, 1)} / {_fmt_float(mean, 1)} / {_fmt_int(max_val)}"


def _load_optional_raw(results_path: Path, exp_name: str) -> pd.DataFrame | None:
    """Đọc tệp ``<exp_name>_raw.csv`` nếu tồn tại trong ``results_path``."""
    raw_path = results_path / f"{exp_name}_raw.csv"
    if not raw_path.exists():
        return None
    return pd.read_csv(raw_path)


def format_exp1_table(summary_df: pd.DataFrame, raw_df: pd.DataFrame | None = None) -> str:
    """Tạo nội dung Markdown cho bảng kết quả Exp 1 — Tìm đường Base (đề bài §Exp 1, §16.2)."""
    lines: list[str] = [
        "# Bảng kết quả Exp 1 — Tìm đường trên lưới Base (5 thuật toán)",
        "",
        "- **Nguồn dữ liệu:** `results/exp1_search_summary.csv` (lệnh tái lập: "
        "`uv run python -m experiments.exp1_search --seed 0`).",
        "- **Biểu đồ kèm theo:** "
        "[`exp1_search_expanded.png`](../../../results/exp1_search_expanded.png), "
        "[`exp1_search_cost_ratio.png`](../../../results/exp1_search_cost_ratio.png), "
        "[`exp1_search_time.png`](../../../results/exp1_search_time.png).",
    ]
    if raw_df is not None and not raw_df.empty:
        mismatches = exp1_search.ucs_astar_mismatches(raw_df)
        unreach = exp1_search.unreachable_detection_rate(raw_df) * 100.0
        n_maps = int(raw_df["instance_id"].nunique())
        lines.append(
            f"- **Kiểm tra chéo ({len(raw_df):,} lượt chạy trên {n_maps:,} bản đồ):** "
            f"sai lệch UCS vs A* = `{mismatches}`; nhận diện ca không tới được = `{unreach:.1f}%`."
        )
    lines.append("")

    headers = (
        "Kích thước",
        "Thuật toán",
        "Số bản đồ",
        "Tìm thấy",
        "Số bước TB",
        "Chi phí TB",
        "Tỷ số / UCS",
        "Node mở rộng TB",
        "Thời gian TB (ms)",
    )
    align = ("left", "left", "right", "right", "right", "right", "right", "right", "right")

    sections = (
        (False, "Bảng 1a — Chi phí đồng nhất (`weighted = False`, mọi ô đi được tốn 1 phút)"),
        (True, "Bảng 1b — Chi phí không đều (`weighted = True`, ô thường 1 phút, ô chậm 5 phút)"),
    )
    algo_rank = {a: idx for idx, a in enumerate(exp1_search.ALGO_ORDER)}

    for is_weighted, title in sections:
        sub = summary_df[summary_df["weighted"].astype(bool) == is_weighted].copy()
        sub["_rank"] = sub["algo_or_method"].map(lambda a: algo_rank.get(str(a), 99))
        sub = sub.sort_values(["size", "_rank"])

        table_rows: list[list[str]] = []
        for _, r in sub.iterrows():
            sz = int(r["size"])
            table_rows.append(
                [
                    f"{sz}×{sz}",
                    _ALGO_LABELS.get(str(r["algo_or_method"]), str(r["algo_or_method"])),
                    _fmt_int(r["n_maps"]),
                    _fmt_pct(r["found_rate"]),
                    _fmt_float(r["mean_moves"], 2),
                    _fmt_float(r["mean_cost"], 2),
                    _fmt_float(r["mean_cost_ratio_vs_ucs"], 4),
                    _fmt_float(r["mean_expanded"], 2),
                    _fmt_float(r["mean_time_ms"], 4),
                ]
            )
        lines.append(f"## {title}")
        lines.append("")
        lines.append(_md_table(headers, table_rows, align))
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def format_exp2_table(summary_df: pd.DataFrame, raw_df: pd.DataFrame | None = None) -> str:
    """Tạo nội dung Markdown cho bảng kết quả Exp 2 — Xếp lịch CSP Base (đề bài §Exp 2, §16.2)."""
    lines: list[str] = [
        "# Bảng kết quả Exp 2 — Xếp lịch CSP Base (3 phương pháp)",
        "",
        "- **Nguồn dữ liệu:** `results/exp2_csp_summary.csv` (lệnh tái lập: "
        "`uv run python -m experiments.exp2_csp --seed 0`).",
        "- **Biểu đồ kèm theo:** "
        "[`exp2_csp_calls.png`](../../../results/exp2_csp_calls.png), "
        "[`exp2_csp_time.png`](../../../results/exp2_csp_time.png), "
        "[`exp2_csp_status.png`](../../../results/exp2_csp_status.png).",
    ]
    if raw_df is not None and not raw_df.empty:
        disag = exp2_csp.status_disagreements(raw_df)
        n_to = int((raw_df["status"] == "timeout").sum())
        n_inst = int(raw_df["instance_id"].nunique())
        min_solved = float(summary_df["share_solved"].min()) * 100.0
        lines.append(
            f"- **Kiểm tra chéo ({len(raw_df):,} lượt giải trên {n_inst:,} instance):** "
            f"mâu thuẫn kết luận = `{disag}`; tổng lượt timeout = `{n_to}`; "
            f"tỷ lệ khả thi nhỏ nhất = `{min_solved:.1f}%`."
        )
    lines.append("")

    headers = (
        "Cấu hình (T / R / S)",
        "Mức ràng buộc",
        "Phương pháp",
        "Khả thi",
        "Vô nghiệm",
        "Timeout",
        "Trivial",
        "Lời gọi (med / mean / max)",
        "Backtrack (med)",
        "Thời gian trung vị (ms)",
    )
    align = (
        "left",
        "left",
        "left",
        "right",
        "right",
        "right",
        "right",
        "right",
        "right",
        "right",
    )

    method_rank = {m: idx for idx, m in enumerate(exp2_csp.METHOD_ORDER)}
    level_rank = {lv: idx for idx, lv in enumerate(exp2_csp.LEVEL_ORDER)}

    sections = (
        ("tasks", "Bảng 2a — Họ `tasks` (tăng số task, 2 robot, `n_slots = ceil(T/2) + 1`)"),
        ("robots", "Bảng 2b — Họ `robots` (tăng số robot, 8 task, `n_slots = ceil(8/R) + 1`)"),
    )

    for fam, title in sections:
        sub = summary_df[summary_df["family"] == fam].copy()
        sub["_lrank"] = sub["level"].map(lambda lv: level_rank.get(str(lv), 99))
        sub["_mrank"] = sub["algo_or_method"].map(lambda m: method_rank.get(str(m), 99))
        sub = sub.sort_values(["family_value", "_lrank", "_mrank"])

        table_rows: list[list[str]] = []
        for _, r in sub.iterrows():
            cfg = f"{int(r['n_tasks'])}T / {int(r['n_robots'])}R / {int(r['n_slots'])}S"
            table_rows.append(
                [
                    cfg,
                    _LEVEL_LABELS.get(str(r["level"]), str(r["level"])),
                    _METHOD_LABELS.get(str(r["algo_or_method"]), str(r["algo_or_method"])),
                    _fmt_pct(r["share_solved"]),
                    _fmt_pct(r["share_infeasible"]),
                    _fmt_pct(r["share_timeout"]),
                    _fmt_pct(r["share_trivial"]),
                    _fmt_calls_triple(r["median_calls"], r["mean_calls"], r["max_calls"]),
                    _fmt_float(r["median_backtracks"], 1),
                    _fmt_float(r["median_time_ms"], 4),
                ]
            )
        lines.append(f"## {title}")
        lines.append("")
        lines.append(_md_table(headers, table_rows, align))
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def format_exp2p_table(summary_df: pd.DataFrame, raw_df: pd.DataFrame | None = None) -> str:
    """Tạo nội dung Markdown cho bảng kết quả Exp 2+ — CSP Base + pin (§16.2)."""
    lines: list[str] = [
        "# Bảng kết quả Exp 2+ — Xếp lịch CSP Base + pin (3 phương pháp)",
        "",
        "- **Nguồn dữ liệu:** `results/exp2p_energy_csp_summary.csv` (lệnh tái lập: "
        "`uv run python -m experiments.exp2p_energy_csp --seed 0`).",
        "- **Biểu đồ kèm theo:** "
        "[`exp2p_energy_csp_calls.png`](../../../results/exp2p_energy_csp_calls.png), "
        "[`exp2p_energy_csp_time.png`](../../../results/exp2p_energy_csp_time.png), "
        "[`exp2p_energy_csp_status.png`](../../../results/exp2p_energy_csp_status.png), "
        "[`exp2p_energy_csp_diagnosis.png`](../../../results/exp2p_energy_csp_diagnosis.png).",
    ]
    if raw_df is not None and not raw_df.empty:
        disag = exp2p_energy_csp.status_disagreements(raw_df)
        n_to = int((raw_df["status"] == "timeout").sum())
        n_inst = int(raw_df["instance_id"].nunique())
        lines.append(
            f"- **Kiểm tra chéo ({len(raw_df):,} lượt giải trên {n_inst:,} instance):** "
            f"mâu thuẫn kết luận = `{disag}`; tổng lượt timeout = `{n_to}`."
        )
    lines.append("")

    family_rank = {f: idx for idx, f in enumerate(exp2p_energy_csp.FAMILY_ORDER)}
    method_rank = {m: idx for idx, m in enumerate(exp2p_energy_csp.METHOD_ORDER)}

    ordered_df = summary_df.copy()
    ordered_df["_frank"] = ordered_df["family"].map(lambda f: family_rank.get(str(f), 99))
    ordered_df["_mrank"] = ordered_df["algo_or_method"].map(lambda m: method_rank.get(str(m), 99))
    ordered_df = ordered_df.sort_values(["_frank", "family_value", "_mrank"])

    perf_headers = (
        "Họ",
        "Cấu hình (T / R / S / K)",
        "Phương pháp",
        "Khả thi",
        "Vô nghiệm",
        "Timeout",
        "Trivial",
        "Lời gọi (med / mean / max)",
        "Backtrack (med)",
        "Thời gian trung vị (ms)",
    )
    perf_align = (
        "left",
        "left",
        "left",
        "right",
        "right",
        "right",
        "right",
        "right",
        "right",
        "right",
    )

    perf_rows: list[list[str]] = []
    for _, r in ordered_df.iterrows():
        cfg = (
            f"{int(r['n_tasks'])}T / {int(r['n_robots'])}R / "
            f"{int(r['n_slots'])}S / {int(r['n_stations'])}K"
        )
        perf_rows.append(
            [
                _FAMILY_LABELS.get(str(r["family"]), str(r["family"])),
                cfg,
                _METHOD_LABELS.get(str(r["algo_or_method"]), str(r["algo_or_method"])),
                _fmt_pct(r["share_solved"]),
                _fmt_pct(r["share_infeasible"]),
                _fmt_pct(r["share_timeout"]),
                _fmt_pct(r["share_trivial"]),
                _fmt_calls_triple(r["median_calls"], r["mean_calls"], r["max_calls"]),
                _fmt_float(r["median_backtracks"], 1),
                _fmt_float(r["median_time_ms"], 4),
            ]
        )

    lines.append("## Bảng 2+a — Hiệu năng giải CSP Base + pin theo 4 họ cấu hình")
    lines.append("")
    lines.append(_md_table(perf_headers, perf_rows, perf_align))
    lines.append("")

    # Bảng 2: Phân bố chẩn đoán vô nghiệm 5 bước (tham chiếu bt_mrv_fc).
    diag_df = ordered_df[ordered_df["algo_or_method"] == "bt_mrv_fc"]
    if diag_df.empty:
        diag_df = ordered_df.drop_duplicates(subset=["family", "family_value"])

    diag_headers = (
        "Họ",
        "Cấu hình (T / R / S / K)",
        "Tổng vô nghiệm",
        "B1: Thời gian/Base",
        "B2: Pin task",
        "B3: Base",
        "B4: Thiếu trạm",
        "B5: Chuỗi pin",
        "Chưa kết luận",
    )
    diag_align = ("left", "left", "right", "right", "right", "right", "right", "right", "right")
    diag_cols = (
        "diag_task_time_or_base",
        "diag_task_battery",
        "diag_base_infeasible",
        "diag_station_shortage",
        "diag_chain_battery",
        "diag_inconclusive",
    )

    diag_rows: list[list[str]] = []
    totals = [0] * len(diag_cols)
    for _, r in diag_df.iterrows():
        cfg = (
            f"{int(r['n_tasks'])}T / {int(r['n_robots'])}R / "
            f"{int(r['n_slots'])}S / {int(r['n_stations'])}K"
        )
        counts = [int(r[col]) for col in diag_cols]
        for idx, cnt in enumerate(counts):
            totals[idx] += cnt
        diag_rows.append(
            [
                _FAMILY_LABELS.get(str(r["family"]), str(r["family"])),
                cfg,
                str(sum(counts)),
                *(str(c) for c in counts),
            ]
        )
    diag_rows.append(
        [
            "**Tổng cộng**",
            "—",
            f"**{sum(totals)}**",
            *(f"**{c}**" for c in totals),
        ]
    )

    lines.append("## Bảng 2+b — Phân bố chẩn đoán vô nghiệm 5 bước (tham chiếu `bt_mrv_fc`)")
    lines.append("")
    lines.append(_md_table(diag_headers, diag_rows, diag_align))
    lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def format_exp3p_table(summary_df: pd.DataFrame, raw_df: pd.DataFrame | None = None) -> str:
    """Tạo nội dung Markdown cho bảng kết quả Exp 3+ — Pin, đội robot và trạm sạc (§16.2).

    Bảng 3+a/3+b lấy từ Phần A (ngưỡng ``B_max`` và mốc demo), bảng 3+c từ Phần B (quy mô
    đội robot). Các phần C–E được trình bày bằng biểu đồ.
    """
    charts = ", ".join(
        f"[`{exp3p_battery.NAME}_{c}.png`](../../../results/{exp3p_battery.NAME}_{c}.png)"
        for c in exp3p_battery.CHART_NAMES
    )
    lines: list[str] = [
        "# Bảng kết quả Exp 3+ — Ngưỡng pin, đội robot, trạm sạc và thuật toán chặng",
        "",
        "- **Nguồn dữ liệu:** `results/exp3p_battery_summary.csv` (lệnh tái lập: "
        "`uv run python -m experiments.exp3p_battery --seed 0`).",
        f"- **Biểu đồ kèm theo:** {charts}.",
    ]
    if raw_df is not None and not raw_df.empty:
        recomputed = exp3p_battery.summarize(raw_df)
        disag = recomputed.attrs["status_disagreements"]
        hardest = recomputed.attrs.get("hardest_alpha")
        skipped = recomputed.attrs.get("skipped_base_infeasible", {})
        raw_a = raw_df[raw_df["part"] == "A"]
        n_kept = int(raw_a[raw_a["case"] == "random"]["seed"].nunique())
        lines.append(
            f"- **Kiểm tra chéo ({len(raw_df):,} dòng thô):** Phần A giữ `{n_kept}` instance "
            f"Base-feasible; số lượt rút Base-infeasible bị bỏ qua theo phần = `{skipped}`; "
            f"mâu thuẫn kết luận (Phần A) = `{disag}`; đỉnh khó nhất (`bt_mrv_fc`) tại "
            f"`α = {hardest}`."
        )
    lines.append("")

    method_rank = {m: idx for idx, m in enumerate(exp3p_battery.METHOD_ORDER)}
    ordered_df = summary_df[summary_df["part"] == "A"].copy()
    ordered_df["_mrank"] = ordered_df["algo_or_method"].map(lambda m: method_rank.get(str(m), 99))
    ordered_df = ordered_df.sort_values(["alpha", "_mrank"])

    headers = (
        "α",
        "B_max TB",
        "Phương pháp",
        "Khả thi",
        "Vô nghiệm",
        "Lời gọi (med / mean / max)",
        "Backtrack (med)",
        "Thời gian trung vị (ms)",
    )
    align = ("right", "right", "left", "right", "right", "right", "right", "right")

    rows: list[list[str]] = []
    for _, r in ordered_df.iterrows():
        rows.append(
            [
                f"{float(r['alpha']):.2f}",
                _fmt_float(r["mean_B_max"], 2),
                _METHOD_LABELS.get(str(r["algo_or_method"]), str(r["algo_or_method"])),
                f"{float(r['pct_solved']):.1f}%",
                _fmt_pct(r["share_infeasible"]),
                _fmt_calls_triple(r["median_calls"], r["mean_calls"], r["max_calls"]),
                _fmt_float(r["median_backtracks"], 1),
                _fmt_float(r["median_time_ms"], 4),
            ]
        )

    lines.append("## Bảng 3+a — Tỷ lệ khả thi và chi phí giải theo hệ số ngưỡng `α`")
    lines.append("")
    lines.append(_md_table(headers, rows, align))
    lines.append("")

    if raw_df is not None and not raw_df.empty:
        raw_a = raw_df[raw_df["part"] == "A"]
        demo_df = raw_a[raw_a["case"] != "random"].copy()
        if not demo_df.empty:
            cp_headers = (
                "Mốc demo",
                "Loại",
                "B_max",
                "Trạng thái",
                "BT (gọi / bt / ms)",
                "BT+MRV (gọi / bt / ms)",
                "BT+MRV+FC (gọi / bt / ms)",
            )
            cp_align = ("left", "left", "right", "left", "right", "right", "right")
            cp_rows: list[list[str]] = []
            for inst_id in dict.fromkeys(demo_df["instance_id"].tolist()):
                sub = demo_df[demo_df["instance_id"] == inst_id]
                by_m = {str(row["algo_or_method"]): row for _, row in sub.iterrows()}
                first = sub.iloc[0]
                statuses = sorted({str(row["status"]) for _, row in sub.iterrows()})
                status_str = statuses[0] if len(statuses) == 1 else " / ".join(statuses)

                def _cell(m: str, _by_m: dict[str, pd.Series] = by_m) -> str:
                    if m not in _by_m:
                        return "—"
                    rr = _by_m[m]
                    return (
                        f"{_fmt_int(rr['calls'])} / {_fmt_int(rr['backtracks'])} / "
                        f"{_fmt_float(rr['time_ms'], 3)}"
                    )

                cp_rows.append(
                    [
                        f"`{inst_id}`",
                        _DEMO_CASE_LABELS.get(str(first["case"]), str(first["case"])),
                        _fmt_int(first["B_max"]),
                        f"`{status_str}`",
                        _cell("bt"),
                        _cell("bt_mrv"),
                        _cell("bt_mrv_fc"),
                    ]
                )

            lines.append("## Bảng 3+b — Các mốc kiểm chứng trên instance demo (đặc tả §12.2)")
            lines.append("")
            lines.append(_md_table(cp_headers, cp_rows, cp_align))
            lines.append("")

    part_b = summary_df[summary_df["part"] == "B"].copy()
    if not part_b.empty:
        part_b["robots"] = pd.to_numeric(part_b["robots"]).astype(int)
        part_b["stations"] = pd.to_numeric(part_b["stations"]).astype(int)
        part_b = part_b.sort_values(["robots", "stations"])

        headers = (
            "Số robot (k)",
            "Số trạm (s)",
            "Số kho",
            "Vô nghiệm Base",
            "Khả thi (α ≤ 4.0)",
            "Trung vị min α",
            "P90 min α",
            "Trung vị min B_max",
            "Số cận trên",
            "Chẩn đoán chính",
        )
        align = (
            "right",
            "right",
            "right",
            "right",
            "right",
            "right",
            "right",
            "right",
            "right",
            "left",
        )
        rows: list[list[str]] = []
        for _, r in part_b.iterrows():
            diag = "" if pd.isna(r["top_diagnosis"]) else str(r["top_diagnosis"]).strip()
            rows.append(
                [
                    _fmt_int(r["robots"]),
                    _fmt_int(r["stations"]),
                    _fmt_int(r["n_instances"]),
                    _fmt_pct(r["share_base_infeasible"]),
                    _fmt_pct(r["share_solved_by_4"]),
                    _fmt_float(r["median_min_alpha"], 2),
                    _fmt_float(r["p90_min_alpha"], 2),
                    _fmt_float(r["median_min_B_max"], 1),
                    _fmt_int(r["n_upper_bound"]),
                    f"`{diag}`" if diag else "—",
                ]
            )
        lines.append(
            "## Bảng 3+c — Phần B: dung lượng pin tối thiểu (min α) theo số robot và số trạm"
        )
        lines.append("")
        lines.append(_md_table(headers, rows, align))
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


_TABLE_SPECS = (
    (exp1_search.NAME, format_exp1_table),
    (exp2_csp.NAME, format_exp2_table),
    (exp2p_energy_csp.NAME, format_exp2p_table),
    (exp3p_battery.NAME, format_exp3p_table),
)


def build_all_tables(
    results_path: Path = DEFAULT_RESULTS_DIR,
    out_dir: Path = DEFAULT_OUT_DIR,
) -> list[Path]:
    """Đọc 4 file ``*_summary.csv`` trong ``results_path`` và ghi 4 bảng Markdown."""
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    for exp_name, formatter in _TABLE_SPECS:
        summary_path = results_path / f"{exp_name}_summary.csv"
        if not summary_path.exists():
            raise FileNotFoundError(
                f"Không tìm thấy tệp tóm tắt bắt buộc: {summary_path}. "
                "Hãy chạy `uv run python -m experiments.run_all` trước."
            )
        summary_df = pd.read_csv(summary_path)
        raw_df = _load_optional_raw(results_path, exp_name)
        content = formatter(summary_df, raw_df)
        target = out_dir / f"{exp_name}.md"
        target.write_text(content, encoding="utf-8")
        written.append(target)

    return written


def _parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Phân tích đối số ``--results-dir`` và ``--out-dir`` cho trình tạo bảng báo cáo."""
    parser = argparse.ArgumentParser(
        description="Chuyển các file summary CSV của 4 thí nghiệm thành bảng Markdown cho báo cáo."
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=DEFAULT_RESULTS_DIR,
        help="Thư mục chứa các file exp*_summary.csv (mặc định: results/).",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help="Thư mục ghi các file bảng Markdown (mặc định: docs/report/tables/).",
    )
    return parser.parse_args(list(argv) if argv is not None else None)


def main(argv: Sequence[str] | None = None) -> list[Path]:
    """Điểm vào dòng lệnh: tạo toàn bộ 4 bảng Markdown vào ``docs/report/tables/``."""
    args = _parse_args(argv)
    written = build_all_tables(args.results_dir, args.out_dir)
    for path in written:
        print(f"[make_report_tables] Đã ghi {path}")
    return written


if __name__ == "__main__":
    main()
