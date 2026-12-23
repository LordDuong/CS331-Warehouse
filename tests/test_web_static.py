"""Kiểm thử tĩnh cho trang web ``web/``: tệp, URL cho phép và allow-list của worker (MS15 §5)."""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

from ui.draw import ROUTE_COLORS
from warehouse.demo import BASE_STEPS, ENERGY_CHECKPOINTS, ENERGY_STEPS

REPO_ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = REPO_ROOT / "web"
CONTENT_DIR = WEB_DIR / "content"

REQUIRED_GLOSSARY_KEYS = frozenset(
    {
        # search
        "moves",
        "cost",
        "expanded",
        "time_ms",
        "frontier",
        "closed",
        "heuristic",
        "optimal",
        # Base scheduling
        "round_trip",
        "slot",
        "window",
        "eligible",
        "available",
        "precedence",
        "calls",
        "backtracks",
        "status_solved",
        "status_infeasible",
        "status_timeout",
        "method_bt",
        "method_mrv",
        "method_fc",
        # battery
        "battery",
        "b_max",
        "b0",
        "rho",
        "mu",
        "refill",
        "station",
        "mode_direct",
        "mode_pre",
        "mode_post",
        "activity_charge",
        "energy_map",
        # diagnosis steps
        "diag_step1",
        "diag_step2",
        "diag_step3",
        "diag_step4",
        "diag_step5",
        # energy-search outcomes
        "no_charge",
        "with_charge",
        "no_path",
        "insufficient_battery",
        # pruning
        "prune_energy_map",
        "prune_dominance",
        # leg quality (MS16)
        "leg_quality",
        "triangle_violation",
        # validation checks
        "check_1",
        "check_2",
        "check_3",
        "check_4",
        "check_5",
        "check_6",
    }
)
# Chữ cái chỉ có trong tiếng Việt (có dấu); ký hiệu toán như τ, ρ, μ, b̄ không bị bắt nhầm.
_VIETNAMESE_RE = re.compile(
    r"[À-ÃÈ-ÊÌÍÒ-ÕÙÚÝà-ãè-êìíò-õùúýĂăĐđĨĩŨũƠơƯưẠ-ỹ]|\b(?:theo|trong|khi|kho|pin)\b"
)
_JS_COMMENT_RE = re.compile(r"/\*.*?\*/|(?<![:\"'])//[^\n]*", re.DOTALL)
_HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)

ALLOWED_PYODIDE_CDN_PREFIX = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/"
ALLOWED_PYODIDE_RELEASE_URL = "https://github.com/pyodide/pyodide/releases/tag/314.0.8"
ALLOWED_SVG_XMLNS = "http://www.w3.org/2000/svg"

_URL_RE = re.compile(r"""https?://[^\s"'`<>)\]]+""")
_REL_IMPORT_RE = re.compile(r"""^\s*import\s+.*?\s+from\s+["'](\.[^"']+)["']""", re.MULTILINE)
_ATTR_REF_RE = re.compile(r"""(?:src|href)=["']([^"']+)["']""")


def _iter_web_source_files() -> list[Path]:
    """Liệt kê mọi tệp HTML, CSS, JS viết tay dưới ``web/`` (bỏ qua ``bundle/`` và ``vendor/``)."""
    results: list[Path] = []
    for ext in ("*.html", "*.css", "*.js"):
        for path in sorted(WEB_DIR.rglob(ext)):
            rel = path.relative_to(WEB_DIR)
            if rel.parts and rel.parts[0] in {"bundle", "vendor"}:
                continue
            results.append(path)
    return results


def _public_bridge_functions() -> set[str]:
    """Đọc AST của ``web/bridge.py`` để lấy tập hàm công khai top-level."""
    bridge_path = WEB_DIR / "bridge.py"
    tree = ast.parse(bridge_path.read_text(encoding="utf-8"), filename=str(bridge_path))
    return {
        node.name
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and not node.name.startswith("_")
    }


def _extract_worker_allow_list(worker_text: str) -> list[str]:
    """Trích danh sách tên hàm trong ``const ALLOWED_FUNCTIONS = [...]`` của ``worker.js``."""
    match = re.search(
        r"const\s+ALLOWED_FUNCTIONS\s*=\s*\[(?P<body>[^\]]*)\]",
        worker_text,
        re.DOTALL,
    )
    assert match is not None, "Không tìm thấy khai báo ALLOWED_FUNCTIONS trong web/js/worker.js."
    return re.findall(r"""["']([A-Za-z0-9_]+)["']""", match.group("body"))


