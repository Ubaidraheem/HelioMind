"""The wizard reads canonical estimates; no preset or physical default is changed."""

from fastapi.testclient import TestClient

from app.domain.catalog import get_catalog


def test_catalog_is_the_complete_existing_typed_catalog(client: TestClient) -> None:
    response = client.get("/api/catalog/appliances")
    assert response.status_code == 200
    body = response.json()
    assert body["appliances"] == [entry.model_dump(mode="json") for entry in get_catalog()]
    assert len(body["appliances"]) == 12
    assert body["metadata"]["simulated"] and body["metadata"]["perfect_foresight"]
    assert body["metadata"]["strategy"] == "appliance_catalog"
    assert all(entry["justification"] for entry in body["appliances"])
    assert "/api/catalog/appliances" in client.get("/openapi.json").json()["paths"]
