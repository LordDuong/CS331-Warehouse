"""Static tests for the web page files."""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

from warehouse.demo import BASE_STEPS, ENERGY_CHECKPOINTS, ENERGY_STEPS

REPO_ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = REPO_ROOT / "web"
CONTENT_DIR = WEB_DIR / "content"

REQUIRED_GLOSSARY_KEYS = frozenset(
    {
        "moves",
        "cost",
        "expanded",
        "time_ms",
        "frontier",
        "closed",
        "heuristic",
        "optimal",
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
        "diag_step1",
        "diag_step2",
        "diag_step3",
        "diag_step4",
        "diag_step5",
        "no_charge",
        "with_charge",
        "no_path",
        "insufficient_battery",
        "prune_energy_map",
        "prune_dominance",
        "leg_quality",
        "triangle_violation",
        "check_1",
        "check_2",
        "check_3",
        "check_4",
        "check_5",
        "check_6",
    }
)
ALLOWED_PYODIDE_CDN_PREFIX = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/"
ALLOWED_PYODIDE_RELEASE_URL = "https://github.com/pyodide/pyodide/releases/tag/314.0.8"
ALLOWED_SVG_XMLNS = "http://www.w3.org/2000/svg"

_URL_RE = re.compile(r"""https?://[^\s"'`<>)\]]+""")
_REL_IMPORT_RE = re.compile(r"""^\s*import\s+.*?\s+from\s+["'](\.[^"']+)["']""", re.MULTILINE)
_ATTR_REF_RE = re.compile(r"""(?:src|href)=["']([^"']+)["']""")


def _iter_web_source_files() -> list[Path]:
    """List the page's HTML, CSS and JavaScript files."""
    results: list[Path] = []
    for ext in ("*.html", "*.css", "*.js"):
        for path in sorted(WEB_DIR.rglob(ext)):
            rel = path.relative_to(WEB_DIR)
            if rel.parts and rel.parts[0] in {"bundle", "vendor"}:
                continue
            results.append(path)
    return results


def _public_bridge_functions() -> set[str]:
    """Return the public functions of ``web/bridge.py``."""
    bridge_path = WEB_DIR / "bridge.py"
    tree = ast.parse(bridge_path.read_text(encoding="utf-8"), filename=str(bridge_path))
    return {
        node.name
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and not node.name.startswith("_")
    }


def _extract_worker_allow_list(worker_text: str) -> list[str]:
    """Return the function names allowed by ``worker.js``."""
    match = re.search(
        r"const\s+ALLOWED_FUNCTIONS\s*=\s*\[(?P<body>[^\]]*)\]",
        worker_text,
        re.DOTALL,
    )
    assert match is not None
    return re.findall(r"""["']([A-Za-z0-9_]+)["']""", match.group("body"))


def test_web_core_files_and_relative_references_exist() -> None:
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

    html_text = index_path.read_text(encoding="utf-8")
    for ref in _ATTR_REF_RE.findall(html_text):
        if ref.startswith(("http://", "https://", "#", "data:")):
            continue
        assert (WEB_DIR / ref).is_file()

    for js_path in js_files:
        text = js_path.read_text(encoding="utf-8")
        for rel_import in _REL_IMPORT_RE.findall(text):
            resolved = (js_path.parent / rel_import).resolve()
            assert resolved.is_file()


def test_web_references_only_allowed_urls() -> None:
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
            violations.append(f"{rel}: URL not allowed: {cleaned}")

    assert not violations, "\n".join(violations)


def test_worker_allow_list_only_names_bridge_functions() -> None:
    worker_path = WEB_DIR / "js" / "worker.js"
    assert worker_path.is_file()

    allow_list = _extract_worker_allow_list(worker_path.read_text(encoding="utf-8"))
    assert allow_list
    assert len(allow_list) == len(set(allow_list))

    bridge_fns = _public_bridge_functions()
    unknown = sorted(set(allow_list) - bridge_fns)
    assert not unknown
    assert set(allow_list) == bridge_fns


