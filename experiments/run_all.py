"""Run all experiments and write a summary README next to the results."""

from __future__ import annotations

import argparse
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType

import pandas as pd

from experiments import (
    exp1_search,
    exp2_csp,
    exp2p_energy_csp,
    exp3p_battery,
)
from experiments.common import results_dir, save_fig, write_csv

_BASE_MODULES: tuple[tuple[str, ModuleType], ...] = (
    ("Exp 1 — Search on random grids (5 algorithms)", exp1_search),
    ("Exp 2 — Standard CSP (3 solvers)", exp2_csp),
)

_ENERGY_MODULES: tuple[tuple[str, ModuleType], ...] = (
    ("Exp 3 — Extended CSP (3 solvers)", exp2p_energy_csp),
    ("Exp 4 — Battery size, fleet size and shared stations", exp3p_battery),
)

ALL_MODULES: tuple[tuple[str, ModuleType], ...] = _BASE_MODULES + _ENERGY_MODULES


@dataclass(frozen=True)
class ExperimentRecord:
    """Summary of one experiment that was run or read back."""

    title: str
    name: str
    elapsed_s: float | None
    reused: bool
    n_rows: int
    files: tuple[str, ...]
    highlights: tuple[str, ...]


def _parse_run_all_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse the command-line options."""
    parser = argparse.ArgumentParser(description="Run all four experiments and write README.md.")
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Run small, fast configurations and save them to results/quick/.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=0,
        help="Base random seed of all experiments (default: 0).",
    )
    parser.add_argument(
        "--reuse-base",
        action="store_true",
        help=(
            "Full runs only: reuse the saved results of Exp 1 and Exp 2 in "
            "results/ and run only Exp 3 and Exp 4."
        ),
    )
    parser.add_argument(
        "--only",
        type=str,
        default=None,
        help=(
            "Run only the listed experiments (comma-separated, for example "
            "`exp3p_battery` or `exp2p_energy_csp,exp3p_battery`) and reuse the saved CSV files "
            "of the others for README.md."
        ),
    )
    parser.add_argument(
        "--readme-only",
        action="store_true",
        help="Rebuild README.md from the saved CSV files without running anything.",
    )
    return parser.parse_args(list(argv) if argv is not None else None)


def _extract_highlights(
    name: str, raw_df: pd.DataFrame, summary_df: pd.DataFrame
) -> tuple[str, ...]:
    """Extract the main figures of an experiment for the README."""
    if name == exp1_search.NAME:
        mismatches = summary_df.attrs["ucs_astar_mismatches"]
        unreach = summary_df.attrs["unreachable_detection_rate"] * 100.0
        weighted = summary_df[summary_df["weighted"] == True]  # noqa: E712
        max_size = int(weighted["size"].max()) if not weighted.empty else 0
        sub = weighted[weighted["size"] == max_size].set_index("algo_or_method")
        lines = [
            f"UCS and A* mismatches: `{mismatches}`; unreachable cases detected: `{unreach:.1f}%`.",
        ]
        if "ucs" in sub.index and "astar" in sub.index:
            ucs_exp = float(sub.loc["ucs", "mean_expanded"])
            ast_exp = float(sub.loc["astar", "mean_expanded"])
            ratio = ucs_exp / ast_exp if ast_exp > 0 else 0.0
            lines.append(
                f"Largest weighted grid ({max_size}×{max_size}): A* expands `{ast_exp:.2f}` "
                f"nodes on average, UCS `{ucs_exp:.2f}` (`{ratio:.2f}×` more)."
            )
        return tuple(lines)

    if name == exp2_csp.NAME:
        disag = summary_df.attrs["status_disagreements"]
        n_to = int((raw_df["status"] == "timeout").sum())
        min_solved = float(summary_df["share_solved"].min()) if not summary_df.empty else 0.0
        max_bt = int(raw_df[raw_df["algo_or_method"] == "bt"]["calls"].max())
        max_fc = int(raw_df[raw_df["algo_or_method"] == "bt_mrv_fc"]["calls"].max())
        return (
            f"Status disagreements between solvers: `{disag}`; timeouts: `{n_to}`.",
            f"Lowest solved share over all settings: `{min_solved * 100:.1f}%`.",
            f"Most recursive calls: `bt` = `{max_bt}` vs `bt_mrv_fc` = `{max_fc}`.",
        )

    if name == exp2p_energy_csp.NAME:
        disag = summary_df.attrs["status_disagreements"]
        diag_dist = summary_df.attrs.get("diagnosis_distribution", {})
        non_mixed = summary_df.attrs.get("non_mixed_family_values", [])
        n_to = int((raw_df["status"] == "timeout").sum())
        fc_rows = raw_df[raw_df["algo_or_method"] == "bt_mrv_fc"]
        bt_rows = raw_df[raw_df["algo_or_method"] == "bt"]
        bt_med = float(bt_rows["calls"].astype(float).median())
        fc_med = float(fc_rows["calls"].astype(float).median())
        bt_mean = float(bt_rows["calls"].astype(float).mean())
        fc_mean = float(fc_rows["calls"].astype(float).mean())
        lines = [
            f"Status disagreements between solvers: `{disag}`; timeouts: `{n_to}`.",
            f"Median calls over all runs: `bt` = `{bt_med:.1f}`, `bt_mrv_fc` = `{fc_med:.1f}` "
            f"(means: `{bt_mean:.1f}` vs `{fc_mean:.1f}`).",
            f"Diagnoses of infeasible runs (`bt_mrv_fc`): `{diag_dist}`.",
        ]
        if non_mixed:
            lines.append(f"Values without both solved and infeasible runs: `{non_mixed}`.")
        return tuple(lines)

    if name == exp3p_battery.NAME:
        lines_3p: list[str] = []
        skipped = summary_df.attrs.get("skipped_base_infeasible", {})
        if skipped:
            skip_desc = ", ".join(f"{p}={skipped.get(p, 0)}" for p in exp3p_battery.PARTS)
            lines_3p.append(f"Standard-infeasible draws skipped per part: `{skip_desc}`.")

        if "case" in raw_df.columns:
            raw_a = raw_df[(raw_df["part"] == "A") & (raw_df["case"] == "random")]
        else:
            raw_a = raw_df.iloc[0:0]
        if not raw_a.empty:
            disag = summary_df.attrs.get("status_disagreements", "?")
            hardest = summary_df.attrs.get("hardest_alpha")
            hardest_map = summary_df.attrs.get("hardest_alpha_by_method", {})
            demo_cp = summary_df.attrs.get("demo_checkpoints", {})
            n_kept = int(raw_a["seed"].nunique())
            cp_keys = (
                "demo-no-station-27",
                "demo-no-station-28",
                "demo-station-x1",
                "demo-station-x2",
                "demo-station-x3",
            )
            cp_desc = ", ".join(f"`{k}`={demo_cp.get(k, '?')}" for k in cp_keys)
            lines_3p.append(
                f"Part A, `{n_kept}` Standard-feasible instances: disagreements "
                f"`{disag}`; hardest region (`bt_mrv_fc`): `α = {hardest}` "
                f"(per solver: `{hardest_map}`)."
            )
            lines_3p.append(f"Part A, demo thresholds: {cp_desc}.")

        def _fmt_min_alpha(row: pd.Series) -> str:
            if pd.isna(row["median_min_alpha"]):
                return "—"
            val = float(row["median_min_alpha"])
            ub = int(row["n_upper_bound"]) if pd.notna(row.get("n_upper_bound", 0)) else 0
            return f"≤{val:.2f}×" if ub > 0 else f"{val:.2f}×"

        part_b = summary_df.attrs.get("part_b", pd.DataFrame())
        if not part_b.empty:
            raw_b = raw_df[raw_df["part"] == "B"]
            b_tasks = (
                int(pd.to_numeric(raw_b["n_tasks"], errors="coerce").dropna().iloc[0])
                if not raw_b.empty
                and not pd.to_numeric(raw_b["n_tasks"], errors="coerce").dropna().empty
                else 0
            )
            b_slots = (
                int(pd.to_numeric(raw_b["n_slots"], errors="coerce").dropna().iloc[0])
                if not raw_b.empty
                and not pd.to_numeric(raw_b["n_slots"], errors="coerce").dropna().empty
                else 0
            )
            b_fragments: list[str] = []
            r1 = part_b[part_b["robots"] == 1]
            if not r1.empty:
                bi_pct = float(r1["share_base_infeasible"].mean()) * 100.0
                b_fragments.append(f"1 robot is Standard-infeasible in `{bi_pct:.0f}%` of cases")
            r2 = part_b[part_b["robots"] == 2].sort_values("stations")
            if not r2.empty:
                s0 = r2[r2["stations"] == 0]
                s_max = r2.iloc[-1]
                s_max_n = int(s_max["stations"])
                s0_val = _fmt_min_alpha(s0.iloc[0]) if not s0.empty else "—"
                smax_val = _fmt_min_alpha(s_max)
                b_fragments.append(
                    f"2 robots need a median battery of `{s0_val}` (0 stations) and "
                    f"`{smax_val}` ({s_max_n} stations)"
                )
            r3 = part_b[part_b["robots"] == 3].sort_values("stations")
            if not r3.empty:
                r3_0 = r3.iloc[0]
                r3_val = _fmt_min_alpha(r3_0)
                b_fragments.append(f"3 robots need `{r3_val}` ({int(r3_0['stations'])} stations)")
            if b_fragments:
                lines_3p.append(
                    f"Part B, {b_tasks} tasks / {b_slots} slots: " + "; ".join(b_fragments) + "."
                )

        part_c = summary_df.attrs.get("part_c", pd.DataFrame())
        if not part_c.empty:
            raw_c = raw_df[raw_df["part"] == "C"]
            c_robots = (
                int(pd.to_numeric(raw_c["robots"], errors="coerce").dropna().iloc[0])
                if not raw_c.empty
                and not pd.to_numeric(raw_c["robots"], errors="coerce").dropna().empty
                else 2
            )
            ref_alpha = float(part_c["alpha"].min())
            sub_c = part_c[part_c["alpha"] == ref_alpha]
            n_min = int(sub_c["n_tasks"].min())
            n_max = int(sub_c["n_tasks"].max())
            s11 = sub_c[(sub_c["stations"] == 1) & (sub_c["rho"] == 1)].set_index("n_tasks")
            s21 = sub_c[(sub_c["stations"] == 2) & (sub_c["rho"] == 1)].set_index("n_tasks")
            s12 = sub_c[(sub_c["stations"] == 1) & (sub_c["rho"] == 2)].set_index("n_tasks")
            if n_min in s11.index and n_max in s11.index:
                p_lo = float(s11.loc[n_min, "share_solved"]) * 100.0
                p_hi = float(s11.loc[n_max, "share_solved"]) * 100.0
                mean_11 = float(s11["share_solved"].mean()) * 100.0
                mean_21 = float(s21["share_solved"].mean()) * 100.0 if not s21.empty else 0.0
                mean_12 = float(s12["share_solved"].mean()) * 100.0 if not s12.empty else 0.0
                lines_3p.append(
                    f"Part C, 1 station for {c_robots} robots (`α={ref_alpha:g}`): solved "
                    "share from "
                    f"`{p_lo:.1f}%` (`N={n_min}`) to `{p_hi:.1f}%` (`N={n_max}`); "
                    f"means over `N`: 1 station `{mean_11:.1f}%`, 2 stations "
                    f"`{mean_21:.1f}%`, fast charging `ρ=2` `{mean_12:.1f}%`."
                )

        return tuple(lines_3p)

    return ()


def _run_module(
    title: str,
    mod: ModuleType,
    *,
    quick: bool,
    seed: int,
) -> ExperimentRecord:
    """Run one experiment and save its files."""
    t0 = time.perf_counter()
    raw_df = mod.run(quick=quick, seed=seed)
    summary_df = mod.summarize(raw_df)
    figs = mod.plot(raw_df)

    raw_path = write_csv(raw_df, f"{mod.NAME}_raw", quick=quick)
    sum_path = write_csv(summary_df, f"{mod.NAME}_summary", quick=quick)
    fig_paths = [
        save_fig(fig, f"{mod.NAME}_{chart}", quick=quick)
        for chart, fig in zip(mod.CHART_NAMES, figs, strict=True)
    ]
    elapsed_s = time.perf_counter() - t0
    files = (raw_path.name, sum_path.name, *(p.name for p in fig_paths))
    highlights = _extract_highlights(mod.NAME, raw_df, summary_df)
    print(f"[{mod.NAME}] Done in {elapsed_s:.2f}s ({len(raw_df)} rows).")
    if "part_elapsed_s" in raw_df.attrs:
        print(f"[{mod.NAME}] Time per part (s): {raw_df.attrs['part_elapsed_s']}")
    return ExperimentRecord(
        title=title,
        name=mod.NAME,
        elapsed_s=elapsed_s,
        reused=False,
        n_rows=len(raw_df),
        files=files,
        highlights=highlights,
    )


def _reuse_existing_module(
    title: str,
    mod: ModuleType,
    target_dir: Path,
) -> ExperimentRecord | None:
    """Read back an experiment's CSV files without running it."""
    raw_path = target_dir / f"{mod.NAME}_raw.csv"
    sum_path = target_dir / f"{mod.NAME}_summary.csv"
    if not (raw_path.exists() and sum_path.exists()):
        return None
    raw_df = pd.read_csv(raw_path)
    summary_df = mod.summarize(raw_df)
    files = (
        raw_path.name,
        sum_path.name,
        *(
            f"{mod.NAME}_{chart}.png"
            for chart in mod.CHART_NAMES
            if (target_dir / f"{mod.NAME}_{chart}.png").exists()
        ),
    )
    highlights = _extract_highlights(mod.NAME, raw_df, summary_df)
    print(f"[{mod.NAME}] Reused saved results ({len(raw_df)} rows).")
    return ExperimentRecord(
        title=title,
        name=mod.NAME,
        elapsed_s=None,
        reused=True,
        n_rows=len(raw_df),
        files=files,
        highlights=highlights,
    )


