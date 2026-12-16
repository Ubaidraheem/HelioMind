"""LP acceptance is measured on the full replay, with explicit forced-failure coverage."""

from types import SimpleNamespace
from typing import Any, NoReturn

import numpy as np
import pytest

from app.domain.models import AC_KINDS, Battery, Mode, SiteType, SolarArray
from app.domain.optimizer import OptimizerSettings
from app.domain.results import PlanResult
from app.domain.schedules import OccupancySchedule, TimeWindow
from app.engine import optimizer
from app.engine.battery import initial_energy
from app.engine.modes import get_mode
from app.engine.objective import evaluate_objective, no_worse
from app.engine.optimizer import simulate_optimizer
from app.engine.optimizer_report import OptimizerComparison
from app.engine.rules import simulate_rules
from app.engine.validation import audit_intervals
from tests.m4_fixtures import scenario_for, weather_for


@pytest.mark.parametrize("mode", list(Mode))
@pytest.mark.parametrize("kind", list(SiteType))
@pytest.mark.parametrize(
    "configuration", ("Grid only", "Solar only", "Battery only", "Solar + battery")
)
def test_every_optimizer_plan_is_replayed_and_meets_weighted_and_cost_saver_acceptance(
    optimizer_comparisons: tuple[OptimizerComparison, ...],
    mode: Mode,
    kind: SiteType,
    configuration: str,
) -> None:
    row = next(
        r
        for r in optimizer_comparisons
        if r.optimizer.scenario.mode == mode
        and r.optimizer.scenario.site.site_type == kind
        and r.reference.configuration == configuration
    )
    p, rules = row.optimizer, row.reference.rules
    m = p.optimizer_metadata
    assert m is not None and m.status == "solved", m
    assert m.objective_accepted and m.cost_saver_accepted
    assert not p.issues and p.kpis.valid_for_comparison
    assert p.schedule == rules.schedule
    assert p.load_settings == rules.load_settings and p.metrics_settings == rules.metrics_settings
    assert m.simulated_objective == evaluate_objective(p, m.weights)
    assert no_worse(m.simulated_objective.total, m.rules_objective.total)
    assert p.intervals[-1].battery_energy_end_kwh >= initial_energy(p.scenario.site.battery)
    assert len(m.predictions) == 96
    assert m.cost_gap is not None and abs(m.cost_gap) < 1e-5
    assert (
        audit_intervals(
            p.scenario,
            p.intervals,
            weather=p.weather,
            schedule=p.schedule,
            load_settings=p.load_settings,
        )
        == ()
    )
    for actual, reference, prediction in zip(
        p.intervals, rules.intervals, m.predictions, strict=True
    ):
        assert abs(actual.balance_residual_kw) < 1e-12
        assert actual.reason_code and actual.explanation
        assert actual.reason_code in actual.action_codes
        assert abs(prediction.grid_import_kw - actual.grid_import_kw) < 1e-6
        for group in p.scenario.site.appliances:
            if group.kind not in AC_KINDS:
                a = next(a for a in actual.appliances if a.group_id == group.id)
                b = next(a for a in reference.appliances if a.group_id == group.id)
                assert a.served_kw == b.served_kw
    if mode == Mode.COST_SAVER:
        assert no_worse(p.kpis.comparison_cost, rules.kpis.comparison_cost)
        for before, after in zip(rules.kpis.zone_comfort, p.kpis.zone_comfort, strict=True):
            assert after.comfort.violating_intervals <= before.comfort.violating_intervals
            assert after.comfort.unmet_degree_hours <= before.comfort.unmet_degree_hours + 1e-9
    restored = PlanResult.model_validate_json(p.model_dump_json())
    assert restored == p


@pytest.mark.parametrize("failure", ("status", "exception", "nonfinite", "certificate"))
def test_forced_solver_failure_falls_back_without_an_optimizer_success_claim(
    monkeypatch: pytest.MonkeyPatch,
    failure: str,
) -> None:
    s = scenario_for()
    w = weather_for(s)
    rules = simulate_rules(s, w)
    original = optimizer.linprog

    def force(*args: Any, **kwargs: Any) -> Any:
        if failure == "exception":
            raise RuntimeError("forced HiGHS failure")
        if failure == "status":
            return SimpleNamespace(success=False, status=2, x=None, message="forced infeasibility")
        result = original(*args, **kwargs)
        result.x[0] = np.nan if failure == "nonfinite" else result.x[0] + 1
        return result

    monkeypatch.setattr(optimizer, "linprog", force)
    p = simulate_optimizer(s, w, reference_rules=rules)
    assert p.optimizer_metadata is not None and p.optimizer_metadata.status == "fallback"
    assert not p.optimizer_metadata.objective_accepted
    assert p.kpis == rules.kpis and p.issues == rules.issues
    assert all(
        i.reason_code == "OPTIMIZER_FALLBACK" and "fallback" in i.explanation for i in p.intervals
    )


def test_reference_accounting_and_inputs_cannot_be_changed_to_fake_an_incumbent() -> None:
    s = scenario_for()
    w = weather_for(s)
    rules = simulate_rules(s, w)
    with pytest.raises(ValueError, match="accounting"):
        simulate_optimizer(
            s,
            w,
            reference_rules=rules.with_updates(kpis=rules.kpis.with_updates(electricity_cost=1.0)),
        )
    with pytest.raises(ValueError, match="identical"):
        simulate_optimizer(
            s,
            w,
            reference_rules=rules.with_updates(weather=w.with_updates(temperature_c=(39.0,) * 192)),
        )
    with pytest.raises(ValueError, match="mode"):
        simulate_optimizer(s, w, parameters=get_mode(Mode.ECO), reference_rules=rules)


