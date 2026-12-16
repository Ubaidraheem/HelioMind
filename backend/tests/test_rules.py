"""Shared-model rule integration, comfort dominance and physical adverse cases."""

from datetime import date
from math import sqrt
from pathlib import Path

import pytest

from app.domain.models import ApplianceKind, Battery, Mode, SiteType, SolarArray
from app.domain.presets import get_preset
from app.domain.results import PlanResult
from app.domain.schedules import OccupancySchedule, TimeWindow
from app.engine.baseline import simulate_baseline
from app.engine.battery import initial_energy
from app.engine.metrics import simulated_savings_percent
from app.engine.rules import simulate_rules
from app.engine.rules_report import RuleComparison, render_rule_report
from app.engine.validation import audit_intervals
from tests.m4_fixtures import scenario_for, weather_for
from tests.m5_fixtures import policy_for


@pytest.mark.parametrize("mode", list(Mode))
@pytest.mark.parametrize("kind", list(SiteType))
@pytest.mark.parametrize(
    "configuration", ["Grid only", "Solar only", "Battery only", "Solar + battery"]
)
def test_every_preset_asset_mode_is_balanced_and_never_trades_comfort_for_cost(
    rule_comparisons: tuple[RuleComparison, ...],
    mode: Mode,
    kind: SiteType,
    configuration: str,
) -> None:
    row = next(
        c
        for c in rule_comparisons
        if c.rules.scenario.mode == mode
        and c.rules.scenario.site.site_type == kind
        and c.configuration == configuration
    )
    b, r = row.baseline, row.rules
    battery = r.scenario.site.battery
    assert not r.issues
    assert r.kpis.valid_for_comparison
    assert r.scenario == b.scenario
    assert r.schedule == b.schedule
    assert r.weather == b.weather
    assert r.load_settings == b.load_settings
    assert r.metrics_settings == b.metrics_settings
    assert r.intervals[0].battery_energy_start_kwh == initial_energy(battery)
    assert r.intervals[-1].battery_energy_end_kwh >= initial_energy(battery)
    assert r.kpis.comfort.violating_intervals <= b.kpis.comfort.violating_intervals
    assert r.kpis.comfort.unmet_degree_hours <= b.kpis.comfort.unmet_degree_hours + 1e-9
    if b.kpis.comfort.comfort_percent is not None and b.kpis.comfort.comfort_percent < 95:
        assert r.kpis.comfort.comfort_percent is not None
        assert r.kpis.comfort.comfort_percent > b.kpis.comfort.comfort_percent
    assert not audit_intervals(
        r.scenario,
        r.intervals,
        weather=r.weather,
        schedule=r.schedule,
        load_settings=r.load_settings,
    )
    for x in r.intervals:
        assert abs(x.balance_residual_kw) < 1e-12
        assert 0 <= x.battery_energy_end_kwh <= battery.capacity_kwh
        assert x.battery_energy_end_kwh == pytest.approx(
            x.battery_energy_start_kwh
            + (sqrt(0.9) * x.battery_charge_kw - x.battery_discharge_kw / sqrt(0.9)) / 4,
            abs=1e-12,
        )
        assert x.reason_code.strip() and x.explanation.strip()
        assert x.reason_code in x.action_codes
        assert x.grid_import_kw * x.solar_export_kw < 1e-12
        assert all(a.served_kw == a.requested_kw for a in x.appliances if a.critical)
    for job in r.schedule.runs:
        actual = [
            next(a.served_kw for a in x.appliances if a.group_id == job.group_id)
            for x in r.intervals[job.start_step : job.start_step + len(job.power_kw)]
        ]
        assert actual == pytest.approx(job.power_kw)


def test_report_is_fresh_and_nonwinning_cases_are_not_replaced_with_baseline(
    rule_comparisons: tuple[RuleComparison, ...],
) -> None:
    assert Path("../docs/M5_RULES_REPORT.md").read_text(encoding="utf-8") == render_rule_report(
        rule_comparisons
    )
    losing = [
        c
        for c in rule_comparisons
        if c.rules.kpis.electricity_cost > c.baseline.kpis.electricity_cost + 1e-8
    ]
    assert losing
    for comparison in losing:
        savings = simulated_savings_percent(comparison.baseline.kpis, comparison.rules.kpis)
        assert savings is not None and savings < 0
    assert all(c.rules.strategy == "rules" and c.rules.rule_metadata is not None for c in losing)