def write_results_readme(
    records: Sequence[ExperimentRecord],
    *,
    quick: bool,
    seed: int,
    total_elapsed_s: float,
) -> Path:
    """Write the README of the results folder."""
    target_dir = results_dir(quick=quick)
    readme_path = target_dir / "README.md"
    mode_desc = "quick (`--quick`)" if quick else "full"
    cmd = (
        f"uv run python -m experiments.run_all --quick --seed {seed}"
        if quick
        else f"uv run python -m experiments.run_all --seed {seed}"
    )

    all_reused = all(rec.reused for rec in records)
    lines: list[str] = [
        "# Experiment results",
        "",
        f"- **Mode:** {mode_desc}",
        f"- **Base seed:** `{seed}`",
        *([] if all_reused else [f"- **Total time:** `{total_elapsed_s:.2f} s`"]),
        f"- **Command:** `{cmd}`",
        "",
    ]

    for rec in records:
        lines.append(f"## {rec.title}")
        lines.append("")
        if rec.reused or rec.elapsed_s is None:
            lines.append(f"- **Rows:** `{rec.n_rows}` (saved results).")
        else:
            lines.append(f"- **Time:** `{rec.elapsed_s:.2f} s` (`{rec.n_rows}` rows).")
        files_md = ", ".join(f"`{fname}`" for fname in rec.files)
        lines.append(f"- **Files:** {files_md}")
        for hl in rec.highlights:
            lines.append(f"- {hl}")
        lines.append("")

    readme_path.write_text("\n".join(lines), encoding="utf-8")
    return readme_path


