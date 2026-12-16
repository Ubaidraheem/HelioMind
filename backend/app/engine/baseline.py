"""Naive baseline wrapper around the shared physical/accounting simulator."""

from app.domain.models import Scenario
from app.domain.results import LoadSettings, MetricsSettings, PlanResult, SharedLoadSchedule
from app.domain.weather import WeatherSeries
from app.engine.simulation import simulate_plan


def simulate_baseline(
    scenario: Scenario,
    weather: WeatherSeries,
    *,
    schedule: SharedLoadSchedule | None = None,
    load_settings: LoadSettings | None = None,
    metrics_settings: MetricsSettings | None = None,
) -> PlanResult:
    return simulate_plan(
        scenario,
        weather,
        schedule=schedule,
        load_settings=load_settings,
        metrics_settings=metrics_settings,
    )
