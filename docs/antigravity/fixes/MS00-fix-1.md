# Fix request — MS00, round 1

> Send in the **same** Antigravity conversation that implemented MS00:
> `Execute @docs/antigravity/fixes/MS00-fix-1.md`

Re-read `AGENTS.md`. Stay within the file list of `docs/antigravity/prompts/MS00-bootstrap-models-io.md`
(§3). This round needs only `warehouse/instance_io.py`, `tests/test_instance_io.py` and
`docs/milestones/MS00-handoff.md`.

The architect's review found the defects below. Fix **all** of them, add a regression test for each
(unless the row says "test exists"), re-run the Definition of Done, then append a section
`## Fix round 1` to `docs/milestones/MS00-handoff.md` (what changed per defect + DoD output). Then stop.

**Rule change, already made by the architect.** `docs/ARCHITECTURE.md` §5.1 and the MS00 prompt §4.3
now say: whenever `energy` is present, enabled or not, `rho` must be an integer ≥ 1 (default 1) and `mu`
an integer ≥ 0 (default 0), and a value given in the file is never replaced silently. Only the
per-robot `B_max`/`b0` checks depend on `enabled`. Reason: spec §14.1 says only `B_max` and `b0` are
ignored when energy is off, and spec §4 defines ρ as a positive integer and μ ≥ 0 without conditions.

Answer to your question in §8 of the hand-off: `extend-exclude = ["legacy", "*.md"]` is accepted. The
architect confirmed that ruff 0.17.7 reformats the Python blocks in `docs/ARCHITECTURE.md` otherwise.

| # | Where (file:line) | Problem | Expected behaviour (spec/ARCHITECTURE reference) | Evidence (command / output) |
|---|---|---|---|---|
| 1 | `warehouse/instance_io.py:184`, `:214`, `:522–523` | `rho_valid` is assigned but never read; `_ = rho_valid` only silences the unused-variable lint. | Delete the variable and lines 522–523. No behaviour change. Test exists: the whole suite must stay green. | `grep -n rho_valid warehouse/instance_io.py` prints 4 lines. |
| 2 | `warehouse/instance_io.py:209–227` | With `enabled: false`, `rho` and `mu` are not validated: `rho: 0` and `mu: -3` are kept as given, and a non-integer such as `"rho": "x"` is silently replaced by 1. | Validate `rho` and `mu` whenever `energy` is a dict, regardless of `enabled`, with the existing messages (ARCHITECTURE §5.1, spec §4). Keep the `b0 ≥ mu` check only when energy is enabled. Leave everything else as is: `B_max`/`b0` skipped when disabled, station checks, `enabled`/`refill` checks. | The command below prints `1 -3`. After the fix it must raise `InstanceError` naming both `rho` and `mu`. |

Evidence command for row 2:

```bash
uv run python -c "from warehouse.instance_io import from_dict, to_dict, load; d = to_dict(load('data/assignment_energy.json')); d['energy'].update(enabled=False, rho='x', mu=-3); e = from_dict(d).energy; print(e.rho, e.mu)"
```

Regression tests for row 2, in `tests/test_instance_io.py`. Build each input from `_valid_energy_dict()`
with `energy.enabled = False` and robots `[{"id": "R1"}, {"id": "R2"}]`, so that no battery field can be
the cause of the error:

- `rho = 0` → `InstanceError` whose message contains `rho`;
- `mu = -1` → `InstanceError` whose message contains `mu`;
- `rho = "x"` → `InstanceError` whose message contains `rho`;
- `rho = 2`, `mu = 1` → loads, with `inst.energy.rho == 2` and `inst.energy.mu == 1`.

Definition of Done:

```bash
uv run ruff format . && uv run ruff check . && uv run pytest
uv run python -c "from warehouse.instance_io import load; i = load('data/assignment_energy.json'); print(i.m, i.slot_start(3), [s.id for s in i.active_stations()])"
# expected: 3 28 ['K']; the 46 existing tests still pass, plus the new ones
```

Constraints:

- Do not change anything unrelated to these rows.
- Do not weaken, skip or delete tests; do not change expected numbers.
- Do not edit `docs/ARCHITECTURE.md` or the MS00 prompt (R10); the architect has already updated them.
- If you disagree with a row, do not "fix" it — explain why under "Questions" in the hand-off.
