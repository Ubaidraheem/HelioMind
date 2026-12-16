"""Pure clear-sky/cloud estimates and conversion of weather irradiance to solar kW."""

from datetime import datetime, timedelta

import numpy as np

from app.domain.models import SolarArray
from app.domain.weather import FloatArray, SolarCurveSettings, WeatherSeries, readonly_array
from app.engine.environment.timebase import validate_timebase


def clear_sky_irradiance(
    timestamps: tuple[datetime, ...], settings: SolarCurveSettings | None = None
) -> FloatArray:
    validate_timebase(timestamps)
    curve = settings if settings is not None else SolarCurveSettings()
    # Midpoints describe average forcing within each quarter-hour approximation.
    midpoints = tuple(stamp + timedelta(minutes=7, seconds=30) for stamp in timestamps)
    hours = np.asarray(
        [stamp.hour + stamp.minute / 60 + stamp.second / 3600 for stamp in midpoints]
    )
    phase = (hours - curve.sunrise_hour) / (curve.sunset_hour - curve.sunrise_hour)
    power = np.where((phase > 0) & (phase < 1), np.sin(np.pi * phase), 0.0)
    return readonly_array(tuple(float(value) for value in power * curve.peak_irradiance_w_m2))


def irradiance_from_clouds(
    timestamps: tuple[datetime, ...],
    cloud_cover_percent: FloatArray,
    settings: SolarCurveSettings | None = None,
) -> FloatArray:
    curve = settings if settings is not None else SolarCurveSettings()
    clouds = np.asarray(cloud_cover_percent, dtype=np.float64)
    if (
        clouds.shape != (len(timestamps),)
        or not np.all(np.isfinite(clouds))
        or np.any(clouds < 0)
        or np.any(clouds > 100)
    ):
        raise ValueError("cloud cover must be an aligned finite array between 0 and 100 percent")
    irradiance = clear_sky_irradiance(timestamps, curve) * (
        1 - curve.cloud_attenuation_fraction * clouds / 100
    )
    return readonly_array(tuple(float(value) for value in irradiance))


def generate_solar(array: SolarArray, weather: WeatherSeries) -> FloatArray:
    # Forecast and synthetic irradiance already include clouds: never attenuate twice.
    irradiance = weather.arrays().irradiance_w_m2
    try:
        with np.errstate(over="raise", invalid="raise"):
            output = array.capacity_kw * (irradiance / 1000) * array.derate_fraction
    except FloatingPointError as error:
        raise ValueError("solar parameters and irradiance must yield finite power") from error
    if not np.all(np.isfinite(output)):
        raise ValueError("solar parameters and irradiance must yield finite power")
    return readonly_array(tuple(float(value) for value in output))