def test_web_core_files_and_relative_references_exist() -> None:
    """``web/index.html``, CSS và mọi mô-đun ``web/js/*.js`` tồn tại và tham chiếu nội bộ hợp lệ."""
    index_path = WEB_DIR / "index.html"
    assert index_path.is_file()

    js_files = sorted((WEB_DIR / "js").glob("*.js"))
    expected_js = {
        "anim.js",
        "app.js",
        "charts.js",
        "editor.js",
        "experiments_view.js",
        "explain.js",
        "pyodide_client.js",
        "results.js",
        "search_replay.js",
        "worker.js",
    }
    assert expected_js.issubset({p.name for p in js_files})

    # Kiểm tra các đường dẫn src/href tương đối trong index.html
    html_text = index_path.read_text(encoding="utf-8")
    for ref in _ATTR_REF_RE.findall(html_text):
        if ref.startswith(("http://", "https://", "#", "data:")):
            continue
        assert (WEB_DIR / ref).is_file(), f"index.html tham chiếu tệp không tồn tại: {ref}"

    # Kiểm tra mọi lệnh import tương đối giữa các ES module trong web/js/
    for js_path in js_files:
        text = js_path.read_text(encoding="utf-8")
        for rel_import in _REL_IMPORT_RE.findall(text):
            resolved = (js_path.parent / rel_import).resolve()
            assert resolved.is_file(), (
                f"{js_path.relative_to(REPO_ROOT)} import tệp không tồn tại: {rel_import}"
            )


def test_web_references_only_allowed_urls() -> None:
    """Trang web không tham chiếu CDN, font, framework hay URL ngoài danh sách cho phép (§5)."""
    files = _iter_web_source_files()
    assert files

    violations: list[str] = []
    for path in files:
        rel = path.relative_to(REPO_ROOT)
        text = path.read_text(encoding="utf-8")
        for url in _URL_RE.findall(text):
            cleaned = url.rstrip(".,;:")
            if cleaned.startswith(ALLOWED_PYODIDE_CDN_PREFIX):
                continue
            if cleaned == ALLOWED_PYODIDE_RELEASE_URL:
                continue
            if cleaned == ALLOWED_SVG_XMLNS:
                continue
            violations.append(f"{rel}: URL ngoài danh sách cho phép: {cleaned}")

    assert not violations, "\n".join(violations)


def test_worker_allow_list_only_names_bridge_functions() -> None:
    """Allow-list trong ``web/js/worker.js`` chỉ liệt kê các hàm công khai của ``bridge.py``."""
    worker_path = WEB_DIR / "js" / "worker.js"
    assert worker_path.is_file()

    allow_list = _extract_worker_allow_list(worker_path.read_text(encoding="utf-8"))
    assert allow_list, "ALLOWED_FUNCTIONS trong worker.js không được rỗng."
    assert len(allow_list) == len(set(allow_list)), "ALLOWED_FUNCTIONS chứa tên hàm trùng lặp."

    bridge_fns = _public_bridge_functions()
    unknown = sorted(set(allow_list) - bridge_fns)
    assert not unknown, f"Allow-list chứa hàm không có trong web/bridge.py: {unknown}"
    # Mọi hàm công khai của bridge đều có mặt trong allow-list
    assert set(allow_list) == bridge_fns


def test_css_palette_matches_draw_route_colors() -> None:
    """Bảng màu ``--route-0..7`` trong ``web/css/style.css`` khớp đúng ``ui/draw.ROUTE_COLORS``."""
    css_text = (WEB_DIR / "css" / "style.css").read_text(encoding="utf-8")
    for idx, hex_color in enumerate(ROUTE_COLORS):
        pattern = rf"--route-{idx}\s*:\s*{re.escape(hex_color)}\b"
        assert re.search(pattern, css_text, re.IGNORECASE), (
            f"Thiếu hoặc lệch màu --route-{idx} ({hex_color}) trong web/css/style.css."
        )


