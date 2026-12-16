"""Forecast rules with physical limits first and an independent baseline comfort guard."""

from collections.abc import Mapping
from math import fsum, log
from typing import Literal

from app.domain.models import ApplianceGroup, ApplianceKind, Scenario, TariffKind, Zone
from app.domain.results import (
    FeasibilityIssue,
    LoadSettings,
    MetricsSettings,
    PlanResult,
    SharedLoadSchedule,
)
from app.domain.rules import RuleParameters, RuleRunMetadata
from app.domain.weather import WeatherSeries
from app.engine.baseline import simulate_baseline
from app.engine.battery import battery_limits, energy_bounds, initial_energy
from app.engine.dispatch import EnergyFlows, route_energy, terminal_energy_floor
from app.engine.environment.solar import generate_solar
from app.engine.environment.tariff import resolve_tariff_at
from app.engine.environment.timebase import STEP_HOURS
from app.engine.modes import get_mode
from app.engine.rule_forecast import build_rule_forecast
from app.engine.simulation import SimulationInputs, ZoneControl, simulate_plan
from app.engine.thermal.rc import rc_step
from app.engine.thermal.simulation import occupied_at, simulate_zone_step


class RulePolicy:
    strategy: Literal["rules"] = "rules"

    def __init__(
        self,
        inputs: SimulationInputs,
        parameters: RuleParameters,
        guard_zones: frozenset[str] = frozenset(),
    ) -> None:
        self.inputs = inputs
        self.parameters = parameters
        self.mode = parameters.mode
        self.guard_zones = guard_zones
        self.forecast = build_rule_forecast(inputs, parameters.comfort_margin_c)
        self.solar = generate_solar(inputs.scenario.site.solar, inputs.weather)
        self.tariff = resolve_tariff_at(
            inputs.scenario.site.tariff, inputs.timestamps, inputs.scenario.site.location.timezone
        )
        self.actions: dict[int, tuple[str, ...]] = {}
        self.precool_budget: dict[int, float] = {}

    def _next_peak(self, index: int) -> tuple[int, ...]:
        start = next(
            (i for i in range(index, 96) if self.tariff.period_kinds[i] == TariffKind.PEAK), None
        )
        if start is None:
            return ()
        end = next(
            (i for i in range(start, 96) if self.tariff.period_kinds[i] != TariffKind.PEAK), 96
        )
        return tuple(range(start, end))

    def _outage_target(self, index: int) -> tuple[float, float]:
        site = self.inputs.scenario.site
        b = site.battery
        minimum, maximum = energy_bounds(b)
        if not b.capacity_kwh:
            return 0.0, 0.0
        start = next((i for i in range(index + 1, 96) if not self.inputs.grid_on[i]), None)
        if start is None:
            return minimum, minimum
        end = next((i for i in range(start, 96) if self.inputs.grid_on[i]), 96)
        need = fsum(
            max(
                0.0,
                self.forecast.critical_load_kw[i]
                - min(float(self.solar[i]), site.inverter_ac_limit_kw),
            )
            * STEP_HOURS
            / b.discharge_efficiency
            for i in range(start, end)
        )
        target = min(maximum, need + (initial_energy(b) if end == 96 else minimum) + 1e-8)
        future_charge = (
            sum(self.inputs.grid_on[index + 1 : start])
            * min(b.max_charge_kw, site.inverter_ac_limit_kw)
            * b.charge_efficiency
            * STEP_HOURS
        )
        return target, max(minimum, target - future_charge)

    def _storage_targets(self, index: int) -> tuple[float, float, tuple[str, ...]]:
        site = self.inputs.scenario.site
        b = site.battery
        minimum, maximum = energy_bounds(b)
        if not b.capacity_kwh:
            return 0.0, 0.0, ()
        reserve = min(
            maximum,
            max(
                minimum,
                b.capacity_kwh * b.reserve_soc_percent / 100,
                b.capacity_kwh * self.parameters.grid_reserve_fraction,
            ),
        )
        peak = self._next_peak(index)
        peak_need = fsum(
            max(0.0, self.forecast.total_load_kw[i] - float(self.solar[i]))
            * STEP_HOURS
            / b.discharge_efficiency
            for i in peak
        )
        peak_target = min(maximum, max(reserve, b.capacity_kwh * self.parameters.peak_soc_target))
        hold = min(peak_target, reserve + peak_need) if peak and index < peak[0] else reserve
        codes: list[str] = []
        if self.parameters.solar_recharge_aware_reserve and peak and index < peak[0]:
            recharge = fsum(
                min(
                    b.max_charge_kw,
                    site.inverter_ac_limit_kw,
                    max(0.0, float(self.solar[i]) - self.forecast.total_load_kw[i]),
                )
                * STEP_HOURS
                * b.charge_efficiency
                for i in range(index + 1, peak[0])
            )
            forecast_hold = max(reserve, hold - recharge)
            if forecast_hold < hold - 1e-8:
                codes.append("FORECAST_SOLAR_RECHARGE")
            hold = forecast_hold
        outage, outage_floor = self._outage_target(index)
        hold = max(hold, outage, reserve)
        required = max(
            terminal_energy_floor(site, sum(self.inputs.grid_on[index + 1 : 96])), outage_floor
        )
        if peak and index < peak[0] and hold > reserve:
            codes.append("HOLD_FOR_PEAK")
        if outage > minimum or self.parameters.grid_reserve_fraction:
            codes.append("OUTAGE_RESERVE_TARGET")
        # Charging targets do not predict a cheap tariff by clock hour: use dated tariff samples.
        remaining_prices = [
            float(self.tariff.prices_per_kwh[i]) for i in range(index, 96) if self.inputs.grid_on[i]
        ]
        price = float(self.tariff.prices_per_kwh[index])
        cheap = bool(remaining_prices) and price <= min(remaining_prices) + 1e-9
        target = required
        if cheap:
            target = max(target, outage, reserve)
            if peak and index < peak[0]:
                surplus = fsum(
                    min(
                        b.max_charge_kw,
                        max(0.0, float(self.solar[i]) - self.forecast.total_load_kw[i]),
                    )
                    * STEP_HOURS
                    * b.charge_efficiency
                    for i in range(index + 1, peak[0])
                )
                expensive = max(float(self.tariff.prices_per_kwh[i]) for i in peak)
                # Include both charge and discharge wear in this rough break-even check.
                economic = (
                    price / b.round_trip_efficiency
                    + b.wear_cost_per_kwh * (1 + 1 / b.round_trip_efficiency)
                    < expensive
                )
                if economic and self.parameters.allow_grid_arbitrage:
                    target = max(target, hold - surplus)
            stamp = self.inputs.timestamps[index]
            minute = stamp.hour * 60 + stamp.minute
            if any(a <= minute < b for a, b in self.parameters.night_window.segments()):
                stop = min(index + 97, 192)
                pv_ahead = fsum(float(x) * STEP_HOURS for x in self.solar[index + 1 : stop])
                load_ahead = fsum(
                    x * STEP_HOURS for x in self.forecast.total_load_kw[index + 1 : stop]
                )
                weak = pv_ahead < self.parameters.weak_solar_ratio * load_ahead
                if weak or self.parameters.grid_reserve_fraction:
                    target = max(target, b.capacity_kwh * self.parameters.night_soc_target)
                    if weak:
                        codes.append("WEAK_SOLAR_NIGHT_TARGET")
        return max(required, hold), min(maximum, max(required, target)), tuple(codes)

    def normal_fraction(
        self, index: int, group: ApplianceGroup, states: Mapping[str, float]
    ) -> float:
        if (
            group.kind != ApplianceKind.CEILING_FAN
            or group.zone_id is None
            or group.zone_id in self.guard_zones
            or group.critical
            or self.tariff.period_kinds[index] != TariffKind.PEAK
        ):
            return 1.0
        if any(
            job.start_step <= index < job.start_step + len(job.power_kw)
            for job in self.inputs.schedule.runs
        ):
            return 1.0
        zone = next(z for z in self.inputs.scenario.site.zones if z.id == group.zone_id)
        free = rc_step(
            zone.thermal,
            states[zone.id],
            self.inputs.weather.temperature_c[index],
            internal_gain_kw=self.forecast.internal_gain_kw[zone.id][index],
            solar_gain_kw=zone.thermal.effective_solar_area_m2
            * self.inputs.weather.irradiance_w_m2[index]
            / 1000,
        ).end_temperature_c
        target = min(
            zone.comfort.maximum_c - self.parameters.comfort_margin_c,
            zone.comfort.preferred_c + self.parameters.peak_relaxation_c,
        )
        if (
            free > target
            or free < zone.comfort.minimum_c
            or free > self.forecast.reachable_upper_c[zone.id][index + 1]
        ):
            return 1.0
        # Four quarter-hour slots per deterministic duty cycle, with no critical service changes.
        return float(index % 4 < round(self.parameters.fan_peak_duty * 4))

    def choose_target(
        self, index: int, zone: Zone, state: float, extra_heat_kw: float, energy_kwh: float
    ) -> ZoneControl:
        stamp = self.inputs.timestamps[index]
        occupied = occupied_at(zone, stamp)
        preferred = zone.comfort.preferred_c
        if zone.id in self.guard_zones:
            return ZoneControl(preferred if occupied else None, ("BASELINE_COMFORT_GUARD",))
        if not self.inputs.grid_on[index]:
            return ZoneControl(preferred if occupied else None)
        p = self.parameters
        target = max(zone.comfort.minimum_c, preferred + p.preferred_offset_c) if occupied else None
        codes: list[str] = []
        if occupied and self.tariff.period_kinds[index] == TariffKind.PEAK and p.peak_relaxation_c:
            target = max(
                zone.comfort.minimum_c,
                min(zone.comfort.maximum_c - p.comfort_margin_c, preferred + p.peak_relaxation_c),
            )
            codes.append("PEAK_SETPOINT_RELAX")
        peak = self._next_peak(index)
        # Stored cold needs an occupied peak (or first post-peak interval) to serve.
        upcoming_occupancy = bool(peak) and any(
            occupied_at(zone, self.inputs.timestamps[i])
            for i in range(peak[0], min(peak[-1] + 2, 192))
        )
        b = self.inputs.scenario.site.battery
        solar_surplus = float(self.solar[index]) > self.forecast.total_load_kw[index]
        next_use = next(
            (i for i in range(index + 1, 96) if occupied_at(zone, self.inputs.timestamps[i])),
            None,
        )
        solar_lead = min(
            24.0,
            -zone.thermal.resistance_c_per_kw
            * zone.thermal.capacitance_kwh_per_c
            * log(p.solar_cold_retention),
        )
        solar_window = (
            p.solar_aware_precooling
            and solar_surplus
            and next_use is not None
            and (next_use - index) * STEP_HOURS <= solar_lead
        )
        full_target = energy_kwh >= b.capacity_kwh * p.peak_soc_target - 1e-8
        protected, _, _ = self._storage_targets(index)
        discharge = battery_limits(
            b, energy_kwh, grid_available=True, discharge_floor_kwh=protected
        ).discharge_kw
        stored_available = discharge > 0
        if index not in self.precool_budget:
            self.precool_budget[index] = max(
                0.0,
                min(
                    self.inputs.scenario.site.inverter_ac_limit_kw,
                    float(self.solar[index])
                    + (0.0 if p.solar_aware_precooling and solar_surplus else discharge),
                )
                - self.forecast.total_load_kw[index],
            )
        if solar_window or (
            peak
            and 0 < peak[0] - index <= round(p.precool_hours / STEP_HOURS)
            and upcoming_occupancy
            and full_target
            and (solar_surplus or stored_available)
        ):
            desired = max(zone.comfort.minimum_c, preferred - p.precool_delta_c)
            groups = tuple(
                g
                for g in self.inputs.scenario.site.appliances
                if g.ac is not None and g.zone_id == zone.id
            )

            def electrical(candidate: float | None) -> float:
                return simulate_zone_step(
                    zone,
                    starts_at=stamp,
                    indoor_temperature_c=state,
                    outdoor_temperature_c=self.inputs.weather.temperature_c[index],
                    irradiance_w_m2=self.inputs.weather.irradiance_w_m2[index],
                    setpoint_c=candidate,
                    ac_groups=groups,
                    additional_internal_gain_kw=extra_heat_kw,
                    allow_unoccupied_cooling=True,
                ).electrical_kw

            normal = electrical(target)
            budget = self.precool_budget[index]
            high = target if target is not None else zone.comfort.maximum_c
            if high >= desired and electrical(high) - normal <= budget:
                low = desired
                # Choose a partial lower target within the actual optional renewable/storage budget.
                for _ in range(18):
                    middle = (low + high) / 2
                    if electrical(middle) - normal > budget:
                        low = middle
                    else:
                        high = middle
                extra = max(0.0, electrical(high) - normal)
                if extra > 1e-9:
                    target = high
                    self.precool_budget[index] = max(0.0, budget - extra)
                    codes.append("PRECOOL_ON_SOLAR" if solar_surplus else "PRECOOL_ON_BATTERY")
                    if solar_window:
                        codes.append("SOLAR_THERMAL_WINDOW")
        # Backward reachability uses the same RC coefficients and installed available capacity.
        free = rc_step(
            zone.thermal,
            state,
            self.inputs.weather.temperature_c[index],
            internal_gain_kw=zone.thermal.background_gain_kw
            + extra_heat_kw
            + (zone.thermal.occupied_gain_kw if occupied else 0.0),
            solar_gain_kw=zone.thermal.effective_solar_area_m2
            * self.inputs.weather.irradiance_w_m2[index]
            / 1000,
        ).end_temperature_c
        upper = self.forecast.reachable_upper_c[zone.id][index + 1]
        if free > upper:
            guarded_target = max(zone.comfort.minimum_c, min(zone.comfort.maximum_c, upper))
            if target is None or guarded_target < target:
                target = guarded_target
                codes.append("COMFORT_OVERRIDE")
        if codes and target is not None:
            # Do not claim pre-cooling when the controller actually coasts with zero demand.
            groups = tuple(
                g
                for g in self.inputs.scenario.site.appliances
                if g.ac is not None and g.zone_id == zone.id
            )
            step = simulate_zone_step(
                zone,
                starts_at=stamp,
                indoor_temperature_c=state,
                outdoor_temperature_c=self.inputs.weather.temperature_c[index],
                irradiance_w_m2=self.inputs.weather.irradiance_w_m2[index],
                setpoint_c=target,
                ac_groups=groups,
                additional_internal_gain_kw=extra_heat_kw,
                allow_unoccupied_cooling=True,
            )
            if step.electrical_kw == 0:
                codes = [c for c in codes if not c.startswith("PRECOOL_")]
        return ZoneControl(target, tuple(codes))

    def route(
        self,
        index: int,
        energy_kwh: float,
        load_kw: float,
        solar_kw: float,
        *,
        grid_available: bool,
    ) -> EnergyFlows:
        site = self.inputs.scenario.site
        protected, target, codes = self._storage_targets(index)
        required = terminal_energy_floor(site, sum(self.inputs.grid_on[index + 1 : 96]))
        flows = route_energy(
            site,
            energy_kwh,
            load_kw,
            solar_kw,
            grid_available=grid_available,
            minimum_end_energy_kwh=required,
            discharge_floor_kwh=protected,
            grid_charge_target_kwh=target,
        )
        actions = ["RULE_OCCUPIED_CONTROL" if grid_available else "OUTAGE_CRITICAL_ONLY"]
        if grid_available:
            actions.extend(codes)
            if flows.grid_charging_equivalent_kw > 0 and target > energy_kwh:
                price = float(self.tariff.prices_per_kwh[index])
                if (
                    price
                    <= min(
                        float(self.tariff.prices_per_kwh[i])
                        for i in range(index, 96)
                        if self.inputs.grid_on[i]
                    )
                    + 1e-9
                ):
                    actions.append("GRID_CHARGE_CHEAP")
            if flows.terminal_restoration:
                actions.append("TERMINAL_SOC_RESTORATION")
        if flows.battery_discharge_kw > 0:
            actions.append(
                "PEAK_BATTERY_DISCHARGE"
                if self.tariff.period_kinds[index] == TariffKind.PEAK
                else "BATTERY_LOAD_SUPPORT"
            )
        self.actions[index] = tuple(actions)
        return flows

    def interval_actions(self, index: int) -> tuple[str, ...]:
        return self.actions[index]


