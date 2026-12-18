"""Real transport-blocked tests for M11 endpoint and accounting contracts."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.api.explore_schemas import Economics
from app.services import simulation
from app.services.advisor import discounted_payback
from tests.api.helpers import preset_request

FIELDS = (
    "gross_bill",
    "inventory_credit",
    "adjusted_cost",
    "comfort_percentage",
    "unmet_degree_hours",
    "peak_hour_grid_kwh",
    "battery_cycles",
)


def check_metadata(body: dict[str, Any]) -> None:
    meta = body["metadata"]
    assert meta["simulated"] and meta["perfect_foresight"]
    assert meta["date"] == "2026-06-15"
    assert meta["seed"] == 42 and meta["weather_source"] == "synthetic"
    assert meta["assumptions_version"] and body["assumptions"]


def test_whatif_empty_overrides_match_compare_and_cached_change(client: TestClient) -> None:
    request = preset_request()
    payload = {"request": request, "strategy": "optimizer", "overrides": {}}
    response = client.post("/api/whatif", json=payload)
    assert response.status_code == 200, response.text
    body = response.json()
    check_metadata(body)
    assert not body["cache_hit"]
    full = client.post("/api/compare", json=request).json()
    assert set(body["results"]) == {"baseline", "optimizer"}
    for role, result in body["results"].items():
        for field in FIELDS:
            assert result[field] == full["results"][role][field]
            assert body["deltas"][role][field] == 0
    payload["overrides"] = {"solar_kw": 7.5, "battery_kwh": 0, "peak_price": 80}
    first = client.post("/api/whatif", json=payload).json()
    repeat = client.post("/api/whatif", json=payload).json()
    assert not first["cache_hit"] and repeat["cache_hit"]
    assert repeat["results"] == first["results"]
    for role, result in repeat["results"].items():
        assert result["battery_cycles"] is None
        assert repeat["deltas"][role]["gross_bill"] == (
            result["gross_bill"] - repeat["original"][role]["gross_bill"]
        )


def test_whatif_optimizer_failure_is_labelled_and_not_cached(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(*args: object, **kwargs: object) -> Any:
        raise RuntimeError("forced optimizer failure")

    monkeypatch.setattr(simulation, "simulate_optimizer", fail)
    request = preset_request()
    payload = {"request": request, "strategy": "optimizer", "overrides": {"solar_kw": 6}}
    for _ in range(2):
        response = client.post("/api/whatif", json=payload)
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["metadata"]["fallback"] and not body["cache_hit"]
        assert body["results"]["optimizer"]["metadata"]["actual_strategy"] == "rules"
        assert "Rules" in body["results"]["optimizer"]["fallback_reason"]


def test_resilience_replays_plan_start_and_clips_midnight(client: TestClient) -> None:
    request = preset_request()
    comparison = client.post("/api/compare", json=request).json()
    plan = comparison["results"]["optimizer"]["plan"]
    response = client.post(
        "/api/resilience",
        json={
            "request": request,
            "strategy": "optimizer",
            "start_interval": 94,
            "duration_intervals": 20,
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    check_metadata(body)
    assert body["simulated_hours"] == 0.5 and body["requested_hours"] == 5
    assert body["critical_only"]["capped"]
    for key in ("critical_only", "critical_and_cooling"):
        outcome = body[key]
        assert 0 <= outcome["survival_hours"] <= 0.5
        assert len(outcome["timeline"]) == 3
        first = outcome["timeline"][0]
        assert first["timestamp"] == plan["intervals"][94]["starts_at"]
        assert first["battery_soc_percent"] == pytest.approx(
            plan["intervals"][94]["battery_energy_start_kwh"]
            / plan["scenario"]["site"]["battery"]["capacity_kwh"]
            * 100
        )
        assert first["indoor_temperature_c"] == {
            z["zone_id"]: z["start_temperature_c"] for z in plan["intervals"][94]["zones"]
        }
        assert all(0 <= item["battery_soc_percent"] <= 100 for item in outcome["timeline"])


def test_resilience_reports_power_failure_without_assets(client: TestClient) -> None:
    request = preset_request()
    request["preset"]["solar_enabled"] = False
    request["preset"]["battery_enabled"] = False
    response = client.post(
        "/api/resilience",
        json={
            "request": request,
            "strategy": "baseline",
            "start_interval": 0,
            "duration_intervals": 4,
        },
    )
    assert response.status_code == 200, response.text
    outcome = response.json()["critical_only"]
    assert outcome["survival_hours"] == 0 and not outcome["capped"]
    assert outcome["failure_at"] == outcome["timeline"][0]["timestamp"]
    assert {"CRITICAL_SHORTFALL", "NO_STORAGE"} <= set(outcome["reason_codes"])
    assert all(point["battery_soc_percent"] is None for point in outcome["timeline"])


def test_advisor_reconstructs_weighted_gross_bills_and_inventory_free_payback(
    client: TestClient,
) -> None:
    defaults = client.get("/api/advisor/defaults").json()
    economics = defaults["economics"]
    economics.update(
        solar_price_per_kw=1, battery_price_per_kwh=0, discount_rate=0, annual_degradation=0
    )
    response = client.post(
        "/api/advisor",
        json={
            "request": preset_request(),
            "options": [{"solar_kw": 2}],
            "economics": economics,
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    check_metadata(body)
    [option] = body["options"]
    assert len(option["days"]) == 4 and option["investment"] == 2
    annual = sum(
        day["represented_days"] * (day["original_gross_bill"] - day["upgraded_gross_bill"])
        for day in option["days"]
    )
    assert option["annual_savings"] == pytest.approx(annual)
    assert annual > 0
    assert option["discounted_payback_years"] == pytest.approx(2 / annual)
    assert option["payback_status"] == "payback"
    assert all(day["metadata"]["weather_source"] == "synthetic" for day in option["days"])


def test_discounted_payback_negative_and_horizon() -> None:
    econ = Economics(analysis_years=2, discount_rate=0.1, annual_degradation=0.1)
    assert discounted_payback(100, -50, econ) is None
    assert discounted_payback(100, 0, econ) is None
    assert discounted_payback(1000, 50, econ) is None
    assert discounted_payback(50, 50, econ) == pytest.approx(1 + (50 - 50 / 1.1) / (45 / 1.21))


@pytest.mark.parametrize(
    ("route", "fields"),
    [
        ("whatif", {"overrides": {"battery_kwh": -1}}),
        ("resilience", {"start_interval": 96, "duration_intervals": 0}),
        ("advisor", {"options": [{"solar_kw": 0, "battery_kwh": 0}]}),
    ],
)
def test_explore_errors_are_field_level(
    client: TestClient, route: str, fields: dict[str, Any]
) -> None:
    response = client.post("/api/" + route, json={"request": preset_request(), **fields})
    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["field"]
