"""Fresh household/two-zone/96-step calls: actual solve and total time, no reference reuse."""

import argparse
import platform
from statistics import median

from app.domain.models import Mode, SiteType
from app.engine.baseline_report import run_preset_comparisons
from app.engine.optimizer import simulate_optimizer


def benchmark(repeats: int = 5) -> str:
    if repeats < 1:
        raise ValueError("benchmark needs at least one repeat")
    reference = next(
        plan
        for label, plan in run_preset_comparisons()
        if label == "Solar + battery" and plan.scenario.site.site_type == SiteType.HOUSEHOLD
    )
    lines = [
        "# M6 measured optimizer benchmark",
        "",
        f"{platform.platform()}, Python {platform.python_version()}; "
        f"{repeats} fresh calls per mode. "
        "Household solar+battery, 96 steps, two zones, 2026-06-15 seed 42. "
        "Solve includes HiGHS, sparse assembly and refinements. Total also includes Rules, "
        "LP construction, full replay and audits. The first sample is retained; no sample "
        "is dropped. Reference data generation/import time is outside the calls. "
        "Under two seconds is a goal on this machine, not a universal guarantee.",
        "",
        "| Mode | Median solve s | Worst solve s | Median total s | Worst total s |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    solves, totals = [], []
    for mode in Mode:
        mode_solve, mode_total = [], []
        for _ in range(repeats):
            result = simulate_optimizer(
                reference.scenario.with_updates(mode=mode), reference.weather
            )
            m = result.optimizer_metadata
            assert m is not None
            if m.status != "solved":
                raise RuntimeError(f"benchmark did not solve: {m.message}")
            mode_solve.append(m.solve_seconds)
            mode_total.append(m.elapsed_seconds)
        solves.extend(mode_solve)
        totals.extend(mode_total)
        lines.append(
            f"| {mode.value} | {median(mode_solve):.6f} | {max(mode_solve):.6f} | "
            f"{median(mode_total):.6f} | {max(mode_total):.6f} |"
        )
    lines += [
        "",
        f"Overall median/worst solve: {median(solves):.6f}/{max(solves):.6f} s. "
        f"Overall median/worst total: {median(totals):.6f}/{max(totals):.6f} s.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(benchmark(args.repeats), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
