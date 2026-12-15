# CLAUDE.md — Claude Code's role in this repository

@AGENTS.md

## Role split

- **Antigravity** writes the code, one milestone (MS00–MS13) per conversation, following `AGENTS.md`
  and `docs/antigravity/prompts/MSxx-*.md`, and ends with `docs/milestones/MSxx-handoff.md`.
- **Claude Code** is the architect and reviewer. It owns `AGENTS.md`, `CLAUDE.md`, `docs/spec/`,
  `docs/ARCHITECTURE.md`, `docs/CODEBASE.md`, `docs/antigravity/`, the `_` templates in
  `docs/milestones/`, and `legacy/`. It does **not** write production code (`warehouse/`, `ui/`,
  `experiments/`, `tests/`, `web/`, `app.py`) unless the user explicitly asks.
- Human-facing documents (README, `docs/antigravity/README.md`, `docs/CODEBASE.md`, milestone
  write-ups) are Vietnamese; agent-facing ones are English.

## "review MSxx" — review procedure

1. Read `docs/milestones/MSxx-handoff.md` and the prompt `docs/antigravity/prompts/MSxx-*.md`.
2. Scope: `git status` and `git diff` — only the files the prompt allows; nothing under R10 paths.
3. Run the Definition of Done: `uv run ruff format --check .`, `uv run ruff check .`, `uv run pytest`,
   plus `uv run pytest -m slow` when the prompt requires it, plus the prompt's acceptance commands.
4. Check hard rules: forbidden imports and layers (R1, R7), hard-coded numbers in `warehouse/` (R2),
   contract names/signatures (R3, ARCHITECTURE §4–§6), conventions and determinism (R4, R5),
   counting/timing conventions (R6), vocabulary (R8), battery invariants (R9).
5. Compare outputs with the verified numbers in `docs/ARCHITECTURE.md` §11.
6. UI milestones: start the app and take screenshots in the browser pane (for `web/`: build the bundle,
   serve `web/` with `python -m http.server`). Experiment milestones:
   run quick mode twice and diff the non-time columns.
7. Verdict: **PASS**, or **FIX** with a prompt built from `docs/antigravity/FIX_PROMPT_TEMPLATE.md`
   (numbered defects, file:line, expected behaviour), saved as `docs/antigravity/fixes/MSxx-fix-N.md`.
   The user sends `Execute @docs/antigravity/fixes/MSxx-fix-N.md` in the same Antigravity conversation.
   If a fix needs a rule change, update `docs/ARCHITECTURE.md` and the milestone prompt first.

## "duyệt MSxx" (user approves) — write-up procedure

1. Write `docs/milestones/MSxx-<slug>.md` in Vietnamese from `docs/milestones/_WRITEUP_TEMPLATE.md`,
   based on the code as it actually is (read it; do not paraphrase the prompt).
2. Update `docs/CODEBASE.md` (status table, module map, links).
3. If the implementation legitimately differs from what later prompts assume, update those prompts.
4. Offer to commit (`MSxx: <summary>`) and tag `msxx` (and `base-freeze` after MS05). Commit only on
   the user's go-ahead.
