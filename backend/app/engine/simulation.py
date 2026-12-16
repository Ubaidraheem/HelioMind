"""Shared chronological simulator; policies choose controls, never physical accounting."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from math import fsum
from typing import Literal, Protocol
from zoneinfo import ZoneInfo

from app.domain.models import AC_KINDS, ApplianceGroup, Flexibility, Mode, Scenario, Zone
from app.domain.results import (
    ApplianceInterval,
    LoadSettings,
    MetricsSettings,
    PlanInterval,
    PlanResult,
    SharedLoadSchedule,
    ZonePlanInterval,
)
from app.domain.weather import WeatherSeries
from app.engine.battery import initial_energy
from app.engine.dispatch import EnergyFlows, route_baseline_energy
from app.engine.environment.solar import generate_solar
from app.engine.environment.tariff import resolve_tariff_at
from app.engine.environment.timebase import STEP_HOURS, build_timebase
from app.engine.explanations import explain_rule_interval, primary_rule_reason
from app.engine.loads import build_load_profiles, build_shared_schedule, grid_availability
from app.engine.metrics import compute_metrics
from app.engine.thermal.simulation import occupied_at, simulate_zone_step
from app.engine.validation import AUDIT_TOLERANCE, audit_intervals


@dataclass(frozen=True)
class SimulationInputs:
    scenario: Scenario
    weather: WeatherSeries
    timestamps: tuple[datetime, ...]
    grid_on: tuple[bool, ...]
    schedule: SharedLoadSchedule
    load_settings: LoadSettings
    metrics_settings: MetricsSettings


@dataclass(frozen=True)
class ZoneControl:
    setpoint_c: float | None
    actions: tuple[str, ...] = ()
    availability_by_group: Mapping[str, float] | None = None


class SimulationPolicy(Protocol):
    @property
    def strategy(self) -> Literal["rules", "baseline_prestart", "optimizer"]: ...

    mode: Mode

    def normal_fraction(
        self, index: int, group: ApplianceGroup, states: Mapping[str, float]
    ) -> float: ...

    def choose_target(
        self, index: int, zone: Zone, state: float, extra_heat_kw: float, energy_kwh: float
    ) -> ZoneControl: ...

    def route(
        self,
        index: int,
        energy_kwh: float,
        load_kw: float,
        solar_kw: float,
        *,
        grid_available: bool,
    ) -> EnergyFlows: ...

    def interval_actions(self, index: int) -> tuple[str, ...]: ...


def simulate_plan(
    scenario: Scenario,
    weather: WeatherSeries,
    *,
    schedule: SharedLoadSchedule | None = None,
    load_settings: LoadSettings | None = None,
    metrics_settings: MetricsSettings | None = None,
    policy_factory: Callable[[SimulationInputs], SimulationPolicy] | None = None,
) -> PlanResult:
    """Simulate 96 intervals from a 48-hour forecast, returning honest infeasibility."""
    site = scenario.site
    expected = build_timebase(scenario.start_date, site.location.timezone, days=2)
    if len(weather.timestamps) != 192 or any(
        a.timestamp() != b.timestamp() for a, b in zip(weather.timestamps, expected, strict=True)
    ):
        raise ValueError("simulation needs an aligned 48-hour weather window for the scenario date")
    local = tuple(stamp.astimezone(ZoneInfo(site.location.timezone)) for stamp in expected[:96])
    grid_on = grid_availability(scenario, local)
    canonical = build_shared_schedule(site, local, grid_on)
    if schedule is not None and schedule != canonical:
        raise ValueError("provided schedule must match the shared deterministic rule scheduler")
    schedule = canonical if schedule is None else schedule
    loads = load_settings if load_settings is not None else LoadSettings()
    metrics = metrics_settings if metrics_settings is not None else MetricsSettings()
    fractions = {x.kind: x.fraction for x in loads.heat_fractions}
    profiles = build_load_profiles(site, local, schedule)
    solar = generate_solar(site.solar, weather)
    prices = resolve_tariff_at(site.tariff, local, site.location.timezone)
    policy = (
        None
        if policy_factory is None
        else policy_factory(
            SimulationInputs(
                scenario,
                weather,
                tuple(expected),
                grid_availability(scenario, expected),
                schedule,
                loads,
                metrics,
            )
        )
    )
    states = {zone.id: zone.initial_temperature_c for zone in site.zones}
    energy = initial_energy(site.battery)
    intervals: list[PlanInterval] = []
    for index, stamp in enumerate(local):
        on = grid_on[index]
        future = sum(grid_on[index + 1 :])
        requested = {
            group.id: profiles[group.id][index]
            for group in site.appliances
            if group.kind not in AC_KINDS
        }
        # Outage policy sheds all non-critical classes in the specified order.
        wanted = {
            group.id: requested[group.id] if on or group.critical else 0.0
            for group in site.appliances
            if group.kind not in AC_KINDS
        }
        thermal_actions: list[str] = []
        if on:
            served = {
                group.id: wanted[group.id]
                * (
                    1.0
                    if policy is None or group.critical
                    else policy.normal_fraction(index, group, states)
                )
                for group in site.appliances
                if group.kind not in AC_KINDS
            }
        else:
            critical_request = fsum(wanted.values())
            available = (
                route_baseline_energy(
                    site,
                    energy,
                    critical_request,
                    float(solar[index]),
                    grid_available=False,
                    future_grid_slots=future,
                )
                if policy is None
                else policy.route(
                    index, energy, critical_request, float(solar[index]), grid_available=False
                )
            ).served_load_kw
            ratio = available / critical_request if critical_request else 1.0
            served = {key: power * ratio for key, power in wanted.items()}
        appliances: list[ApplianceInterval] = []
        for group in site.appliances:
            if group.kind not in AC_KINDS:
                appliances.append(
                    ApplianceInterval(
                        group_id=group.id,
                        kind=group.kind,
                        zone_id=group.zone_id,
                        flexibility=group.flexibility,
                        critical=group.critical,
                        requested_kw=requested[group.id],
                        served_kw=served[group.id],
                        sensible_heat_kw=served[group.id] * fractions[group.kind]
                        if group.zone_id is not None
                        else 0.0,
                    )
                )
        zones: list[ZonePlanInterval] = []
        for zone in site.zones:
            groups = tuple(
                g for g in site.appliances if g.zone_id == zone.id and g.kind in AC_KINDS
            )
            target = zone.comfort.preferred_c if occupied_at(zone, stamp) else None
            control = ZoneControl(target)
            extra_heat = fsum(a.sensible_heat_kw for a in appliances if a.zone_id == zone.id)
            if policy is not None:
                control = policy.choose_target(index, zone, states[zone.id], extra_heat, energy)
                target = control.setpoint_c
                thermal_actions.extend(control.actions)
            preview = simulate_zone_step(
                zone,
                starts_at=stamp,
                indoor_temperature_c=states[zone.id],
                outdoor_temperature_c=weather.temperature_c[index],
                irradiance_w_m2=weather.irradiance_w_m2[index],
                setpoint_c=target,
                ac_groups=groups,
                additional_internal_gain_kw=extra_heat,
                allow_unoccupied_cooling=policy is not None,
                availability_by_group=control.availability_by_group,
            )
            thermal = (
                preview
                if on
                else simulate_zone_step(
                    zone,
                    starts_at=stamp,
                    indoor_temperature_c=states[zone.id],
                    outdoor_temperature_c=weather.temperature_c[index],
                    irradiance_w_m2=weather.irradiance_w_m2[index],
                    setpoint_c=target,
                    ac_groups=groups,
                    additional_internal_gain_kw=extra_heat,
                    availability_by_group={g.id: 0.0 for g in groups},
                    allow_unoccupied_cooling=policy is not None,
                )
            )
            for group in groups:
                # Thermal dispatch sorts IDs; map explicitly rather than depending on preset order.
                actual = next(u for u in thermal.equipment if u.group_id == group.id)
                demand_unit = next(u for u in preview.equipment if u.group_id == group.id)
                appliances.append(
                    ApplianceInterval(
                        group_id=group.id,
                        kind=group.kind,
                        zone_id=zone.id,
                        flexibility=group.flexibility,
                        critical=group.critical,
                        requested_kw=demand_unit.electrical_kw,
                        served_kw=actual.electrical_kw,
                        sensible_heat_kw=0.0,
                    )
                )
            zones.append(
                ZonePlanInterval(
                    zone_id=zone.id,
                    occupied=thermal.occupied,
                    setpoint_c=thermal.setpoint_c,
                    start_temperature_c=thermal.start_temperature_c,
                    indoor_temperature_c=thermal.end_temperature_c,
                    mean_temperature_c=thermal.mean_temperature_c,
                    internal_gain_kw=thermal.internal_gain_kw,
                    solar_gain_kw=thermal.solar_gain_kw,
                    requested_cooling_kw=thermal.requested_cooling_kw,
                    cooling_kw=thermal.delivered_cooling_kw,
                    electrical_kw=thermal.electrical_kw,
                    reason_code=thermal.reason_code,
                    explanation=thermal.explanation,
                )
            )
            states[zone.id] = thermal.end_temperature_c
        load = fsum(a.served_kw for a in appliances)
        flows = (
            route_baseline_energy(
                site, energy, load, float(solar[index]), grid_available=on, future_grid_slots=future
            )
            if policy is None
            else policy.route(index, energy, load, float(solar[index]), grid_available=on)
        )
        critical_shortfall = fsum(
            max(0.0, a.requested_kw - a.served_kw) for a in appliances if a.critical
        )
        actions = ["BASELINE_OCCUPIED_PREFERRED" if on else "OUTAGE_CRITICAL_ONLY"]
        for condition, code in (
            (flows.solar_to_load_kw > 0, "SOLAR_DIRECT"),
            (flows.solar_to_battery_kw > 0, "CHARGE_FROM_SURPLUS"),
            (flows.battery_discharge_kw > 0, "BASELINE_LOAD_DISCHARGE"),
            (flows.terminal_restoration, "BASELINE_SOC_RESTORATION"),
            (flows.solar_export_kw > 0, "EXPORT_SURPLUS"),
            (flows.solar_curtailed_kw > 0, "SOLAR_CURTAILMENT"),
            (any(z.reason_code == "AC_CAPACITY_LIMIT" for z in zones), "AC_CAPACITY_LIMIT"),
            (critical_shortfall > AUDIT_TOLERANCE, "CRITICAL_SUPPLY_INFEASIBLE"),
        ):
            if condition:
                actions.append(code)
        order = {
            Flexibility.SHIFTABLE: 0,
            Flexibility.THERMAL: 1,
            Flexibility.NORMAL: 2,
            Flexibility.CRITICAL: 3,
        }
        shed = tuple(
            a.group_id
            for a in sorted(appliances, key=lambda a: (order[a.flexibility], a.group_id))
            if not a.critical and a.requested_kw - a.served_kw > AUDIT_TOLERANCE
        )
        explanation = (
            "Occupied zones request their preferred setpoint; empty zones have no cooling. "
            if on
            else "Outage: shiftable, thermal and normal loads are shed; "
            "available PV and battery serve critical demand. "
        )
        explanation += (
            f"Solar {solar[index]:.4f} kW; served load {load:.4f} kW; "
            f"grid import {flows.grid_to_load_kw + flows.grid_to_battery_kw:.4f} kW; "
            f"battery {energy:.6f} to {flows.battery_energy_end_kwh:.6f} kWh. "
            "No pre-cooling or tariff-based dispatch."
        )
        if flows.terminal_restoration:
            explanation += " Accounted charging preserves ending SOC at the current tariff price."
        if critical_shortfall > AUDIT_TOLERANCE:
            explanation += f" INFEASIBLE: critical supply shortfall {critical_shortfall:.6f} kW."
        if policy is not None:
            # Keep common physical action codes; policy owns economic/thermal labels.
            actions = list(
                dict.fromkeys(
                    (
                        *policy.interval_actions(index),
                        *thermal_actions,
                        *(
                            a
                            for a in actions
                            if a
                            not in {
                                "BASELINE_OCCUPIED_PREFERRED",
                                "BASELINE_LOAD_DISCHARGE",
                                "BASELINE_SOC_RESTORATION",
                            }
                        ),
                    )
                )
            )
            if on and any(
                not a.critical
                and a.flexibility == Flexibility.NORMAL
                and a.served_kw < a.requested_kw
                for a in appliances
            ):
                actions.append("NORMAL_FAN_CYCLE")
            explanation = explain_rule_interval(
                policy.mode, actions, flows, energy, critical_shortfall_kw=critical_shortfall
            )
            if policy.strategy == "baseline_prestart":
                explanation = "Naive pre-start reference: " + explanation.removeprefix(
                    f"{policy.mode.value}: "
                )
        intervals.append(
            PlanInterval(
                starts_at=stamp,
                ends_at=thermal.ends_at,
                grid_available=on,
                tariff_period=str(prices.period_names[index]),
                tariff_kind=prices.period_kinds[index],
                price_per_kwh=float(prices.prices_per_kwh[index]),
                solar_potential_kw=float(solar[index]),
                solar_to_load_kw=flows.solar_to_load_kw,
                solar_to_battery_kw=flows.solar_to_battery_kw,
                solar_export_kw=flows.solar_export_kw,
                solar_curtailed_kw=flows.solar_curtailed_kw,
                grid_to_load_kw=flows.grid_to_load_kw,
                grid_to_battery_kw=flows.grid_to_battery_kw,
                battery_discharge_kw=flows.battery_discharge_kw,
                battery_energy_start_kwh=energy,
                battery_energy_end_kwh=flows.battery_energy_end_kwh,
                battery_soc_percent=min(
                    100.0, 100 * flows.battery_energy_end_kwh / site.battery.capacity_kwh
                )
                if site.battery.capacity_kwh
                else None,
                requested_load_kw=fsum(a.requested_kw for a in appliances),
                served_load_kw=load,
                critical_shortfall_kw=critical_shortfall,
                shed_group_ids=shed,
                appliances=tuple(sorted(appliances, key=lambda a: a.group_id)),
                zones=tuple(zones),
                reason_code=(actions[0] if policy is None else primary_rule_reason(actions))
                if critical_shortfall <= AUDIT_TOLERANCE
                else "CRITICAL_SUPPLY_INFEASIBLE",
                action_codes=tuple(actions),
                explanation=explanation,
                energy_cost=STEP_HOURS
                * (
                    (flows.grid_to_load_kw + flows.grid_to_battery_kw)
                    * float(prices.prices_per_kwh[index])
                    - flows.solar_export_kw * site.tariff.export_price_per_kwh
                ),
            )
        )
        energy = flows.battery_energy_end_kwh
    issues = (
        *schedule.issues,
        *audit_intervals(
            scenario, intervals, weather=weather, schedule=schedule, load_settings=loads
        ),
    )
    return PlanResult(
        strategy="baseline" if policy is None else policy.strategy,
        scenario=scenario,
        weather=weather,
        schedule=schedule,
        load_settings=loads,
        metrics_settings=metrics,
        intervals=tuple(intervals),
        issues=issues,
        kpis=compute_metrics(scenario, intervals, metrics, feasible=not issues),
    )