def test_tomorrow_weather_changes_night_charging_without_changing_todays_weather() -> None:
    site = get_preset("household")
    site = site.with_updates(solar=site.solar.with_updates(capacity_kw=12.0))
    scenario = scenario_for(site)
    strong = weather_for(scenario)
    weak = strong.with_updates(irradiance_w_m2=(*strong.irradiance_w_m2[:96], *(0.0,) * 96))
    assert strong.day(0) == weak.day(0)
    a, b = policy_for(scenario, strong), policy_for(scenario, weak)
    bright = a.route(88, 5.0, 0.5, 0.0, grid_available=True)
    cloudy = b.route(88, 5.0, 0.5, 0.0, grid_available=True)
    assert cloudy.grid_charging_equivalent_kw > bright.grid_charging_equivalent_kw
    assert cloudy.battery_energy_end_kwh > bright.battery_energy_end_kwh
    assert "WEAK_SOLAR_NIGHT_TARGET" in b.interval_actions(88)
    assert "GRID_CHARGE_CHEAP" in b.interval_actions(88)


def test_cheap_tariff_is_dated_and_supports_the_cross_midnight_window() -> None:
    scenario = scenario_for(get_preset("household").with_updates(solar=SolarArray()))
    policy = policy_for(scenario, weather_for(scenario))
    midnight = policy.route(0, 2.0, 1.0, 0.0, grid_available=True)
    evening = policy.route(80, 2.0, 1.0, 0.0, grid_available=True)
    assert policy.tariff.prices_per_kwh[0] == policy.tariff.prices_per_kwh[88] == 35
    assert policy.tariff.prices_per_kwh[80] == 65
    assert midnight.grid_charging_equivalent_kw > 0
    assert evening.grid_charging_equivalent_kw == 0
    assert "GRID_CHARGE_CHEAP" not in policy.interval_actions(80)


def test_terminal_outage_is_prepared_with_real_energy_and_critical_service() -> None:
    s = scenario_for().with_updates(grid_outages=(TimeWindow(start_minute=1320, end_minute=1440),))
    weather = weather_for(s)
    r = simulate_rules(s, weather)
    assert not r.issues
    assert r.intervals[-1].battery_energy_end_kwh >= initial_energy(s.site.battery)
    for x in r.intervals[88:]:
        assert x.grid_import_kw == x.solar_export_kw == 0
        assert all(a.served_kw == a.requested_kw for a in x.appliances if a.critical)
        assert all(a.served_kw == 0 for a in x.appliances if not a.critical)
        assert all(z.electrical_kw == 0 for z in x.zones)
        assert "OUTAGE_CRITICAL_ONLY" in x.action_codes


def test_impossible_critical_and_terminal_service_are_reported_not_fabricated() -> None:
    site = get_preset("household")
    s = scenario_for(
        site.with_updates(
            solar=SolarArray(),
            battery=site.battery.with_updates(
                capacity_kwh=0.1,
                max_charge_kw=0.1,
                max_discharge_kw=0.1,
            ),
        )
    ).with_updates(grid_outages=(TimeWindow(start_minute=0, end_minute=1440),))
    r = simulate_rules(s, weather_for(s, irradiance=0.0))
    assert not r.kpis.valid_for_comparison
    assert {i.code for i in r.issues} >= {"CRITICAL_SUPPLY_INFEASIBLE", "TERMINAL_SOC_INFEASIBLE"}
    assert all(abs(x.balance_residual_kw) < 1e-12 for x in r.intervals)
    assert all(x.reason_code and x.explanation for x in r.intervals)
    assert simulated_savings_percent(r.kpis, r.kpis) is None


def test_cold_day_comfort_guard_reruns_physics_without_a_cost_based_fallback() -> None:
    scenario = scenario_for().with_updates(mode=Mode.COMFORT_FIRST)
    weather = weather_for(scenario, temperature=15.0, irradiance=0.0)
    baseline = simulate_baseline(scenario, weather)
    result = simulate_rules(scenario, weather)
    assert result.rule_metadata is not None
    assert result.rule_metadata.comfort_guard_zone_ids
    assert result.kpis.comfort.violating_intervals <= baseline.kpis.comfort.violating_intervals
    assert result.kpis.comfort.unmet_degree_hours <= baseline.kpis.comfort.unmet_degree_hours + 1e-9
    for zone_id in result.rule_metadata.comfort_guard_zone_ids:
        assert any("BASELINE_COMFORT_GUARD" in x.action_codes for x in result.intervals)
        for a, b in zip(result.intervals, baseline.intervals, strict=True):
            assert (
                next(z for z in a.zones if z.zone_id == zone_id).indoor_temperature_c
                == next(z for z in b.zones if z.zone_id == zone_id).indoor_temperature_c
            )