def _parse_only_names(only_arg: str | None) -> set[str] | None:
    """Parse and check the names given to ``--only``."""
    if only_arg is None:
        return None
    valid_names = {mod.NAME for _, mod in ALL_MODULES}
    selected = {item.strip() for item in only_arg.split(",") if item.strip()}
    if not selected:
        raise ValueError("--only must not be empty.")
    unknown = sorted(selected - valid_names)
    if unknown:
        raise ValueError(
            f"Unknown experiments in --only: {unknown}. Valid names: {sorted(valid_names)}."
        )
    return selected


def main(argv: Sequence[str] | None = None) -> list[ExperimentRecord]:
    """Run the selected experiments and write the README."""
    args = _parse_run_all_args(argv)
    only_names = _parse_only_names(args.only)
    target_dir = results_dir(quick=args.quick)
    t_all0 = time.perf_counter()

    records: list[ExperimentRecord] = []
    base_names = {mod.NAME for _, mod in _BASE_MODULES}

    for title, mod in ALL_MODULES:
        if args.readme_only:
            reused = _reuse_existing_module(title, mod, target_dir)
            if reused is not None:
                records.append(reused)
            continue

        if only_names is not None:
            if mod.NAME in only_names:
                records.append(_run_module(title, mod, quick=args.quick, seed=args.seed))
            else:
                reused = _reuse_existing_module(title, mod, target_dir)
                if reused is not None:
                    records.append(reused)
            continue

        if args.reuse_base and not args.quick and mod.NAME in base_names:
            reused = _reuse_existing_module(title, mod, target_dir)
            if reused is not None:
                records.append(reused)
                continue
        records.append(_run_module(title, mod, quick=args.quick, seed=args.seed))

    total_elapsed_s = time.perf_counter() - t_all0
    readme_path = write_results_readme(
        records,
        quick=args.quick,
        seed=args.seed,
        total_elapsed_s=total_elapsed_s,
    )
    print(f"[run_all] Done in {total_elapsed_s:.2f}s. Wrote {readme_path}.")
    return records


if __name__ == "__main__":
    main()