def test_module_worker_loads_pyodide_mjs_without_import_scripts() -> None:
    """Kiểm thử hồi quy MS15-fix-1: dùng module worker và nạp ``pyodide.mjs`` bằng ``import()``."""
    client_text = (WEB_DIR / "js" / "pyodide_client.js").read_text(encoding="utf-8")
    worker_text = (WEB_DIR / "js" / "worker.js").read_text(encoding="utf-8")

    # 1. pyodide_client.js khởi tạo module Web Worker
    assert re.search(
        r"""new\s+Worker\(\s*["']js/worker\.js["']\s*,\s*\{\s*type\s*:\s*["']module["']\s*\}\s*\)""",
        client_text,
    ), "pyodide_client.js phải tạo Worker với { type: 'module' } (MS15 §4.3)."

    # 2. worker.js tuyệt đối không dùng importScripts hoặc pyodide.js (classic worker)
    assert "importScripts" not in worker_text, (
        "worker.js không được chứa importScripts (Pyodide 314 từ chối classic worker)."
    )
    assert "pyodide.js" not in worker_text, (
        "worker.js phải nạp pyodide.mjs, không tham chiếu pyodide.js."
    )

    # 3. Nạp bản offline ../vendor/pyodide/pyodide.mjs trước, rồi fallback đúng CDN pyodide.mjs
    cdn_mjs = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs"
    local_mjs = "../vendor/pyodide/pyodide.mjs"
    assert local_mjs in worker_text
    assert cdn_mjs in worker_text

    init_idx = worker_text.index("async function initPyodide")
    init_body = worker_text[init_idx:]
    try_match = re.search(
        r"try\s*\{(?P<try_body>[^}]*)\}\s*catch\s*\([^)]*\)\s*\{(?P<catch_body>[^}]*)\}",
        init_body,
        re.DOTALL,
    )
    assert try_match is not None, "initPyodide phải có khối try/catch thử bản offline rồi CDN."

    try_body = try_match.group("try_body")
    catch_body = try_match.group("catch_body")
    assert re.search(r"await\s+import\s*\(", try_body), (
        "Khối try phải dùng await import(...) cho bản offline."
    )
    assert "localModuleUrl" in try_body or local_mjs in try_body
    assert re.search(r"await\s+import\s*\(", catch_body), (
        "Khối catch phải dùng await import(...) cho bản CDN."
    )
    assert "CDN_MODULE_URL" in catch_body or cdn_mjs in catch_body
    assert re.search(r"pyodideMod\.loadPyodide\s*\(\s*\{\s*indexURL\s*\}\s*\)", init_body), (
        "initPyodide phải gọi loadPyodide({ indexURL }) trên module đã import."
    )


def test_glossary_has_all_required_keys_and_matches_all_data_explain_attrs() -> None:
    """``glossary.json`` có đủ 53 khóa (MS15 + MS16) và mọi ``data-explain`` đều tồn tại."""
    glossary_path = CONTENT_DIR / "glossary.json"
    assert glossary_path.is_file()
    glossary = json.loads(glossary_path.read_text(encoding="utf-8"))
    assert isinstance(glossary, dict)

    missing_required = sorted(REQUIRED_GLOSSARY_KEYS - set(glossary))
    assert not missing_required, f"glossary.json thiếu khóa bắt buộc §4.5: {missing_required}"

    for key, entry in glossary.items():
        assert isinstance(entry, dict), f"Mục glossary '{key}' phải là dict."
        for req_field in ("title", "short", "long"):
            val = entry.get(req_field)
            assert isinstance(val, str) and val.strip(), f"Mục '{key}' thiếu '{req_field}'."
        if "example" in entry:
            assert isinstance(entry["example"], str) and entry["example"].strip()

    # Quét mọi data-explain="<literal>" trong web/**/*.html và web/**/*.js
    literal_re = re.compile(r"""data-explain=["']([A-Za-z0-9_]+)["']""")
    used_keys: set[str] = set()
    for path in _iter_web_source_files():
        if path.suffix not in {".html", ".js"}:
            continue
        used_keys.update(literal_re.findall(path.read_text(encoding="utf-8")))

    assert used_keys, "Không tìm thấy thuộc tính data-explain nào trong web/."
    unknown = sorted(used_keys - set(glossary))
    assert not unknown, f"Khóa data-explain không tồn tại trong glossary.json: {unknown}"


