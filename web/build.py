"""Đóng gói tất định mã Python và dữ liệu JSON thành ``py.zip`` cho Pyodide (MS15 §4.2.3).

Chỉ dùng thư viện chuẩn Python và không truy cập mạng (quy tắc R7, R13). Chạy hai lần liên
tiếp luôn tạo ra tệp ``py.zip`` giống hệt nhau từng byte (đã sắp tên mục, cố định mốc thời
gian ``1980-01-01`` và loại trừ ``__pycache__``).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import zipfile
from pathlib import Path
from typing import Any

PYODIDE_VERSION = "314.0.8"
_FIXED_ZIP_TIME: tuple[int, int, int, int, int, int] = (1980, 1, 1, 0, 0, 0)
_UI_PURE_FILES: tuple[str, ...] = ("__init__.py", "validation.py", "timeline.py", "leg_quality.py")


def repo_root() -> Path:
    """Trả về thư mục gốc của kho mã nguồn chứa gói ``warehouse/`` và ``web/``."""
    return Path(__file__).resolve().parent.parent


def collect_bundle_entries(root: Path | None = None) -> list[tuple[str, Path]]:
    """Thu thập danh sách ``(tên_trong_zip, đường_dẫn_nguồn)`` đã sắp thứ tự tất định (§4.2.3)."""
    base = repo_root() if root is None else Path(root).resolve()
    entries: list[tuple[str, Path]] = []

    warehouse_dir = base / "warehouse"
    for py_path in sorted(warehouse_dir.glob("*.py")):
        if py_path.is_file():
            entries.append((f"warehouse/{py_path.name}", py_path))

    ui_dir = base / "ui"
    for ui_name in _UI_PURE_FILES:
        ui_path = ui_dir / ui_name
        if not ui_path.is_file():
            raise FileNotFoundError(f"Missing required pure module in ui/: {ui_path}")
        entries.append((f"ui/{ui_name}", ui_path))

    bridge_path = base / "web" / "bridge.py"
    if not bridge_path.is_file():
        raise FileNotFoundError(f"Missing bridge file web/bridge.py: {bridge_path}")
    entries.append(("bridge.py", bridge_path))

    data_dir = base / "data"
    for json_path in sorted(data_dir.glob("*.json")):
        if json_path.is_file():
            entries.append((f"data/{json_path.name}", json_path))

    entries.sort(key=lambda item: item[0])
    return entries


def collect_result_files(root: Path | None = None) -> list[Path]:
    """Thu thập ``results/*_summary.csv`` và ``results/*.png`` theo thứ tự tên (MS15 §4.2.3)."""
    base = repo_root() if root is None else Path(root).resolve()
    results_dir = base / "results"
    if not results_dir.is_dir():
        return []
    files: list[Path] = []
    files.extend(p for p in results_dir.glob("*_summary.csv") if p.is_file())
    files.extend(p for p in results_dir.glob("*.png") if p.is_file())
    files.sort(key=lambda p: p.name)
    return files


def build_bundle(out_dir: Path | None = None, root: Path | None = None) -> dict[str, Any]:
    """Tạo ``py.zip`` tất định, sao chép ``results/`` và ghi ``manifest.json`` vào ``out_dir``."""
    base = repo_root() if root is None else Path(root).resolve()
    target_dir = (base / "web" / "bundle") if out_dir is None else Path(out_dir).resolve()
    target_dir.mkdir(parents=True, exist_ok=True)

    entries = collect_bundle_entries(base)
    zip_path = target_dir / "py.zip"

    with zipfile.ZipFile(zip_path, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for arcname, src_path in entries:
            info = zipfile.ZipInfo(filename=arcname, date_time=_FIXED_ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o644 << 16
            zf.writestr(info, src_path.read_bytes())

    # Sao chép bảng tổng hợp CSV và biểu đồ PNG của 6 thí nghiệm (Part F, MS15 §4.2.3)
    result_src_files = collect_result_files(base)
    result_names: list[str] = []
    if result_src_files:
        results_out = target_dir / "results"
        results_out.mkdir(parents=True, exist_ok=True)
        for src in result_src_files:
            shutil.copyfile(src, results_out / src.name)
            result_names.append(src.name)

    py_zip_sha256 = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    manifest: dict[str, Any] = {
        "files": [arcname for arcname, _ in entries],
        "py_zip_sha256": py_zip_sha256,
        "pyodide_version": PYODIDE_VERSION,
        "results_files": result_names,
    }
    manifest_path = target_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return manifest


def main(argv: list[str] | None = None) -> int:
    """Điểm vào dòng lệnh: ``uv run python web/build.py [thư_mục_đích]`` (MS15 §4.2.3)."""
    parser = argparse.ArgumentParser(
        description="Bundle the Python core and JSON data into web/bundle/py.zip for Pyodide.",
    )
    parser.add_argument(
        "out_dir",
        nargs="?",
        default=None,
        help="Output folder for py.zip and manifest.json (default: web/bundle).",
    )
    args = parser.parse_args(argv)
    target = Path(args.out_dir) if args.out_dir is not None else None
    manifest = build_bundle(target)
    print(
        f"Packed {len(manifest['files'])} files into py.zip "
        f"(sha256={manifest['py_zip_sha256'][:12]}..., Pyodide {manifest['pyodide_version']})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
