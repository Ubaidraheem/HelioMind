"""Symmetric inventory valuation, unchanged naive baseline and comfort-matched comparisons."""

from math import sqrt

import pytest

from app.domain.models import Mode, TariffKind
from app.domain.presets import get_preset
from app.domain.results import MetricsSettings, PlanResult
from app.domain.schedules import OccupancySchedule
from app.engine.baseline import simulate_baseline
from app.engine.fair_comparison import RuleComparison, compare_baseline
from app.engine.metrics import simulated_savings_percent
from app.engine.optimizer import simulate_optimizer
from app.engine.prestart import comfort_is_matched, simulate_prestart_baseline
from app.engine.rules import simulate_rules
from tests.m4_fixtures import scenario_for, weather_for


def test_terminal_inventory_value_uses_recoverable_offpeak_energy_for_every_strategy() -> None:
    site = get_preset("household")
    site = site.with_updates(
        appliances=(),
        zones=tuple(
            z.with_updates(occupancy=OccupancySchedule(weekday=(), weekend=())) for z in site.zones
        ),
    )
    s = scenario_for(site)
    weather = weather_for(s, irradiance=1000.0)
    plans = (
        simulate_baseline(s, weather),
        simulate_prestart_baseline(s, weather),
        simulate_rules(s, weather),
        simulate_optimizer(s, weather),
    )
    for plan in plans:
        k = plan.kpis
        assert k.electricity_cost == 0
        assert plan.intervals[-1].battery_energy_end_kwh == 10
        assert k.terminal_surplus_kwh == 5
        assert k.terminal_value_per_stored_kwh == pytest.approx(35 * sqrt(0.9))
        assert k.terminal_energy_credit == pytest.approx(5 * 35 * sqrt(0.9))
        assert k.comparison_cost == pytest.approx(-5 * 35 * sqrt(0.9))
        assert (
            simulated_savings_percent(k, k) is None
        )  # Negative net reference is not a percentage base.
        restored = PlanResult.model_validate_json(plan.model_dump_json())
        assert restored.kpis.comparison_cost == k.comparison_cost


def test_inventory_tolerance_removes_only_roundoff_and_override_is_explicit() -> None:
    s = scenario_for()
    base = simulate_baseline(s, weather_for(s))
    assert base.intervals[-1].battery_energy_end_kwh > 5
    assert base.kpis.terminal_surplus_kwh == base.kpis.terminal_energy_credit == 0
    site = s.site.with_updates(appliances=())
    s = s.with_updates(site=site)
    settings = MetricsSettings(
        terminal_value_per_stored_kwh_override=7.0, terminal_value_multiplier=0.5
    )
    full = simulate_baseline(s, weather_for(s, irradiance=1000.0), metrics_settings=settings)
    assert full.kpis.terminal_surplus_kwh == 5
    assert full.kpis.terminal_value_per_stored_kwh == 3.5
    assert full.kpis.terminal_energy_credit == 17.5
    assert full.metrics_settings == settings


def test_no_offpeak_label_falls_back_to_minimum_dated_import_price() -> None:
    site = get_preset("household")
    tariff = site.tariff.with_updates(
        weekday=tuple(p.with_updates(kind=TariffKind.SHOULDER) for p in site.tariff.weekday),
        weekend=tuple(p.with_updates(kind=TariffKind.SHOULDER) for p in site.tariff.weekend),
    )
    s = scenario_for(site.with_updates(appliances=(), tariff=tariff))
    result = simulate_baseline(s, weather_for(s, irradiance=1000.0))
    assert result.kpis.terminal_value_per_stored_kwh == pytest.approx(35 * sqrt(0.9))


def test_prestart_zero_reproduces_every_original_physical_interval_and_bill() -> None:
    s = scenario_for()
    weather = weather_for(s)
    original = simulate_baseline(s, weather)
    experiment = simulate_prestart_baseline(s, weather, lead_minutes=0)
    assert original.strategy == "baseline"
    assert experiment.strategy == "baseline_prestart"
    assert original.kpis == experiment.kpis
    for a, b in zip(original.intervals, experiment.intervals, strict=True):
        exclude = {"reason_code", "action_codes", "explanation"}
        assert a.model_dump(exclude=exclude) == b.model_dump(exclude=exclude)


def test_prestart_is_uniform_preferred_only_and_does_not_prepare_unscored_tomorrow() -> None:
    s = scenario_for(get_preset("community_hall"))
    r = simulate_prestart_baseline(s, weather_for(s))
    assert r.reference_prestart_minutes == 360
    assert (
        r.intervals[24].zones[0].setpoint_c == s.site.zones[0].comfort.preferred_c
    )  # Prepare noon.
    assert r.intervals[92].zones[0].setpoint_c is None  # Tomorrow's 05:00 is outside this horizon.
    assert all(
        z.setpoint_c is None or z.setpoint_c == s.site.zones[0].comfort.preferred_c
        for x in r.intervals
        for z in x.zones
    )
    for bad in (-15, 1, True, 1455):
        with pytest.raises(ValueError, match="pre-start"):
            simulate_prestart_baseline(s, r.weather, lead_minutes=bad)


