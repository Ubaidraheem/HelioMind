"""Mutated output must fail physical/accounting audits rather than manufacture success."""

import pytest

from app.domain.results import PlanResult
from app.engine.baseline import simulate_baseline
from app.engine.validation import audit_intervals
from tests.m4_fixtures import scenario_for, weather_for


@pytest.fixture(scope="module")
def result() -> PlanResult:
    s = scenario_for()
    return simulate_baseline(s, weather_for(s))


@pytest.mark.parametrize(
    "field,value,code",
    [
        ("solar_curtailed_kw", 99.0, "ENERGY_BALANCE"),
        ("grid_to_battery_kw", 9.0, "INVERTER_CHARGE_LIMIT"),
        ("battery_energy_end_kwh", 9.0, "SOC_DYNAMICS"),
        ("battery_soc_percent", 99.0, "SOC_ACCOUNTING"),
        ("energy_cost", 999.0, "COST_ACCOUNTING"),
        ("grid_available", False, "OUTAGE_GRID_FLOW"),
        ("battery_discharge_kw", 20.0, "INVERTER_OUTPUT_LIMIT"),
        ("solar_export_kw", 1.0, "GRID_OPPOSING_FLOWS"),
    ],
)
def test_corrupted_interval_is_rejected(
    result: PlanResult, field: str, value: object, code: str
) -> None:
    intervals = list(result.intervals)
    # Use a grid-importing interval, so outage/opposing-flow mutations actually exercise grid flow.
    index = next(i for i, x in enumerate(intervals) if x.grid_import_kw > 0.1)
    intervals[index] = intervals[index].with_updates(**{field: value})
    issues = audit_intervals(result.scenario, intervals)
    assert code in {x.code for x in issues}


def test_thermal_service_and_critical_metadata_cannot_be_faked(result: PlanResult) -> None:
    intervals = list(result.intervals)
    x = intervals[0]
    fridge = next(a for a in x.appliances if a.group_id == "refrigerator")
    forged = fridge.with_updates(critical=False)
    z = x.zones[0].with_updates(indoor_temperature_c=25.0, internal_gain_kw=0.0)
    intervals[0] = x.with_updates(
        appliances=tuple(forged if a.group_id == fridge.group_id else a for a in x.appliances),
        zones=(z, *x.zones[1:]),
    )
    issues = audit_intervals(
        result.scenario,
        intervals,
        weather=result.weather,
        schedule=result.schedule,
        load_settings=result.load_settings,
    )
    assert {x.code for x in issues} >= {"APPLIANCE_METADATA", "ZONE_HEAT", "THERMAL_DYNAMICS"}


def test_audit_catches_unpaid_terminal_refill_and_missing_appliances(result: PlanResult) -> None:
    intervals = list(result.intervals)
    intervals[-1] = intervals[-1].with_updates(battery_energy_end_kwh=0.0)
    assert "TERMINAL_SOC_INFEASIBLE" in {
        i.code for i in audit_intervals(result.scenario, intervals)
    }
    intervals = list(result.intervals)
    intervals[0] = intervals[0].with_updates(appliances=())
    assert "APPLIANCE_IDENTITIES" in {i.code for i in audit_intervals(result.scenario, intervals)}