def test_module_worker_loads_pyodide_mjs_without_import_scripts() -> None:
    client_text = (WEB_DIR / "js" / "pyodide_client.js").read_text(encoding="utf-8")
    worker_text = (WEB_DIR / "js" / "worker.js").read_text(encoding="utf-8")

    assert re.search(
        r"""new\s+Worker\(\s*["']js/worker\.js["']\s*,\s*\{\s*type\s*:\s*["']module["']\s*\}\s*\)""",
        client_text,
    )

    assert "importScripts" not in worker_text
    assert "pyodide.js" not in worker_text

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
    assert try_match is not None

    try_body = try_match.group("try_body")
    catch_body = try_match.group("catch_body")
    assert re.search(r"await\s+import\s*\(", try_body)
    assert "localModuleUrl" in try_body or local_mjs in try_body
    assert re.search(r"await\s+import\s*\(", catch_body)
    assert "CDN_MODULE_URL" in catch_body or cdn_mjs in catch_body
    assert re.search(r"pyodideMod\.loadPyodide\s*\(\s*\{\s*indexURL\s*\}\s*\)", init_body)


def test_glossary_has_all_required_keys_and_matches_all_data_explain_attrs() -> None:
    glossary_path = CONTENT_DIR / "glossary.json"
    assert glossary_path.is_file()
    glossary = json.loads(glossary_path.read_text(encoding="utf-8"))
    assert isinstance(glossary, dict)

    missing_required = sorted(REQUIRED_GLOSSARY_KEYS - set(glossary))
    assert not missing_required

    for entry in glossary.values():
        assert isinstance(entry, dict)
        for req_field in ("title", "short", "long"):
            val = entry.get(req_field)
            assert isinstance(val, str) and val.strip()
        if "example" in entry:
            assert isinstance(entry["example"], str) and entry["example"].strip()

    literal_re = re.compile(r"""data-explain=["']([A-Za-z0-9_]+)["']""")
    used_keys: set[str] = set()
    for path in _iter_web_source_files():
        if path.suffix not in {".html", ".js"}:
            continue
        used_keys.update(literal_re.findall(path.read_text(encoding="utf-8")))

    assert used_keys
    unknown = sorted(used_keys - set(glossary))
    assert not unknown


def test_experiments_view_references_existing_result_files() -> None:
    text = (WEB_DIR / "js" / "experiments_view.js").read_text(encoding="utf-8")
    refs = re.findall(r"""bundle/results/([A-Za-z0-9_.-]+)""", text)
    assert len(refs) == 18
    for name in refs:
        assert (REPO_ROOT / "results" / name).is_file(), f"name={name}"


def test_search_replay_handles_skip_and_coarse_browser_timer() -> None:
    replay_text = (WEB_DIR / "js" / "search_replay.js").read_text(encoding="utf-8")
    results_text = (WEB_DIR / "js" / "results.js").read_text(encoding="utf-8")

    assert re.search(r"""kind\s*===\s*["']skip["']""", replay_text)
    assert re.search(r"pushes\s*-\s*expands\s*-\s*skips", replay_text)
    assert "< 0.1 ms" in replay_text
    assert "< 0.1 ms" in results_text


def test_algo_matrix_json_schema() -> None:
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


def test_web_has_four_tabs_with_standard_and_extended_names() -> None:
    html_text = (WEB_DIR / "index.html").read_text(encoding="utf-8")
    assert '<html lang="en">' in html_text
    assert re.findall(r'data-tab="(\w+)"', html_text) == ["base", "energy", "search", "experiments"]
    labels = re.findall(r'data-tab="\w+">\s*(.*?)\s*</button>', html_text)
    assert labels == ["1. Standard", "2. Extended", "3. Step-by-Step Search", "4. Experiments"]
    for path in _iter_web_source_files():
        text = path.read_text(encoding="utf-8")
        assert "qa_view" not in text and "tour.json" not in text

    for step in (*BASE_STEPS, *ENERGY_STEPS, *ENERGY_CHECKPOINTS):
        assert not re.search(r"\bBase\b", f"{step.title} {step.note}")


def test_search_replay_speeds_and_default() -> None:
    text = (WEB_DIR / "js" / "search_replay.js").read_text(encoding="utf-8")
    speeds = [float(v) for v in re.findall(r'<option value="([\d.]+)"[^>]*>[\d.]+ steps?/s', text)]
    assert speeds == [0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0]
    assert '<option value="1" selected>' in text
    assert "this.speed = 1;" in text


def test_experiments_view_has_one_tab_per_experiment() -> None:
    text = (WEB_DIR / "js" / "experiments_view.js").read_text(encoding="utf-8")
    assert 'role="tab"' in text and "showExperiment(" in text
    assert 'href="#exp-card-' not in text
