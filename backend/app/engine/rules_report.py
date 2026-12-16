"""Offline simulated comparisons for all six presets, four asset cases and five modes."""

import argparse
from dataclasses import dataclass
from pathlib import Path

from app.domain.models import Mode, SiteType
from app.domain.results import PlanResult
from app.engine.baseline import simulate_baseline
from app.engine.baseline_report import run_preset_comparisons
from app.engine.metrics import simulated_savings_percent
from app.engine.modes import get_mode
from app.engine.rules import simulate_rules


@dataclass(frozen=True)
class RuleComparison:
    configuration: str
    baseline: PlanResult
    rules: PlanResult


def run_rule_comparisons(modes: tuple[Mode, ...] = tuple(Mode)) -> tuple[RuleComparison, ...]:
    references = run_preset_comparisons()
    results: list[RuleComparison] = []
    for mode in modes:
        for label, reference in references:
            scenario = reference.scenario.with_updates(mode=mode)
            baseline = (
                reference
                if mode == reference.scenario.mode
                else simulate_baseline(
                    scenario,
                    reference.weather,
                    schedule=reference.schedule,
                    load_settings=reference.load_settings,
                    metrics_settings=reference.metrics_settings,
                )
            )
            rules = simulate_rules(
                scenario,
                baseline.weather,
                schedule=baseline.schedule,
                load_settings=baseline.load_settings,
                metrics_settings=baseline.metrics_settings,
            )
            results.append(RuleComparison(label, baseline, rules))
    return tuple(results)


def number(value: float | None, places: int = 2) -> str:
    return "N/A" if value is None else f"{value:.{places}f}"


def pair(before: float | None, after: float | None, places: int = 2) -> str:
    return f"{number(before, places)} → {number(after, places)}"


