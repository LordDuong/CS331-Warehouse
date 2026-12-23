"""Helpers shared by all experiments."""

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
    "#2563EB",
    "#EA580C",
    "#059669",
    "#9333EA",
    "#DC2626",
    "#0891B2",
    "#CA8A04",
)

STATUS_COLORS: dict[str, str] = {
    "solved": "#16A34A",
    "infeasible": "#DC2626",
    "timeout": "#D97706",
}


def results_dir(quick: bool = False) -> Path:
    """Return the output folder (``results/`` or ``results/quick/``), creating it if needed."""
    target = REPO_ROOT / "results" / "quick" if quick else REPO_ROOT / "results"
    target.mkdir(parents=True, exist_ok=True)
    return target


def ordered(df: pd.DataFrame, extra_columns: Sequence[str] = ()) -> pd.DataFrame:
    """Put the common columns first, then the experiment's own columns."""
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
    """Write a DataFrame to a CSV file in the output folder."""
    stem = name[:-4] if name.endswith(".csv") else name
    path = results_dir(quick) / f"{stem}.csv"
    df.to_csv(path, index=False, na_rep="")
    return path


def save_fig(fig: Figure, name: str, quick: bool = False, *, dpi: int = 150) -> Path:
    """Save a figure as a PNG file in the output folder."""
    stem = name[:-4] if name.endswith(".png") else name
    path = results_dir(quick) / f"{stem}.png"
    fig.savefig(path, dpi=dpi, bbox_inches="tight")
    return path


def parse_args(
    argv: Sequence[str] | None = None,
    *,
    description: str = "",
) -> argparse.Namespace:
    """Parse the ``--quick`` and ``--seed`` options."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Run a small, fast configuration and save it to results/quick/.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=0,
        help="Base random seed (default: 0).",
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
    """Create a figure with an Agg canvas, without pyplot."""
    fig = Figure(figsize=figsize, dpi=dpi)
    FigureCanvasAgg(fig)
    axes = fig.subplots(nrows, ncols, **subplot_kw)
    return fig, axes


def style_axes(ax: Axes, *, grid_axis: str = "y") -> None:
    """Apply the common chart style to an axis."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#94A3B8")
    ax.spines["bottom"].set_color("#94A3B8")
    ax.grid(axis=grid_axis, color="#E2E8F0", linestyle="--", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=9)
