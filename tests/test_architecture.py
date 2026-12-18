"""Kiểm thử rào chắn kiến trúc bằng AST (không import các module được quét)."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
WAREHOUSE_DIR = REPO_ROOT / "warehouse"
EXCLUDED_DIRS = frozenset(
    {".venv", "legacy", ".git", "__pycache__", ".pytest_cache", ".ruff_cache"}
)

FORBIDDEN_TOP_LEVEL = frozenset(
    {
        "networkx",
        "constraint",
        "ortools",
        "simpleai",
        "igraph",
        "pyswip",
        "legacy",
    }
)

WAREHOUSE_FORBIDDEN_LAYERS = frozenset(
    {
        "streamlit",
        "pandas",
        "matplotlib",
        "numpy",
        "ui",
        "experiments",
        "web",
    }
)

WEB_ALLOWED_UI_MODULES = frozenset({"validation", "timeline", "leg_quality"})


def _iter_python_files(root: Path) -> list[Path]:
    """Liệt kê mọi file .py dưới root, bỏ qua các thư mục bị loại trừ."""
    files: list[Path] = []
    for path in sorted(root.rglob("*.py")):
        rel_parts = path.relative_to(REPO_ROOT).parts
        if any(part in EXCLUDED_DIRS for part in rel_parts):
            continue
        if len(rel_parts) >= 2 and rel_parts[0] == "web" and rel_parts[1] in {"bundle", "vendor"}:
            continue
        files.append(path)
    return files


def _extract_imports(path: Path) -> list[tuple[int, str | None, list[str]]]:
    """Trích xuất mọi lệnh import từ AST: (level, module, danh sách tên alias)."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    imports: list[tuple[int, str | None, list[str]]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append((0, alias.name, []))
        elif isinstance(node, ast.ImportFrom):
            names = [alias.name for alias in node.names]
            imports.append((node.level, node.module, names))
    return imports


def test_warehouse_only_imports_stdlib_or_warehouse() -> None:
    """Mọi file dưới warehouse/ chỉ được import thư viện chuẩn Python hoặc warehouse."""
    py_files = _iter_python_files(WAREHOUSE_DIR)
    assert py_files, "Không tìm thấy file Python nào dưới warehouse/."

    violations: list[str] = []
    allowed_top = sys.stdlib_module_names | {"warehouse"}

    for path in py_files:
        rel = path.relative_to(REPO_ROOT)
        for level, module, _names in _extract_imports(path):
            if level > 0:
                continue  # import tương đối nội bộ gói warehouse được phép
            if module is None:
                continue
            top = module.split(".")[0]
            if top not in allowed_top:
                violations.append(f"{rel}: import '{module}' không thuộc stdlib hoặc warehouse")

    assert not violations, "\n".join(violations)


def test_no_forbidden_libraries_anywhere() -> None:
    """Không file .py nào trong repo (trừ .venv/, legacy/) được import thư viện cấm."""
    py_files = _iter_python_files(REPO_ROOT)
    assert py_files

    violations: list[str] = []

    for path in py_files:
        rel = path.relative_to(REPO_ROOT)
        for level, module, names in _extract_imports(path):
            if level > 0 or module is None:
                continue
            top = module.split(".")[0]
            if top in FORBIDDEN_TOP_LEVEL or top.startswith("aima"):
                violations.append(f"{rel}: cấm import '{module}'")
            # Kiểm tra scipy.sparse.csgraph ở mọi dạng import
            if module == "scipy.sparse.csgraph" or module.startswith("scipy.sparse.csgraph."):
                violations.append(f"{rel}: cấm import '{module}'")
            if module == "scipy.sparse" and "csgraph" in names:
                violations.append(f"{rel}: cấm import 'scipy.sparse.csgraph'")
            if module == "scipy" and "sparse.csgraph" in names:
                violations.append(f"{rel}: cấm import 'scipy.sparse.csgraph'")

    assert not violations, "\n".join(violations)


def test_planner_does_not_import_search_energy() -> None:
    """warehouse/planner.py (nếu tồn tại) không được import search_energy (đặc tả §9)."""
    planner_path = WAREHOUSE_DIR / "planner.py"
    if not planner_path.exists():
        return

    violations: list[str] = []
    for level, module, names in _extract_imports(planner_path):
        if module is not None:
            parts = module.split(".")
            if "search_energy" in parts:
                violations.append(f"warehouse/planner.py: cấm import '{module}'")
        if "search_energy" in names and (level > 0 or module in {"warehouse", None}):
            violations.append("warehouse/planner.py: cấm import 'search_energy'")

    assert not violations, "\n".join(violations)


