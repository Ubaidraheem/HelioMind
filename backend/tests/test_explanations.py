"""Every simulated rule interval has accurate nonempty reasons and readable explanations."""

import pytest

from app.domain.models import Mode
from app.engine.dispatch import EnergyFlows
from app.engine.explanations import ACTION_TEXT, explain_rule_interval, primary_rule_reason
from app.engine.rules_report import RuleComparison


def test_all_modes_and_scenarios_have_no_unexplained_intervals(
    rule_comparisons: tuple[RuleComparison, ...],
) -> None:
    for row in rule_comparisons:
        for x in row.rules.intervals:
            assert x.reason_code.strip() and x.explanation.strip()
            assert x.action_codes and all(code in ACTION_TEXT for code in x.action_codes)
            assert x.reason_code == primary_rule_reason(x.action_codes)
            assert "kW" in x.explanation and "kWh" in x.explanation
            if "GRID_CHARGE_CHEAP" in x.action_codes:
                assert x.grid_import_kw > 0
                assert x.battery_energy_end_kwh > x.battery_energy_start_kwh
            if "CHARGE_FROM_SURPLUS" in x.action_codes:
                assert x.solar_to_battery_kw > 0
            if "PEAK_BATTERY_DISCHARGE" in x.action_codes:
                assert x.battery_discharge_kw > 0


def test_safety_and_comfort_reasons_outrank_economic_actions() -> None:
    assert primary_rule_reason(("SOLAR_DIRECT", "OUTAGE_CRITICAL_ONLY")) == "OUTAGE_CRITICAL_ONLY"
    assert primary_rule_reason(("GRID_CHARGE_CHEAP", "COMFORT_OVERRIDE")) == "COMFORT_OVERRIDE"
    assert (
        primary_rule_reason(("OUTAGE_CRITICAL_ONLY", "CRITICAL_SUPPLY_INFEASIBLE"))
        == "CRITICAL_SUPPLY_INFEASIBLE"
    )


def test_empty_and_unknown_reasons_are_not_silently_accepted() -> None:
    flows = EnergyFlows(0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 1.0, 5.0, False)
    for codes in ((), ("UNRECOGNIZED",)):
        with pytest.raises(ValueError, match="known"):
            explain_rule_interval(Mode.BALANCED, codes, flows, 5.0, critical_shortfall_kw=0.0)
        with pytest.raises(ValueError, match="known"):
            primary_rule_reason(codes)