def test_experiments_view_references_existing_result_files() -> None:
    """Mọi đường dẫn ``bundle/results/...`` trong ``experiments_view.js`` đều tồn tại ở results/."""
    text = (WEB_DIR / "js" / "experiments_view.js").read_text(encoding="utf-8")
    refs = re.findall(r"""bundle/results/([A-Za-z0-9_.-]+)""", text)
    assert len(refs) == 18  # 4 summary CSV + 14 PNG
    for name in refs:
        assert (REPO_ROOT / "results" / name).is_file(), (
            f"experiments_view.js tham chiếu tệp không tồn tại trong results/: {name}"
        )


def test_search_replay_handles_skip_and_coarse_browser_timer() -> None:
    """Kiểm thử hồi quy MS15-fix-2: xử lý ``skip`` trong frontier và định dạng ``< 0.1 ms``."""
    replay_text = (WEB_DIR / "js" / "search_replay.js").read_text(encoding="utf-8")
    results_text = (WEB_DIR / "js" / "results.js").read_text(encoding="utf-8")

    assert re.search(r"""kind\s*===\s*["']skip["']""", replay_text), (
        "search_replay.js phải xử lý sự kiện 'skip' trong buildFrameState."
    )
    assert re.search(r"pushes\s*-\s*expands\s*-\s*skips", replay_text), (
        "search_replay.js phải tính kích thước frontier bằng pushes - expands - skips."
    )
    assert "< 0.1 ms" in replay_text, "search_replay.js phải hiển thị '< 0.1 ms' khi < 0.1 ms."
    assert "< 0.1 ms" in results_text, "results.js phải hiển thị '< 0.1 ms' khi < 0.1 ms."


def test_algo_matrix_json_schema() -> None:
    """``algo_matrix.json`` hợp lệ: có đủ 5 dòng search, ≥ 3 dòng CSP và đủ mọi cột (MS16)."""
    matrix_path = CONTENT_DIR / "algo_matrix.json"
    assert matrix_path.is_file()
    data = json.loads(matrix_path.read_text(encoding="utf-8"))
    columns = data.get("columns")
    rows = data.get("rows")
    assert isinstance(columns, list) and len(columns) == 6
    assert isinstance(rows, list)

    search_rows = [r for r in rows if r.get("kind") == "search"]
    csp_rows = [r for r in rows if r.get("kind") == "csp"]
    assert [r["key"] for r in search_rows] == ["bfs", "dfs", "ucs", "greedy", "astar"]
    assert len(csp_rows) >= 3

    for row in rows:
        assert isinstance(row.get("key"), str) and row["key"].strip()
        assert isinstance(row.get("label"), str) and row["label"].strip()
        assert isinstance(row.get("note"), str) and row["note"].strip()
        cells = row.get("cells")
        assert isinstance(cells, dict)
        for col in columns:
            assert col in cells and isinstance(cells[col], str) and cells[col].strip()


def _vietnamese_lines(text: str) -> list[str]:
    """Liệt kê các dòng còn chữ tiếng Việt trong ``text``."""
    return [line.strip() for line in text.splitlines() if _VIETNAMESE_RE.search(line)]


