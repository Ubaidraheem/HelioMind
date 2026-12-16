"""Edited site JSON runs end to end, with safe errors and no hidden live HTTP."""

from datetime import date
from typing import NoReturn

import pytest
from fastapi.testclient import TestClient

from app.domain.models import Battery, Mode, Scenario, SolarArray
from app.domain.presets import get_preset
from app.domain.schedules import TimeWindow
from app.engine.modes import get_mode
from app.main import create_app
from app.services.container import Services
from tests.api.helpers import preset_request


def test_saved_site_json_runs_all_strategies_with_custom_settings(client: TestClient) -> None:
    site = get_preset("household").with_updates(name="Edited household")
    created = client.post("/api/sites", json=site.model_dump(mode="json"))
    scenario = Scenario(
        id="edited", name="Edited run", site=created.json()["site"], start_date=date(2026, 6, 15)
    )
    response = client.post(
        "/api/compare",
        json={
            "scenario": scenario.model_dump(mode="json"),
            "metrics_settings": {"grid_emission_factor_kg_per_kwh": 0.6},
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["inputs"]["scenario"] == scenario.model_dump(mode="json")
    for result in body["results"].values():
        assert result["plan"]["metrics_settings"]["grid_emission_factor_kg_per_kwh"] == 0.6
        assert result["plan"]["scenario"]["site"]["name"] == "Edited household"


def test_malformed_json_and_mode_conflict_return_consistent_validation(client: TestClient) -> None:
    response = client.post(
        "/api/compare", content="{", headers={"content-type": "application/json"}
    )
    assert response.status_code == 422 and response.json()["error"]["code"] == "validation_error"
    payload = preset_request()
    payload["rule_parameters"] = get_mode(Mode.ECO).model_dump(mode="json")
    response = client.post("/api/compare", json=payload)
    assert response.status_code == 422
    assert "mode must match" in response.json()["error"]["details"][0]["message"]


def test_unexpected_server_error_is_sanitized_with_metadata(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app = create_app(database_url="sqlite://")
    services = app.state.services
    assert isinstance(services, Services)

    def failure(*args: object, **kwargs: object) -> NoReturn:
        raise RuntimeError("private internal detail must not be echoed")

    monkeypatch.setattr(services.simulation, "compare", failure)
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.post("/api/compare", json=preset_request())
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert response.json()["metadata"]["context"] == "error"
    assert "private internal" not in response.text
    assert "x-heliomind-metadata" in response.headers


def test_cache_does_not_turn_infeasible_plan_into_a_savings_claim(client: TestClient) -> None:
    site = get_preset("household").with_updates(
        solar=SolarArray(), battery=Battery(), inverter_ac_limit_kw=0.0
    )
    scenario = Scenario(
        id="no-power",
        name="No power",
        site=site,
        start_date=date(2026, 6, 15),
        grid_outages=(TimeWindow(start_minute=0, end_minute=1440),),
    )
    response = client.post("/api/compare", json={"scenario": scenario.model_dump(mode="json")})
    assert response.status_code == 200, response.text
    for result in response.json()["results"].values():
        assert not result["valid_for_comparison"]
        assert result["headline_savings"]["amount"] is None
        assert result["headline_savings"]["reason"] == "infeasible_plan"
        assert result["plan"]["issues"]
