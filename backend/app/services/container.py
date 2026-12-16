"""Explicit app-owned service state, injectable for isolated API tests."""

from dataclasses import dataclass

from app.engine.environment.weather import WeatherProvider
from app.services.database import Database
from app.services.simulation import SimulationService


@dataclass(frozen=True)
class Services:
    database: Database
    weather: WeatherProvider
    simulation: SimulationService
