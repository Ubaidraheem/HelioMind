"""M5c solar acceptance, previous-win protection and real policy ablations."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from app.domain.models import Mode, SiteType
from app.engine.fair_comparison import RuleComparison
from app.engine.modes import get_mode
from app.engine.solar_report import (
    load_previous_costs,
    load_previous_trace,
    previous_wins,
    render_solar_report,
)
from tests.m4_fixtures import scenario_for, weather_for
from tests.m5_fixtures import policy_for

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.mark.parametrize("mode", (Mode.COST_SAVER, Mode.BALANCED, Mode.ECO))
@pytest.mark.parametrize("site_type", list(SiteType))
@pytest.mark.parametrize("configuration", ("Solar only", "Solar + battery"))
def test_solar_cost_is_within_two_percent_of_matched_reference_at_full_comfort(
    rule_comparisons: tuple[RuleComparison, ...],
    mode: Mode,
    site_type: SiteType,
    configuration: str,
) -> None:
    row = next(
        row
        for row in rule_comparisons
        if row.rules.scenario.mode == mode
        and row.rules.scenario.site.site_type == site_type
        and row.configuration == configuration
    )
    assert row.comfort_matched
    assert row.rules.kpis.comfort.comfort_percent == 100
    assert row.rules.kpis.comfort.unmet_degree_hours == 0
    assert row.rules.kpis.comparison_cost <= row.comfort_baseline.kpis.comparison_cost * 1.02 + 1e-8


def test_previous_wins_do_not_regress_and_neither_reference_is_changed(
    rule_comparisons: tuple[RuleComparison, ...],
) -> None:
    previous = load_previous_costs(FIXTURES / "m5b_costs.json")
    assert previous.source_commit == "0e651e4"
    assert len(previous.rows) == len(rule_comparisons) == 120
    lookup = {
        (row.rules.scenario.mode, row.rules.scenario.site.id, row.configuration): row
        for row in rule_comparisons
    }
    for old in previous.rows:
        row = lookup[old.mode, old.site_id, old.configuration]
        assert row.baseline.kpis.comparison_cost == pytest.approx(old.original_cost, abs=1e-8)
        assert row.comfort_baseline.kpis.comparison_cost == pytest.approx(
            old.reference_cost, abs=1e-8
        )
    for old in previous_wins(previous):
        row = lookup[old.mode, old.site_id, old.configuration]
        assert row.rules.kpis.comparison_cost <= old.rules_cost * 1.01 + 1e-8


def test_optional_solar_guards_select_complete_cost_and_comfort_checked_traces(
    rule_comparisons: tuple[RuleComparison, ...],
) -> None:
    thermal_rejections = policy_rejections = accepted_windows = 0
    for row in rule_comparisons:
        rule = row.rules
        meta = rule.rule_metadata
        assert meta is not None
        if meta.solar_disabled_comparison_cost is not None:
            assert rule.kpis.comparison_cost <= meta.solar_disabled_comparison_cost + 1e-8
        if meta.solar_policy_disabled_comparison_cost is not None:
            assert rule.kpis.comparison_cost <= meta.solar_policy_disabled_comparison_cost + 1e-8
        if meta.solar_precooling_rejected:
            thermal_rejections += 1
            assert not meta.effective_solar_aware_precooling
            assert "SOLAR_PRECOOL_REJECTED" in rule.intervals[0].action_codes
        if meta.solar_policy_rejected:
            policy_rejections += 1
            assert not meta.effective_solar_aware_precooling
            assert not meta.effective_solar_recharge_aware_reserve
            assert "SOLAR_POLICY_REJECTED" in rule.intervals[0].action_codes
        accepted_windows += sum("SOLAR_THERMAL_WINDOW" in x.action_codes for x in rule.intervals)
    assert thermal_rejections and policy_rejections and accepted_windows


def test_solar_preparation_uses_thermal_retention_and_does_not_require_full_soc() -> None:
    s = scenario_for()
    weather = weather_for(s, irradiance=1000.0)
    slow = policy_for(s, weather)
    zone = s.site.zones[0]
    # 11:00 is before Balanced's old 15:00 window; 50% SOC is below its 90% gate.
    target = slow.choose_target(44, zone, 25.0, 0.0, 5.0)
    assert "SOLAR_THERMAL_WINDOW" in target.actions
    assert target.setpoint_c is not None
    assert zone.comfort.minimum_c <= target.setpoint_c < zone.comfort.preferred_c
    fast_zone = zone.with_updates(thermal=zone.thermal.with_updates(capacitance_kwh_per_c=0.1))
    fast_s = s.with_updates(
        site=s.site.with_updates(
            zones=tuple(fast_zone if z.id == zone.id else z for z in s.site.zones)
        )
    )
    fast = policy_for(fast_s, weather)
    assert "SOLAR_THERMAL_WINDOW" not in fast.choose_target(44, fast_zone, 25.0, 0.0, 5.0).actions
    dark = policy_for(s, weather_for(s, irradiance=0.0))
    assert "SOLAR_THERMAL_WINDOW" not in dark.choose_target(44, zone, 25.0, 0.0, 5.0).actions


def test_future_solar_can_reduce_optional_peak_hold_but_not_configured_reserve() -> None:
    s = scenario_for()
    weather = weather_for(s, irradiance=1000.0)
    weather = weather.with_updates(
        irradiance_w_m2=tuple(
            1000.0 if 6 <= stamp.hour < 18 else 0.0 for stamp in weather.timestamps
        )
    )
    aware = policy_for(s, weather)
    old_hold = policy_for(
        s, weather, get_mode(s.mode).with_updates(solar_recharge_aware_reserve=False)
    )
    new_floor, _, codes = aware._storage_targets(32)
    old_floor, _, _ = old_hold._storage_targets(32)
    assert new_floor < old_floor
    assert new_floor >= s.site.battery.capacity_kwh * s.site.battery.reserve_soc_percent / 100
    assert "FORECAST_SOLAR_RECHARGE" in codes


@pytest.mark.parametrize("bad", (0.0, 1.0, -0.1, 1.1, True))
def test_cold_retention_is_an_editable_validated_fraction(bad: float) -> None:
    with pytest.raises(ValidationError):
        get_mode(Mode.BALANCED).with_updates(solar_cold_retention=bad)


def test_solar_evidence_is_fresh_and_contains_every_household_interval(
    rule_comparisons: tuple[RuleComparison, ...],
) -> None:
    previous = load_previous_costs(FIXTURES / "m5b_costs.json")
    trace = load_previous_trace(FIXTURES / "m5b_household_trace.json")
    assert len(trace.intervals) == 96
    assert tuple(x.index for x in trace.intervals) == tuple(range(96))
    assert trace.source_commit == previous.source_commit
    assert Path("../docs/M5C_SOLAR_REPORT.md").read_text(encoding="utf-8") == render_solar_report(
        rule_comparisons, previous, trace
    )
