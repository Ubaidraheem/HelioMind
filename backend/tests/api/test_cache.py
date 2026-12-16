"""Comparison hashes cover physical inputs and coalesce concurrent identical work."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Event

import pytest

from app.api.schemas import ComparisonResponse, ResolvedInputs, SimulationRequest
from app.engine.environment.weather import WeatherProvider
from app.services.simulation import SimulationService, input_hash
from tests.api.helpers import preset_request


def test_hash_ignores_only_volatile_retrieval_metadata_and_covers_settings() -> None:
    service = SimulationService(WeatherProvider())
    inputs = service.resolve(SimulationRequest.model_validate(preset_request()))
    key = input_hash(inputs)
    changed = inputs.with_updates(
        weather=inputs.weather.with_updates(
            metadata=inputs.weather.metadata.with_updates(
                retrieved_at=inputs.weather.metadata.retrieved_at + timedelta(seconds=1),
                cache_status="hit",
                age_seconds=1.0,
                cache_warning="write_failed",
            )
        )
    )
    assert input_hash(changed) == key
    alternatives = (
        inputs.with_updates(scenario=inputs.scenario.with_updates(random_seed=43)),
        inputs.with_updates(
            metrics_settings=inputs.metrics_settings.with_updates(
                grid_emission_factor_kg_per_kwh=0.6
            )
        ),
        inputs.with_updates(
            optimizer_settings=inputs.optimizer_settings.with_updates(time_limit_seconds=11.0)
        ),
        inputs.with_updates(
            weather=inputs.weather.with_updates(
                temperature_c=(
                    inputs.weather.temperature_c[0] + 0.1,
                    *inputs.weather.temperature_c[1:],
                )
            )
        ),
    )
    assert all(input_hash(other) != key for other in alternatives)


def test_ttl_and_lru_invalidate_completed_comparisons() -> None:
    now = [0.0]
    service = SimulationService(
        WeatherProvider(), max_entries=1, ttl_seconds=10, clock=lambda: now[0]
    )
    first = SimulationRequest.model_validate(preset_request())
    other = SimulationRequest.model_validate(preset_request(seed=43))
    result = service.compare(first)
    assert not result.cache.hit and service.compare(first).cache.hit
    now[0] = 10.0
    assert not service.compare(first).cache.hit
    assert not service.compare(other).cache.hit
    assert not service.compare(first).cache.hit
    service.clear_cache()
    assert not service.compare(first).cache.hit


def test_simultaneous_identical_calls_share_one_computation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    service = SimulationService(WeatherProvider())
    request = SimulationRequest.model_validate(preset_request())
    entered, release, second_resolved = Event(), Event(), Event()
    compute, resolve = service._compute, service.resolve
    counts = [0, 0]

    def counted(inputs: ResolvedInputs, key: str) -> ComparisonResponse:
        counts[0] += 1
        entered.set()
        assert release.wait(10)
        return compute(inputs, key)

    def resolved(payload: SimulationRequest) -> ResolvedInputs:
        result = resolve(payload)
        counts[1] += 1
        if counts[1] == 2:
            second_resolved.set()
        return result

    monkeypatch.setattr(service, "_compute", counted)
    monkeypatch.setattr(service, "resolve", resolved)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(service.compare, request)
        assert entered.wait(10)
        second = pool.submit(service.compare, request)
        assert second_resolved.wait(10)
        release.set()
        a, b = first.result(timeout=20), second.result(timeout=20)
    assert counts[0] == 1
    assert a.results == b.results and not a.cache.hit and b.cache.hit


def test_compute_failure_clears_pending_request_and_does_not_poison_cache(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    service = SimulationService(WeatherProvider())
    request = SimulationRequest.model_validate(preset_request())
    compute = service._compute

    def fail(inputs: ResolvedInputs, key: str) -> ComparisonResponse:
        raise RuntimeError("forced computation failure")

    monkeypatch.setattr(service, "_compute", fail)
    with pytest.raises(RuntimeError, match="forced computation failure"):
        service.compare(request)
    monkeypatch.setattr(service, "_compute", compute)
    assert not service.compare(request).cache.hit
    assert service.compare(request).cache.hit


@pytest.mark.parametrize("capacity,ttl", ((0, 1), (1, -1)))
def test_invalid_cache_configuration_is_rejected(capacity: int, ttl: float) -> None:
    with pytest.raises(ValueError):
        SimulationService(WeatherProvider(), max_entries=capacity, ttl_seconds=ttl)
