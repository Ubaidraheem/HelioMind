"""Integrated baseline scenarios: conservation, faithful comfort and real restoration costs."""

from pathlib import Path

import pytest

from app.domain.models import AC_KINDS, Battery, Flexibility, SiteType, SolarArray
from app.domain.presets import get_preset
from app.domain.results import LoadSettings, PlanResult
from app.domain.schedules import OccupancySchedule, TimeWindow
from app.engine.baseline import simulate_baseline
from app.engine.baseline_report import render_report, run_preset_comparisons
from app.engine.battery import initial_energy
from app.engine.validation import audit_intervals
from tests.m4_fixtures import scenario_for, weather_for


@pytest.fixture(scope="module")
def comparisons() -> tuple[tuple[str, PlanResult], ...]:
    return run_preset_comparisons()


@pytest.mark.parametrize("kind", list(SiteType))
@pytest.mark.parametrize("assets", ["Grid only", "Solar only", "Battery only", "Solar + battery"])
def test_every_preset_asset_combination_conserves_energy_soc_and_run_obligations(
    comparisons: tuple[tuple[str, PlanResult], ...],
    kind: SiteType,
    assets: str,
) -> None:
    r = next(r for label, r in comparisons if label == assets and r.scenario.site.site_type == kind)
    b = r.scenario.site.battery
    assert not r.issues
    assert r.kpis.valid_for_comparison
    assert len(r.intervals) == 96
    assert r.intervals[-1].battery_energy_end_kwh >= initial_energy(b)
    for x in r.intervals:
        assert abs(x.balance_residual_kw) < 1e-12
        assert 0 <= x.battery_energy_end_kwh <= b.capacity_kwh
        assert x.reason_code and x.explanation and x.action_codes
        assert x.served_load_kw == pytest.approx(sum(a.served_kw for a in x.appliances))
        assert not x.critical_shortfall_kw
    for job in r.schedule.runs:
        installed = next(g for g in r.scenario.site.appliances if g.id == job.group_id)
        request = next(j for j in installed.runs if j.id == job.run_id)
        served = [
            next(a for a in x.appliances if a.group_id == job.group_id).served_kw
            for x in r.intervals[job.start_step : job.start_step + len(job.power_kw)]
        ]
        assert served == pytest.approx(job.power_kw)
        assert sum(served) / 4 == pytest.approx(request.energy_per_run_kwh)


def test_assets_do_not_change_measured_comfort_or_shared_schedule(
    comparisons: tuple[tuple[str, PlanResult], ...],
) -> None:
    for kind in SiteType:
        runs = [r for _, r in comparisons if r.scenario.site.site_type == kind]
        assert all(r.schedule == runs[0].schedule for r in runs)
        assert all(r.kpis.comfort == runs[0].kpis.comfort for r in runs)
        assert runs[0].kpis.comfort.comfort_percent is not None
        assert runs[0].kpis.comfort.comfort_percent == pytest.approx(
            100
            * (
                1
                - runs[0].kpis.comfort.violating_intervals / runs[0].kpis.comfort.occupied_intervals
            )
        )
        assert sum(
            z.comfort.unmet_degree_hours for z in runs[0].kpis.zone_comfort
        ) == pytest.approx(runs[0].kpis.comfort.unmet_degree_hours)


def test_report_matches_computed_values_and_keeps_prestart_separate(
    comparisons: tuple[tuple[str, PlanResult], ...],
) -> None:
    report = render_report(comparisons)
    assert Path("../docs/M4_BASELINE_REPORT.md").read_text(encoding="utf-8") == report
    assert "No score-driven retuning" in report
    assert "EXPERIMENT_ONLY_PRESTART" in report
    assert report.count("| yes |") == 24


