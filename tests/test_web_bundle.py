"""Kiểm thử trình đóng gói ``web/build.py`` và khả năng chạy độc lập giống Pyodide (MS15 §5)."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

from web import build


def test_build_bundle_entries_and_determinism(tmp_path: Path) -> None:
    """Đóng gói vào ``tmp_path`` chứa đủ tệp quy định và hai lần build giống nhau từng byte."""
    dir_a = tmp_path / "run_a"
    dir_b = tmp_path / "run_b"

    manifest_a = build.build_bundle(dir_a)
    exit_code = build.main([str(dir_b)])
    assert exit_code == 0

    zip_a = dir_a / "py.zip"
    zip_b = dir_b / "py.zip"
    assert zip_a.is_file() and zip_b.is_file()

    bytes_a = zip_a.read_bytes()
    bytes_b = zip_b.read_bytes()
    assert bytes_a == bytes_b

    manifest_b = json.loads((dir_b / "manifest.json").read_text(encoding="utf-8"))
    assert manifest_a == manifest_b
    assert manifest_a["pyodide_version"] == "314.0.8"
    assert manifest_a["py_zip_sha256"] == hashlib.sha256(bytes_a).hexdigest()

    with zipfile.ZipFile(zip_a, "r") as zf:
        names = zf.namelist()
        assert names == sorted(names)
        assert names == manifest_a["files"]
        assert "bridge.py" in names
        assert "ui/__init__.py" in names
        assert "ui/validation.py" in names
        assert "ui/timeline.py" in names
        assert "warehouse/search.py" in names
        assert "warehouse/planner.py" in names
        assert "warehouse/demo.py" in names
        assert "data/assignment_instance.json" in names
        assert "data/assignment_energy.json" in names

        # Không chứa __pycache__ hay các module UI phụ thuộc Streamlit/matplotlib
        assert not any("__pycache__" in name for name in names)
        assert "ui/draw.py" not in names
        assert "ui/state.py" not in names
        assert "ui/tab_base.py" not in names

        # Mốc thời gian cố định 1980-01-01 cho mọi mục
        for info in zf.infolist():
            assert info.date_time == (1980, 1, 1, 0, 0, 0)

    # Part F: results/*_summary.csv và results/*.png được sao chép vào <out_dir>/results/
    results_dir = dir_a / "results"
    assert results_dir.is_dir()
    summary_csvs = sorted(p.name for p in results_dir.glob("*_summary.csv"))
    pngs = sorted(p.name for p in results_dir.glob("*.png"))
    assert len(summary_csvs) == 4
    assert len(pngs) == 14
    assert manifest_a["results_files"] == sorted(summary_csvs + pngs)
    assert not list(results_dir.glob("*_raw.csv"))


def test_extracted_bundle_runs_isolated_like_pyodide(tmp_path: Path) -> None:
    """Giải nén ``py.zip`` và chạy ``python -I`` chỉ có thư mục đó trên ``sys.path``."""
    bundle_dir = tmp_path / "bundle"
    extract_dir = tmp_path / "extracted"
    build.build_bundle(bundle_dir)

    with zipfile.ZipFile(bundle_dir / "py.zip", "r") as zf:
        zf.extractall(extract_dir)

    probe_code = (
        "import json, sys; "
        f"sys.path.insert(0, {str(extract_dir)!r}); "
        "import bridge; "
        "cat = json.loads(bridge.demo_catalog()); "
        "assert cat['ok'] is True; "
        "assert len(cat['base']['steps']) == 5; "
        "assert len(cat['energy']['steps']) == 7; "
        "p = json.loads(bridge.plan(json.dumps(cat['energy']['instance']), "
        "'energy', 'astar', 'bt_mrv_fc', 10.0)); "
        "assert p['ok'] is True and p['status'] == 'solved'; "
        "print('OK')"
    )
    proc = subprocess.run(
        [sys.executable, "-I", "-c", probe_code],
        cwd=str(tmp_path),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"stdout={proc.stdout}\nstderr={proc.stderr}"
    assert proc.stdout.strip() == "OK"
