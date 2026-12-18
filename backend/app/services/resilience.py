"""Counterfactual islanded continuation from the selected plan's physical state."""

from datetime import datetime
from math import fsum

from app.api.explore_schemas import (
    M11_ASSUMPTIONS_VERSION,
    OutagePoint,
    ResilienceRequest,
    ResilienceResponse,
    Survival,
)
from app.api.schemas import ResolvedInputs
from app.domain.models import AC_KINDS, Site
from app.domain.results import ApplianceInterval, PlanResult
from app.engine.battery import battery_limits, energy_bounds
from app.engine.dispatch import route_energy
from app.engine.environment.solar import generate_solar
from app.engine.environment.timebase import STEP_HOURS
from app.engine.thermal.simulation import ThermalInterval, occupied_at, simulate_zone_step
from app.engine.validation import AUDIT_TOLERANCE
from app.services.simulation import SimulationService, input_hash, metadata

REASONS = {
    "INVERTER_LIMIT": "The hybrid inverter cannot supply all requested load.",
    "BATTERY_RESERVE": "Usable battery energy reached the physical reserve or was "
    "insufficient for the full interval. The on-grid reserve was available.",
    "BATTERY_POWER_LIMIT": "The battery discharge power limit restricts supply.",
    "NO_STORAGE": "Available solar was insufficient and there is no installed storage.",
    "CRITICAL_SHORTFALL": "Critical electrical demand could not be fully served.",
    "AC_CAPACITY_LIMIT": "Available AC capacity cannot hold the occupied ceiling.",
    "COMFORT_CEILING": "An occupied zone reached the outage already above its ceiling "
    "or exceeded the ceiling during it.",
}


def supply_reasons(site: Site, energy: float, solar: float, demand: float) -> list[str]:
    limits = battery_limits(site.battery, energy, grid_available=False)
    reasons = []
    if site.inverter_ac_limit_kw < demand - AUDIT_TOLERANCE:
        reasons.append("INVERTER_LIMIT")
    if solar + limits.discharge_kw < demand - AUDIT_TOLERANCE:
        if not site.battery.capacity_kwh:
            reasons.append("NO_STORAGE")
        else:
            stored_kw = max(0.0, energy - energy_bounds(site.battery)[0])
            stored_kw *= site.battery.discharge_efficiency / STEP_HOURS
            if solar + stored_kw < demand - AUDIT_TOLERANCE:
                reasons.append("BATTERY_RESERVE")
            if solar + site.battery.max_discharge_kw < demand - AUDIT_TOLERANCE:
                reasons.append("BATTERY_POWER_LIMIT")
    return reasons


