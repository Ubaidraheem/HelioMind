"""Weather behavior is exercised entirely with fixed clocks, local files and MockTransport."""

import json
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import cast

import httpx2
import numpy as np
import pytest
from pydantic import JsonValue, ValidationError

from app.domain.models import Location
from app.domain.weather import SyntheticWeatherSettings, WeatherRequest, WeatherSeries
from app.engine.environment.__main__ import main as environment_main
from app.engine.environment.cache import JsonWeatherCache, MemoryWeatherCache, cache_key
from app.engine.environment.weather import (
    OpenMeteoTransport,
    WeatherProvider,
    WeatherProviderSettings,
    forecast_parameters,
    generate_synthetic_weather,
    normalize_open_meteo,
)

NOW = datetime(2026, 6, 14, 12, tzinfo=UTC)


@pytest.fixture
def request_input() -> WeatherRequest:
    return WeatherRequest(
        location=Location(city="Karachi", latitude=24.86, longitude=67.01),
        start_date=date(2026, 6, 15),
    )


@pytest.fixture
def forecast_payload() -> dict[str, JsonValue]:
    path = Path(__file__).parent / "fixtures" / "weather" / "open_meteo_hourly.json"
    return cast(dict[str, JsonValue], json.loads(path.read_text(encoding="utf-8")))


def mock_client(handler: Callable[[httpx2.Request], httpx2.Response]) -> httpx2.Client:
    return httpx2.Client(transport=httpx2.MockTransport(handler), trust_env=False)


def unavailable(_request: httpx2.Request) -> httpx2.Response:
    raise httpx2.ConnectError("Simulated offline connection; no network was contacted.")