def simulate_rules(
    scenario: Scenario,
    weather: WeatherSeries,
    *,
    parameters: RuleParameters | None = None,
    schedule: SharedLoadSchedule | None = None,
    load_settings: LoadSettings | None = None,
    metrics_settings: MetricsSettings | None = None,
) -> PlanResult:
    settings = get_mode(scenario.mode) if parameters is None else parameters
    if settings.mode != scenario.mode:
        raise ValueError("mode parameters must match the scenario mode")
    baseline = simulate_baseline(
        scenario,
        weather,
        schedule=schedule,
        load_settings=load_settings,
        metrics_settings=metrics_settings,
    )

    def worsened(result: PlanResult, reference: PlanResult) -> frozenset[str]:
        references = {z.zone_id: z.comfort for z in reference.kpis.zone_comfort}
        return frozenset(
            z.zone_id
            for z in result.kpis.zone_comfort
            if z.comfort.violating_intervals > references[z.zone_id].violating_intervals
            or z.comfort.unmet_degree_hours > references[z.zone_id].unmet_degree_hours + 1e-9
        )

    def controlled(active: RuleParameters) -> tuple[PlanResult, frozenset[str]]:
        def run(guard: frozenset[str]) -> PlanResult:
            return simulate_plan(
                scenario,
                weather,
                schedule=baseline.schedule,
                load_settings=baseline.load_settings,
                metrics_settings=baseline.metrics_settings,
                policy_factory=lambda inputs: RulePolicy(inputs, active, guard),
            )

        result = run(frozenset())
        guard = worsened(result, baseline)
        if guard:
            result = run(guard)
        remaining = worsened(result, baseline)
        if remaining:
            issue = FeasibilityIssue(
                code="COMFORT_COMPARISON_INFEASIBLE",
                explanation="Physical service differences prevent baseline comfort dominance "
                "in zones: " + ", ".join(sorted(remaining)),
            )
            result = result.with_updates(
                issues=(*result.issues, issue),
                kpis=result.kpis.with_updates(valid_for_comparison=False),
            )
        return result, guard

    def solar_checked(
        active: RuleParameters,
    ) -> tuple[PlanResult, frozenset[str], float | None, float | None, bool]:
        result, guard = controlled(active)
        if not active.solar_aware_precooling or not scenario.site.solar.capacity_kw:
            return result, guard, None, None, False
        alternative, alternative_guard = controlled(
            active.with_updates(solar_aware_precooling=False)
        )
        enabled = result.kpis.comparison_cost
        disabled = alternative.kpis.comparison_cost
        rejected = alternative.kpis.valid_for_comparison and (
            not result.kpis.valid_for_comparison
            or bool(worsened(result, alternative))
            or enabled > disabled + 1e-8
        )
        if rejected:
            result, guard = alternative, alternative_guard
            first = result.intervals[0]
            first = first.with_updates(
                action_codes=(*first.action_codes, "SOLAR_PRECOOL_REJECTED"),
                explanation=first.explanation
                + f" Optional solar pre-cooling rejected: projected adjusted costs "
                f"enabled/disabled {enabled:.6f}/{disabled:.6f}; comfort and safety also checked.",
            )
            result = result.with_updates(intervals=(first, *result.intervals[1:]))
        return result, guard, enabled, disabled, rejected

    result, guard, solar_enabled, solar_disabled, solar_rejected = solar_checked(settings)
    enabled_cost: float | None = None
    disabled_cost: float | None = None
    rejected = False
    effective = settings.allow_grid_arbitrage
    if settings.allow_grid_arbitrage:
        (
            alternative,
            alternative_guard,
            alt_solar_enabled,
            alt_solar_disabled,
            alt_solar_rejected,
        ) = solar_checked(settings.with_updates(allow_grid_arbitrage=False))
        enabled_cost = result.kpis.comparison_cost
        disabled_cost = alternative.kpis.comparison_cost
        # This check is only about an optional marginal arbitrage action, never a baseline fallback.
        if alternative.kpis.valid_for_comparison and (
            not result.kpis.valid_for_comparison
            or worsened(result, alternative)
            or enabled_cost > disabled_cost + 1e-8
        ):
            result, guard = alternative, alternative_guard
            solar_enabled, solar_disabled, solar_rejected = (
                alt_solar_enabled,
                alt_solar_disabled,
                alt_solar_rejected,
            )
            rejected, effective = True, False
            first = result.intervals[0]
            first = first.with_updates(
                action_codes=(*first.action_codes, "ARBITRAGE_REJECTED"),
                explanation=first.explanation
                + (
                    f" Optional arbitrage rejected: projected adjusted costs enabled/disabled "
                    f"{enabled_cost:.6f}/{disabled_cost:.6f}; comfort and safety also checked."
                ),
            )
            result = result.with_updates(intervals=(first, *result.intervals[1:]))
    planned = result.with_updates(
        rule_metadata=RuleRunMetadata(
            parameters=settings,
            comfort_guard_zone_ids=tuple(sorted(guard)),
            baseline_comfort_percent=baseline.kpis.comfort.comfort_percent,
            baseline_unmet_degree_hours=baseline.kpis.comfort.unmet_degree_hours,
            effective_allow_grid_arbitrage=effective,
            arbitrage_enabled_comparison_cost=enabled_cost,
            arbitrage_disabled_comparison_cost=disabled_cost,
            arbitrage_rejected=rejected,
            effective_solar_aware_precooling=settings.solar_aware_precooling and not solar_rejected,
            solar_enabled_comparison_cost=solar_enabled,
            solar_disabled_comparison_cost=solar_disabled,
            solar_precooling_rejected=solar_rejected,
            effective_solar_recharge_aware_reserve=settings.solar_recharge_aware_reserve,
        )
    )
    if not scenario.site.solar.capacity_kw or not (
        settings.solar_aware_precooling or settings.solar_recharge_aware_reserve
    ):
        return planned
    # A bounded marginal check of the two new optional actions, never a baseline selection.
    # Both flags are disabled in the recursive call, so this check has exactly one level.
    unchanged = simulate_rules(
        scenario,
        weather,
        parameters=settings.with_updates(
            solar_aware_precooling=False, solar_recharge_aware_reserve=False
        ),
        schedule=baseline.schedule,
        load_settings=baseline.load_settings,
        metrics_settings=baseline.metrics_settings,
    )
    policy_rejected = unchanged.kpis.valid_for_comparison and (
        not planned.kpis.valid_for_comparison
        or bool(worsened(planned, unchanged))
        or planned.kpis.comparison_cost > unchanged.kpis.comparison_cost + 1e-8
    )
    selected = unchanged if policy_rejected else planned
    metadata = selected.rule_metadata
    assert metadata is not None
    metadata = metadata.with_updates(
        parameters=settings,
        solar_policy_enabled_comparison_cost=planned.kpis.comparison_cost,
        solar_policy_disabled_comparison_cost=unchanged.kpis.comparison_cost,
        solar_policy_rejected=policy_rejected,
    )
    if policy_rejected:
        first = selected.intervals[0]
        first = first.with_updates(
            action_codes=(*first.action_codes, "SOLAR_POLICY_REJECTED"),
            explanation=first.explanation
            + f" Optional solar policy rejected: projected adjusted costs enabled/disabled "
            f"{planned.kpis.comparison_cost:.6f}/{unchanged.kpis.comparison_cost:.6f}; "
            "comfort and safety also checked.",
        )
        selected = selected.with_updates(intervals=(first, *selected.intervals[1:]))
    return selected.with_updates(rule_metadata=metadata)