@pytest.mark.parametrize("mode", list(Mode))
def test_all_reference_comparisons_are_comfort_matched_and_credit_is_symmetric(
    mode: Mode,
    rule_comparisons: tuple[RuleComparison, ...],
) -> None:
    for row in rule_comparisons:
        if row.rules.scenario.mode != mode:
            continue
        assert row.comfort_matched
        o, c, r = row.baseline, row.comfort_baseline, row.rules
        assert c.schedule == o.schedule == r.schedule
        assert c.scenario == o.scenario == r.scenario
        assert c.metrics_settings == o.metrics_settings == r.metrics_settings
        assert c.kpis.comfort.violating_intervals == r.kpis.comfort.violating_intervals == 0
        assert c.kpis.comfort.unmet_degree_hours == r.kpis.comfort.unmet_degree_hours == 0
        for plan in (o, c, r):
            assert not plan.issues
            assert all(abs(x.balance_residual_kw) < 1e-12 for x in plan.intervals)
            assert (
                plan.intervals[-1].battery_energy_end_kwh
                >= plan.intervals[0].battery_energy_start_kwh
            )
            k = plan.kpis
            assert k.comparison_cost == k.electricity_cost - k.terminal_energy_credit
            assert k.electricity_cost == pytest.approx(
                k.import_cost - k.export_credit + k.demand_cost
            )
        assert row.savings_vs_comfort_percent == pytest.approx(
            100 * (c.kpis.comparison_cost - r.kpis.comparison_cost) / c.kpis.comparison_cost
        )


def test_unmatched_or_different_input_reference_cannot_claim_comfort_matched_savings() -> None:
    s = scenario_for()
    weather = weather_for(s)
    original = simulate_baseline(s, weather)
    rules = simulate_rules(s, weather)
    row = RuleComparison("Solar + battery", original, rules, original)
    assert not row.comfort_matched
    assert row.savings_vs_comfort_percent is None
    matched = simulate_prestart_baseline(s, weather)
    changed = matched.with_updates(
        metrics_settings=matched.metrics_settings.with_updates(
            terminal_value_multiplier=0.5,
        )
    )
    assert not comfort_is_matched(changed, rules)


def test_already_matching_original_reference_is_not_burdened_with_unneeded_prestart() -> None:
    s = scenario_for(get_preset("school"))
    original = simulate_baseline(s, weather_for(s))
    row = compare_baseline(original, "Solar + battery")
    assert comfort_is_matched(original, row.rules)
    assert row.comfort_baseline.reference_prestart_minutes == 0
    assert row.comfort_baseline.kpis == original.kpis
    assert row.savings_vs_comfort_percent == row.savings_vs_occupancy_percent


def test_m5b_arbitrage_loss_remains_reproducible_without_a_baseline_fallback() -> None:
    from app.engine.modes import get_mode

    s = scenario_for(get_preset("clinic")).with_updates(mode=Mode.COST_SAVER)
    weather = weather_for(s)
    guarded = simulate_rules(
        s,
        weather,
        parameters=get_mode(s.mode).with_updates(
            solar_aware_precooling=False, solar_recharge_aware_reserve=False
        ),
    )
    assert guarded.rule_metadata is not None
    meta = guarded.rule_metadata
    assert meta.parameters.allow_grid_arbitrage
    assert meta.arbitrage_rejected
    assert not meta.effective_allow_grid_arbitrage
    assert meta.arbitrage_enabled_comparison_cost is not None
    assert meta.arbitrage_disabled_comparison_cost is not None
    assert meta.arbitrage_enabled_comparison_cost > meta.arbitrage_disabled_comparison_cost
    assert guarded.kpis.comparison_cost == meta.arbitrage_disabled_comparison_cost
    assert "ARBITRAGE_REJECTED" in guarded.intervals[0].action_codes
    assert guarded.strategy == "rules"


def test_m5b_household_eco_gap_is_not_caused_by_arbitrage() -> None:
    from app.engine.modes import get_mode

    site = get_preset("household")
    s = scenario_for(site).with_updates(mode=Mode.COST_SAVER)
    weather = weather_for(s)
    legacy = get_mode(s.mode).with_updates(
        solar_aware_precooling=False, solar_recharge_aware_reserve=False
    )
    cost = simulate_rules(s, weather, parameters=legacy)
    noarb = simulate_rules(s, weather, parameters=legacy.with_updates(allow_grid_arbitrage=False))
    eco = simulate_rules(
        s.with_updates(mode=Mode.ECO),
        weather,
        parameters=get_mode(Mode.ECO).with_updates(
            solar_aware_precooling=False, solar_recharge_aware_reserve=False
        ),
    )
    assert cost.kpis == noarb.kpis
    assert eco.kpis.comparison_cost < cost.kpis.comparison_cost
    assert cost.rule_metadata is not None
    assert (
        cost.rule_metadata.arbitrage_enabled_comparison_cost
        == cost.rule_metadata.arbitrage_disabled_comparison_cost
    )
    assert eco.kpis.solar_curtailed_kwh < cost.kpis.solar_curtailed_kwh
    assert eco.kpis.peak_hour_grid_kwh < cost.kpis.peak_hour_grid_kwh


def test_arbitrage_check_never_accepts_a_higher_adjusted_bill_across_all_120_cases(
    rule_comparisons: tuple[RuleComparison, ...],
) -> None:
    for row in rule_comparisons:
        meta = row.rules.rule_metadata
        assert meta is not None
        if meta.arbitrage_disabled_comparison_cost is not None:
            assert row.rules.kpis.comparison_cost <= meta.arbitrage_disabled_comparison_cost + 1e-8
        if meta.arbitrage_rejected:
            assert not meta.effective_allow_grid_arbitrage
