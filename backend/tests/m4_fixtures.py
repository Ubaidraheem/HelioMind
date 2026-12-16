"""Deterministic offline baseline inputs; no clock or network dependency."""

from datetime import UTC, date, datetime

from app.domain.models import Scenario, Site
from app.domain.presets import get_preset
from app.domain.weather import WeatherRequest, WeatherSeries
from app.engine.environment.weather import generate_synthetic_weather


def scenario_for(site: Site | None = None, *, day: date = date(2026, 6, 15)) -> Scenario:
    selected = get_preset("household") if site is None else site
    return Scenario(id="reference", name="Offline reference", site=selected, start_date=day)


def weather_for(
    scenario: Scenario, *, temperature: float | None = None, irradiance: float | None = None
) -> WeatherSeries:
    weather = generate_synthetic_weather(
        WeatherRequest(
            location=scenario.site.location,
            start_date=scenario.start_date,
            days=2,
            seed=scenario.random_seed,
        ),
        retrieved_at=datetime(2026, 6, 15, tzinfo=UTC),
    )
    return weather.with_updates(
        temperature_c=weather.temperature_c if temperature is None else (temperature,) * 192,
        irradiance_w_m2=weather.irradiance_w_m2 if irradiance is None else (irradiance,) * 192,
    )