def test_rule_results_are_repeatable_serializable_and_validate_reference_inputs() -> None:
    scenario = scenario_for(day=date(2026, 6, 20))
    weather = weather_for(scenario)
    r = simulate_rules(scenario, weather)
    assert simulate_rules(scenario, weather, schedule=r.schedule) == r
    assert PlanResult.model_validate_json(r.model_dump_json()) == r
    with pytest.raises(ValueError, match="scheduler"):
        simulate_rules(scenario, weather, schedule=r.schedule.with_updates(runs=()))
    with pytest.raises(ValueError, match="48-hour"):
        simulate_rules(scenario, weather.day(0))


def test_no_assets_or_occupancy_produces_zero_bill_and_no_fake_comfort() -> None:
    site = get_preset("household")
    s = scenario_for(
        site.with_updates(
            appliances=(),
            solar=SolarArray(),
            battery=Battery(),
            inverter_ac_limit_kw=0.0,
            zones=tuple(
                z.with_updates(occupancy=OccupancySchedule(weekday=(), weekend=()))
                for z in site.zones
            ),
        )
    )
    r = simulate_rules(s, weather_for(s))
    assert r.kpis.electricity_cost == 0
    assert r.kpis.battery_equivalent_cycles is None
    assert r.kpis.solar_self_consumption_percent is None
    assert r.kpis.comfort.comfort_percent is None
    assert r.kpis.comfort.unmet_degree_hours == 0
    assert not r.issues


def test_optional_precooling_cannot_spend_battery_energy_protected_for_peak() -> None:
    s = scenario_for()
    policy = policy_for(s, weather_for(s, irradiance=0.0))
    zone = s.site.zones[0]
    control = policy.choose_target(60, zone, 25.0, 0.0, 9.0)
    assert not any(code.startswith("PRECOOL_") for code in control.actions)
    flow = policy.route(60, 9.0, 1.0, 0.0, grid_available=True)
    assert flow.battery_discharge_kw == 0
    assert flow.grid_to_load_kw == 1


def test_normal_fans_cycle_only_after_thermal_coasting_and_never_interrupt_a_run() -> None:
    s = scenario_for()
    p = policy_for(s, weather_for(s))
    fan = next(
        g
        for g in s.site.appliances
        if g.zone_id == s.site.zones[0].id and g.kind == ApplianceKind.CEILING_FAN
    )
    light = next(g for g in s.site.appliances if g.kind == ApplianceKind.LED_LIGHT)
    cool_states = {z.id: 23.0 for z in s.site.zones}
    assert p.normal_fraction(75, fan, cool_states) == 0
    assert p.normal_fraction(75, light, cool_states) == 1
    assert p.normal_fraction(75, fan, {key: 30.0 for key in cool_states}) == 1
    washer = next(g for g in s.site.appliances if g.kind == ApplianceKind.WASHING_MACHINE)
    edited = washer.with_updates(
        runs=(
            washer.runs[0].with_updates(
                earliest_start_minute=1080,
                deadline_minute=1200,
            ),
        )
    )
    s = s.with_updates(
        site=s.site.with_updates(
            appliances=tuple(edited if g.id == washer.id else g for g in s.site.appliances)
        )
    )
    p = policy_for(s, weather_for(s))
    assert p.inputs.schedule.runs[0].start_step == 72
    assert p.normal_fraction(75, fan, cool_states) == 1


def test_outage_critical_policy_can_access_reserve_without_grid_flow() -> None:
    s = scenario_for()
    p = policy_for(s, weather_for(s))
    flow = p.route(72, 2.0, 0.5, 0.0, grid_available=False)
    assert flow.served_load_kw == 0.5
    assert flow.battery_energy_end_kwh < 2.0
    assert flow.grid_to_load_kw == flow.grid_to_battery_kw == flow.solar_export_kw == 0
    assert "OUTAGE_CRITICAL_ONLY" in p.interval_actions(72)


