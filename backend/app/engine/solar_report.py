"""Reproducible M5c acceptance and interval evidence from recorded M5b simulations."""

from datetime import date
from math import fsum
from pathlib import Path

from pydantic import BaseModel

from app.domain.models import AC_KINDS, Mode, SiteType
from app.engine.fair_comparison import RuleComparison


class PreviousCost(BaseModel):
    mode: Mode
    site_id: str
    configuration: str
    original_cost: float
    reference_cost: float
    rules_cost: float


class PreviousCosts(BaseModel):
    source_commit: str
    seed: int
    date: date
    rows: tuple[PreviousCost, ...]


class PreviousZone(BaseModel):
    zone_id: str
    setpoint_c: float | None
    indoor_temperature_c: float
    electrical_kw: float


class PreviousInterval(BaseModel):
    index: int
    time: str
    solar_kw: float
    forecast_load_kw: float
    old_grid_kw: float
    old_solar_load_kw: float
    old_charge_kw: float
    old_soc: float
    old_curtailed_kw: float
    old_actions: tuple[str, ...]
    old_zones: tuple[PreviousZone, ...]


class PreviousTrace(BaseModel):
    source_commit: str
    intervals: tuple[PreviousInterval, ...]


def load_previous_costs(path: Path) -> PreviousCosts:
    return PreviousCosts.model_validate_json(path.read_text(encoding="utf-8"))


def load_previous_trace(path: Path) -> PreviousTrace:
    return PreviousTrace.model_validate_json(path.read_text(encoding="utf-8"))


def solar_acceptance_cases(rows: tuple[RuleComparison, ...]) -> tuple[RuleComparison, ...]:
    return tuple(
        row
        for row in rows
        if row.rules.scenario.mode in (Mode.COST_SAVER, Mode.BALANCED, Mode.ECO)
        and row.configuration in ("Solar only", "Solar + battery")
    )


def previous_wins(previous: PreviousCosts) -> tuple[PreviousCost, ...]:
    # Protect a previous win against either labelled reference, not only C.
    return tuple(
        row
        for row in previous.rows
        if row.rules_cost < max(row.original_cost, row.reference_cost) - 1e-8
    )


