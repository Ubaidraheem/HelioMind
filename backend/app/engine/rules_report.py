"""Offline fair comparisons against occupancy-only and comfort-matched references."""

import argparse
from pathlib import Path

from app.domain.models import Mode, SiteType
from app.engine.baseline import simulate_baseline
from app.engine.baseline_report import run_preset_comparisons
from app.engine.fair_comparison import RuleComparison as RuleComparison
from app.engine.fair_comparison import compare_baseline, number, render_fair_table
from app.engine.modes import get_mode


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
            results.append(compare_baseline(baseline, label))
    return tuple(results)


def _triple(values: tuple[float | None, ...], places: int = 2) -> str:
    return " / ".join(number(v, places) for v in values)


def _loss_reason(row: RuleComparison) -> str:
    ref, rule = row.comfort_baseline.kpis, row.rules.kpis
    reasons: list[str] = []
    if rule.served_load_kwh > ref.served_load_kwh + 1e-6:
        reasons.append("More actual electrical service/preparation")
    if rule.grid_import_kwh > ref.grid_import_kwh + 1e-6:
        reasons.append("more grid energy after PV/storage timing and losses")
    if rule.peak_hour_grid_kwh > ref.peak_hour_grid_kwh + 1e-6:
        reasons.append("more peak-period imports")
    meta = row.rules.rule_metadata
    if meta is not None:
        if meta.parameters.preferred_offset_c < 0:
            reasons.append("cooler occupied preference than C")
        if (
            meta.parameters.grid_reserve_fraction > 0
            and row.rules.scenario.site.battery.capacity_kwh
        ):
            reasons.append("higher on-grid preparedness reserve")
    if rule.terminal_energy_credit > ref.terminal_energy_credit + 1e-6:
        reasons.append("extra terminal inventory already credited")
    return "; ".join(reasons) or "Tariff timing and storage throughput differ; see component deltas"


