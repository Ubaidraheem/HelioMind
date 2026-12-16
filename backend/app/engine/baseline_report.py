"""Offline reproducible M4 preset comparisons and sizing diagnostics."""

import argparse
from datetime import UTC, date, datetime
from pathlib import Path

from app.domain.models import Battery, Scenario, SolarArray
from app.domain.presets import list_presets
from app.domain.results import PlanResult
from app.domain.weather import WeatherRequest
from app.engine.baseline import simulate_baseline
from app.engine.environment.weather import generate_synthetic_weather

REFERENCE_DATE = date(2026, 6, 15)


def run_preset_comparisons() -> tuple[tuple[str, PlanResult], ...]:
    results: list[tuple[str, PlanResult]] = []
    for preset in list_presets():
        weather = generate_synthetic_weather(
            WeatherRequest(location=preset.location, start_date=REFERENCE_DATE, days=2, seed=42),
            retrieved_at=datetime(2026, 6, 15, tzinfo=UTC),
        )
        for label, solar, battery in (
            ("Grid only", SolarArray(), Battery()),
            ("Solar only", preset.solar, Battery()),
            ("Battery only", SolarArray(), preset.battery),
            ("Solar + battery", preset.solar, preset.battery),
        ):
            site = preset.with_updates(
                solar=solar,
                battery=battery,
                inverter_ac_limit_kw=preset.inverter_ac_limit_kw
                if solar.capacity_kw or battery.capacity_kwh
                else 0.0,
            )
            scenario = Scenario(id=site.id, name=site.name, site=site, start_date=REFERENCE_DATE)
            results.append((label, simulate_baseline(scenario, weather)))
    return tuple(results)