def test_calibration_retains_honest_comfort_target_misses_and_no_baseline_prestart(
    comparisons: tuple[tuple[str, PlanResult], ...],
) -> None:
    for label, r in comparisons:
        for x in r.intervals:
            for z in x.zones:
                zone = next(zone for zone in r.scenario.site.zones if zone.id == z.zone_id)
                assert z.setpoint_c == (zone.comfort.preferred_c if z.occupied else None)
                if not z.occupied:
                    assert z.cooling_kw == z.electrical_kw == 0
        if label != "Solar + battery":
            continue
        comfort = r.kpis.comfort.comfort_percent
        assert comfort is not None
        if r.scenario.site.site_type in (SiteType.HOUSEHOLD, SiteType.APARTMENT):
            assert comfort < 85
            assert r.kpis.comfort.unmet_degree_hours > 0
        elif r.scenario.site.site_type == SiteType.COMMUNITY_HALL:
            assert 85 <= comfort <= 95
        else:
            assert comfort > 95  # Honest result of the exact approved capacities and envelopes.


def test_no_precooling_and_actual_appliance_heat_is_added_once() -> None:
    scenario = scenario_for()
    result = simulate_baseline(scenario, weather_for(scenario))
    for x in result.intervals:
        for z in x.zones:
            zone = next(zone for zone in scenario.site.zones if zone.id == z.zone_id)
            assert z.setpoint_c == (zone.comfort.preferred_c if z.occupied else None)
            assert z.internal_gain_kw == pytest.approx(
                zone.thermal.background_gain_kw
                + (zone.thermal.occupied_gain_kw if z.occupied else 0)
                + sum(a.sensible_heat_kw for a in x.appliances if a.zone_id == z.zone_id)
            )
            if not z.occupied:
                assert z.cooling_kw == z.electrical_kw == 0


def test_tariff_changes_cost_but_not_physical_operation_and_restoration_is_paid() -> None:
    preset = get_preset("household")
    site = preset.with_updates(solar=SolarArray())
    scenario = scenario_for(site)
    weather = weather_for(scenario)
    a = simulate_baseline(scenario, weather)
    tariff = site.tariff.with_updates(
        weekday=tuple(
            p.with_updates(price_per_kwh=p.price_per_kwh * 7) for p in site.tariff.weekday
        ),
        weekend=tuple(
            p.with_updates(price_per_kwh=p.price_per_kwh * 7) for p in site.tariff.weekend
        ),
    )
    b = simulate_baseline(scenario.with_updates(site=site.with_updates(tariff=tariff)), weather)
    assert b.kpis.electricity_cost == pytest.approx(a.kpis.electricity_cost * 7)
    assert a.schedule == b.schedule
    for x, y in zip(a.intervals, b.intervals, strict=True):
        assert x.grid_import_kw == y.grid_import_kw
        assert x.battery_energy_end_kwh == y.battery_energy_end_kwh
        assert x.zones == y.zones
    charged = sum(x.grid_to_battery_kw for x in a.intervals) / 4
    assert charged > 0
    assert a.kpis.import_cost == pytest.approx(sum(x.energy_cost for x in a.intervals))
    assert a.kpis.grid_import_kwh > a.kpis.served_load_kwh  # Actual round-trip losses.
    assert any("BASELINE_SOC_RESTORATION" in x.action_codes for x in a.intervals)


def test_outage_protects_critical_loads_uses_reserve_and_disables_all_other_classes() -> None:
    original = get_preset("household")
    # Start at reserve with no PV, so critical outage service must actually access it.
    s = scenario_for(
        original.with_updates(
            solar=SolarArray(),
            battery=original.battery.with_updates(
                initial_soc_percent=20.0,
            ),
        )
    ).with_updates(grid_outages=(TimeWindow(start_minute=1080, end_minute=1200),))
    r = simulate_baseline(s, weather_for(s))
    assert not r.issues
    for x in r.intervals[72:80]:
        assert not x.grid_available
        assert x.grid_import_kw == x.solar_export_kw == 0
        assert x.battery_discharge_kw > 0
        assert all(a.served_kw == a.requested_kw for a in x.appliances if a.critical)
        assert all(a.served_kw == 0 for a in x.appliances if not a.critical)
        assert not any(a.group_id in x.shed_group_ids for a in x.appliances if a.critical)
        order = {Flexibility.SHIFTABLE: 0, Flexibility.THERMAL: 1, Flexibility.NORMAL: 2}
        shed_classes = [
            order[next(a.flexibility for a in x.appliances if a.group_id == key)]
            for key in x.shed_group_ids
        ]
        assert shed_classes == sorted(shed_classes)
    assert min(x.battery_soc_percent for x in r.intervals if x.battery_soc_percent is not None) < 20
    assert r.intervals[-1].battery_energy_end_kwh >= initial_energy(s.site.battery)