def _python_message_strings(path: Path) -> list[str]:
    """Trích mọi hằng chuỗi không phải docstring của một tệp Python (gồm phần chữ của f-string)."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    docstrings = {
        id(node.body[0].value)
        for node in ast.walk(tree)
        if isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef)
        and node.body
        and isinstance(node.body[0], ast.Expr)
    }
    return [
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and id(node) not in docstrings
    ]


def test_web_user_visible_text_is_english() -> None:
    """Toàn bộ chữ hiển thị trên web là tiếng Anh: HTML, JS, nội dung JSON và thông báo Python."""
    leftovers: dict[str, list[str]] = {}
    for path in _iter_web_source_files():
        if path.suffix == ".css":
            continue
        pattern = _JS_COMMENT_RE if path.suffix == ".js" else _HTML_COMMENT_RE
        leftovers[path.name] = _vietnamese_lines(pattern.sub("", path.read_text(encoding="utf-8")))
    for path in sorted(CONTENT_DIR.glob("*.json")):
        leftovers[path.name] = _vietnamese_lines(path.read_text(encoding="utf-8"))
    python_sources = [
        *sorted((REPO_ROOT / "warehouse").glob("*.py")),
        WEB_DIR / "bridge.py",
        *(REPO_ROOT / "ui" / name for name in ("validation.py", "timeline.py", "leg_quality.py")),
    ]
    for path in python_sources:
        leftovers[path.name] = [
            text for text in _python_message_strings(path) if _VIETNAMESE_RE.search(text)
        ]
    assert {name: lines for name, lines in leftovers.items() if lines} == {}


def test_web_has_four_tabs_with_standard_and_extended_names() -> None:
    """Web có đúng 4 tab Standard, Extended, Step-by-Step Search, Experiments; không còn tên cũ."""
    html_text = (WEB_DIR / "index.html").read_text(encoding="utf-8")
    assert '<html lang="en">' in html_text
    assert re.findall(r'data-tab="(\w+)"', html_text) == ["base", "energy", "search", "experiments"]
    labels = re.findall(r'data-tab="\w+">\s*(.*?)\s*</button>', html_text)
    assert labels == ["1. Standard", "2. Extended", "3. Step-by-Step Search", "4. Experiments"]
    for path in _iter_web_source_files():
        text = path.read_text(encoding="utf-8")
        assert "Thuyết minh" not in text and "qa_view" not in text and "tour.json" not in text

    for step in (*BASE_STEPS, *ENERGY_STEPS, *ENERGY_CHECKPOINTS):
        assert not re.search(r"\bBase\b", f"{step.title} {step.note}")


def test_search_replay_speeds_and_default() -> None:
    """Tab tìm đường từng bước có đúng 7 mức tốc độ, mặc định 1 bước/giây."""
    text = (WEB_DIR / "js" / "search_replay.js").read_text(encoding="utf-8")
    speeds = [float(v) for v in re.findall(r'<option value="([\d.]+)"[^>]*>[\d.]+ steps?/s', text)]
    assert speeds == [0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0]
    assert '<option value="1" selected>' in text
    assert "this.speed = 1;" in text


def test_experiments_view_has_one_tab_per_experiment() -> None:
    """Mỗi thí nghiệm là một tab con; không còn liên kết neo cuộn trang."""
    text = (WEB_DIR / "js" / "experiments_view.js").read_text(encoding="utf-8")
    assert 'role="tab"' in text and "showExperiment(" in text
    assert 'href="#exp-card-' not in text


def test_charts_beside_map_and_editor_popup_in_both_tabs() -> None:
    """Tab 1 và 2: biểu đồ cạnh bản đồ, các bảng sửa nằm trong popup mở bằng nút."""
    editor = (WEB_DIR / "js" / "editor.js").read_text(encoding="utf-8")
    results = (WEB_DIR / "js" / "results.js").read_text(encoding="utf-8")
    start = editor.index("const rightColumnHtml")
    right_column = editor[start : editor.index("this.container.innerHTML", start)]
    for suffix in ("gantt-chart", "btn-open-editor", "editor-modal", "btn-close-editor"):
        assert f'this._id("{suffix}")' in right_column
    assert 'role="dialog"' in right_column
    assert 'id="energy-battery-chart"' in right_column
    assert 'renderGanttChart(this._el("gantt-chart")' in editor
    assert 'renderBatteryChart(this._el("battery-chart")' in editor
    # Khu vực kết quả không vẽ lại hai biểu đồ, tránh trùng id.
    assert "renderGanttChart" not in results and "renderBatteryChart" not in results


def test_standard_plan_summary_sits_under_gantt() -> None:
    """Tab 1: tóm tắt kết quả nằm dưới Gantt và được truyền vào ``renderResultsSection``."""
    editor = (WEB_DIR / "js" / "editor.js").read_text(encoding="utf-8")
    results = (WEB_DIR / "js" / "results.js").read_text(encoding="utf-8")
    gantt = editor.index('this._id("gantt-chart")')
    assert (
        gantt < editor.index('this._id("plan-summary")') < editor.index("this.container.innerHTML")
    )
    assert "summaryEl = null" in results
    for block in ("headerRow", "diagBox", "statsStrip", "expBox", "checksWrap"):
        assert f"summary.appendChild({block});" in results
