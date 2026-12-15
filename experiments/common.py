"""Tiện ích chung cho khung thí nghiệm M7 (đặc tả §14.4, §16.2; ARCHITECTURE §8)."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import pandas as pd  # noqa: E402
from matplotlib.axes import Axes  # noqa: E402
from matplotlib.backends.backend_agg import FigureCanvasAgg  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402

REPO_ROOT: Path = Path(__file__).resolve().parent.parent

# 12 cột chuẩn bắt buộc đứng đầu mọi file CSV thí nghiệm (đặc tả §14.4, ARCHITECTURE §8).
COMMON_COLUMNS: list[str] = [
    "exp",
    "instance_id",
    "seed",
    "size",
    "algo_or_method",
    "status",
    "moves",
    "cost",
    "expanded",
    "calls",
    "backtracks",
    "time_ms",
]

PALETTE: tuple[str, ...] = (
    "#2563EB",  # xanh dương
    "#EA580C",  # cam
    "#059669",  # xanh lá
    "#9333EA",  # tím
    "#DC2626",  # đỏ
    "#0891B2",  # xanh ngọc
    "#CA8A04",  # vàng đất
)

STATUS_COLORS: dict[str, str] = {
    "solved": "#16A34A",  # xanh lá
    "infeasible": "#DC2626",  # đỏ
    "timeout": "#D97706",  # hổ phách
}


def results_dir(quick: bool = False) -> Path:
    """Trả về thư mục lưu kết quả (``results/`` hoặc ``results/quick/``) và tạo nếu chưa có (§8)."""
    target = REPO_ROOT / "results" / "quick" if quick else REPO_ROOT / "results"
    target.mkdir(parents=True, exist_ok=True)
    return target


def ordered(df: pd.DataFrame, extra_columns: Sequence[str] = ()) -> pd.DataFrame:
    """Sắp thứ tự cột chuẩn (``COMMON_COLUMNS`` trước, cột riêng sau); cột không áp dụng để trống.

    Không sửa đổi DataFrame đầu vào (đặc tả §14.4, ARCHITECTURE §8).
    """
    out = df.copy()
    cols: list[str] = list(COMMON_COLUMNS)
    for col in extra_columns:
        if col not in cols:
            cols.append(col)

    for col in cols:
        if col not in out.columns:
            out[col] = ""

    return out[cols]


def write_csv(df: pd.DataFrame, name: str, quick: bool = False) -> Path:
    """Ghi DataFrame ra file CSV trong thư mục kết quả, giá trị trống xuất chuỗi rỗng (§14.4)."""
    stem = name[:-4] if name.endswith(".csv") else name
    path = results_dir(quick) / f"{stem}.csv"
    df.to_csv(path, index=False, na_rep="")
    return path


def save_fig(fig: Figure, name: str, quick: bool = False, *, dpi: int = 150) -> Path:
    """Lưu hình matplotlib ``Figure`` ra file PNG độ phân giải cao trong thư mục kết quả (§8)."""
    stem = name[:-4] if name.endswith(".png") else name
    path = results_dir(quick) / f"{stem}.png"
    fig.savefig(path, dpi=dpi, bbox_inches="tight")
    return path


def parse_args(
    argv: Sequence[str] | None = None,
    *,
    description: str = "",
) -> argparse.Namespace:
    """Phân tích đối số dòng lệnh chuẩn ``--quick`` và ``--seed`` cho mọi module thí nghiệm (§8)."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Chạy cấu hình nhanh (lưới/số seed nhỏ) và lưu kết quả vào results/quick/.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=0,
        help="Seed gốc cho bộ sinh dữ liệu tái lập (mặc định: 0).",
    )
    return parser.parse_args(list(argv) if argv is not None else None)


def new_figure(
    nrows: int = 1,
    ncols: int = 1,
    *,
    figsize: tuple[float, float] = (10.5, 4.4),
    dpi: int = 150,
    **subplot_kw: Any,
) -> tuple[Figure, Any]:
    """Tạo ``Figure`` và trục vẽ hướng đối tượng gắn backend Agg (không rò rỉ pyplot)."""
    fig = Figure(figsize=figsize, dpi=dpi)
    FigureCanvasAgg(fig)
    axes = fig.subplots(nrows, ncols, **subplot_kw)
    return fig, axes


def style_axes(ax: Axes, *, grid_axis: str = "y") -> None:
    """Áp dụng phong cách trình bày gọn sạch thống nhất cho trục biểu đồ thí nghiệm."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#94A3B8")
    ax.spines["bottom"].set_color("#94A3B8")
    ax.grid(axis=grid_axis, color="#E2E8F0", linestyle="--", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=9)