def test_physical_shortfall_and_unrestorable_soc_are_explicit_infeasibility() -> None:
    original = get_preset("household")
    s = scenario_for(
        original.with_updates(
            solar=SolarArray(),
            battery=original.battery.with_updates(
                capacity_kwh=0.1,
                max_charge_kw=0.1,
                max_discharge_kw=0.1,
            ),
        )
    ).with_updates(grid_outages=(TimeWindow(start_minute=0, end_minute=1440),))
    r = simulate_baseline(s, weather_for(s, irradiance=0.0))
    assert {i.code for i in r.issues} >= {
        "CRITICAL_SUPPLY_INFEASIBLE",
        "TERMINAL_SOC_INFEASIBLE",
        "RUN_SCHEDULE_INFEASIBLE",
    }
    assert not r.kpis.valid_for_comparison
    assert r.kpis.critical_unserved_kwh > 0
    assert r.kpis.comfort.unmet_degree_hours > 0
    assert all(abs(x.balance_residual_kw) < 1e-12 for x in r.intervals)
    assert all(
        not a.critical for x in r.intervals for a in x.appliances if a.group_id in x.shed_group_ids
    )


def test_reproducibility_json_roundtrip_and_forecast_alignment() -> None:
    s = scenario_for()
    weather = weather_for(s)
    a = simulate_baseline(s, weather)
    assert simulate_baseline(s, weather, schedule=a.schedule) == a
    assert PlanResult.model_validate_json(a.model_dump_json()) == a
    with pytest.raises(ValueError, match="48-hour"):
        simulate_baseline(s, weather.day(0))
    wrong = weather_for(scenario_for(day=s.start_date.replace(day=16)))
    with pytest.raises(ValueError, match="aligned"):
        simulate_baseline(s, wrong)
    with pytest.raises(ValueError, match="scheduler"):
        simulate_baseline(s, weather, schedule=a.schedule.with_updates(runs=()))


def test_zero_assets_empty_occupancy_and_editable_heat_estimates() -> None:
    original = get_preset("household")
    zones = tuple(
        z.with_updates(occupancy=OccupancySchedule(weekday=(), weekend=())) for z in original.zones
    )
    site = original.with_updates(
        solar=SolarArray(), battery=Battery(), inverter_ac_limit_kw=0.0, zones=zones, appliances=()
    )
    s = scenario_for(site)
    r = simulate_baseline(s, weather_for(s))
    assert r.kpis.electricity_cost == 0
    assert r.kpis.comfort.comfort_percent is None
    assert r.kpis.comfort.status == "not_applicable"
    assert r.kpis.solar_self_consumption_percent is None
    assert r.kpis.battery_equivalent_cycles is None
    assert all(x.battery_soc_percent is None for x in r.intervals)
    assert not audit_intervals(s, r.intervals)
    heat = LoadSettings()
    edited = heat.with_updates(
        heat_fractions=tuple(h.with_updates(fraction=0.0) for h in heat.heat_fractions)
    )
    regular = scenario_for()
    noheat = simulate_baseline(regular, weather_for(regular), load_settings=edited)
    assert all(a.sensible_heat_kw == 0 for x in noheat.intervals for a in x.appliances)
    assert all(
        a.sensible_heat_kw == 0
        for x in noheat.intervals
        for a in x.appliances
        if a.kind in AC_KINDS
    )
