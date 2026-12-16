"""All public simulation roles expose cash bills, stock credit and computed savings."""

from types import SimpleNamespace
from typing import Any, NoReturn, cast

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.schemas import STRATEGIES
from app.domain.presets import get_preset
from app.engine import optimizer
from app.services import simulation
from tests.api.helpers import preset_request


def test_comparison_runs_all_four_on_identical_inputs_and_headlines_cash_savings(
    client: TestClient,
) -> None:
    response = client.post("/api/compare", json=preset_request())
    assert response.status_code == 200, response.text
    body = response.json()
    assert set(body["results"]) == set(STRATEGIES)
    assert len(body["input_hash"]) == 64
    assert body["cache"]["hit"] is False
    baseline = body["results"]["baseline"]
    for strategy, result in body["results"].items():
        meta = result["metadata"]
        assert meta["simulated"] and meta["perfect_foresight"]
        assert meta["weather_source"] == "synthetic" and meta["date"] == "2026-06-15"
        assert meta["seed"] == 42 and meta["mode"] == "balanced" and meta["strategy"] == strategy
        assert meta["assumptions_version"] == "M7-v1" and meta["input_hash"] == body["input_hash"]
        assert not result["fallback"]
        assert result["gross_bill"] == result["plan"]["kpis"]["electricity_cost"]
        assert result["inventory_credit"] == result["plan"]["kpis"]["terminal_energy_credit"]
        assert result["adjusted_cost"] == result["gross_bill"] - result["inventory_credit"]
        assert result["comfort_percentage"] == result["plan"]["kpis"]["comfort"]["comfort_percent"]
        assert (
            result["unmet_degree_hours"] == result["plan"]["kpis"]["comfort"]["unmet_degree_hours"]
        )
        assert result["headline_savings"]["basis"] == "gross_bill"
        expected = baseline["gross_bill"] - result["gross_bill"]
        assert result["headline_savings"]["amount"] == expected
        assert result["headline_savings"]["percent"] == 100 * expected / baseline["gross_bill"]
        assert result["adjusted_cost_savings"]["basis"] == "adjusted_cost"
        assert (
            result["adjusted_cost_savings"]["amount"]
            == baseline["adjusted_cost"] - result["adjusted_cost"]
        )
        assert result["plan"]["scenario"] == body["inputs"]["scenario"]
        assert result["plan"]["weather"] == body["inputs"]["weather"]
        assert result["plan"]["schedule"] == baseline["plan"]["schedule"]
        assert all(i["reason_code"] and i["explanation"] for i in result["plan"]["intervals"])
    assert response.headers["x-heliomind-metadata"] == body_metadata(response)
    warm = client.post("/api/compare", json=preset_request()).json()
    assert warm["cache"]["hit"] and warm["results"] == body["results"]


def body_metadata(response: Any) -> str:
    from app.api.schemas import ResponseMetadata

    return ResponseMetadata.model_validate(response.json()["metadata"]).model_dump_json()


@pytest.mark.parametrize(
    "endpoint,strategy",
    (
        ("baseline", "baseline"),
        ("comfort-reference", "comfort_matched_reference"),
        ("rules", "rules"),
        ("optimize", "optimizer"),
    ),
)
def test_single_strategy_contract(client: TestClient, endpoint: str, strategy: str) -> None:
    response = client.post("/api/simulate/" + endpoint, json=preset_request())
    assert response.status_code == 200, response.text
    result = response.json()["result"]
    assert result["metadata"]["strategy"] == strategy
    assert {
        "gross_bill",
        "inventory_credit",
        "adjusted_cost",
        "comfort_percentage",
        "unmet_degree_hours",
        "peak_hour_grid_kwh",
        "battery_cycles",
    } <= result.keys()
    assert result["headline_savings"]["basis"] == "gross_bill"


def test_negative_adjusted_cost_is_not_a_cash_savings_headline(client: TestClient) -> None:
    response = client.post("/api/compare", json=preset_request("school"))
    assert response.status_code == 200, response.text
    result = response.json()["results"]["optimizer"]
    assert (
        abs(result["gross_bill"]) < 1e-9
        and result["inventory_credit"] > 0
        and result["adjusted_cost"] < 0
    )
    assert "not income" in result["negative_adjusted_cost_explanation"]
    assert result["headline_savings"]["percent"] == pytest.approx(100, abs=1e-9)
    assert result["adjusted_cost_savings"]["percent"] > 100


@pytest.mark.parametrize("mode", ("comfort_first", "outage_ready"))
def test_nonzero_inventory_credit_never_becomes_headline_cash_savings(
    client: TestClient, mode: str
) -> None:
    response = client.post("/api/compare", json=preset_request(mode=mode))
    assert response.status_code == 200, response.text
    body = response.json()
    result = body["results"]["rules"]
    assert result["inventory_credit"] > 0
    assert result["headline_savings"]["amount"] != result["adjusted_cost_savings"]["amount"]
    assert (
        result["headline_savings"]["amount"]
        == body["results"]["baseline"]["gross_bill"] - result["gross_bill"]
    )