def render_solar_report(
    rows: tuple[RuleComparison, ...], previous: PreviousCosts, trace: PreviousTrace
) -> str:
    lookup = {(r.rules.scenario.mode, r.rules.scenario.site.id, r.configuration): r for r in rows}
    acceptance = solar_acceptance_cases(rows)
    misses = tuple(
        r
        for r in acceptance
        if not r.comfort_matched
        or r.rules.kpis.comfort.comfort_percent != 100
        or r.rules.kpis.comparison_cost > r.comfort_baseline.kpis.comparison_cost * 1.02 + 1e-8
    )
    wins = previous_wins(previous)
    regressions = tuple(
        old
        for old in wins
        if lookup[old.mode, old.site_id, old.configuration].rules.kpis.comparison_cost
        > old.rules_cost * 1.01 + 1e-8
    )
    household = next(
        r
        for r in rows
        if r.rules.scenario.mode == Mode.BALANCED
        and r.rules.scenario.site.site_type == SiteType.HOUSEHOLD
        and r.configuration == "Solar + battery"
    )
    lines = [
        "# M5c solar-aware pre-cooling: all figures simulated",
        "",
        f"Before: recorded simulations from `{previous.source_commit}`, seed {previous.seed}, "
        f"{previous.date}. After: current code with the same weather, presets, models, "
        "appliance jobs, original and comfort references, and inventory valuation. "
        "The historical JSON fixtures are evidence and test inputs only; the controller "
        "never reads them. No preset calibration, LP or baseline cost selection is used.",
        "",
        "## Diagnosis and general correction",
        "",
        "M5b's fixed peak-only window ignored earlier solar even after storage filled. "
        "Household Balanced opened its window at 15:00 for the 18:00 peak; C started the "
        "living room at 11:00 for 17:00 occupancy. A full-SOC gate and protected peak floor "
        "then competed with late thermal pull-down. Lowering the target more deeply did "
        "not compensate for insufficient cooling time. The forecast peak hold also "
        "ignored replenishment from later solar, causing avoidable current imports.",
        "",
        "The new solar opportunity window is min(24, -R*C*ln(retention)) hours before "
        "the next occupied interval inside today's plan, default retention 0.5. It can "
        "start before the fixed peak window and does not require full SOC. The shared "
        "forecast-surplus budget is allocated across zones and never includes protected "
        "battery power in a solar opportunity. Setpoint depth stays in the existing mode "
        "and comfort band. Future recharge reduces only the optional peak hold; configured "
        "reserve, outage protection and physical terminal floors remain intact.",
        "",
        "Optional thermal actions receive a forecast cost/comfort check with those actions "
        "disabled. The combined new thermal/recharge policy also receives the same check "
        "against the existing rule controller with both options disabled, preventing "
        "harmful interactions. The M5b arbitrage check still applies. These are bounded "
        "deterministic rule rollouts, sharing all models and jobs; neither reference's "
        "cost nor any preset identifier chooses the result. Ties retain requested settings. "
        "Only one complete physical trajectory is selected. Flags, both costs and rejection "
        "reasons are saved with results.",
        "",
        "## Acceptance and previous-win checks",
        "",
        f"Solar cases inside the 2% cost ceiling with 100% comfort: "
        f"{len(acceptance) - len(misses)}/{len(acceptance)}. "
        f"Previous wins protected within 1%: {len(wins) - len(regressions)}/{len(wins)}. "
        "A previous win means lower adjusted cost than either O or C in M5b. "
        "Absolute classification/roundoff tolerance is 1e-8 currency units.",
        "",
        "| Mode / preset / assets | Reference C cost | Rule cost | Cost gap % | Comfort % |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for row in acceptance:
        reference_kpi, rule_kpi = row.comfort_baseline.kpis, row.rules.kpis
        gap = (
            100
            * (rule_kpi.comparison_cost - reference_kpi.comparison_cost)
            / reference_kpi.comparison_cost
        )
        lines.append(
            f"| {row.rules.scenario.mode.value} / {row.rules.scenario.site.name} / "
            f"{row.configuration} | {reference_kpi.comparison_cost:.6f} | "
            f"{rule_kpi.comparison_cost:.6f} | {gap:+.4f} | {rule_kpi.comfort.comfort_percent} |"
        )
    lines += [
        "",
        "| Previous winning mode / preset / assets | M5b cost | M5c cost | Change % |",
        "| --- | ---: | ---: | ---: |",
    ]
    for previous_win in wins:
        current = lookup[
            previous_win.mode, previous_win.site_id, previous_win.configuration
        ].rules.kpis.comparison_cost
        change = 100 * (current - previous_win.rules_cost) / previous_win.rules_cost
        lines.append(
            f"| {previous_win.mode.value} / {previous_win.site_id} / "
            f"{previous_win.configuration} | "
            f"{previous_win.rules_cost:.6f} | {current:.6f} | {change:+.4f} |"
        )
    lines += [
        "",
        "## Household/Both interval evidence: Balanced, before / after / reference C",
        "",
        "All 96 intervals are shown. Costs are actual import power times 0.25 hours times "
        "the dated tariff; the main report separately audits terminal credits. Temperatures "
        "are physical interval endpoints. SOC is interval-end percent. Setpoints are living "
        "room, bedroom; `off` means no thermostat request. PV curtailment and grid columns "
        "show why a colder target at a later time does not recover lost solar.",
        "",
        "| Time | PV kW | Grid kW before / after / C | SOC % before / after / C | "
        "Curtailed kW before / after / C | Living C before / after / C | "
        "Bedroom C before / after / C | Setpoints before -> after | New actions |",
        "| --- | ---: | --- | --- | --- | --- | --- | --- | --- |",
    ]
    old_thermal_pv: list[float] = []
    new_thermal_pv: list[float] = []
    ref_thermal_pv: list[float] = []
    for old, new, ref in zip(
        trace.intervals,
        household.rules.intervals,
        household.comfort_baseline.intervals,
        strict=True,
    ):
        non_ac = fsum(a.served_kw for a in ref.appliances if a.kind not in AC_KINDS)
        # Conservative AC allocation: all non-AC and occupied AC receive PV first.
        occupied = {z.zone_id: z.occupied for z in new.zones}
        for points, solar, zones in (
            (old_thermal_pv, old.old_solar_load_kw, old.old_zones),
            (new_thermal_pv, new.solar_to_load_kw, new.zones),
            (ref_thermal_pv, ref.solar_to_load_kw, ref.zones),
        ):
            empty = fsum(z.electrical_kw for z in zones if not occupied[z.zone_id])
            live = fsum(z.electrical_kw for z in zones if occupied[z.zone_id])
            points.append(max(0.0, min(empty, solar - non_ac - live)) * 0.25)

        def point(value: float | None) -> str:
            return "off" if value is None else f"{value:.2f}"

        temperature_strings = [
            " / ".join(
                f"{value:.2f}"
                for value in (
                    old.old_zones[index].indoor_temperature_c,
                    new.zones[index].indoor_temperature_c,
                    ref.zones[index].indoor_temperature_c,
                )
            )
            for index in range(2)
        ]

        lines.append(
            f"| {old.time} | {old.solar_kw:.3f} | {old.old_grid_kw:.3f} / "
            f"{new.grid_import_kw:.3f} / {ref.grid_import_kw:.3f} | "
            f"{old.old_soc:.2f} / {new.battery_soc_percent:.2f} / {ref.battery_soc_percent:.2f} | "
            f"{old.old_curtailed_kw:.3f} / {new.solar_curtailed_kw:.3f} / "
            f"{ref.solar_curtailed_kw:.3f} | {temperature_strings[0]} | {temperature_strings[1]} | "
            f"{', '.join(point(z.setpoint_c) for z in old.old_zones)} -> "
            f"{', '.join(point(z.setpoint_c) for z in new.zones)} | "
            f"{', '.join(new.action_codes)} |"
        )
    lines += [
        "",
        "Conservative PV-to-unoccupied-AC allocation (non-AC and occupied AC first), "
        f"before / after / C: {fsum(old_thermal_pv):.6f} / "
        f"{fsum(new_thermal_pv):.6f} / {fsum(ref_thermal_pv):.6f} kWh. "
        "This is an explicit shared-bus allocation convention, not a measured appliance meter. "
        "During this reference day's PV hours non-AC service is identical across strategies.",
        "",
        "## Optional-rule audit: all figures simulated",
        "",
        "Costs are enabled / disabled. Thermal costs belong to the selected reserve/arbitrage "
        "branch; combined-policy costs also include its marginal checks. The final selected "
        "trajectory can retain the original hold when releasing it is not economical.",
        "",
        "| Mode / preset / assets | Thermal costs | Thermal rejected | "
        "Combined-policy costs | Combined policy rejected |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        meta = row.rules.rule_metadata
        if meta is None or meta.solar_policy_enabled_comparison_cost is None:
            continue
        lines.append(
            f"| {row.rules.scenario.mode.value} / {row.rules.scenario.site.name} / "
            f"{row.configuration} | {meta.solar_enabled_comparison_cost} / "
            f"{meta.solar_disabled_comparison_cost} | {meta.solar_precooling_rejected} | "
            f"{meta.solar_policy_enabled_comparison_cost:.6f} / "
            f"{meta.solar_policy_disabled_comparison_cost:.6f} | {meta.solar_policy_rejected} |"
        )
    if misses or regressions:
        lines += ["", "## Unmet acceptance checks and interval evidence", ""]
        for row in misses:
            lines.append(
                f"{row.rules.scenario.mode.value} / {row.rules.scenario.site.name} / "
                f"{row.configuration}: cost or comfort target missed; the following "
                "intervals show additional grid imports."
            )
            for rule, ref in zip(row.rules.intervals, row.comfort_baseline.intervals, strict=True):
                if rule.grid_import_kw > ref.grid_import_kw + 1e-8:
                    lines.append(
                        f"- {rule.starts_at.isoformat()}: Rules/C grid "
                        f"{rule.grid_import_kw:.6f}/{ref.grid_import_kw:.6f} kW, "
                        f"price {rule.price_per_kwh}; {rule.explanation}"
                    )
        for missed_previous in regressions:
            lines.append(
                f"Previous-win regression: {missed_previous.mode.value}/"
                f"{missed_previous.site_id}/{missed_previous.configuration}"
            )
    lines += [
        "",
        "Full mode tables, both savings columns, comfort/DH, peak energy, cycles, every "
        "remaining reference loss and gross/credit accounting are in [M5_RULES_REPORT.md]"
        "(M5_RULES_REPORT.md). Figures are simulated, not a general guarantee for other weather "
        "or buildings. Safety/critical loads remain hard constraints and comfort stays soft "
        "and explicitly scored. No actual or forecast physics is clipped to pass these checks.",
        "",
    ]
    return "\n".join(lines)
