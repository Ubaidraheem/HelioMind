"""Hand-computed bills, demand proration, emissions, cycling and savings denominators."""

from datetime import date
from math import sqrt

import pytest

from app.domain.models import Battery, SolarArray
from app.domain.presets import get_preset
from app.domain.results import MetricsSettings
from app.engine.baseline import simulate_baseline
from app.engine.metrics import simulated_savings_percent
from tests.m4_fixtures import scenario_for, weather_for


def test_manual_flat_load_cost_and_actual_month_length_prior_peak() -> None:
    original = get_preset("household")
    fridge = next(g for g in original.appliances if g.id == "refrigerator")
    tariff = original.tariff.with_updates(
        monthly_demand_charge_per_kw=300.0, prior_month_to_date_peak_kw=2.0
    )
    site = original.with_updates(
        appliances=(fridge,),
        battery=Battery(),
        solar=SolarArray(),
        inverter_ac_limit_kw=0.0,
        tariff=tariff,
    )
    s = scenario_for(site, day=date(2024, 2, 1))  # Thursday in a leap-year February.
    r = simulate_baseline(
        s,
        weather_for(s),
        metrics_settings=MetricsSettings(
            grid_emission_factor_kg_per_kwh=0.7,
        ),
    )
    k = r.kpis
    # 150W * 35% duty = 0.0525kW. Thu weekday: 8h offpeak35, 12h shoulder45, 4h peak65.
    assert k.grid_import_kwh == pytest.approx(0.0525 * 24)
    assert k.import_cost == pytest.approx(0.0525 * (8 * 35 + 12 * 45 + 4 * 65))
    assert k.peak_hour_grid_kwh == pytest.approx(0.0525 * 4)
    assert k.max_grid_kw == pytest.approx(0.0525)
    assert k.demand_cost == pytest.approx(300 * 2 / 29)
    assert k.electricity_cost == pytest.approx(k.import_cost + 600 / 29)
    assert k.grid_carbon_kg == pytest.approx(1.26 * 0.7)
    assert k.battery_internal_throughput_kwh == 0
    assert k.battery_equivalent_cycles is None
    assert k.solar_self_consumption_percent is None
    assert k.label == "simulated"
    assert r.metrics_settings.grid_emission_factor_kg_per_kwh == 0.7
    # Current day maximum dominates an editable unknown prior peak; June has 30 days.
    s = scenario_for(site.with_updates(tariff=tariff.with_updates(prior_month_to_date_peak_kw=0.0)))
    june = simulate_baseline(s, weather_for(s))
    assert june.kpis.demand_cost == pytest.approx(300 * 0.0525 / 30)


def test_export_credit_and_curtailment_have_distinct_accounting() -> None:
    original = get_preset("household")
    site = original.with_updates(
        appliances=(),
        battery=Battery(),
        inverter_ac_limit_kw=1.0,
        solar=original.solar.with_updates(net_metering_enabled=True),
        tariff=original.tariff.with_updates(export_price_per_kwh=10.0),
    )
    s = scenario_for(site)
    r = simulate_baseline(s, weather_for(s, irradiance=1000.0))
    assert r.kpis.solar_potential_kwh == 5 * 0.8 * 24
    assert r.kpis.grid_export_kwh == 24
    assert r.kpis.export_credit == 240
    assert r.kpis.solar_curtailed_kwh == 72
    assert r.kpis.solar_self_consumption_percent == 0
    assert r.kpis.electricity_cost == -240
    assert r.kpis.grid_carbon_kg == 0  # No assumed avoided emissions credit for export.


def test_internal_throughput_cycles_and_ac_boundary_wear_are_distinct() -> None:
    original = get_preset("household")
    s = scenario_for(
        original.with_updates(battery=original.battery.with_updates(wear_cost_per_kwh=2.0))
    )
    r = simulate_baseline(s, weather_for(s))
    internal = sum(
        (sqrt(0.9) * x.battery_charge_kw + x.battery_discharge_kw / sqrt(0.9)) / 4
        for x in r.intervals
    )
    ac_throughput = sum((x.battery_charge_kw + x.battery_discharge_kw) / 4 for x in r.intervals)
    assert r.kpis.battery_internal_throughput_kwh == pytest.approx(internal)
    assert r.kpis.battery_equivalent_cycles == pytest.approx(internal / 20)
    assert r.kpis.battery_wear_cost == pytest.approx(2 * ac_throughput)
    assert r.kpis.electricity_cost == pytest.approx(sum(x.energy_cost for x in r.intervals))
    used = sum((x.solar_to_load_kw + x.solar_to_battery_kw) / 4 for x in r.intervals)
    assert r.kpis.solar_self_consumption_percent == pytest.approx(
        100 * used / r.kpis.solar_potential_kwh
    )


def test_simulated_savings_can_be_negative_or_undefined_and_cannot_compare_infeasibility() -> None:
    s = scenario_for()
    k = simulate_baseline(s, weather_for(s)).kpis
    assert simulated_savings_percent(
        k, k.with_updates(electricity_cost=k.electricity_cost * 1.1)
    ) == pytest.approx(-10)
    assert simulated_savings_percent(k, k.with_updates(electricity_cost=0.0)) == 100
    assert simulated_savings_percent(k.with_updates(electricity_cost=0.0), k) is None
    assert simulated_savings_percent(k.with_updates(electricity_cost=-1.0), k) is None
    assert simulated_savings_percent(k, k.with_updates(valid_for_comparison=False)) is None
    with pytest.raises(ValueError, match="currency"):
        simulated_savings_percent(k, k.with_updates(currency="USD"))
