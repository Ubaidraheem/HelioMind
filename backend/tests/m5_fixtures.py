"""Rule-policy fixtures with fully offline weather and explicit shared inputs."""

from app.domain.models import Scenario
from app.domain.results import LoadSettings, MetricsSettings
from app.domain.rules import RuleParameters
from app.domain.weather import WeatherSeries
from app.engine.baseline import simulate_baseline
from app.engine.environment.timebase import build_timebase
from app.engine.loads import grid_availability
from app.engine.modes import get_mode
from app.engine.rules import RulePolicy
from app.engine.simulation import SimulationInputs


def policy_for(
    scenario: Scenario, weather: WeatherSeries, parameters: RuleParameters | None = None
) -> RulePolicy:
    baseline = simulate_baseline(scenario, weather)
    stamps = build_timebase(scenario.start_date, scenario.site.location.timezone, days=2)
    return RulePolicy(
        SimulationInputs(
            scenario,
            weather,
            stamps,
            grid_availability(scenario, stamps),
            baseline.schedule,
            LoadSettings(),
            MetricsSettings(),
        ),
        get_mode(scenario.mode) if parameters is None else parameters,
    )
