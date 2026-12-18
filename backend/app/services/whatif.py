"""Counterfactual asset and comfort overrides with shared physical accounting."""

from pydantic import ValidationError

from app.api.errors import invalid
from app.api.explore_schemas import (
    M11_ASSUMPTIONS_VERSION,
    MetricDelta,
    Overrides,
    WhatIfRequest,
    WhatIfResponse,
)
from app.api.schemas import StrategySummary
from app.domain.models import Site, TariffKind
from app.services.simulation import SimulationService, input_hash, metadata

ABSENT_BATTERY_C_RATE = 0.3

ASSET_ASSUMPTION = (
    "Existing battery power limits and inverter rating stay fixed. New battery power is "
    "0.3 kW/kWh when starting without battery power. A previously absent inverter is "
    "sized to the greater of solar capacity and battery charge or discharge power."
)


def override_site(site: Site, change: Overrides) -> Site:
    battery = site.battery
    solar = site.solar
    tariff = site.tariff
    if change.battery_kwh is not None and change.battery_kwh != battery.capacity_kwh:
        size = change.battery_kwh
        new_power = size * ABSENT_BATTERY_C_RATE
        battery = battery.with_updates(
            capacity_kwh=size,
            max_charge_kw=(battery.max_charge_kw if battery.capacity_kwh else new_power)
            if size
            else 0.0,
            max_discharge_kw=(battery.max_discharge_kw if battery.capacity_kwh else new_power)
            if size
            else 0.0,
        )
    if change.solar_kw is not None:
        solar = solar.with_updates(capacity_kw=change.solar_kw)
    if change.peak_price is not None:
        tariff = tariff.with_updates(
            **{
                day: tuple(
                    period.with_updates(price_per_kwh=change.peak_price)
                    if period.kind is TariffKind.PEAK
                    else period
                    for period in periods
                )
                for day, periods in (("weekday", tariff.weekday), ("weekend", tariff.weekend))
            }
        )
    zones = (
        site.zones
        if change.comfort is None
        else tuple(zone.with_updates(comfort=change.comfort) for zone in site.zones)
    )
    inverter = site.inverter_ac_limit_kw or max(
        solar.capacity_kw, battery.max_charge_kw, battery.max_discharge_kw
    )
    return site.with_updates(
        solar=solar, battery=battery, tariff=tariff, zones=zones, inverter_ac_limit_kw=inverter
    )


def optional_delta(before: float | None, after: float | None) -> float | None:
    return None if before is None or after is None else after - before


def metrics_delta(before: StrategySummary, after: StrategySummary) -> MetricDelta:
    return MetricDelta(
        gross_bill=after.gross_bill - before.gross_bill,
        inventory_credit=after.inventory_credit - before.inventory_credit,
        adjusted_cost=after.adjusted_cost - before.adjusted_cost,
        comfort_percentage=optional_delta(before.comfort_percentage, after.comfort_percentage),
        unmet_degree_hours=after.unmet_degree_hours - before.unmet_degree_hours,
        peak_hour_grid_kwh=after.peak_hour_grid_kwh - before.peak_hour_grid_kwh,
        battery_cycles=optional_delta(before.battery_cycles, after.battery_cycles),
    )


def whatif(payload: WhatIfRequest, service: SimulationService) -> WhatIfResponse:
    inputs = service.resolve(payload.request)
    try:
        scenario = inputs.scenario.with_updates(
            site=override_site(inputs.scenario.site, payload.overrides)
        )
    except ValidationError as exc:
        raise invalid("overrides", "Overrides produced an invalid site.") from exc
    changed = inputs.with_updates(scenario=scenario)
    before, original_hit = service.selected_plans(inputs, payload.strategy)
    key = input_hash(changed)
    if key == input_hash(inputs):
        after, hit = before, original_hit
    else:
        after, hit = service.selected_plans(changed, payload.strategy)
    original = {
        name: StrategySummary.model_validate(item.model_dump(exclude={"plan"}))
        for name, item in before.items()
    }
    results = {
        name: StrategySummary.model_validate(item.model_dump(exclude={"plan"}))
        for name, item in after.items()
    }
    return WhatIfResponse(
        metadata=metadata(changed, "whatif", key).with_updates(
            assumptions_version=M11_ASSUMPTIONS_VERSION,
            fallback=any(item.fallback for item in (*original.values(), *results.values())),
        ),
        assumptions=(
            "Deltas are modified minus original for the same strategy. Weather, date and seed "
            "are held fixed. The baseline uses the same inputs as its paired strategy.",
            "Comfort overrides apply one band to all zones and reset the day-start temperature "
            "to the new preferred setpoint under the shared simulation conventions.",
            ASSET_ASSUMPTION,
            "Gross bills and inventory-adjusted costs are separate. Comparing a cheaper run "
            "still requires checking comfort and feasibility.",
        ),
        original=original,
        results=results,
        deltas={name: metrics_delta(original[name], item) for name, item in results.items()},
        cache_hit=hit,
    )
