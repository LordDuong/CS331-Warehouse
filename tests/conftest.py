"""Fixture dùng chung cho toàn bộ bộ kiểm thử pytest."""

from __future__ import annotations

from pathlib import Path

import pytest

from warehouse.grid import Grid
from warehouse.instance_io import from_dict, load
from warehouse.models import Instance, LegTable
from warehouse.search import build_leg_table

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"


@pytest.fixture
def energy_instance() -> Instance:
    """Instance demo Base + pin (data/assignment_energy.json)."""
    return load(DATA_DIR / "assignment_energy.json")


@pytest.fixture
def base_instance() -> Instance:
    """Instance demo Base (data/assignment_instance.json)."""
    return load(DATA_DIR / "assignment_instance.json")


@pytest.fixture
def figure2_instance() -> Instance:
    """Instance bản đồ Figure 2 5x5 (data/figure2_instance.json)."""
    return load(DATA_DIR / "figure2_instance.json")


@pytest.fixture
def legacy_instance() -> Instance:
    """Instance bản đồ 10x10 chuyển đổi từ kho mẫu cũ (data/legacy_10x10.json)."""
    return load(DATA_DIR / "legacy_10x10.json")


@pytest.fixture
def demo_grid(energy_instance: Instance) -> Grid:
    """Đối tượng Grid tạo từ bản đồ demo (data/assignment_energy.json)."""
    return Grid.from_instance(energy_instance)


@pytest.fixture
def base_legs(base_instance: Instance) -> LegTable:
    """Bảng chặng A* cho instance demo Base (data/assignment_instance.json)."""
    return build_leg_table(base_instance, "astar")


@pytest.fixture
def energy_legs(energy_instance: Instance) -> LegTable:
    """Bảng chặng A* cho instance demo Base + pin (data/assignment_energy.json)."""
    return build_leg_table(energy_instance, "astar")


@pytest.fixture
def v1_regression_instance() -> Instance:
    """Instance hồi quy lỗi v1 của ARCHITECTURE §11 (đặc tả §8.6)."""
    return from_dict(
        {
            "name": "v1_regression",
            "grid": ["........."],
            "depot": [0, 0],
            "slots": [20, 20],
            "robots": [{"id": "R1", "available": [1, 2], "B_max": 20, "b0": 5}],
            "tasks": [
                {
                    "id": "t",
                    "pickup": [0, 1],
                    "eligible": ["R1"],
                    "window": [1, 1],
                    "after": [],
                },
                {
                    "id": "u",
                    "pickup": [0, 7],
                    "eligible": ["R1"],
                    "window": [2, 2],
                    "after": [],
                },
            ],
            "energy": {
                "enabled": True,
                "rho": 1,
                "mu": 0,
                "refill": False,
                "stations": [{"id": "k", "cell": [0, 2], "active": True}],
            },
        }
    )


@pytest.fixture
def v1_regression_legs(v1_regression_instance: Instance) -> LegTable:
    """Bảng chặng UCS cho instance hồi quy lỗi v1 (ARCHITECTURE §11)."""
    return build_leg_table(v1_regression_instance, "ucs")