def render_rule_report(results: tuple[RuleComparison, ...]) -> str:
    lines = [
        "# M5c solar-aware rules and fair cost comparison: all figures simulated",
        "",
        "Reproduce from `backend/`: `uv run --locked python -m app.engine.rules_report`. "
        "Reference: Monday 2026-06-15, Asia/Karachi, synthetic seed 42, 48-hour weather / "
        "96 dispatch steps, no outages. M4b and occupancy-only baseline controls are unchanged.",
        "",
        "## Accounting and comfort references",
        "",
        "Every strategy keeps its actual gross electricity bill. Comparison cost subtracts "
        "an explicitly estimated inventory credit: max(0, ending stored kWh - initial stored "
        "kWh), above a 1e-6 kWh numerical threshold, times the lowest dated off-peak import "
        "price times discharge efficiency. With default tariffs/efficiency this is about "
        "33.203915 PKR per stored kWh. No off-peak label falls back to the minimum dated "
        "import price. All strategies use the same settings, with editable value override "
        "and multiplier. This is unrealized inventory value, not cash export revenue. "
        "The original lower terminal-SOC feasibility constraint still applies.",
        "",
        "C uses **zero pre-start when O already comfort-matches R**, avoiding needless cooling. "
        "Otherwise it is a separate naive six-hour fixed-pre-start experiment: preferred setpoint "
        "during occupancy and the preceding six hours, restricted to occupied intervals "
        "inside this plan. It has no tariff awareness, setpoint lowering, peak relaxation "
        "or fan cycling; its battery routing is exactly the naive baseline. Lead time is "
        "one editable 360-minute value wherever preparation is needed, never selected by cost. "
        "The zero/six-hour choice is based only on comfort metrics. All references "
        "share initial state, physical models, jobs, weather and cost/credit calculation. "
        "A strict per-zone comfort-match check gates savings versus C; an unmatched reference "
        "is explicitly N/A. This is a commissioning example, not an optimal comfort baseline.",
        "",
        "## Five mode parameter presets: editable estimates",
        "",
        "| Mode | Pre-peak h / lower C | Peak relaxation C | Preferred offset C | "
        "Peak / night SOC % | Grid reserve % | Arbitrage requested |",
        "| --- | --- | ---: | ---: | --- | ---: | --- |",
    ]
    for mode in Mode:
        p = get_mode(mode)
        lines.append(
            f"| {mode.value} | {p.precool_hours:g} / {p.precool_delta_c:g} | "
            f"{p.peak_relaxation_c:g} | {p.preferred_offset_c:g} | "
            f"{100 * p.peak_soc_target:g} / {100 * p.night_soc_target:g} | "
            f"{100 * p.grid_reserve_fraction:g} | {p.allow_grid_arbitrage} |"
        )
    lines += [
        "",
        "## Household solar+battery: simulated five-mode results",
        "",
        "| Mode | Adjusted cost O / C / R | Savings vs O % | Savings vs C % | "
        "Rule bill / credit | Comfort % O / C / R | Rule peak kWh | "
        "Rule cycles | Rule final SOC % |",
        "| --- | --- | ---: | ---: | --- | --- | ---: | ---: | ---: |",
    ]
    for row in results:
        if (
            row.configuration != "Solar + battery"
            or row.rules.scenario.site.site_type != SiteType.HOUSEHOLD
        ):
            continue
        plans = (row.baseline, row.comfort_baseline, row.rules)
        k = row.rules.kpis
        lines.append(
            f"| {row.rules.scenario.mode.value} | "
            f"{_triple(tuple(p.kpis.comparison_cost for p in plans))} | "
            f"{number(row.savings_vs_occupancy_percent)} | "
            f"{number(row.savings_vs_comfort_percent)} | "
            f"{k.electricity_cost:.2f} / {k.terminal_energy_credit:.2f} | "
            f"{_triple(tuple(p.kpis.comfort.comfort_percent for p in plans))} | "
            f"{k.peak_hour_grid_kwh:.3f} | {number(k.battery_equivalent_cycles, 3)} | "
            f"{number(row.rules.intervals[-1].battery_soc_percent)} |"
        )
    for mode in (Mode.BALANCED, Mode.COST_SAVER, Mode.COMFORT_FIRST, Mode.ECO, Mode.OUTAGE_READY):
        rows = tuple(r for r in results if r.rules.scenario.mode == mode)
        if not rows:
            continue
        lines += [
            "",
            f"## {mode.value}: all 24 simulated comparisons",
            "",
            *render_fair_table(rows),
        ]
        wins_o = sum(
            r.savings_vs_occupancy_percent is not None
            and r.rules.kpis.comparison_cost < r.baseline.kpis.comparison_cost - 1e-8
            for r in rows
        )
        wins_c = sum(
            r.savings_vs_comfort_percent is not None
            and r.rules.kpis.comparison_cost < r.comfort_baseline.kpis.comparison_cost - 1e-8
            for r in rows
        )
        matches = sum(r.comfort_matched for r in rows)
        ties_o = sum(
            abs(r.rules.kpis.comparison_cost - r.baseline.kpis.comparison_cost) <= 1e-8
            for r in rows
        )
        ties_c = sum(
            r.comfort_matched
            and abs(r.rules.kpis.comparison_cost - r.comfort_baseline.kpis.comparison_cost) <= 1e-8
            for r in rows
        )
        lines += [
            "",
            f"Cost wins vs O: {wins_o}/{len(rows)}; vs C: {wins_c}/{len(rows)}. "
            f"Comfort-matched comparisons: {matches}/{len(rows)}.",
            f"Wins / ties / losses vs O: {wins_o} / {ties_o} / "
            f"{len(rows) - wins_o - ties_o}; vs C: {wins_c} / {ties_c} / "
            f"{matches - wins_c - ties_c}. Classification uses absolute 1e-8 currency tolerance.",
        ]
    lines += [
        "",
        "## Every rule loss versus comfort-matched C: simulated reasons",
        "",
        "These are observed accounting differences, not preset-specific branches. Component "
        "deltas reconcile exactly: delta import cost - delta export credit + delta demand "
        "cost - delta terminal credit = delta adjusted cost. More cooling or reserve is "
        "not free even at identical occupied band-comfort scores.",
        "",
        "| Mode / preset / assets | Adjusted cost R-C | "
        "Import / export / demand / stock-credit deltas | "
        "Served kWh R-C | Grid kWh R-C | Reason |",
        "| --- | ---: | --- | ---: | ---: | --- |",
    ]
    losses = 0
    unmatched = 0
    for row in results:
        if not row.comfort_matched:
            unmatched += 1
            continue
        ref, k = row.comfort_baseline.kpis, row.rules.kpis
        if k.comparison_cost <= ref.comparison_cost + 1e-8:
            continue
        losses += 1
        lines.append(
            f"| {row.rules.scenario.mode.value} / {row.rules.scenario.site.name} / "
            f"{row.configuration} | {k.comparison_cost - ref.comparison_cost:+.3f} | "
            f"{k.import_cost - ref.import_cost:+.3f} / "
            f"{k.export_credit - ref.export_credit:+.3f} / "
            f"{k.demand_cost - ref.demand_cost:+.3f} / "
            f"{k.terminal_energy_credit - ref.terminal_energy_credit:+.3f} | "
            f"{k.served_load_kwh - ref.served_load_kwh:+.3f} | "
            f"{k.grid_import_kwh - ref.grid_import_kwh:+.3f} | {_loss_reason(row)} |"
        )
    lines += [
        "",
        f"Losses versus C: {losses}/{len(results)}. Unmatched references: {unmatched}.",
        "",
        "## Symmetric gross-bill / terminal-credit audit: all figures simulated",
        "",
        "| Mode / preset / assets | Gross bills O / C / R | Credits O / C / R | "
        "Final stored kWh O / C / R | C lead minutes |",
        "| --- | --- | --- | --- | ---: |",
    ]
    for row in results:
        plans = (row.baseline, row.comfort_baseline, row.rules)
        lines.append(
            f"| {row.rules.scenario.mode.value} / {row.rules.scenario.site.name} / "
            f"{row.configuration} | {_triple(tuple(p.kpis.electricity_cost for p in plans))} | "
            f"{_triple(tuple(p.kpis.terminal_energy_credit for p in plans))} | "
            f"{_triple(tuple(p.intervals[-1].battery_energy_end_kwh for p in plans), 3)} | "
            f"{row.comfort_baseline.reference_prestart_minutes} |"
        )
    lines += [
        "",
        "## Eco versus Cost Saver and the arbitrage fix",
        "",
        "The Cost Saver enabled/disabled check below holds every other control constant. "
        "If those projected adjusted bills are equal, arbitrage cannot explain Eco's lower "
        "household bill; Eco has a longer/deeper pre-cooling window and other declared "
        "setpoint/storage controls. No preset retuning was applied.",
        "",
        "| Mode / preset / assets | Raw enabled / disabled adjusted cost | Arbitrage rejected |",
        "| --- | --- | --- |",
    ]
    for row in results:
        meta = row.rules.rule_metadata
        if meta is None or meta.arbitrage_enabled_comparison_cost is None:
            continue
        if not meta.arbitrage_rejected and not (
            row.configuration == "Solar + battery"
            and row.rules.scenario.site.site_type == SiteType.HOUSEHOLD
        ):
            continue
        lines.append(
            f"| {row.rules.scenario.mode.value} / {row.rules.scenario.site.name} / "
            f"{row.configuration} | {number(meta.arbitrage_enabled_comparison_cost, 6)} / "
            f"{number(meta.arbitrage_disabled_comparison_cost, 6)} | {meta.arbitrage_rejected} |"
        )
    lines += [
        "",
        "The optional-arbitrage guard performs two forecast rollouts of the same rule "
        "policy with only arbitrage toggled. Reject enabled arbitrage if a feasible disabled "
        "rollout has lower inventory-adjusted cost (absolute tolerance 1e-8 currency units) "
        "or better comfort. This is a general marginal-profit rule, not a baseline fallback "
        "or a preset-specific winner selection. Requested/effective settings, raw check costs "
        "and rejections are saved; only the selected physical trajectory is reported. "
        "Other controls may still lose against C; every such case is listed above.",
        "",
        "## Limits and reproducibility",
        "",
        "All jobs, hard bounds, critical service, reserve/outage access and ending SOC >= "
        "initial remain enforced; impossible traces are diagnostics ineligible for savings. "
        "Comfort means unrounded occupied endpoint band scoring, not humidity or perceived "
        "fan benefit. Matching those metrics does not imply identical indoor temperatures "
        "or identical occupant preferences. The six-hour reference is deliberately explicit "
        "and not an optimal commissioning recommendation. Fixed reference tariffs/geometry "
        "remain editable estimates. No M6 optimizer is implemented.",
        "",
        "Exact formulas, tolerances, valuations, reference rules and evidence are in "
        "[ASSUMPTIONS.md](ASSUMPTIONS.md#m5b-fair-cost-comparison). Negative savings, ties and "
        "nonpositive reference-cost denominators are retained or labelled N/A, never forced "
        "into wins.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--solar-audit-output", type=Path)
    parser.add_argument("--previous-costs", type=Path)
    parser.add_argument("--previous-trace", type=Path)
    args = parser.parse_args()
    if args.solar_audit_output is not None and (
        args.previous_costs is None or args.previous_trace is None
    ):
        parser.error("solar audit requires --previous-costs and --previous-trace snapshots")
    results = run_rule_comparisons()
    report = render_rule_report(results)
    if args.output is None:
        print(report)
    else:
        args.output.write_text(report, encoding="utf-8", newline="\n")
    if args.solar_audit_output is not None:
        from app.engine.solar_report import (
            load_previous_costs,
            load_previous_trace,
            render_solar_report,
        )

        args.solar_audit_output.write_text(
            render_solar_report(
                results,
                load_previous_costs(args.previous_costs),
                load_previous_trace(args.previous_trace),
            ),
            encoding="utf-8",
            newline="\n",
        )


if __name__ == "__main__":
    main()
