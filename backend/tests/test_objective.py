"""Objective units and the approved numerical comparison, independent of the solver."""

from math import inf, nan

import pytest

from app.domain.rules import ObjectiveWeights
from app.engine.baseline import simulate_baseline
from app.engine.objective import comparison_tolerance, evaluate_objective, no_worse
from tests.m4_fixtures import scenario_for, weather_for


def test_objective_components_use_inventory_adjusted_cost_degree_hours_daily_peak_and_wear() -> (
    None
):
    s = scenario_for()
    p = simulate_baseline(s, weather_for(s))
    p = p.with_updates(
        kpis=p.kpis.with_updates(
            electricity_cost=100.0,
            terminal_energy_credit=10.0,
            max_grid_kw=3.0,
            battery_wear_cost=4.0,
            comfort=p.kpis.comfort.with_updates(unmet_degree_hours=2.0),
        )
    )
    weights = ObjectiveWeights(
        discomfort_per_degree_hour=100.0, peak_per_kw=20.0, battery_wear_multiplier=1.5
    )
    actual = evaluate_objective(p, weights)
    assert actual.comparison_cost == 90
    assert actual.discomfort_penalty == 200
    assert actual.peak_penalty == 60
    assert actual.wear_penalty == 6
    assert actual.total == 356


@pytest.mark.parametrize("reference", (0.0, 100.0, -100.0, 100000.0))
def test_approved_tolerance_is_scale_aware_and_does_not_round_away_failures(
    reference: float,
) -> None:
    tol = comparison_tolerance(reference)
    assert tol == 1e-6 * max(1, abs(reference))
    assert no_worse(reference + tol, reference)
    assert not no_worse(reference + 2 * tol, reference)
    assert not no_worse(nan, reference)
    assert not no_worse(inf, reference)
    assert not no_worse(reference, inf)
    with pytest.raises(ValueError, match="finite"):
        comparison_tolerance(inf)
