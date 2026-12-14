"""Tiện ích chung cho thí nghiệm: sinh bản đồ/instance theo seed, lưu bảng và biểu đồ."""
from __future__ import annotations

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
RESULTS = ROOT / "results"
RESULTS.mkdir(exist_ok=True)

from warehouse.grid import Grid  # noqa: E402

PALETTE = ["#FF5A1F", "#3E6E8E", "#4E8B6E", "#8A5CF6", "#C77700", "#6B7280"]


def random_grid(n: int, density: float, weighted: bool, seed: int) -> Grid:
    """Lưới n×n: vật cản theo mật độ, ô chậm (10% số ô trống) nếu weighted. Góc (0,0) và (n-1,n-1) luôn trống."""
    rng = random.Random(seed)
    rows = []
    for y in range(n):
        row = []
        for x in range(n):
            r = rng.random()
            if r < density:
                row.append("#")
            elif weighted and r < density + 0.10 * (1 - density) * 1.0:
                row.append("s")
            else:
                row.append(".")
        rows.append(row)
    rows[0][0] = "."
    rows[n - 1][n - 1] = "."
    return Grid(["".join(r) for r in rows])


def walled_grid(n: int, seed: int) -> Grid:
    """Ca không tới được: đích bị bao kín bởi vật cản."""
    g = random_grid(n, 0.15, True, seed)
    rows = [list(r) for r in g.rows()]
    for dx, dy in ((-1, 0), (0, -1), (-1, -1)):
        rows[n - 1 + dy][n - 1 + dx] = "#"
    return Grid(["".join(r) for r in rows])


def save(df, name: str) -> Path:
    path = RESULTS / f"{name}.csv"
    df.to_csv(path, index=False)
    print(f"→ {path.relative_to(ROOT)}")
    return path


def style_axes(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#E3E6E9")
    ax.set_axisbelow(True)