def render_rule_report(results: tuple[RuleComparison, ...]) -> str:
    lines = [
        "# M5 simulated Baseline versus Rules",
        "",
        "All figures are **simulated**, including costs, savings, comfort, degree-hours, "
        "energy and cycles. Reproduce from `backend/`: "
        "`uv run --locked python -m app.engine.rules_report`.",
        "",
        "Reference: Monday 2026-06-15, Asia/Karachi, offline synthetic weather seed 42, "
        "48-hour forecast / 96-step plan, no outages. M4b defaults stand without further tuning. "
        "Both strategies share physics, appliance jobs, initial conditions, terminal SOC and "
        "cost accounting. Baseline has no pre-start. B → R means Baseline → Rules; costs are "
        "PKR/day, DH is occupied unmet degree-hours, peak is peak-tariff grid kWh, cycles are "
        "nominal-capacity equivalent cycles at the internal storage boundary. N/A means "
        "absent battery or undefined/infeasible savings, never a fabricated win.",
        "",
        "## Five parameter presets: editable estimates",
        "",
        "Weights are saved for the M6 objective: cost + lambda*DH + mu*max_grid_kW + "
        "wear_multiplier*wear_cost. M5 applies deterministic rules, not an LP or an objective "
        "candidate search. Eco avoids discretionary grid arbitrage and emphasizes renewables; "
        "the constant emissions estimate does not claim hourly marginal-carbon forecasts.",
        "",
        "| Mode | Pre-peak h / lower °C | Peak relaxation °C | Preferred offset °C | "
        "Peak / night SOC % | Weak PV ratio | Grid reserve % | Fan duty | Grid arbitrage | "
        "lambda / mu / wear |",
        "| --- | --- | ---: | ---: | --- | ---: | ---: | ---: | --- | --- |",
    ]
    for mode in Mode:
        p = get_mode(mode)
        lines.append(
            f"| {mode.value} | {p.precool_hours:g} / {p.precool_delta_c:g} | "
            f"{p.peak_relaxation_c:g} | {p.preferred_offset_c:g} | "
            f"{100 * p.peak_soc_target:g} / {100 * p.night_soc_target:g} | "
            f"{p.weak_solar_ratio:g} | "
            f"{100 * p.grid_reserve_fraction:g} | {p.fan_peak_duty:g} | "
            f"{'yes' if p.allow_grid_arbitrage else 'no'} | "
            f"{p.weights.discomfort_per_degree_hour:g} / {p.weights.peak_per_kw:g} / "
            f"{p.weights.battery_wear_multiplier:g} |"
        )
    lines += [
        "",
        "## Reference household, solar + battery: simulated mode effects",
        "",
        "| Mode | Cost B → R PKR | Savings % | Comfort % B → R | Peak kWh B → R | "
        "Cycles B → R | Final rule SOC % |",
        "| --- | --- | ---: | --- | --- | --- | ---: |",
    ]
    for row in results:
        if (
            row.configuration != "Solar + battery"
            or row.rules.scenario.site.site_type != SiteType.HOUSEHOLD
        ):
            continue
        before, after = row.baseline.kpis, row.rules.kpis
        lines.append(
            f"| {row.rules.scenario.mode.value} | "
            f"{pair(before.electricity_cost, after.electricity_cost)} | "
            f"{number(simulated_savings_percent(before, after))} | "
            f"{pair(before.comfort.comfort_percent, after.comfort.comfort_percent)} | "
            f"{pair(before.peak_hour_grid_kwh, after.peak_hour_grid_kwh, 3)} | "
            f"{pair(before.battery_equivalent_cycles, after.battery_equivalent_cycles, 3)} | "
            f"{number(row.rules.intervals[-1].battery_soc_percent)} |"
        )
    lines += [
        "",
        "The blueprint's original household cost-win acceptance is **not met** "
        "on this reference: all five modes improve comfort but cost more. The user's M5 "
        "requirement explicitly asks for honest reporting of non-wins; no acceptance pass, "
        "preset retuning or cost-based baseline substitution is claimed.",
    ]
    for mode in (Mode.BALANCED, Mode.COST_SAVER, Mode.COMFORT_FIRST, Mode.ECO, Mode.OUTAGE_READY):
        rows = tuple(r for r in results if r.rules.scenario.mode == mode)
        if not rows:
            continue
        lines += [
            "",
            f"## {mode.value}: all figures simulated",
            "",
            "| Preset | Configuration | Cost B → R | Savings % | Comfort % B → R | "
            "Unmet DH B → R | Peak kWh B → R | Battery cycles B → R |",
            "| --- | --- | --- | ---: | --- | --- | --- | --- |",
        ]
        for row in rows:
            b, r = row.baseline.kpis, row.rules.kpis
            lines.append(
                f"| {row.rules.scenario.site.name} | {row.configuration} | "
                f"{pair(b.electricity_cost, r.electricity_cost)} | "
                f"{number(simulated_savings_percent(b, r))} | "
                f"{pair(b.comfort.comfort_percent, r.comfort.comfort_percent)} | "
                f"{pair(b.comfort.unmet_degree_hours, r.comfort.unmet_degree_hours, 3)} | "
                f"{pair(b.peak_hour_grid_kwh, r.peak_hour_grid_kwh, 3)} | "
                f"{pair(b.battery_equivalent_cycles, r.battery_equivalent_cycles, 3)} |"
            )
        wins = sum(
            row.rules.kpis.electricity_cost < row.baseline.kpis.electricity_cost - 1e-8
            for row in rows
            if row.rules.kpis.valid_for_comparison
        )
        failures = sum(not row.rules.kpis.valid_for_comparison for row in rows)
        lines += [
            "",
            f"Strict cost wins: {wins}/{len(rows)}. Infeasible comparisons: {failures}. "
            "Ties and cost increases remain visible.",
        ]
    lines += [
        "",
        "## Every non-winning case: simulated accounting diagnostics",
        "",
        "These are observed accounting differences, not preset-specific rules. More cooling "
        "service, weak-solar charging targets, storage losses and terminal inventory can "
        "increase costs. Rules never switches to baseline because it is cheaper. A separate "
        "per-zone guard prevents worse occupied violation counts or degree-hours, and records "
        "guarded zones explicitly. Ending inventory receives no artificial cost credit.",
        "",
        "| Mode / preset / configuration | Cost change PKR | Served-load change kWh | "
        "Grid-import change kWh | Final stored change kWh | Comfort guard zones |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in results:
        baseline_plan, rule_plan = row.baseline, row.rules
        if (
            rule_plan.kpis.electricity_cost < baseline_plan.kpis.electricity_cost - 1e-8
            and rule_plan.kpis.valid_for_comparison
        ):
            continue
        guard = rule_plan.rule_metadata.comfort_guard_zone_ids if rule_plan.rule_metadata else ()
        inventory_change = (
            rule_plan.intervals[-1].battery_energy_end_kwh
            - baseline_plan.intervals[-1].battery_energy_end_kwh
        )
        lines.append(
            f"| {rule_plan.scenario.mode.value} / {rule_plan.scenario.site.name} / "
            f"{row.configuration} | "
            f"{rule_plan.kpis.electricity_cost - baseline_plan.kpis.electricity_cost:+.3f} | "
            f"{rule_plan.kpis.served_load_kwh - baseline_plan.kpis.served_load_kwh:+.3f} | "
            f"{rule_plan.kpis.grid_import_kwh - baseline_plan.kpis.grid_import_kwh:+.3f} | "
            f"{inventory_change:+.3f} | "
            f"{', '.join(guard) if guard else 'none'} |"
        )
    lines += [
        "",
        "## Interpretation and limits",
        "",
        "The baseline can have a low bill partly because it leaves occupied cooling unmet. "
        "Preparing thermal mass supplies additional real cooling; all its cost is counted. "
        "A strict cost win is not guaranteed. Little occupied evening cooling can leave "
        "grid-only/solar-only cases tied, while weak-following-day storage targets can retain "
        "more energy and increase a one-day bill. The mode tables expose these effects.",
        "",
        "Only non-critical fans may cycle, after their zone's cooling coasts off and with no "
        "active shared appliance run. Critical loads and uninterrupted jobs are protected. "
        "Perceived fan comfort, humidity, temperature-dependent COP and degradation are not "
        "modeled. A 100% temperature score is calculated from occupied endpoints, not a "
        "real-world comfort guarantee. Infeasible plans are diagnostic and not savings wins.",
        "",
        "Actual mode parameters, comfort guard IDs and 96 explained intervals are serialized "
        "in each result. Exact equations/defaults are in "
        "[ASSUMPTIONS.md](ASSUMPTIONS.md#m5-rule-engine-policy-and-fairness). "
        "The reference performance goal is not a guarantee. M6 remains unimplemented.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = render_rule_report(run_rule_comparisons())
    if args.output is None:
        print(report)
    else:
        args.output.write_text(report, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
