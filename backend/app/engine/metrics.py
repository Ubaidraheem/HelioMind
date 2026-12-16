"""Accounting from interval output; no modeled savings or comfort is a constant."""

from calendar import monthrange
from collections.abc import Sequence
from math import fsum

from app.domain.models import Scenario, TariffKind
from app.domain.results import KPIReport, MetricsSettings, PlanInterval, ZoneComfortReport
from app.engine.battery import initial_energy
from app.engine.environment.timebase import STEP_HOURS
from app.engine.thermal.comfort import aggregate_comfort, score_comfort


def compute_metrics(
    scenario: Scenario,
    intervals: Sequence[PlanInterval],
    settings: MetricsSettings,
    *,
    feasible: bool,
) -> KPIReport:
    if len(intervals) != 96:
        raise ValueError("daily metrics require 96 intervals")
    site = scenario.site
    tariff = site.tariff
    imported = fsum(x.grid_import_kw * STEP_HOURS for x in intervals)
    exported = fsum(x.solar_export_kw * STEP_HOURS for x in intervals)
    import_cost = fsum(x.grid_import_kw * STEP_HOURS * x.price_per_kwh for x in intervals)
    export_credit = exported * tariff.export_price_per_kwh
    maximum = max(x.grid_import_kw for x in intervals)
    low_prices = [x.price_per_kwh for x in intervals if x.tariff_kind == TariffKind.OFF_PEAK]
    value = settings.terminal_value_per_stored_kwh_override
    if value is None:
        value = (
            min(low_prices or [x.price_per_kwh for x in intervals])
            * site.battery.discharge_efficiency
        )
    value = value * settings.terminal_value_multiplier if site.battery.capacity_kwh else 0.0
    surplus = max(0.0, intervals[-1].battery_energy_end_kwh - initial_energy(site.battery))
    if surplus <= settings.terminal_soc_tolerance_kwh:
        surplus = 0.0
    days = monthrange(scenario.start_date.year, scenario.start_date.month)[1]
    demand = (
        tariff.monthly_demand_charge_per_kw
        * max(tariff.prior_month_to_date_peak_kw, maximum)
        / days
    )
    potential = fsum(x.solar_potential_kw * STEP_HOURS for x in intervals)
    direct = fsum(x.solar_to_load_kw * STEP_HOURS for x in intervals)
    charge = fsum(x.solar_to_battery_kw * STEP_HOURS for x in intervals)
    throughput = fsum(
        (
            site.battery.charge_efficiency * x.battery_charge_kw
            + x.battery_discharge_kw / site.battery.discharge_efficiency
        )
        * STEP_HOURS
        for x in intervals
    )
    zones = tuple(
        ZoneComfortReport(
            zone_id=zone.id,
            comfort=score_comfort(
                tuple(
                    next(z for z in x.zones if z.zone_id == zone.id).indoor_temperature_c
                    for x in intervals
                ),
                tuple(next(z for z in x.zones if z.zone_id == zone.id).occupied for x in intervals),
                zone.comfort,
            ),
        )
        for zone in site.zones
    )
    return KPIReport(
        currency=tariff.currency,
        valid_for_comparison=feasible,
        import_cost=import_cost,
        export_credit=export_credit,
        demand_cost=demand,
        electricity_cost=import_cost - export_credit + demand,
        terminal_surplus_kwh=surplus,
        terminal_value_per_stored_kwh=value,
        terminal_energy_credit=surplus * value,
        battery_wear_cost=site.battery.wear_cost_per_kwh
        * fsum((x.battery_charge_kw + x.battery_discharge_kw) * STEP_HOURS for x in intervals),
        grid_import_kwh=imported,
        grid_export_kwh=exported,
        peak_hour_grid_kwh=fsum(
            x.grid_import_kw * STEP_HOURS for x in intervals if x.tariff_kind == TariffKind.PEAK
        ),
        max_grid_kw=maximum,
        solar_potential_kwh=potential,
        solar_direct_kwh=direct,
        solar_charge_kwh=charge,
        solar_curtailed_kwh=fsum(x.solar_curtailed_kw * STEP_HOURS for x in intervals),
        solar_self_consumption_percent=min(100.0, 100 * (direct + charge) / potential)
        if potential
        else None,
        battery_internal_throughput_kwh=throughput,
        battery_equivalent_cycles=throughput / (2 * site.battery.capacity_kwh)
        if site.battery.capacity_kwh
        else None,
        grid_carbon_kg=imported * settings.grid_emission_factor_kg_per_kwh,
        served_load_kwh=fsum(x.served_load_kw * STEP_HOURS for x in intervals),
        critical_unserved_kwh=fsum(x.critical_shortfall_kw * STEP_HOURS for x in intervals),
        comfort=aggregate_comfort(tuple(z.comfort for z in zones)),
        zone_comfort=zones,
    )


def simulated_savings_percent(reference: KPIReport, candidate: KPIReport) -> float | None:
    """Inventory-adjusted savings; undefined for nonpositive/infeasible references."""
    if (
        not reference.valid_for_comparison
        or not candidate.valid_for_comparison
        or reference.comparison_cost <= 0
    ):
        return None
    if reference.currency != candidate.currency:
        raise ValueError("savings require the same currency")
    return 100 * (reference.comparison_cost - candidate.comparison_cost) / reference.comparison_cost