@pytest.mark.parametrize("days,length", [(1, 96), (2, 192), (7, 672)])
def test_explicit_offline_needs_no_http_or_cache(
    request_input: WeatherRequest,
    days: int,
    length: int,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_fetch(_self: OpenMeteoTransport, _request: WeatherRequest) -> object:
        pytest.fail("offline mode must never call the transport")

    def fail_cache(_self: MemoryWeatherCache, _key: str) -> WeatherSeries | None:
        pytest.fail("explicit synthetic mode must not require a cache")

    monkeypatch.setattr(OpenMeteoTransport, "fetch", fail_fetch)
    monkeypatch.setattr(MemoryWeatherCache, "get", fail_cache)
    provider = WeatherProvider(clock=lambda: NOW)
    weather = provider.get_weather(request_input.with_updates(days=days), offline=True)
    arrays = weather.arrays()
    assert len(weather.timestamps) == length
    for values in (
        arrays.temperature_c,
        arrays.humidity_percent,
        arrays.cloud_cover_percent,
        arrays.irradiance_w_m2,
    ):
        assert values.shape == (length,)
        assert values.dtype == np.float64
        assert np.all(np.isfinite(values))
        assert not values.flags.writeable
        with pytest.raises(ValueError):
            values.setflags(write=True)
    assert weather.metadata.source == "synthetic"
    assert weather.metadata.fallback_reason == "offline_requested"
    assert weather.metadata.retrieved_at == NOW
    assert WeatherSeries.model_validate_json(weather.model_dump_json()) == weather


def test_synthetic_seed_is_reproducible_across_horizons_and_overlapping_dates(
    request_input: WeatherRequest,
) -> None:
    day = generate_synthetic_weather(request_input.with_updates(days=1), retrieved_at=NOW)
    week = generate_synthetic_weather(request_input.with_updates(days=7), retrieved_at=NOW)
    tomorrow = generate_synthetic_weather(
        request_input.with_updates(start_date=date(2026, 6, 16), days=1),
        retrieved_at=NOW,
    )
    assert day == week.day(0)
    assert tomorrow == week.day(1)
    other_seed = generate_synthetic_weather(request_input.with_updates(seed=43), retrieved_at=NOW)
    assert week.temperature_c[:192] != other_seed.temperature_c
    assert week.cloud_cover_percent[:192] != other_seed.cloud_cover_percent
    for index in (-1, 7, True):
        with pytest.raises(ValueError):
            week.day(index)


def test_synthetic_generation_does_not_modify_global_random_state(
    request_input: WeatherRequest,
) -> None:
    state = np.random.get_state()
    try:
        np.random.seed(123)
        expected = np.random.random(2)
        np.random.seed(123)
        first = np.random.random()
        generate_synthetic_weather(request_input, retrieved_at=NOW)
        second = np.random.random()
        np.testing.assert_array_equal([first, second], expected)
    finally:
        np.random.set_state(state)


def test_synthetic_parameters_and_clipped_percentages_are_editable(
    request_input: WeatherRequest,
) -> None:
    settings = SyntheticWeatherSettings(
        mean_temperature_c=35.0,
        temperature_noise_std_c=0.0,
        mean_humidity_percent=95.0,
        humidity_noise_std_percent=0.0,
        mean_cloud_cover_percent=100.0,
        cloud_noise_std_percent=0.0,
    )
    weather = generate_synthetic_weather(request_input, retrieved_at=NOW, settings=settings)
    assert min(weather.temperature_c) >= 29
    assert max(weather.temperature_c) <= 41
    assert min(weather.humidity_percent) >= 0
    assert max(weather.humidity_percent) == 100
    assert set(weather.cloud_cover_percent) == {100.0}


def test_online_contract_and_midpoint_vs_preceding_hour_radiation(
    request_input: WeatherRequest,
    forecast_payload: dict[str, JsonValue],
) -> None:
    calls: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        calls.append(request)
        return httpx2.Response(200, json=forecast_payload)

    with mock_client(handler) as client:
        weather = WeatherProvider(
            transport=OpenMeteoTransport(client=client), clock=lambda: NOW
        ).get_weather(
            request_input.with_updates(days=1),
        )
    assert len(calls) == 1
    query = calls[0].url.params
    assert query["timezone"] == "UTC"
    assert query["timeformat"] == "unixtime"
    assert query["start_date"] == "2026-06-14"
    assert query["end_date"] == "2026-06-15"
    assert "shortwave_radiation" in query["hourly"]
    assert weather.temperature_c[0] == pytest.approx(24 + 19.125 / 3)
    assert weather.humidity_percent[0] == pytest.approx(70 - 19.125)
    hourly = forecast_payload["hourly"]
    assert isinstance(hourly, dict)
    radiation = hourly["shortwave_radiation"]
    assert isinstance(radiation, list)
    # Local 06:00 is UTC 01:00; all four quarters use the mean labelled UTC 02:00.
    raw_mean = radiation[26]
    assert isinstance(raw_mean, float)
    assert weather.irradiance_w_m2[24:28] == (raw_mean,) * 4
    assert sum(weather.irradiance_w_m2[24:28]) * 0.25 == pytest.approx(raw_mean)
    assert weather.timestamps[0].isoformat() == "2026-06-15T00:00:00+05:00"
    assert weather.metadata.source == "open_meteo"


@pytest.mark.parametrize("days,length", [(1, 96), (2, 192), (7, 672)])
def test_mock_forecast_covers_each_supported_horizon(
    request_input: WeatherRequest,
    forecast_payload: dict[str, JsonValue],
    days: int,
    length: int,
) -> None:
    series = normalize_open_meteo(
        forecast_payload, request_input.with_updates(days=days), retrieved_at=NOW
    )
    assert series.arrays().temperature_c.shape == (length,)
    assert (
        series.timestamps
        == generate_synthetic_weather(
            request_input.with_updates(days=days),
            retrieved_at=NOW,
        ).timestamps
    )


def test_cache_hit_expiry_seed_independence_and_location_keys(
    request_input: WeatherRequest,
    forecast_payload: dict[str, JsonValue],
) -> None:
    calls: list[httpx2.Request] = []
    clock = [NOW]

    def handler(request: httpx2.Request) -> httpx2.Response:
        calls.append(request)
        return httpx2.Response(200, json=forecast_payload)

    with mock_client(handler) as client:
        provider = WeatherProvider(
            transport=OpenMeteoTransport(client=client), clock=lambda: clock[0]
        )
        first = provider.get_weather(request_input)
        clock[0] += timedelta(seconds=600)
        cached = provider.get_weather(request_input.with_updates(seed=99))
        assert len(calls) == 1
        assert cached.metadata.cache_status == "hit"
        assert cached.metadata.age_seconds == 600
        assert cached.metadata.retrieved_at == NOW
        assert cached.temperature_c == first.temperature_c
        clock[0] = NOW + timedelta(seconds=3600)
        expired = provider.get_weather(request_input)
        assert len(calls) == 2
        assert expired.metadata.cache_status == "expired"
        assert expired.metadata.retrieved_at == clock[0]
        provider.get_weather(
            request_input.with_updates(
                location=request_input.location.with_updates(latitude=25.0),
            )
        )
        assert len(calls) == 3


@pytest.mark.parametrize("status", [400, 429, 503])
def test_http_failures_return_seeded_synthetic_data(
    request_input: WeatherRequest,
    status: int,
) -> None:
    with mock_client(
        lambda _request: httpx2.Response(status, text="Simulated provider failure")
    ) as client:
        weather = WeatherProvider(
            transport=OpenMeteoTransport(client=client), clock=lambda: NOW
        ).get_weather(request_input)
    expected = generate_synthetic_weather(request_input, retrieved_at=NOW)
    assert weather.temperature_c == expected.temperature_c
    assert weather.metadata.source == "synthetic"
    assert weather.metadata.fallback_reason == "transport_error"


@pytest.mark.parametrize(
    "error", [httpx2.ReadTimeout("Simulated timeout"), httpx2.ConnectError("Offline")]
)
def test_timeout_and_offline_fallback_are_deterministic(
    request_input: WeatherRequest, error: httpx2.HTTPError
) -> None:
    def handler(_request: httpx2.Request) -> httpx2.Response:
        raise error

    with mock_client(handler) as client:
        provider = WeatherProvider(transport=OpenMeteoTransport(client=client), clock=lambda: NOW)
        assert provider.get_weather(request_input) == provider.get_weather(request_input)
        assert provider.get_weather(request_input).metadata.fallback_reason == "transport_error"


@pytest.mark.parametrize(
    "damage",
    [
        "missing_units",
        "wrong_units",
        "null",
        "negative_humidity",
        "nonfinite",
        "duplicate_hour",
        "short_array",
        "missing_coverage",
    ],
)
def test_invalid_provider_data_falls_back_without_extrapolating(
    request_input: WeatherRequest,
    forecast_payload: dict[str, JsonValue],
    damage: str,
) -> None:
    hourly = forecast_payload["hourly"]
    assert isinstance(hourly, dict)
    if damage == "missing_units":
        del forecast_payload["hourly_units"]
    elif damage == "wrong_units":
        units = forecast_payload["hourly_units"]
        assert isinstance(units, dict)
        units["temperature_2m"] = "°F"
    elif damage == "missing_coverage":
        for name, values in hourly.items():
            assert isinstance(values, list)
            hourly[name] = values[:2]
    else:
        name = {
            "null": "temperature_2m",
            "negative_humidity": "relative_humidity_2m",
            "nonfinite": "shortwave_radiation",
            "duplicate_hour": "time",
            "short_array": "cloud_cover",
        }[damage]
        values = hourly[name]
        assert isinstance(values, list)
        if damage == "short_array":
            values.pop()
        elif damage == "duplicate_hour":
            values[1] = values[0]
        else:
            values[0] = {"null": None, "negative_humidity": -1.0, "nonfinite": float("inf")}[damage]

    # A direct stub permits nonfinite input; real JSON cannot represent infinity.
    class StubTransport:
        def fetch(self, _request: WeatherRequest) -> object:
            return forecast_payload

    weather = WeatherProvider(transport=StubTransport(), clock=lambda: NOW).get_weather(
        request_input
    )
    assert weather.metadata.source == "synthetic"
    assert weather.metadata.fallback_reason == "invalid_response"


def test_invalid_json_falls_back(request_input: WeatherRequest) -> None:
    with mock_client(lambda _request: httpx2.Response(200, text="not json")) as client:
        weather = WeatherProvider(
            transport=OpenMeteoTransport(client=client), clock=lambda: NOW
        ).get_weather(request_input)
    assert weather.metadata.fallback_reason == "invalid_response"


def test_disk_cache_survives_provider_recreation(
    tmp_path: Path,
    request_input: WeatherRequest,
    forecast_payload: dict[str, JsonValue],
) -> None:
    directory = tmp_path / "weather"
    with mock_client(lambda _request: httpx2.Response(200, json=forecast_payload)) as client:
        WeatherProvider(
            transport=OpenMeteoTransport(client=client),
            cache=JsonWeatherCache(directory),
            clock=lambda: NOW,
        ).get_weather(request_input)
    with mock_client(unavailable) as client:
        cached = WeatherProvider(
            transport=OpenMeteoTransport(client=client),
            cache=JsonWeatherCache(directory),
            clock=lambda: NOW + timedelta(seconds=30),
        ).get_weather(request_input)
    assert cached.metadata.source == "open_meteo"
    assert cached.metadata.cache_status == "hit"
    assert cached.metadata.age_seconds == 30
    assert not list(directory.glob("*.tmp"))
    with pytest.raises(ValueError):
        JsonWeatherCache(directory).get("../escape")


def test_corrupt_cache_and_failed_cache_write_do_not_break_weather(
    tmp_path: Path,
    request_input: WeatherRequest,
    forecast_payload: dict[str, JsonValue],
) -> None:
    (tmp_path / f"{cache_key(request_input)}.json").write_text("invalid cache", encoding="utf-8")
    with mock_client(unavailable) as client:
        fallback = WeatherProvider(
            transport=OpenMeteoTransport(client=client),
            cache=JsonWeatherCache(tmp_path),
            clock=lambda: NOW,
        ).get_weather(request_input)
    assert fallback.metadata.cache_warning == "read_failed"
    assert fallback.metadata.source == "synthetic"

    class UnwritableCache(MemoryWeatherCache):
        def put(self, _key: str, _series: WeatherSeries) -> None:
            raise PermissionError("Simulated unwritable cache")

    with mock_client(lambda _request: httpx2.Response(200, json=forecast_payload)) as client:
        live = WeatherProvider(
            transport=OpenMeteoTransport(client=client), cache=UnwritableCache(), clock=lambda: NOW
        ).get_weather(request_input)
    assert live.metadata.source == "open_meteo"
    assert live.metadata.cache_warning == "write_failed"


def test_expired_future_or_misaligned_cache_cannot_masquerade_as_fresh(
    request_input: WeatherRequest,
    forecast_payload: dict[str, JsonValue],
) -> None:
    cache = MemoryWeatherCache()
    for retrieved_at, days in (
        (NOW - timedelta(hours=2), 2),
        (NOW + timedelta(hours=1), 2),
        (NOW, 1),
    ):
        series = normalize_open_meteo(
            forecast_payload, request_input.with_updates(days=days), retrieved_at=retrieved_at
        )
        cache.put(cache_key(request_input), series)
        with mock_client(unavailable) as client:
            result = WeatherProvider(
                transport=OpenMeteoTransport(client=client), cache=cache, clock=lambda: NOW
            ).get_weather(request_input)
        assert result.metadata.source == "synthetic"
        assert result.metadata.cache_status == "expired"


def test_invalid_requests_series_and_settings_are_rejected(request_input: WeatherRequest) -> None:
    for update in ({"days": 3}, {"days": True}, {"seed": -1}):
        with pytest.raises(ValidationError):
            request_input.with_updates(**update)
    with pytest.raises(ValidationError):
        WeatherProviderSettings(timeout_seconds=0.0)
    with pytest.raises(ValidationError):
        SyntheticWeatherSettings(mean_temperature_c=float("nan"))
    with pytest.raises(ValueError, match="timezone-aware"):
        WeatherProvider(clock=lambda: NOW.replace(tzinfo=None)).get_weather(
            request_input, offline=True
        )
    series = generate_synthetic_weather(request_input, retrieved_at=NOW)
    for invalid_series in (
        {"temperature_c": ()},
        {"humidity_percent": (101.0,) * 192},
        {"timestamps": (series.timestamps[0],) * 192},
    ):
        with pytest.raises(ValidationError):
            series.with_updates(**invalid_series)


def test_utc_request_padding_includes_final_hour_label(request_input: WeatherRequest) -> None:
    request = request_input.with_updates(
        location=request_input.location.with_updates(timezone="UTC"), days=1
    )
    params = forecast_parameters(request)
    assert params["start_date"] == "2026-06-15"
    assert params["end_date"] == "2026-06-16"


def test_real_http_transport_is_blocked_before_any_socket_is_opened() -> None:
    with (
        httpx2.Client(trust_env=False) as client,
        pytest.raises(pytest.fail.Exception, match="Real HTTP"),
    ):
        client.get("https://example.invalid")


def test_offline_command_runs_with_real_http_blocked(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr("sys.argv", ["environment", "--date", "2026-06-15", "--days", "2"])
    environment_main()
    result = json.loads(capsys.readouterr().out)
    assert result["steps"] == 192
    assert result["weather"]["source"] == "synthetic"
    assert result["weather"]["fallback_reason"] == "offline_requested"
    assert result["solar_shape"] == result["tariff_shape"] == [192]
