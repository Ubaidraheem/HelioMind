"""Explicit offline weather by default; online failures retain synthetic provenance."""

from fastapi import APIRouter, Request

from app.api.dependencies import ServicesDep, expose_metadata
from app.api.schemas import ResponseMetadata, WeatherAPIRequest, WeatherResponse

router = APIRouter(prefix="/api/weather", tags=["weather"])


@router.post("", response_model=WeatherResponse)
def get_weather(
    payload: WeatherAPIRequest, request: Request, services: ServicesDep
) -> WeatherResponse:
    weather = services.weather.get_weather(payload.request, offline=payload.offline)
    meta = ResponseMetadata(
        strategy="weather",
        context="simulation",
        date=payload.request.start_date,
        seed=payload.request.seed,
        weather_provenance=weather.metadata,
        weather_source="synthetic" if weather.metadata.source == "synthetic" else "Open-Meteo",
    )
    return WeatherResponse(metadata=expose_metadata(request, meta), weather=weather)
