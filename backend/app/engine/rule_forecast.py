"""Deterministic 48-hour preferred-load forecasts and RC reachability bounds."""

from dataclasses import dataclass
from math import fsum, inf

from app.domain.models import AC_KINDS
from app.engine.loads import build_load_profiles, build_shared_schedule
from app.engine.simulation import SimulationInputs
from app.engine.thermal.rc import rc_coefficients
from app.engine.thermal.simulation import occupied_at, profile_fraction_at, simulate_zone_step


@dataclass(frozen=True)
class RuleForecast:
    total_load_kw: tuple[float, ...]
    critical_load_kw: tuple[float, ...]
    internal_gain_kw: dict[str, tuple[float, ...]]
    reachable_upper_c: dict[str, tuple[float, ...]]
    profiles: dict[str, tuple[float, ...]]


def build_rule_forecast(inputs: SimulationInputs, margin_c: float) -> RuleForecast:
    site = inputs.scenario.site
    stamps = inputs.timestamps
    first = build_load_profiles(site, stamps[:96], inputs.schedule)
    second_schedule = build_shared_schedule(site, stamps[96:], inputs.grid_on[96:])
    second = build_load_profiles(site, stamps[96:], second_schedule)
    profiles = {key: (*values, *second[key]) for key, values in first.items()}
    heat = {h.kind: h.fraction for h in inputs.load_settings.heat_fractions}
    internal: dict[str, list[float]] = {z.id: [] for z in site.zones}
    caps: dict[str, list[float]] = {z.id: [] for z in site.zones}
    state = {z.id: z.initial_temperature_c for z in site.zones}
    total: list[float] = []
    critical: list[float] = []
    for i, stamp in enumerate(stamps):
        served = {
            g.id: profiles[g.id][i] if inputs.grid_on[i] or g.critical else 0.0
            for g in site.appliances
            if g.kind not in AC_KINDS
        }
        power = fsum(served.values())
        critical.append(fsum(served[g.id] for g in site.appliances if g.critical))
        for zone in site.zones:
            groups = tuple(g for g in site.appliances if g.ac is not None and g.zone_id == zone.id)
            extra = fsum(
                served[g.id] * heat[g.kind]
                for g in site.appliances
                if g.zone_id == zone.id and g.kind not in AC_KINDS
            )
            step = simulate_zone_step(
                zone,
                starts_at=stamp,
                indoor_temperature_c=state[zone.id],
                outdoor_temperature_c=inputs.weather.temperature_c[i],
                irradiance_w_m2=inputs.weather.irradiance_w_m2[i],
                setpoint_c=zone.comfort.preferred_c if occupied_at(zone, stamp) else None,
                ac_groups=groups,
                additional_internal_gain_kw=extra,
                availability_by_group={g.id: float(inputs.grid_on[i]) for g in groups},
            )
            state[zone.id] = step.end_temperature_c
            power += step.electrical_kw
            internal[zone.id].append(step.internal_gain_kw)
            caps[zone.id].append(
                fsum(
                    g.ac.cooling_capacity_kw * g.count * profile_fraction_at(g.duty_profile, stamp)
                    for g in groups
                    if g.ac is not None
                )
                if inputs.grid_on[i]
                else 0.0
            )
        total.append(power)
    bounds: dict[str, tuple[float, ...]] = {}
    for zone in site.zones:
        coefficients = rc_coefficients(zone.thermal)
        upper = [inf] * 193
        ceiling = max(zone.comfort.minimum_c, zone.comfort.maximum_c - margin_c)
        for i in range(191, -1, -1):
            end_limit = min(upper[i + 1], ceiling if occupied_at(zone, stamps[i]) else inf)
            upper[i + 1] = end_limit
            equilibrium = inputs.weather.temperature_c[i] + zone.thermal.resistance_c_per_kw * (
                internal[zone.id][i]
                + zone.thermal.effective_solar_area_m2 * inputs.weather.irradiance_w_m2[i] / 1000
                - caps[zone.id][i]
            )
            upper[i] = (
                (end_limit - coefficients.outdoor_gain * equilibrium) / coefficients.retention
                if coefficients.retention > 0
                else inf
                if equilibrium <= end_limit
                else -inf
            )
        bounds[zone.id] = tuple(upper)
    return RuleForecast(
        tuple(total),
        tuple(critical),
        {key: tuple(values) for key, values in internal.items()},
        bounds,
        profiles,
    )
