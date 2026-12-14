"""Fixture dùng chung cho toàn bộ bộ kiểm thử pytest."""

from __future__ import annotations

from pathlib import Path

import pytest

from warehouse.grid import Grid
from warehouse.instance_io import load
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
