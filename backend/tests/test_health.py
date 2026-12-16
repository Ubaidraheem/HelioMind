"""Verify the public health contract through ASGI."""

from fastapi.testclient import TestClient


def test_health_returns_live_service_contract(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    payload = response.json()
    meta = payload.pop("metadata")
    assert payload == {"status": "ok", "service": "heliomind-api"}
    assert meta["simulated"] and meta["perfect_foresight"]
    assert meta["assumptions_version"] == "M7-v1"


def test_health_is_documented_with_response_schema(client: TestClient) -> None:
    response = client.get("/openapi.json")

    assert response.status_code == 200
    schema = response.json()
    operation = schema["paths"]["/api/health"]["get"]
    assert operation["responses"]["200"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/HealthResponse"
    }
