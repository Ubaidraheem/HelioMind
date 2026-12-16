"""Offline reproducible M4 preset comparisons and sizing diagnostics."""

import argparse
from datetime import UTC, date, datetime
from math import ceil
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
        "# M4 simulated baseline results",
        "",
        "Reproduce from `backend/`: `uv run --locked python -m app.engine.baseline_report`.",
        "",
        "Reference: Monday 2026-06-15, Asia/Karachi, seeded synthetic 48-hour weather (seed 42), "
        "96 decision intervals, no outages, unchanged M1 presets/catalog. This is an offline "
        "simulation example, not a calibrated building prediction or a savings claim. "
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
        "Every preset is below the 95% comfort goal. No defaults have been retuned. "
        "The table below separates startup delay from sustained capacity: an occupied start "
        "above the ceiling reveals warm-up before AC starts; peak steady cooling at preferred "
        "temperature includes envelope, background, occupied, served-appliance and solar heat. "
        "This is a sizing diagnostic, not the much larger first-step pull-down request.",
        "",
        "| Preset / zone | Comfort % | Unmet °C·h | Warm occupancy starts / total | "
        "Installed cooling kW | "
        "Peak steady preferred kW | Proposed cooling kW if current envelope is retained |",
        "| --- | ---: | ---: | --- | ---: | ---: | ---: |",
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
            proposed = max(capacity, ceil(steady * 1.15 * 2) / 2)
            lines.append(
                f"| {site.name} / {zone.name} | {report.comfort_percent:.2f} | "
                f"{report.unmet_degree_hours:.3f} | {hot_starts}/{len(starts)} | "
                f"{capacity:.2f} | {steady:.2f} | {proposed:.2f} |"
            )
    lines += [
        "",
        "## Proposals requiring approval",
        "",
        "1. **Capacity:** if the current envelope/gain estimates are retained, consider the "
        "per-zone cooling capacities above: round 115% of the occupied peak steady preferred "
        "load up to 0.5 kW, never below existing capacity. The 15% headroom is a proposed "
        "estimate for recovery; it does not guarantee a pull-down time or 95% comfort. "
        "Keep COP unchanged initially and recompute rated electrical watts from capacity/COP. "
        "Review inverter/battery sizing after rerunning the revised cooling loads.",
        "2. **Envelope calibration:** retain existing R/C until measured. Their current R "
        "values 1.2–2.5 °C/kW imply envelope conductance 400–833 W/K per zone. "
        "They are very leaky for small rooms and may explain excessive simulated cooling "
        "needs. Before purchasing equipment, propose a calibration experiment at R = 4.0 °C/kW "
        "for the household/apartment/clinic/office zones, R = 3.0 for school classrooms, and "
        "R = 2.0 for the hall, holding C and gains fixed. These are specific **unapproved "
        "what-if values**, not new defaults or measurements. Fit R, C and solar gains against "
        "indoor/outdoor measurements before selecting replacement defaults.",
        "3. **Occupancy startup:** test a separate operator variant that starts cooling "
        "60 minutes before occupied windows at the preferred setpoint (90 minutes for school "
        "classrooms/hall), without lowering it. Early cooling adds accounted energy and can "
        "reduce startup discomfort; it cannot fix sustained undersizing. This would change "
        "the approved occupancy-only baseline policy, so it needs approval and must remain "
        "a separately labelled variant. No pre-start or pre-cooling was used in these results.",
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
