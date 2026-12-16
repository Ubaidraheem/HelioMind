"""Solar physics invariants and explicit cloud treatment."""

from datetime import UTC, date, datetime

import numpy as np
import pytest

from app.domain.models import SolarArray
from app.domain.presets import get_preset
from app.domain.weather import SolarCurveSettings, WeatherRequest
from app.engine.environment.solar import (
    clear_sky_irradiance,
    generate_solar,
    irradiance_from_clouds,
)
from app.engine.environment.timebase import build_timebase
from app.engine.environment.weather import generate_synthetic_weather


def test_clear_sky_is_zero_at_night_and_peaks_near_midday() -> None:
    stamps = build_timebase(date(2026, 6, 15))
    curve = clear_sky_irradiance(stamps)
    assert curve.shape == (96,)
    np.testing.assert_array_equal(curve[:24], np.zeros(24))
    np.testing.assert_array_equal(curve[72:], np.zeros(24))
    assert int(np.argmax(curve)) in (47, 48)
    assert 990 < float(curve.max()) < 1000


def test_clouds_and_derating_scale_computed_power_without_double_attenuation() -> None:
    stamps = build_timebase(date(2026, 6, 15))
    clear = irradiance_from_clouds(stamps, np.zeros(96))
    overcast = irradiance_from_clouds(stamps, np.full(96, 100.0))
    np.testing.assert_allclose(overcast, clear * 0.25)
    request = WeatherRequest(
        location=get_preset("household").location, start_date=date(2026, 6, 15)
    )
    weather = generate_synthetic_weather(request, retrieved_at=datetime(2026, 6, 14, tzinfo=UTC))
    one = generate_solar(SolarArray(capacity_kw=1.0), weather)
    two = generate_solar(SolarArray(capacity_kw=2.0), weather)
    np.testing.assert_allclose(two, one * 2)
    np.testing.assert_allclose(one, weather.arrays().irradiance_w_m2 / 1000 * 0.8)
    assert np.all(one >= 0)
    assert np.all(one <= 0.8)
    assert not one.flags.writeable
    np.testing.assert_array_equal(one[:24], np.zeros(24))
    np.testing.assert_array_equal(one[72:96], np.zeros(24))
    clear_day = weather.day(0).with_updates(
        irradiance_w_m2=tuple(float(value) for value in clear),
        cloud_cover_percent=(0.0,) * 96,
    )
    assert int(np.argmax(generate_solar(SolarArray(capacity_kw=1.0), clear_day))) in (47, 48)
    np.testing.assert_array_equal(generate_solar(SolarArray(), weather), np.zeros(192))


@pytest.mark.parametrize(
    "clouds", [np.zeros(95), np.full(96, -1.0), np.full(96, 101.0), np.full(96, np.nan)]
)
def test_invalid_cloud_arrays_are_rejected(clouds: np.typing.NDArray[np.float64]) -> None:
    with pytest.raises(ValueError):
        irradiance_from_clouds(build_timebase(date(2026, 6, 15)), clouds)


def test_daylight_parameters_are_editable() -> None:
    curve = clear_sky_irradiance(
        build_timebase(date(2026, 6, 15)),
        SolarCurveSettings(
            sunrise_hour=7.0,
            sunset_hour=19.0,
            peak_irradiance_w_m2=800.0,
        ),
    )
    assert np.all(curve[:28] == 0)
    assert int(np.argmax(curve)) in (51, 52)
    assert curve.max() < 800


def test_nonfinite_computed_solar_is_rejected() -> None:
    request = WeatherRequest(
        location=get_preset("household").location,
        start_date=date(2026, 6, 15),
        days=1,
    )
    weather = generate_synthetic_weather(request, retrieved_at=datetime(2026, 6, 14, tzinfo=UTC))
    weather = weather.with_updates(irradiance_w_m2=(3000.0,) * 96)
    with pytest.raises(ValueError, match="finite power"):
        generate_solar(SolarArray(capacity_kw=1e308), weather)