def test_warehouse_does_not_import_upper_layers() -> None:
    """warehouse/** không được import streamlit, pandas, matplotlib, numpy, ui, experiments, web."""
    py_files = _iter_python_files(WAREHOUSE_DIR)
    violations: list[str] = []

    for path in py_files:
        rel = path.relative_to(REPO_ROOT)
        for level, module, _names in _extract_imports(path):
            if level > 0 or module is None:
                continue
            top = module.split(".")[0]
            if top in WAREHOUSE_FORBIDDEN_LAYERS:
                violations.append(f"{rel}: tầng warehouse không được import '{module}'")

    assert not violations, "\n".join(violations)


def test_web_bridge_and_build_only_import_allowed_modules() -> None:
    """web/bridge.py và web/build.py chỉ import stdlib, warehouse và 3 module ui thuần."""
    stdlib = sys.stdlib_module_names
    targets = (
        REPO_ROOT / "web" / "bridge.py",
        REPO_ROOT / "web" / "build.py",
    )
    violations: list[str] = []

    for path in targets:
        assert path.exists(), f"Không tìm thấy tệp {path.relative_to(REPO_ROOT)}."
        rel = path.relative_to(REPO_ROOT)
        for level, module, names in _extract_imports(path):
            if level > 0:
                violations.append(f"{rel}: cấm import tương đối (level={level}, module={module!r})")
                continue
            if module is None:
                continue
            parts = module.split(".")
            top = parts[0]
            if top in stdlib or top == "warehouse":
                continue
            if top == "ui":
                if len(parts) >= 2 and parts[1] in WEB_ALLOWED_UI_MODULES:
                    continue
                if len(parts) == 1 and names and all(n in WEB_ALLOWED_UI_MODULES for n in names):
                    continue
            violations.append(
                f"{rel}: cấm import '{module}' (chỉ cho phép stdlib, warehouse, "
                "ui.validation, ui.timeline)"
            )

    assert not violations, "\n".join(violations)


def test_brute_force_oracle_is_independent() -> None:
    """tests/brute_force.py cấm import battery, scheduling_energy hoặc planner (MS08 §4.3)."""
    bf_path = REPO_ROOT / "tests" / "brute_force.py"
    assert bf_path.exists(), "Không tìm thấy file tests/brute_force.py."

    forbidden = frozenset({"battery", "scheduling_energy", "planner"})
    violations: list[str] = []

    for level, module, names in _extract_imports(bf_path):
        if module is not None:
            parts = module.split(".")
            for mod in forbidden:
                if mod in parts:
                    violations.append(f"tests/brute_force.py: cấm import '{module}'")
        for mod in forbidden:
            if mod in names and (level > 0 or module in {"warehouse", None}):
                violations.append(f"tests/brute_force.py: cấm import '{mod}'")

    assert not violations, "\n".join(violations)


def test_schedule_validator_is_independent() -> None:
    """tests/schedule_validator.py cấm import battery, scheduling_energy, planner (MS09 §4.5)."""
    validator_path = REPO_ROOT / "tests" / "schedule_validator.py"
    assert validator_path.exists(), "Không tìm thấy file tests/schedule_validator.py."

    allowed_warehouse_mods = frozenset({"models", "grid", "instance_io"})
    forbidden = frozenset({"battery", "scheduling_energy", "planner"})
    violations: list[str] = []

    for level, module, names in _extract_imports(validator_path):
        if module is not None:
            parts = module.split(".")
            for mod in forbidden:
                if mod in parts:
                    violations.append(f"tests/schedule_validator.py: cấm import '{module}'")
            if parts[0] == "warehouse":
                if len(parts) > 1 and parts[1] not in allowed_warehouse_mods:
                    violations.append(
                        f"tests/schedule_validator.py: chỉ được import "
                        f"{sorted(allowed_warehouse_mods)} từ warehouse, nhận '{module}'"
                    )
                elif len(parts) == 1:
                    for name in names:
                        if name not in allowed_warehouse_mods:
                            violations.append(
                                f"tests/schedule_validator.py: cấm import 'warehouse.{name}'"
                            )
        for mod in forbidden:
            if mod in names and (level > 0 or module in {"warehouse", None}):
                violations.append(f"tests/schedule_validator.py: cấm import '{mod}'")

    assert not violations, "\n".join(violations)
