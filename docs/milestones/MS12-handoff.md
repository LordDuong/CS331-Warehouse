# MS12 hand-off — Packaging, final runs, checklist, report skeleton

- Date: 2026-12-15
- Agent / model: Antigravity (Gemini)
- Prompt: `docs/antigravity/prompts/MS12-packaging-delivery.md`

## 1. Summary

Completed MS12 to make the *Smart Warehouse Robot Simulator (Base + pin)* hand-in ready with zero new features and zero modifications to frozen Base or battery algorithm modules. Added container packaging (`Dockerfile` using `python:3.12-slim` + `ghcr.io/astral-sh/uv:0.13`, `docker-compose.yml`, `.dockerignore`), verified `.python-version` (`3.12`) and upgraded `.github/workflows/ci.yml` (`actions/checkout@v7`, `astral-sh/setup-uv@v10.4.2`), regenerated all 6 full experiments (`uv run python -m experiments.run_all`, `454.75 s` total) into `results/` and `results/README.md`, and built `experiments/make_report_tables.py` to generate 6 idempotent Markdown tables in `docs/report/tables/`. Completed the Vietnamese `README.md` (including step-by-step Tab 1 4-step and Tab 2 6-step UI demo walkthroughs), created the requirement-to-evidence `docs/CHECKLIST.md` (22 ✅, 5 ⚠️ team/host-Docker items, 0 ❌), and authored the Vietnamese report outline (`docs/report/README.md`) and code-consistent algorithm pseudocode (`docs/report/pseudocode.md`) without writing analysis prose.

## 2. Files

| File | Created / Modified | Purpose |
|---|---|---|
| `Dockerfile` | Created | Python 3.12-slim + `ghcr.io/astral-sh/uv:0.13` image with cached `uv sync --frozen --no-dev`, exposing 8501 for Streamlit |
| `docker-compose.yml` | Created | Single service `app` building `.` and mapping `8501:8501` |
| `.dockerignore` | Created | Excludes `.git`, `.venv`, `__pycache__`, `**/__pycache__`, `**/*.py[cod]`, `.pytest_cache`, `.ruff_cache`, `results/quick`, `legacy`, `docs`, `.claude`, `.github`, `.DS_Store` |
| `.python-version` | Verified unchanged | Already tracked in Git with exact contents `3.12\n` |
| `.github/workflows/ci.yml` | Modified | Upgraded `actions/checkout` (`@v4` → `@v7`) and `astral-sh/setup-uv` (`@v6` → `@v10.4.2`); steps unchanged |
| `experiments/make_report_tables.py` | Created | CLI module turning all 6 `results/exp*_summary.csv` (plus optional `raw.csv` verification metadata & Exp 3+ demo checkpoints) into Markdown tables in `docs/report/tables/` |
| `results/exp*_{raw,summary}.csv`, `results/exp*_*.png`, `results/README.md` | Regenerated | Full seed-0 outputs for all 6 experiments (`uv run python -m experiments.run_all`, `454.75 s`) |
| `docs/report/tables/exp1_search.md` | Created (generated) | Exp 1 Base search Markdown tables (uniform & weighted) |
| `docs/report/tables/exp2_csp.md` | Created (generated) | Exp 2 Base CSP Markdown tables (`tasks` & `robots` families) |
| `docs/report/tables/exp1p_energy_search.md` | Created (generated) | Exp 1+ `(cell, battery)` search summary & battery-level tables |
| `docs/report/tables/exp2p_energy_csp.md` | Created (generated) | Exp 2+ battery CSP performance & 5-step diagnosis distribution tables |
| `docs/report/tables/exp3p_threshold.md` | Created (generated) | Exp 3+ `α` sweep & demo checkpoint verification tables |
| `docs/report/tables/exp4p_ablation.md` | Created (generated) | Exp 4+ 3-method × 5-variant constraint ablation table |
| `docs/report/README.md` | Created | Vietnamese report outline matching spec §16.3, ownership (§19), and links to all 6 tables & 17 PNG figures (no analysis prose) |
| `docs/report/pseudocode.md` | Created | Code-consistent pseudocode for 5 searches, BT/MRV/FC, `(cell, battery)` search + reverse Dijkstra, `F_a`/`ACTIVITY`/`BATTERY_OK`, and 5-step diagnosis |
| `docs/CHECKLIST.md` | Created | Full requirement → evidence → status mapping for spec §21 (Base + Base + pin) and `ASSIGNMENT.md` acceptance tests & deliverables |
| `README.md` | Modified | Complete Vietnamese README: setup (`uv`/`pip`), UI & 4-step/6-step demo walkthroughs, all 6 experiments + `run_all` + `make_report_tables`, tests, Docker, folder tree, doc links |
| `docs/milestones/MS12-handoff.md` | Created | This hand-off note |

