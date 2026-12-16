"""Serializable, immutable weather inputs and aligned NumPy views."""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Annotated, Literal, Self

import numpy as np
from numpy.typing import NDArray
from pydantic import AwareDatetime, Field, model_validator

from app.domain.base import DomainModel, Fraction, NonNegative, Percentage, Positive
from app.domain.models import Location

FloatArray = NDArray[np.float64]


def readonly_array(values: tuple[float, ...]) -> FloatArray:
    # Immutable byte backing prevents a caller making a cached view writable again.
    return np.frombuffer(np.asarray(values, dtype=np.float64).tobytes(), dtype=np.float64)


class WeatherRequest(DomainModel):
    location: Location
    start_date: date
    days: Annotated[int, Field(ge=1, le=7, strict=True)] = 2
    seed: Annotated[int, Field(ge=0, strict=True)] = 42

    @model_validator(mode="after")
    def validate_horizon(self) -> Self:
        if self.days not in (1, 2, 7):
            raise ValueError("weather horizons must be 1, 2 or 7 days")
        return self


class SolarCurveSettings(DomainModel):
    sunrise_hour: Annotated[float, Field(ge=0, lt=24, strict=True)] = 6.0
    sunset_hour: Annotated[float, Field(gt=0, le=24, strict=True)] = 18.0
    peak_irradiance_w_m2: Positive = 1000.0
    cloud_attenuation_fraction: Fraction = 0.75

    @model_validator(mode="after")
    def validate_daylight(self) -> Self:
        if self.sunrise_hour >= self.sunset_hour:
            raise ValueError("synthetic sunrise must precede sunset on the same local day")
        return self


class SyntheticWeatherSettings(DomainModel):
    mean_temperature_c: Annotated[float, Field(gt=-273.15, strict=True)] = 32.0
    temperature_amplitude_c: NonNegative = 6.0
    temperature_peak_hour: Annotated[float, Field(ge=0, lt=24, strict=True)] = 15.0
    temperature_noise_std_c: NonNegative = 0.25
    mean_humidity_percent: Percentage = 60.0
    humidity_amplitude_percent: NonNegative = 15.0
    humidity_noise_std_percent: NonNegative = 1.0
    mean_cloud_cover_percent: Percentage = 25.0
    cloud_noise_std_percent: NonNegative = 10.0
    solar_curve: SolarCurveSettings = Field(default_factory=SolarCurveSettings)


class WeatherMetadata(DomainModel):
    source: Literal["open_meteo", "synthetic"]
    retrieved_at: AwareDatetime
    cache_status: Literal["bypass", "miss", "hit", "expired", "unavailable"]
    age_seconds: NonNegative = 0.0
    fallback_reason: Literal["offline_requested", "transport_error", "invalid_response"] | None = (
        None
    )
    cache_warning: Literal["read_failed", "write_failed"] | None = None


@dataclass(frozen=True)
class WeatherArrays:
    timestamps: tuple[datetime, ...]
    temperature_c: FloatArray
    humidity_percent: FloatArray
    cloud_cover_percent: FloatArray
    irradiance_w_m2: FloatArray


class WeatherSeries(DomainModel):
    timestamps: tuple[AwareDatetime, ...]
    temperature_c: tuple[Annotated[float, Field(gt=-273.15, strict=True)], ...]
    humidity_percent: tuple[Percentage, ...]
    cloud_cover_percent: tuple[Percentage, ...]
    irradiance_w_m2: tuple[NonNegative, ...]
    metadata: WeatherMetadata

    @model_validator(mode="after")
    def validate_alignment(self) -> Self:
        if len(self.timestamps) not in (96, 192, 672):
            raise ValueError("weather must contain 96, 192 or 672 intervals")
        if any(
            len(values) != len(self.timestamps)
            for values in (
                self.temperature_c,
                self.humidity_percent,
                self.cloud_cover_percent,
                self.irradiance_w_m2,
            )
        ):
            raise ValueError("all weather variables must align to the timebase")
        if any(stamp.second or stamp.microsecond or stamp.minute % 15 for stamp in self.timestamps):
            raise ValueError("weather timestamps must align to 15 minutes")
        if any(
            right.timestamp() - left.timestamp() != 900
            for left, right in zip(self.timestamps, self.timestamps[1:], strict=False)
        ):
            raise ValueError("weather timestamps must be consecutive elapsed 15-minute intervals")
        return self

    def arrays(self) -> WeatherArrays:
        return WeatherArrays(
            timestamps=self.timestamps,
            temperature_c=readonly_array(self.temperature_c),
            humidity_percent=readonly_array(self.humidity_percent),
            cloud_cover_percent=readonly_array(self.cloud_cover_percent),
            irradiance_w_m2=readonly_array(self.irradiance_w_m2),
        )

    def day(self, index: int) -> "WeatherSeries":
        if type(index) is not int or not 0 <= index < len(self.timestamps) // 96:
            raise ValueError("day index must select an existing 96-step elapsed-day block")
        start, end = index * 96, (index + 1) * 96
        return self.with_updates(
            timestamps=self.timestamps[start:end],
            temperature_c=self.temperature_c[start:end],
            humidity_percent=self.humidity_percent[start:end],
            cloud_cover_percent=self.cloud_cover_percent[start:end],
            irradiance_w_m2=self.irradiance_w_m2[start:end],
        )
