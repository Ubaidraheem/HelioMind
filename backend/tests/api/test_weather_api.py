"""Offline weather is the default; injected transports prove actual source/fallback metadata."""

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.domain.presets import get_preset
from app.domain.weather import WeatherRequest
from app.engine.environment.weather import WeatherProvider
from app.main import create_app


@pytest.mark.parametrize("days,count", ((1, 96), (2, 192), (7, 672)))
def test_weather_offline_metadata(client: TestClient, days: int, count: int) -> None:
    payload = {
        "request": {
            "location": get_preset("household").location.model_dump(mode="json"),
            "start_date": "2026-06-15",
            "days": days,
            "seed": 42,
        }
    }
    response = client.post("/api/weather", json=payload)
    assert response.status_code == 200, response.text
    body = response.json()
    assert len(body["weather"]["timestamps"]) == count
    assert body["metadata"]["weather_source"] == "synthetic"
    assert body["metadata"]["seed"] == 42 and body["metadata"]["date"] == "2026-06-15"
    assert body["metadata"]["weather_provenance"]["fallback_reason"] == "offline_requested"


@pytest.mark.parametrize("fail", (False, True))
def test_injected_open_meteo_or_fallback_reports_actual_source(fail: bool) -> None:
    class FixtureTransport:
        def fetch(self, request: WeatherRequest) -> object:
            if fail:
                raise OSError("forced offline adapter")
            path = Path(__file__).parents[1] / "fixtures/weather/open_meteo_hourly.json"
            return json.loads(path.read_text(encoding="utf-8"))

    provider = WeatherProvider(
        transport=FixtureTransport(), clock=lambda: datetime(2026, 6, 14, 12, tzinfo=UTC)
    )
    with TestClient(create_app(database_url="sqlite://", weather_provider=provider)) as client:
        response = client.post(
            "/api/weather",
            json={
                "offline": False,
                "request": {
                    "location": get_preset("household").location.model_dump(mode="json"),
                    "start_date": "2026-06-15",
                    "days": 2,
                    "seed": 42,
                },
            },
        )
        assert response.status_code == 200, response.text
        meta = response.json()["metadata"]
        assert meta["weather_source"] == ("synthetic" if fail else "Open-Meteo")
        assert meta["weather_provenance"]["fallback_reason"] == (
            "transport_error" if fail else None
        )