## 3. Public API added or changed

```python
# experiments/make_report_tables.py
DEFAULT_RESULTS_DIR: Path
DEFAULT_OUT_DIR: Path
def format_exp1_table(summary_df: pd.DataFrame, raw_df: pd.DataFrame | None = None) -> str: ...
def format_exp2_table(summary_df: pd.DataFrame, raw_df: pd.DataFrame | None = None) -> str: ...
def format_exp1p_table(summary_df: pd.DataFrame, raw_df: pd.DataFrame | None = None) -> str: ...
def format_exp2p_table(summary_df: pd.DataFrame, raw_df: pd.DataFrame | None = None) -> str: ...
def format_exp3p_table(summary_df: pd.DataFrame, raw_df: pd.DataFrame | None = None) -> str: ...
def format_exp4p_table(summary_df: pd.DataFrame, raw_df: pd.DataFrame | None = None) -> str: ...
def build_all_tables(
    results_path: Path = DEFAULT_RESULTS_DIR,
    out_dir: Path = DEFAULT_OUT_DIR,
) -> list[Path]: ...
def main(argv: Sequence[str] | None = None) -> list[Path]: ...
```

No files under `warehouse/`, `ui/`, `app.py`, `data/`, or `tests/` were modified.

## 4. Acceptance criteria

### Full experiment runtimes (`uv run python -m experiments.run_all`, `--seed 0`)

| Experiment | Runtime | Rows | Key verified checks |
|---|---:|---:|---|
| `exp1_search` | `2.97 s` | `3,150` | `ucs_astar_mismatches = 0`; unreachable detection `100.0%` |
| `exp2_csp` | `50.25 s` | `1,440` | `status_disagreements = 0`; `2` timeouts (`12T low`); `min share_solved = 23.3%` |
| `exp1p_energy_search` | `259.82 s` | `21,600` | `ucs_astar_mismatches = 0`; A* `none → both` reduction `4.59×` |
| `exp2p_energy_csp` | `121.68 s` | `1,080` | `status_disagreements = 0`; `6` timeouts (`8T`); 78 diagnoses recorded |
| `exp3p_threshold` | `3.02 s` | `1,380` | `status_disagreements = 0`; 30 Base-feasible kept (6 skipped); peak `α = 1.75`; all 5 demo checkpoints match |
| `exp4p_ablation` | `16.99 s` | `450` | 30 Base-feasible kept (10 skipped); `refill=on` `+66.7 điểm %` (`0.408×` time ratio) |
| **Total (`run_all`)** | **`454.75 s`** | **`29,100`** | All 12 CSVs, 17 PNGs, and `results/README.md` regenerated cleanly |

### Container result (§4.1)

- `Dockerfile`, `docker-compose.yml`, and `.dockerignore` created and statically verified against §4.1 (`python:3.12-slim`, `ghcr.io/astral-sh/uv:0.13` matching local `uv 0.13.9`, cached `uv sync --frozen --no-dev`, `EXPOSE 8501`, exact Streamlit `CMD`).
- **Docker is not available in this environment** (`which docker` / `docker --version` returned `docker: command not found`); per MS12 §4.1 Docker was **not** installed. Live `docker compose build && docker compose up -d` and `curl -fsS http://localhost:8501/_stcore/health` remain to be run on a Docker-enabled host.

### Checklist summary (`docs/CHECKLIST.md`)

- **Total mapped items:** `27` (6 Base + 11 Base + pin from spec §21, plus 10 acceptance tests & deliverables from `ASSIGNMENT.md`).
- **Status breakdown:** **`22 ✅`**, **`5 ⚠️`**, **`0 ❌`**.
  - The 5 `⚠️` items are strictly non-code / team-owned deliverables or the host-Docker check: report prose (`B6`, `D3`), live Docker host check + 2-minute demo video (`P10`), team member module presentation prep (`P11`), and live class presentation (`D4`).

### Criterion verification table