def test_small_no_asset_no_occupancy_case_has_zero_cost_and_no_fake_comfort() -> None:
    s = scenario_for()
    s = s.with_updates(
        site=s.site.with_updates(
            appliances=(),
            solar=SolarArray(),
            battery=Battery(),
            inverter_ac_limit_kw=0.0,
            zones=tuple(
                z.with_updates(occupancy=OccupancySchedule(weekday=(), weekend=()))
                for z in s.site.zones
            ),
        )
    )
    p = simulate_optimizer(s, weather_for(s))
    assert p.optimizer_metadata is not None and p.optimizer_metadata.status == "solved"
    assert p.kpis.comparison_cost == 0
    assert p.kpis.comfort.comfort_percent is None
    assert p.kpis.comfort.unmet_degree_hours == 0


def test_unmet_comfort_remains_soft_when_no_ac_can_cool_the_room() -> None:
    s = scenario_for()
    s = s.with_updates(
        site=s.site.with_updates(
            appliances=tuple(g for g in s.site.appliances if g.kind not in AC_KINDS),
            solar=SolarArray(),
            battery=Battery(),
            inverter_ac_limit_kw=0.0,
        )
    )
    p = simulate_optimizer(s, weather_for(s, temperature=42.0))
    assert p.optimizer_metadata is not None and p.optimizer_metadata.status == "solved"
    assert not p.issues
    assert p.kpis.comfort.unmet_degree_hours > 0
    assert p.kpis.comfort.violation_percent is not None and p.kpis.comfort.violation_percent > 0


def test_export_and_storage_share_one_physical_inverter_without_opposing_flows() -> None:
    s = scenario_for()
    s = s.with_updates(
        site=s.site.with_updates(
            solar=s.site.solar.with_updates(net_metering_enabled=True),
            tariff=s.site.tariff.with_updates(export_price_per_kwh=15.0),
        )
    )
    p = simulate_optimizer(s, weather_for(s))
    assert p.optimizer_metadata is not None and p.optimizer_metadata.status == "solved"
    assert not p.issues
    for i in p.intervals:
        assert i.grid_import_kw * i.solar_export_kw < 1e-12
        assert i.battery_charge_kw * i.battery_discharge_kw < 1e-12
        assert (
            i.grid_to_battery_kw * (i.solar_to_load_kw + i.solar_export_kw + i.battery_discharge_kw)
            < 1e-12
        )


def test_individually_commanded_ac_units_with_different_cops_use_the_same_full_model() -> None:
    s = scenario_for()
    original = next(g for g in s.site.appliances if g.ac is not None)
    assert original.ac is not None
    unit = original.ac.with_updates(cop=5.0)
    extra = original.with_updates(
        id="zz_efficient_ac", ac=unit, rated_watts=unit.cooling_capacity_kw / 5 * 1000
    )
    s = s.with_updates(site=s.site.with_updates(appliances=(*s.site.appliances, extra)))
    p = simulate_optimizer(s, weather_for(s))
    assert p.optimizer_metadata is not None and p.optimizer_metadata.status == "solved"
    assert not p.issues
    assert p.optimizer_metadata.cost_gap is not None and abs(p.optimizer_metadata.cost_gap) < 1e-5


def test_known_outage_is_replayed_with_only_critical_service_and_real_terminal_restoration() -> (
    None
):
    s = scenario_for().with_updates(grid_outages=(TimeWindow(start_minute=1140, end_minute=1200),))
    p = simulate_optimizer(s, weather_for(s))
    assert p.optimizer_metadata is not None and p.optimizer_metadata.status == "solved"
    assert not p.issues
    assert p.intervals[-1].battery_energy_end_kwh >= initial_energy(s.site.battery)
    for i in p.intervals:
        if not i.grid_available:
            assert i.grid_import_kw == i.solar_export_kw == 0
            assert all(a.served_kw == 0 for a in i.appliances if not a.critical)
            assert all(a.served_kw == a.requested_kw for a in i.appliances if a.critical)


def test_infeasible_critical_outage_is_reported_instead_of_shedding_or_fabricating_supply(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    s = scenario_for()
    s = s.with_updates(
        site=s.site.with_updates(solar=SolarArray(), battery=Battery(), inverter_ac_limit_kw=0.0),
        grid_outages=(TimeWindow(start_minute=1080, end_minute=1200),),
    )

    def unexpected(*args: object, **kwargs: object) -> NoReturn:
        raise AssertionError("infeasible critical service cannot be an LP acceptance claim")

    monkeypatch.setattr(optimizer, "linprog", unexpected)
    p = simulate_optimizer(s, weather_for(s))
    assert p.optimizer_metadata is not None and p.optimizer_metadata.status == "fallback"
    assert not p.kpis.valid_for_comparison
    assert any(i.code == "CRITICAL_SUPPLY_INFEASIBLE" for i in p.issues)


@pytest.mark.parametrize("seconds", (0.0, -1.0, float("nan")))
def test_solver_settings_reject_invalid_time_limit(seconds: float) -> None:
    with pytest.raises(ValueError):
        OptimizerSettings(time_limit_seconds=seconds)