def test_forced_solver_failure_returns_labelled_plan_and_is_not_cached(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original = optimizer.linprog

    def failure(*args: object, **kwargs: object) -> SimpleNamespace:
        return SimpleNamespace(success=False, status=2, x=None, message="forced API solver failure")

    monkeypatch.setattr(optimizer, "linprog", failure)
    for _ in range(2):
        response = client.post("/api/compare", json=preset_request())
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["metadata"]["fallback"] and not body["cache"]["hit"]
        result = body["results"]["optimizer"]
        assert result["fallback"] and result["metadata"]["actual_strategy"] == "rules"
        assert result["fallback_reason"]
        assert result["gross_bill"] == body["results"]["rules"]["gross_bill"]
        assert all(i["reason_code"] == "OPTIMIZER_FALLBACK" for i in result["plan"]["intervals"])
    monkeypatch.setattr(optimizer, "linprog", original)
    recovered = client.post("/api/compare", json=preset_request()).json()
    assert not recovered["metadata"]["fallback"] and not recovered["cache"]["hit"]
    assert client.post("/api/compare", json=preset_request()).json()["cache"]["hit"]


def test_unexpected_optimizer_entry_failure_also_returns_a_plan(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def failure(*args: object, **kwargs: object) -> NoReturn:
        raise OSError("forced entrypoint failure")

    monkeypatch.setattr(simulation, "simulate_optimizer", failure)
    response = client.post("/api/simulate/optimize", json=preset_request())
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["metadata"]["fallback"] and body["result"]["fallback"]
    assert len(body["result"]["plan"]["intervals"]) == 96


@pytest.mark.parametrize(
    "field,value",
    (
        ("seed", -1),
        ("seed", True),
        ("date", "not-a-date"),
        ("mode", "unknown"),
        ("id", "unknown"),
        ("solar_enabled", "yes"),
    ),
)
def test_preset_validation_is_field_level(client: TestClient, field: str, value: object) -> None:
    payload = preset_request()
    payload["preset"][field] = value
    response = client.post("/api/compare", json=payload)
    assert response.status_code == 422, response.text
    error = response.json()
    assert error["error"]["code"] == "validation_error"
    assert any(d["field"] == "preset." + field and d["message"] for d in error["error"]["details"])
    assert error["metadata"]["context"] == "error"


@pytest.mark.parametrize("payload", ({}, {"preset": None}, {"preset": None, "unexpected": 1}))
def test_missing_or_unknown_input_is_422(client: TestClient, payload: dict[str, Any]) -> None:
    response = client.post("/api/compare", json=payload)
    assert response.status_code == 422 and response.json()["error"]["details"]


def test_nested_site_ranges_and_weather_alignment_are_validated(client: TestClient) -> None:
    site = get_preset("household").model_dump(mode="json")
    site["appliances"][0]["count"] = -1
    r = client.post("/api/sites", json=site)
    assert r.status_code == 422
    assert any("count" in e["field"] for e in r.json()["error"]["details"])
    from app.api.schemas import SimulationRequest
    from app.services.container import Services

    state = cast(FastAPI, client.app).state.services
    assert isinstance(state, Services)
    resolved = state.simulation.resolve(SimulationRequest.model_validate(preset_request()))
    payload = {
        "scenario": resolved.scenario.model_dump(mode="json"),
        "weather": resolved.weather.day(0).model_dump(mode="json"),
    }
    r = client.post("/api/compare", json=payload)
    assert r.status_code == 422
    assert r.json()["error"]["details"][0]["field"] == "weather.timestamps"


def test_catalog_errors_openapi_and_deferred_pdf_are_documented(client: TestClient) -> None:
    response = client.get("/api/presets")
    assert response.status_code == 200 and len(response.json()["sites"]) == 6
    assert response.json()["metadata"]["weather_source"] is None
    assert client.get("/api/presets/household").json()["site"]["id"] == "household"
    assert client.get("/api/presets/missing").status_code == 404
    missing = client.get("/api/no-such-route")
    assert missing.status_code == 404 and missing.json()["error"]["code"] == "http_error"
    pdf = client.post("/api/export/pdf")
    assert pdf.status_code == 501 and pdf.json()["error"]["code"] == "pdf_deferred"
    assert "TODO M12" in pdf.json()["error"]["message"]
    schema = client.get("/openapi.json").json()
    for path in (
        "/api/presets",
        "/api/sites",
        "/api/weather",
        "/api/compare",
        "/api/scenarios",
        "/api/export/csv",
        "/api/export/pdf",
    ):
        assert path in schema["paths"]
    op = schema["paths"]["/api/compare"]["post"]
    assert op["responses"]["422"]["content"]["application/json"]["schema"]["$ref"].endswith(
        "/ErrorResponse"
    )
    assert "gross_bill" in schema["components"]["schemas"]["StrategyResponse"]["properties"]