| Criterion (prompt §4–§5) | Evidence (test node id / command output) | Status |
|---|---|---|
| Container files (`Dockerfile`, `docker-compose.yml`, `.dockerignore`) | Files created matching §4.1; Docker unavailable on host (documented above, not installed) | ✅ (files) / ⚠️ (host build) |
| Complete Vietnamese `README.md` (§4.2) | Covers intro, requirements, `uv`/`pip`, UI, 4-step & 6-step demo walkthroughs, all 6 experiments + `run_all` + `make_report_tables`, tests, Docker, tree, links; all links verified (`broken=0`) | ✅ |
| Full `experiments.run_all` + `experiments/make_report_tables.py` → `docs/report/tables/` | `run_all` completed in `454.75 s`; `make_report_tables` generated 6 Markdown tables with SHA-256 idempotency (`IDEMPOTENT_OK 6`); `tests/test_architecture.py` 6/6 passed | ✅ |
| `docs/CHECKLIST.md` covers all spec §21 & brief items, zero `❌` | 27 items mapped to verified pytest node IDs, commands, and result files (`22 ✅`, `5 ⚠️`, `0 ❌`) | ✅ |
| `docs/report/{README.md,pseudocode.md}` skeleton (no analysis prose) | Spec §16.3 outline with §19 owners + links to all 6 tables & 17 PNGs; pseudocode matches `search.py`, `csp.py`, `energy.py`, `search_energy.py`, `battery.py`, `scheduling_energy.py`, `planner.py` | ✅ |
| `.python-version` (`3.12`) + `.github/workflows/ci.yml` bumped | `.python-version` confirmed `3.12\n`; CI bumped to `actions/checkout@v7` and `astral-sh/setup-uv@v10.4.2`, steps unchanged | ✅ |
| Required checks (§5): ruff format, ruff check, fast pytest, slow pytest, Streamlit headless boot | All green (excerpts in §5 below); 119/119 relative Markdown links verified across 10 docs | ✅ |

## 5. Definition of Done output

```text
$ uv run ruff format --check . && uv run ruff check .
58 files already formatted
All checks passed!

$ uv run pytest
........................................................................ [ 17%]
........................................................................ [ 34%]
........................................................................ [ 52%]
........................................................................ [ 69%]
........................................................................ [ 86%]
......................................................                   [100%]
414 passed, 3 deselected in 53.51s

$ uv run pytest -m slow
...                                                                      [100%]
3 passed, 414 deselected in 2.37s

$ uv run python -m experiments.run_all
[exp1_search] Xong sau 2.97s (3150 dòng).
[exp2_csp] Xong sau 50.25s (1440 dòng).
[exp1p_energy_search] Xong sau 259.82s (21600 dòng).
[exp2p_energy_csp] Xong sau 121.68s (1080 dòng).
[exp3p_threshold] Xong sau 3.02s (1380 dòng).
[exp4p_ablation] Xong sau 16.99s (450 dòng).
[run_all] Hoàn thành sau 454.75s. Đã ghi /home/Chariskq/Projects/AI-warehouse/results/README.md.

$ uv run python -m experiments.make_report_tables
[make_report_tables] Đã ghi /home/Chariskq/Projects/AI-warehouse/docs/report/tables/exp1_search.md
[make_report_tables] Đã ghi /home/Chariskq/Projects/AI-warehouse/docs/report/tables/exp2_csp.md
[make_report_tables] Đã ghi /home/Chariskq/Projects/AI-warehouse/docs/report/tables/exp1p_energy_search.md
[make_report_tables] Đã ghi /home/Chariskq/Projects/AI-warehouse/docs/report/tables/exp2p_energy_csp.md
[make_report_tables] Đã ghi /home/Chariskq/Projects/AI-warehouse/docs/report/tables/exp3p_threshold.md
[make_report_tables] Đã ghi /home/Chariskq/Projects/AI-warehouse/docs/report/tables/exp4p_ablation.md
# Idempotency check (2nd run SHA-256 comparison): IDEMPOTENT_OK 6

$ # Headless Streamlit startup & health check (subprocess in same namespace)
HEALTH: ok

$ # Markdown relative link check (README.md, docs/CHECKLIST.md, docs/report/**)
Checked 119 links across 10 files; broken=0
```

## 6. Deviations from spec / ARCHITECTURE / prompt

- **`.github/workflows/ci.yml` (`astral-sh/setup-uv@v10.4.2`, pre-approved in plan):** Prompt §4.6 asked to move `actions/checkout` and `astral-sh/setup-uv` to their latest major versions. `actions/checkout` uses moving major tag `@v7`, whereas `astral-sh/setup-uv` stopped publishing moving major tags (`@v8`/`@v9`/`@v10`) starting at `v8.0.0` (immutable releases), so `@v10` would fail in CI. Pinned to `@v10.4.2` (latest release in the `v10` major series) with user approval.
- **`.python-version`:** Already present and tracked in Git with `3.12\n` from the initial scaffold commit (`e5a2bfd`), so no file edit was required.
- **Docker live check:** Docker is not installed on this machine (`docker: command not found`), so container build/health verification was skipped per MS12 §4.1 without installing Docker.

## 7. Known issues / limitations

- Live container verification (`docker compose build && docker compose up -d && curl -fsS http://localhost:8501/_stcore/health && docker compose down`) still needs to be executed once on a host with Docker installed.
- Team-owned non-code deliverables remain for the team to complete before submission: writing the narrative analysis prose in the report (`docs/report/README.md`), recording the 2-minute demo video (TV5), and preparing individual 10-minute module walkthroughs (TV1–TV5).

## 8. Questions for the architect

- None.
