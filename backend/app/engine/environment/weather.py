"""Pure synthetic/normalization functions with an explicit HTTP/cache/clock adapter."""

from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from typing import Annotated, Protocol, Self

import httpx2
import numpy as np
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.domain.base import DomainModel, NonNegative, Percentage, Positive
from app.domain.weather import (
    FloatArray,
    SyntheticWeatherSettings,
    WeatherMetadata,
    WeatherRequest,
    WeatherSeries,
)
from app.engine.environment.cache import MemoryWeatherCache, WeatherCache, cache_key
from app.engine.environment.solar import irradiance_from_clouds
from app.engine.environment.timebase import STEP_SECONDS, build_timebase

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


class WeatherProviderSettings(DomainModel):
    cache_ttl_seconds: NonNegative = 3600.0
    timeout_seconds: Positive = 5.0
    synthetic: SyntheticWeatherSettings = Field(default_factory=SyntheticWeatherSettings)


class WeatherTransport(Protocol):
    def fetch(self, request: WeatherRequest) -> object: ...


def forecast_parameters(request: WeatherRequest) -> dict[str, str]:
    stamps = build_timebase(request.start_date, request.location.timezone, days=request.days)
    # UTC date padding includes both interpolation endpoints and the final radiation-hour label.
    start = stamps[0].astimezone(UTC).date()
    end = (stamps[-1].astimezone(UTC) + timedelta(seconds=STEP_SECONDS)).date()
    return {
        "latitude": str(request.location.latitude),
        "longitude": str(request.location.longitude),
        "hourly": "temperature_2m,relative_humidity_2m,cloud_cover,shortwave_radiation",
        "temperature_unit": "celsius",
        "timezone": "UTC",
        "timeformat": "unixtime",
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
    }


class OpenMeteoTransport:
    def __init__(
        self, *, timeout_seconds: float = 5.0, client: httpx2.Client | None = None
    ) -> None:
        validated = WeatherProviderSettings(timeout_seconds=timeout_seconds)
        self.timeout_seconds = validated.timeout_seconds
        self.client = client

    def fetch(self, request: WeatherRequest) -> object:
        if self.client is not None:
            response = self.client.get(
                OPEN_METEO_URL,
                params=forecast_parameters(request),
                timeout=self.timeout_seconds,
            )
        else:
            with httpx2.Client(timeout=self.timeout_seconds, trust_env=False) as client:
                response = client.get(OPEN_METEO_URL, params=forecast_parameters(request))
        response.raise_for_status()
        payload: object = response.json()
        return payload


class _HourlyPayload(BaseModel):
    model_config = ConfigDict(extra="ignore", allow_inf_nan=False)

    time: tuple[Annotated[int, Field(strict=True)], ...]
    temperature_2m: tuple[Annotated[float, Field(gt=-273.15, strict=True)], ...]
    relative_humidity_2m: tuple[Percentage, ...]
    cloud_cover: tuple[Percentage, ...]
    shortwave_radiation: tuple[NonNegative, ...]

    @model_validator(mode="after")
    def validate_hours(self) -> Self:
        if len(self.time) < 2 or any(
            len(values) != len(self.time)
            for values in (
                self.temperature_2m,
                self.relative_humidity_2m,
                self.cloud_cover,
                self.shortwave_radiation,
            )
        ):
            raise ValueError("forecast hourly arrays must be aligned and have at least two points")
        if any(b - a != 3600 for a, b in zip(self.time, self.time[1:], strict=False)):
            raise ValueError("forecast must provide consecutive UTC hourly samples")
        return self


class _ForecastPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    hourly: _HourlyPayload
    hourly_units: dict[str, str]
    utc_offset_seconds: Annotated[int, Field(strict=True)]

    @model_validator(mode="after")
    def validate_units(self) -> Self:
        expected = {
            "temperature_2m": "°C",
            "relative_humidity_2m": "%",
            "cloud_cover": "%",
            "shortwave_radiation": "W/m²",
        }
        if self.utc_offset_seconds != 0 or any(
            self.hourly_units.get(key) != unit for key, unit in expected.items()
        ):
            raise ValueError("forecast must use UTC, Celsius, percent and W/m² units")
        return self


def _floats(values: FloatArray) -> tuple[float, ...]:
    return tuple(float(value) for value in values)


def normalize_open_meteo(
    payload: object,
    request: WeatherRequest,
    *,
    retrieved_at: datetime,
) -> WeatherSeries:
    parsed = _ForecastPayload.model_validate(payload)
    hours = parsed.hourly
    stamps = build_timebase(request.start_date, request.location.timezone, days=request.days)
    epochs = np.asarray(hours.time, dtype=np.float64)
    midpoints = np.asarray([stamp.timestamp() + STEP_SECONDS / 2 for stamp in stamps])
    if midpoints[0] < epochs[0] or midpoints[-1] > epochs[-1]:
        raise ValueError("forecast does not cover the requested interpolation window")
    # Radiation at H labels the mean for [H-1h, H), so each quarter receives that mean.
    radiation_indices = np.searchsorted(epochs, midpoints, side="left")
    radiation = np.asarray(hours.shortwave_radiation, dtype=np.float64)[radiation_indices]
    return WeatherSeries(
        timestamps=stamps,
        temperature_c=_floats(np.interp(midpoints, epochs, hours.temperature_2m)),
        humidity_percent=_floats(np.interp(midpoints, epochs, hours.relative_humidity_2m)),
        cloud_cover_percent=_floats(np.interp(midpoints, epochs, hours.cloud_cover)),
        irradiance_w_m2=_floats(radiation),
        metadata=WeatherMetadata(
            source="open_meteo", retrieved_at=retrieved_at, cache_status="miss"
        ),
    )


