"""Mode parameters are editable validated snapshots and produce observable policy differences."""

import pytest
from pydantic import ValidationError

from app.domain.models import Mode, SiteType
from app.domain.rules import RuleParameters
from app.domain.schedules import TimeWindow
from app.engine.modes import get_mode
from app.engine.rules import simulate_rules
from app.engine.rules_report import RuleComparison
from tests.m4_fixtures import scenario_for, weather_for
from tests.m5_fixtures import policy_for


@pytest.mark.parametrize("mode", list(Mode))
def test_each_mode_is_finite_validated_editable_and_saved_in_results(
    mode: Mode,
    rule_comparisons: tuple[RuleComparison, ...],
) -> None:
    p = get_mode(mode)
    assert RuleParameters.model_validate_json(p.model_dump_json()) == p
    assert get_mode(mode) is not p
    assert p.with_updates(peak_relaxation_c=0.25).peak_relaxation_c == 0.25
    assert all(
        r.rules.rule_metadata is not None and r.rules.rule_metadata.parameters == p
        for r in rule_comparisons
        if r.rules.scenario.mode == mode
    )


def test_five_modes_change_the_result_without_changing_baseline_or_appliance_jobs(
    rule_comparisons: tuple[RuleComparison, ...],
) -> None:
    rows = [
        r
        for r in rule_comparisons
        if r.configuration == "Solar + battery"
        and r.rules.scenario.site.site_type == SiteType.HOUSEHOLD
    ]
    assert len(rows) == 5
    assert len({r.rules.kpis.electricity_cost for r in rows}) == 5
    assert len({r.baseline.kpis.electricity_cost for r in rows}) == 1
    assert all(r.rules.schedule == rows[0].rules.schedule for r in rows)
    assert len({r.rules.kpis.peak_hour_grid_kwh for r in rows}) > 1


def test_invalid_mode_or_parameter_ranges_are_rejected() -> None:
    with pytest.raises(ValueError):
        get_mode("unknown")
    p = get_mode(Mode.BALANCED)
    for field, value in (
        ("precool_hours", 1.0),
        ("precool_delta_c", 3.0),
        ("night_soc_target", 1.1),
        ("fan_peak_duty", 0.0),
        ("comfort_margin_c", 0.0),
    ):
        with pytest.raises(ValidationError):
            p.with_updates(**{field: value})
    s = scenario_for()
    with pytest.raises(ValueError, match="match"):
        simulate_rules(s, weather_for(s), parameters=get_mode(Mode.ECO))


def test_grid_arbitrage_is_an_editable_parameter_not_a_hidden_mode_branch() -> None:
    from app.domain.models import SolarArray

    s = scenario_for()
    s = s.with_updates(site=s.site.with_updates(solar=SolarArray()))
    weather = weather_for(s)
    enabled = policy_for(s, weather, get_mode(s.mode))
    disabled = policy_for(s, weather, get_mode(s.mode).with_updates(allow_grid_arbitrage=False))
    assert enabled.route(0, 6.5, 1.0, 0.0, grid_available=True).grid_charging_equivalent_kw > 0
    assert disabled.route(0, 6.5, 1.0, 0.0, grid_available=True).grid_charging_equivalent_kw == 0


def test_editable_night_window_uses_shared_local_clock_boundaries() -> None:
    from app.domain.models import SolarArray

    s = scenario_for()
    s = s.with_updates(site=s.site.with_updates(solar=SolarArray()))
    weather = weather_for(s)
    p = get_mode(s.mode).with_updates(allow_grid_arbitrage=False)
    a = policy_for(s, weather, p)
    b = policy_for(
        s, weather, p.with_updates(night_window=TimeWindow(start_minute=360, end_minute=1080))
    )
    assert a.route(0, 5.0, 1.0, 0.0, grid_available=True).grid_charging_equivalent_kw > 0
    assert b.route(0, 5.0, 1.0, 0.0, grid_available=True).grid_charging_equivalent_kw == 0