def test_known_outage_forces_necessary_charging_even_outside_cheap_slots() -> None:
    s = scenario_for().with_updates(grid_outages=(TimeWindow(start_minute=1095, end_minute=1155),))
    p = policy_for(s, weather_for(s, irradiance=0.0))
    flow = p.route(72, 0.0, 1.0, 0.0, grid_available=True)
    assert p.tariff.prices_per_kwh[72] == 65
    assert flow.grid_charging_equivalent_kw > 0
    assert "GRID_CHARGE_CHEAP" not in p.interval_actions(72)
    assert "OUTAGE_RESERVE_TARGET" in p.interval_actions(72)


def test_unoccupied_weekend_school_has_no_fake_comfort_or_unnecessary_precooling() -> None:
    s = scenario_for(get_preset("school"), day=date(2026, 6, 20))
    r = simulate_rules(s, weather_for(s))
    assert r.kpis.comfort.comfort_percent is None
    assert r.kpis.comfort.unmet_degree_hours == 0
    assert all(z.electrical_kw == 0 and not z.occupied for x in r.intervals for z in x.zones)
    assert not any(code.startswith("PRECOOL_") for x in r.intervals for code in x.action_codes)


def test_precooling_requires_occupied_peak_or_first_postpeak_use() -> None:
    s = scenario_for(get_preset("school"))
    p = policy_for(s, weather_for(s))
    # The office closes before peak; there is no occupied peak use for stored cold.
    office = next(z for z in s.site.zones if z.id == "office")
    decision = p.choose_target(60, office, 26.0, 0.0, s.site.battery.capacity_kwh)
    assert not any(code.startswith("PRECOOL_") for code in decision.actions)


def test_all_control_targets_stay_in_band_while_unmet_cooling_remains_visible(
    rule_comparisons: tuple[RuleComparison, ...],
) -> None:
    for row in rule_comparisons:
        site = row.rules.scenario.site
        assert row.rules.rule_metadata is not None
        for x in row.rules.intervals:
            for z in x.zones:
                zone = next(zone for zone in site.zones if zone.id == z.zone_id)
                if z.setpoint_c is not None:
                    assert zone.comfort.minimum_c <= z.setpoint_c <= zone.comfort.maximum_c
                if z.cooling_kw + 1e-8 < z.requested_cooling_kw:
                    assert z.reason_code in {
                        "AC_CAPACITY_LIMIT",
                        "AC_UNAVAILABLE",
                        "NO_AC_INSTALLED",
                    }


def test_custom_physical_soc_efficiency_and_inverter_limits_override_mode_targets() -> None:
    site = get_preset("household")
    site = site.with_updates(
        inverter_ac_limit_kw=0.75,
        battery=site.battery.with_updates(
            minimum_soc_percent=10.0,
            maximum_soc_percent=50.0,
            initial_soc_percent=40.0,
            reserve_soc_percent=20.0,
            round_trip_efficiency=0.81,
        ),
    )
    s = scenario_for(site).with_updates(mode=Mode.OUTAGE_READY)
    r = simulate_rules(s, weather_for(s))
    assert not r.issues
    assert r.intervals[-1].battery_energy_end_kwh >= 4
    for x in r.intervals:
        assert 1 <= x.battery_energy_end_kwh <= 5
        assert x.battery_energy_end_kwh == pytest.approx(
            x.battery_energy_start_kwh
            + (0.9 * x.battery_charge_kw - x.battery_discharge_kw / 0.9) / 4,
            abs=1e-12,
        )
        assert x.solar_to_load_kw + x.solar_export_kw + x.battery_discharge_kw <= 0.75 + 1e-12


def test_fast_thermal_limit_handles_zero_rc_retention_without_inverting_zero() -> None:
    site = get_preset("apartment")
    zone = site.zones[0]
    zone = zone.with_updates(
        thermal=zone.thermal.with_updates(
            resistance_c_per_kw=0.0001,
            capacitance_kwh_per_c=0.0001,
        )
    )
    s = scenario_for(site.with_updates(zones=(zone,)))
    r = simulate_rules(s, weather_for(s, temperature=40.0))
    assert not r.issues
    assert r.kpis.comfort.unmet_degree_hours > 0
    assert all(z.indoor_temperature_c > 39 for x in r.intervals for z in x.zones)
