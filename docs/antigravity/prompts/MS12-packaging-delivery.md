# MS12 — Packaging, final runs, checklist, report skeleton

> New Antigravity conversation (Planning mode): `Execute @docs/antigravity/prompts/MS12-packaging-delivery.md`

## 0. Read first

- `AGENTS.md`.
- `docs/ARCHITECTURE.md` §7, §10.
- `docs/spec/SPEC-base-pin.md` §16 (deliverables, report outline §16.3, attachments §16.4), §21
  (grading and both checklists).
- `docs/spec/ASSIGNMENT.md` — "Deliverables and assessment".
- `README.md`, `results/README.md`, all `docs/milestones/MS*-handoff.md`.

## 1. Preconditions

MS11 approved (tag `ms11`); `uv run pytest` and `uv run pytest -m slow` are green.

## 2. Goal

Make the project hand-in ready: container, complete README, final experiment results, a checklist that
maps every requirement to evidence, and a report skeleton the team can fill in.

## 3. Files you may create/modify

`Dockerfile`, `docker-compose.yml`, `.dockerignore`, `README.md`, `docs/CHECKLIST.md`,
`docs/report/**`, `experiments/make_report_tables.py`, `results/**` (regenerated),
`.python-version`, `.github/workflows/ci.yml`, `docs/milestones/MS12-handoff.md`. Bug fixes elsewhere
only with a regression test, listed in the hand-off.

## 4. Specification

### 4.1 Container

- `Dockerfile`: `python:3.12-slim`; copy `uv` from `ghcr.io/astral-sh/uv` (pinned minor tag); copy
  `pyproject.toml` + `uv.lock` first and run `uv sync --frozen --no-dev` (layer cache), then copy the
  source; `EXPOSE 8501`; `CMD ["uv", "run", "--no-dev", "streamlit", "run", "app.py",
  "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]`.
- `docker-compose.yml`: one service `app` (build `.`, ports `8501:8501`).
- `.dockerignore`: `.git`, `.venv`, `__pycache__`, `.pytest_cache`, `.ruff_cache`, `results/quick`,
  `legacy`, `docs`, `.claude`.
- If Docker is available: `docker compose build` and `docker compose up -d`, then
  `curl -fsS http://localhost:8501/_stcore/health` returns `ok`; `docker compose down`. If Docker is not
  available, say so in the hand-off (do not install it).

### 4.2 `README.md` (Vietnamese, complete)

Introduction (Base and Base + pin in a few lines); requirements; setup (uv / pip); run the UI; walk-
through of the 4-step and 6-step demos (which buttons, what to expect); run experiments (each module,
`run_all`, quick vs full, where results go); run tests (fast, slow); Docker; folder structure; links to
`docs/spec/`, `docs/ARCHITECTURE.md`, `docs/CHECKLIST.md`, `docs/report/`, `docs/CODEBASE.md`.

### 4.3 Final results

`uv run python -m experiments.run_all` (full); commit-ready outputs in `results/` and
`results/README.md`. `experiments/make_report_tables.py` turns the summary CSVs into Markdown tables in
`docs/report/tables/` (one file per experiment, same layout as the brief's result tables).

### 4.4 `docs/CHECKLIST.md`

Table for **every** item of spec §21 "Checklist Base" and "Checklist Base + pin", plus the brief's
acceptance tests and deliverables: requirement → evidence (test node ids, commands, result files) →
status (✅ / ❌ / ⚠️ with a note). Run the evidence commands to fill the status column.

### 4.5 `docs/report/` skeleton (Vietnamese headings, content left to the team)

`README.md` with the outline of spec §16.3 (Introduction, Problem formulation, Method, Experiments,
Results, Discussion, Conclusion and limitations) — for each section: what to write (bullets citing spec
sections), which tables/figures to include (links into `docs/report/tables/` and `results/*.png`), and
who owns it (spec §19). `pseudocode.md`: pseudocode for the five searches, BT / MRV / FC, the
(cell, battery) search, `BATTERY_OK`/`ACTIVITY`, and the 5-step diagnosis, consistent with the code.
Do not write the analysis prose — that is the team's job.

### 4.6 CI and Python version

- Add `.python-version` containing `3.12`, so local runs, CI and the Docker image use the same
  Python line.
- In `.github/workflows/ci.yml`, move `actions/checkout` and `astral-sh/setup-uv` to their latest major
  versions (MS00 used `@v4` and `@v6`). Keep the steps unchanged.

## 5. Required checks

`uv run ruff format --check .`, `uv run ruff check .`, `uv run pytest`, `uv run pytest -m slow`;
the app starts (`uv run streamlit run app.py --server.headless true` then stop it); container check as
in §4.1.

## 6. Out of scope

New features; algorithm changes.

## 7. Definition of Done

All checks of §5 pass, `docs/CHECKLIST.md` has no ❌ (or each ❌ is explained and accepted by the
architect), full results regenerated.

## 8. Hand-off

Write `docs/milestones/MS12-handoff.md` (runtimes, container result, checklist summary), then stop.