def replay(
    inputs: ResolvedInputs, plan: PlanResult, start: int, steps: int, *, cooling: bool
) -> Survival:
    site = inputs.scenario.site
    weather = inputs.weather
    initial = plan.intervals[start]
    states = {zone.zone_id: zone.start_temperature_c for zone in initial.zones}
    energy = initial.battery_energy_start_kwh
    solar = generate_solar(site.solar, weather)
    fractions = {item.kind: item.fraction for item in inputs.load_settings.heat_fractions}
    equipment = {
        zone.id: tuple(
            group
            for group in site.appliances
            if group.zone_id == zone.id and group.kind in AC_KINDS
        )
        for zone in site.zones
    }

    def soc(kwh: float) -> float | None:
        return 100 * kwh / site.battery.capacity_kwh if site.battery.capacity_kwh else None

    def thermal(
        availability: float,
        index: int,
        stamp: datetime,
        states: dict[str, float],
        critical: tuple[ApplianceInterval, ...],
        fraction: float,
    ) -> dict[str, ThermalInterval]:
        return {
            zone.id: simulate_zone_step(
                zone,
                starts_at=stamp,
                indoor_temperature_c=states[zone.id],
                outdoor_temperature_c=weather.temperature_c[index],
                irradiance_w_m2=weather.irradiance_w_m2[index],
                setpoint_c=zone.comfort.maximum_c if cooling and occupied_at(zone, stamp) else None,
                ac_groups=equipment[zone.id],
                additional_internal_gain_kw=fsum(
                    item.requested_kw * fraction * fractions[item.kind]
                    for item in critical
                    if item.zone_id == zone.id
                ),
                availability_by_group={group.id: availability for group in equipment[zone.id]},
            )
            for zone in site.zones
        }

    points = [
        OutagePoint(
            elapsed_hours=0,
            timestamp=initial.starts_at,
            battery_soc_percent=soc(energy),
            indoor_temperature_c=states.copy(),
            solar_kw=float(solar[start]),
            critical_served_kw=0,
            cooling_kw=0,
            reason_codes=("OUTAGE_START",),
        )
    ]
    failure: tuple[int, datetime, tuple[str, ...]] | None = None
    for index in range(start, start + steps):
        interval = plan.intervals[index]
        stamp = interval.starts_at
        critical = tuple(item for item in interval.appliances if item.critical)
        critical_kw = fsum(item.requested_kw for item in critical)
        pv = float(solar[index])
        essential = route_energy(site, energy, critical_kw, pv, grid_available=False)
        fraction = essential.served_load_kw / critical_kw if critical_kw else 1.0

        preview = thermal(1.0, index, stamp, states, critical, fraction)
        full_demand = critical_kw + fsum(item.electrical_kw for item in preview.values())
        full = route_energy(site, energy, full_demand, pv, grid_available=False)
        limited = full.served_load_kw < full_demand - AUDIT_TOLERANCE
        applied = preview
        if limited and cooling:
            budget = max(0.0, full.served_load_kw - critical_kw)
            low, high = 0.0, 1.0
            applied = thermal(low, index, stamp, states, critical, fraction)
            for _ in range(25):
                mid = (low + high) / 2
                trial = thermal(mid, index, stamp, states, critical, fraction)
                if fsum(item.electrical_kw for item in trial.values()) <= budget:
                    low, applied = mid, trial
                else:
                    high = mid
        ac_kw = fsum(item.electrical_kw for item in applied.values())
        flows = route_energy(site, energy, critical_kw + ac_kw, pv, grid_available=False)
        reasons: list[str] = []
        failure_stamp = interval.ends_at
        if fraction < 1 and critical_kw - essential.served_load_kw > AUDIT_TOLERANCE:
            reasons = ["CRITICAL_SHORTFALL", *supply_reasons(site, energy, pv, critical_kw)]
            failure_stamp = stamp
        if cooling:
            hot = [
                z
                for z in site.zones
                if applied[z.id].occupied
                and (
                    max(states[z.id], applied[z.id].end_temperature_c)
                    > z.comfort.maximum_c + AUDIT_TOLERANCE
                )
            ]
            if hot:
                reasons.append("COMFORT_CEILING")
                if any(states[z.id] > z.comfort.maximum_c + AUDIT_TOLERANCE for z in hot):
                    failure_stamp = stamp
                if any(
                    preview[z.id].end_temperature_c > z.comfort.maximum_c + AUDIT_TOLERANCE
                    and preview[z.id].delivered_cooling_kw
                    < preview[z.id].requested_cooling_kw - AUDIT_TOLERANCE
                    for z in hot
                ):
                    reasons.append("AC_CAPACITY_LIMIT")
                if limited:
                    reasons.extend(supply_reasons(site, energy, pv, full_demand))
        if failure is None and reasons:
            failure = index - start, failure_stamp, tuple(dict.fromkeys(reasons))
        energy = flows.battery_energy_end_kwh
        states = {zone_id: reading.end_temperature_c for zone_id, reading in applied.items()}
        points.append(
            OutagePoint(
                elapsed_hours=(index - start + 1) * STEP_HOURS,
                timestamp=interval.ends_at,
                battery_soc_percent=soc(energy),
                indoor_temperature_c=states,
                solar_kw=pv,
                critical_served_kw=essential.served_load_kw,
                cooling_kw=ac_kw,
                reason_codes=tuple(dict.fromkeys(reasons)) or ("OUTAGE_SERVICE",),
            )
        )
    return Survival(
        survival_hours=(failure[0] if failure else steps) * STEP_HOURS,
        capped=failure is None,
        failure_at=failure[1] if failure else None,
        reason_codes=failure[2] if failure else ("HORIZON_CAP",),
        explanation=" ".join(REASONS[code] for code in failure[2])
        if failure
        else "Service lasted through the simulated outage horizon. Later survival was not tested.",
        timeline=tuple(points),
    )


def resilience(payload: ResilienceRequest, service: SimulationService) -> ResilienceResponse:
    inputs = service.resolve(payload.request)
    results, _ = service.selected_plans(inputs, payload.strategy)
    result = results[payload.strategy]
    start = payload.start_interval
    steps = min(payload.duration_intervals, 96 - start)
    return ResilienceResponse(
        metadata=metadata(inputs, "resilience", input_hash(inputs)).with_updates(
            assumptions_version=M11_ASSUMPTIONS_VERSION,
            fallback=result.fallback,
            actual_strategy=result.metadata.actual_strategy,
        ),
        assumptions=(
            "The outage starts from the selected plan's exact start-of-interval SOC and room "
            "temperatures. PV follows the same forecast and serves critical loads first.",
            "Comfort cooling targets the occupied upper limit and shares remaining power "
            "across zones. Lower comfort limits are not evaluated in outage survival.",
            "On-grid battery reserve is available. The physical SOC floor and inverter "
            "and battery power limits still apply. There is no grid charging or terminal refill.",
            "Survival counts consecutive fully served 15-minute intervals. Temperature "
            "is checked at both ends of occupied intervals. The test stops at the earlier "
            "of the requested end or midnight; later survival is not estimated.",
        ),
        strategy=payload.strategy,
        simulated_hours=steps * STEP_HOURS,
        requested_hours=payload.duration_intervals * STEP_HOURS,
        critical_only=replay(inputs, result.plan, start, steps, cooling=False),
        critical_and_cooling=replay(inputs, result.plan, start, steps, cooling=True),
    )