def render_report(results: tuple[tuple[str, PlanResult], ...]) -> str:
    lines = [
        "# M4b simulated baseline results after approved preset calibration",
        "",
        "Reproduce from `backend/`: `uv run --locked python -m app.engine.baseline_report`.",
        "",
        "Reference: Monday 2026-06-15, Asia/Karachi, seeded synthetic 48-hour weather (seed 42), "
        "96 decision intervals, no outages, user-approved M4b AC/envelope estimates. "
        "All other preset/catalog inputs and the baseline operator are unchanged. This is an "
        "offline archetype simulation, not a measured building calibration or savings claim. "
        "All costs are simulated PKR/day, including actual terminal-restoration charging and "
        "prorated demand cost (default demand tariff zero). Net metering is disabled by default.",
        "",
        "PV/battery capacities and inverter ratings retain each preset's approved values "
        "when present. Absent assets have zero capacity/power; no-asset cases use no inverter. "
        "Identical shared appliance schedules and occupied preferred-setpoint control apply "
        "to all four configurations. Grid bypass supplies remaining load, so asset removal "
        "changes the bill, not comfort, on this grid-available reference day.",
        "",
        "Self-consumption = 100 × (direct PV + PV charged into storage) / potential PV energy; "
        "curtailment stays in the denominator and later storage losses are not deducted. "
        "N/A means zero potential PV. Comfort uses unrounded occupied interval-end temperatures. "
        "Comfort % and unmet degree-hours must always accompany costs.",
        "",
        "| Preset | Configuration | Cost PKR | Comfort % | Unmet °C·h | "
        "PV self-use % | End SOC % | Feasible |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for label, result in results:
        k = result.kpis
        sc = k.solar_self_consumption_percent
        soc = result.intervals[-1].battery_soc_percent
        comfort = k.comfort.comfort_percent
        sc_text = "N/A" if sc is None else f"{sc:.2f}"
        soc_text = "N/A" if soc is None else f"{soc:.6f}"
        lines.append(
            f"| {result.scenario.site.name} | {label} | {k.electricity_cost:.2f} | "
            f"{comfort:.2f} | {k.comfort.unmet_degree_hours:.3f} | "
            f"{sc_text} | {soc_text} | {'yes' if not result.issues else 'NO'} |"
        )
    lines += [
        "",
        "## Comfort and sizing check",
        "",
        "The baseline comfort target is roughly 85–95%; values outside it remain visible. "
        "Only the approved AC capacities and envelope R values were changed. "
        "No score-driven retuning, baseline pre-start or pre-cooling was added. "
        "The table below separates startup delay from sustained capacity: an occupied start "
        "above the ceiling reveals warm-up before AC starts; peak steady cooling at preferred "
        "temperature includes envelope, background, occupied, served-appliance and solar heat. "
        "This is a sizing diagnostic, not the much larger first-step pull-down request.",
        "",
        "| Preset / zone | Comfort % | Unmet °C·h | Warm occupancy starts / total | "
        "Installed cooling kW | "
        "Peak steady preferred kW | Occupied violating intervals |",
        "| --- | ---: | ---: | --- | ---: | ---: | --- |",
    ]
    for label, result in results:
        if label != "Solar + battery":
            continue
        site = result.scenario.site
        for zone in site.zones:
            trajectory = [
                next(z for z in x.zones if z.zone_id == zone.id) for x in result.intervals
            ]
            report = next(z.comfort for z in result.kpis.zone_comfort if z.zone_id == zone.id)
            starts = [
                z
                for i, z in enumerate(trajectory)
                if z.occupied and (i == 0 or not trajectory[i - 1].occupied)
            ]
            hot_starts = sum(z.start_temperature_c > zone.comfort.maximum_c for z in starts)
            capacity = sum(
                g.ac.cooling_capacity_kw * g.count
                for g in site.appliances
                if g.zone_id == zone.id and g.ac is not None
            )
            steady = max(
                (
                    max(
                        0.0,
                        (result.weather.temperature_c[i] - zone.comfort.preferred_c)
                        / zone.thermal.resistance_c_per_kw
                        + z.internal_gain_kw
                        + z.solar_gain_kw,
                    )
                    for i, z in enumerate(trajectory)
                    if z.occupied
                ),
                default=0.0,
            )
            lines.append(
                f"| {site.name} / {zone.name} | {report.comfort_percent:.2f} | "
                f"{report.unmet_degree_hours:.3f} | {hot_starts}/{len(starts)} | "
                f"{capacity:.2f} | {steady:.2f} | "
                f"{report.violating_intervals}/{report.occupied_intervals} |"
            )
    lines += [
        "",
        "## Calibration target and interpretation",
        "",
        "[M4b assumptions](ASSUMPTIONS.md#m4b-approved-preset-calibration) record every old/new "
        "value, floor-area and insulation/window plausibility assumptions, primary references, "
        "and limits. The previous capacity proposals assumed the old envelope was retained. "
        "Applying both approved changes increases capacity relative to steady sensible load; "
        "a 100% dry-bulb score is therefore possible. It is not evidence of realistic humidity "
        "control or calibrated clinical/classroom conditions. No artificial discomfort is added.",
        "",
        "Household/apartment remain below target because evening occupancy begins after a "
        "long AC-off interval; warm walls represented by unchanged thermal capacitance require "
        "hours to recover. School/clinic can exceed target because their early morning starts "
        "are cooler and the approved equipment removes their sensible gains rapidly. Office "
        "startup causes a small remaining violation; the intermittently occupied hall can "
        "remain in range. Per-zone startup/capacity data above expose these mechanisms.",
        "",
        "Separate labelled experiment only: **EXPERIMENT_ONLY_PRESTART** would enable preferred-"
        "setpoint cooling 60 minutes before occupancy (90 minutes for classrooms/hall). "
        "It is not implemented or included in the baseline or these tables; it remains "
        "separate from baseline and is not an M5/optimizer implementation.",
        "",
        "| Preset | Comfort % | Relative to 85–95% baseline target |",
        "| --- | ---: | --- |",
    ]
    combined = tuple(r for label, r in results if label == "Solar + battery")
    for result in combined:
        comfort = result.kpis.comfort.comfort_percent
        status = (
            "N/A"
            if comfort is None
            else "below target"
            if comfort < 85
            else "above target"
            if comfort > 95
            else "within target"
        )
        lines.append(f"| {result.scenario.site.name} | {comfort:.2f} | {status} |")
    lines += [
        "",
        "## Solar, grid and storage reconciliation (solar + battery)",
        "",
        "| Preset | Served load kWh | PV potential kWh | PV direct kWh | PV charge kWh | "
        "PV curtailed kWh | Grid import kWh | Final stored kWh |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for result in combined:
        k = result.kpis
        lines.append(
            f"| {result.scenario.site.name} | {k.served_load_kwh:.3f} | "
            f"{k.solar_potential_kwh:.3f} | {k.solar_direct_kwh:.3f} | "
            f"{k.solar_charge_kwh:.3f} | {k.solar_curtailed_kwh:.3f} | "
            f"{k.grid_import_kwh:.3f} | {result.intervals[-1].battery_energy_end_kwh:.3f} |"
        )
    zero_bills = sum(result.kpis.electricity_cost == 0.0 for _, result in results)
    lines += [
        "",
        f"Zero-cost configurations in this report: **{zero_bills}/{len(results)}**. "
        "The earlier M4 school zero-cost day does not carry over: stronger cooling now serves "
        "previously unmet thermal demand, raising load and grid purchases despite improved "
        "insulation. Lower degree-hours can therefore accompany a higher bill.",
        "",
        "100% PV self-consumption means every potential PV kWh goes directly to loads or "
        "into storage, with no curtailment/export. It does not mean 100% solar-powered loads, "
        "zero grid imports or zero storage losses. School/clinic/office imports remain "
        "visible above. PV charge is measured before battery losses; final storage is not "
        "credited to the bill. Rounded displayed values can differ slightly when summed.",
        "",
        "## Interpretation and limits",
        "",
        "Battery-only bills can exceed grid-only bills: the naive operator discharges without "
        "price awareness, then pays the current tariff and round-trip losses to restore SOC. "
        "A zero bill (for example an oversized solar/storage reference) is a calculated result; "
        "savings percentages against a zero/nonpositive reference are N/A. End SOC may exceed "
        "initial SOC when surplus solar remains stored; stored surplus receives no bill credit. "
        "The output records per-zone comfort, 96 reasons/explanations, all flows, and feasibility. "
        "Infeasible runs retain diagnostic costs/temperatures but are ineligible "
        "for savings comparisons.",
        "",
    ]
    # Keep the original gross-bill diagnostic, then show both fair references in this report too.
    from app.engine.fair_comparison import compare_baseline, render_fair_table

    comparisons = tuple(compare_baseline(result, label) for label, result in results)
    lines += [
        "",
        "## M5b Balanced fairness comparison: all figures simulated",
        "",
        "The original table above retains actual gross bills and baseline thermal control. "
        "The comparison below applies identical terminal inventory valuation to O, C and R. "
        "Surplus value is not cash bill revenue. The complete five-mode gross/credit audit "
        "and every comfort-reference loss are in [M5_RULES_REPORT.md](M5_RULES_REPORT.md).",
        "",
        *render_fair_table(comparisons),
        "",
    ]
    lines += [
        "| Preset / assets | Gross bills O / C / R | Inventory credits O / C / R | "
        "C lead minutes |",
        "| --- | --- | --- | ---: |",
    ]
    for row in comparisons:
        plans = (row.baseline, row.comfort_baseline, row.rules)
        bills = " / ".join(f"{p.kpis.electricity_cost:.2f}" for p in plans)
        credits = " / ".join(f"{p.kpis.terminal_energy_credit:.2f}" for p in plans)
        lines.append(
            f"| {row.rules.scenario.site.name} / {row.configuration} | {bills} | {credits} | "
            f"{row.comfort_baseline.reference_prestart_minutes} |"
        )
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Write UTF-8 Markdown to this explicit path")
    args = parser.parse_args()
    report = render_report(run_preset_comparisons())
    if args.output is not None:
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report)


if __name__ == "__main__":
    main()