def generate_synthetic_weather(
    request: WeatherRequest,
    *,
    retrieved_at: datetime,
    settings: SyntheticWeatherSettings | None = None,
) -> WeatherSeries:
    parameters = settings if settings is not None else SyntheticWeatherSettings()
    stamps = build_timebase(request.start_date, request.location.timezone, days=request.days)
    noise_by_date: dict[date, FloatArray] = {}
    temperatures: list[float] = []
    humidities: list[float] = []
    clouds: list[float] = []
    for stamp in stamps:
        midpoint = stamp + timedelta(seconds=STEP_SECONDS / 2)
        local_date = midpoint.date()
        if local_date not in noise_by_date:
            generator = np.random.Generator(
                np.random.PCG64(np.random.SeedSequence([request.seed, local_date.toordinal()]))
            )
            noise_by_date[local_date] = generator.normal(size=(96, 3))
        noise = noise_by_date[local_date][midpoint.hour * 4 + midpoint.minute // 15]
        hour = midpoint.hour + midpoint.minute / 60 + midpoint.second / 3600
        phase = np.cos(2 * np.pi * (hour - parameters.temperature_peak_hour) / 24)
        temperatures.append(
            float(
                parameters.mean_temperature_c
                + parameters.temperature_amplitude_c * phase
                + parameters.temperature_noise_std_c * noise[0]
            )
        )
        humidities.append(
            float(
                np.clip(
                    parameters.mean_humidity_percent
                    - parameters.humidity_amplitude_percent * phase
                    + parameters.humidity_noise_std_percent * noise[1],
                    0,
                    100,
                )
            )
        )
        clouds.append(
            float(
                np.clip(
                    parameters.mean_cloud_cover_percent
                    + parameters.cloud_noise_std_percent * noise[2],
                    0,
                    100,
                )
            )
        )
    irradiance = irradiance_from_clouds(
        stamps,
        np.asarray(clouds, dtype=np.float64),
        parameters.solar_curve,
    )
    return WeatherSeries(
        timestamps=stamps,
        temperature_c=tuple(temperatures),
        humidity_percent=tuple(humidities),
        cloud_cover_percent=tuple(clouds),
        irradiance_w_m2=_floats(irradiance),
        metadata=WeatherMetadata(
            source="synthetic",
            retrieved_at=retrieved_at,
            cache_status="bypass",
            fallback_reason="offline_requested",
        ),
    )


def _utc_now() -> datetime:
    return datetime.now(UTC)


class WeatherProvider:
    def __init__(
        self,
        *,
        transport: WeatherTransport | None = None,
        cache: WeatherCache | None = None,
        clock: Callable[[], datetime] = _utc_now,
        settings: WeatherProviderSettings | None = None,
    ) -> None:
        self.settings = settings if settings is not None else WeatherProviderSettings()
        self.transport = (
            transport
            if transport is not None
            else OpenMeteoTransport(
                timeout_seconds=self.settings.timeout_seconds,
            )
        )
        self.cache = cache if cache is not None else MemoryWeatherCache()
        self.clock = clock

    def get_weather(self, request: WeatherRequest, *, offline: bool = False) -> WeatherSeries:
        now = self.clock()
        if now.utcoffset() is None:
            raise ValueError("provider clock must be timezone-aware")
        now = now.astimezone(UTC)
        expected = build_timebase(request.start_date, request.location.timezone, days=request.days)
        if offline:
            return generate_synthetic_weather(
                request, retrieved_at=now, settings=self.settings.synthetic
            )
        key = cache_key(request)
        cache_status: str = "miss"
        cache_warning: str | None = None
        try:
            cached = self.cache.get(key)
            if cached is not None:
                age = (now - cached.metadata.retrieved_at).total_seconds()
                aligned = tuple(t.isoformat() for t in cached.timestamps) == tuple(
                    t.isoformat() for t in expected
                )
                if (
                    cached.metadata.source == "open_meteo"
                    and aligned
                    and 0 <= age < self.settings.cache_ttl_seconds
                ):
                    return cached.with_updates(
                        metadata=cached.metadata.with_updates(
                            cache_status="hit",
                            age_seconds=age,
                            cache_warning=None,
                        )
                    )
                cache_status = "expired"
        except (OSError, ValueError):
            cache_status, cache_warning = "unavailable", "read_failed"
        try:
            payload = self.transport.fetch(request)
        except (httpx2.HTTPError, OSError):
            reason = "transport_error"
        except ValueError:
            reason = "invalid_response"
        else:
            try:
                series = normalize_open_meteo(payload, request, retrieved_at=now)
            except ValueError:
                reason = "invalid_response"
            else:
                try:
                    self.cache.put(key, series)
                except (OSError, ValueError):
                    cache_warning = "write_failed"
                return series.with_updates(
                    metadata=series.metadata.with_updates(
                        cache_status=cache_status,
                        cache_warning=cache_warning,
                    )
                )
        synthetic = generate_synthetic_weather(
            request, retrieved_at=now, settings=self.settings.synthetic
        )
        return synthetic.with_updates(
            metadata=synthetic.metadata.with_updates(
                cache_status=cache_status,
                cache_warning=cache_warning,
                fallback_reason=reason,
            )
        )
