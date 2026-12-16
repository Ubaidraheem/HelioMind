"""Saved API snapshots preserve inputs, actual results, numbers and provenance across restart."""

import csv
import io
import json
from pathlib import Path
from typing import cast

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.schemas import STRATEGIES
from app.domain.presets import get_preset
from app.main import create_app
from app.services.container import Services
from tests.api.helpers import preset_request


def test_site_crud_conflicts_and_field_validation(client: TestClient) -> None:
    site = get_preset("household").model_dump(mode="json")
    assert client.get("/api/sites").json()["sites"] == []
    created = client.post("/api/sites", json=site)
    assert created.status_code == 201 and created.json()["site"] == site
    assert client.get("/api/sites/household").json()["site"] == site
    assert client.post("/api/sites", json=site).status_code == 409
    site["name"] = "Edited home"
    assert client.put("/api/sites/household", json=site).json()["site"]["name"] == "Edited home"
    assert len(client.get("/api/sites?limit=1").json()["sites"]) == 1
    assert client.get("/api/sites?limit=0").status_code == 422
    site["id"] = "another"
    assert client.put("/api/sites/household", json=site).status_code == 422
    assert client.delete("/api/sites/household").status_code == 200
    assert client.get("/api/sites/household").status_code == 404
    assert client.delete("/api/sites/household").status_code == 404


def test_saved_load_and_recomputed_physical_numbers_survive_database_restart(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = f"sqlite:///{(tmp_path / 'roundtrip.db').as_posix()}"
    with TestClient(create_app(database_url=url)) as first:
        response = first.post(
            "/api/scenarios", json={"name": "Balanced home", "request": preset_request()}
        )
        assert response.status_code == 201, response.text
        saved = response.json()
        assert set(saved["results"]) == set(STRATEGIES)
        listing = first.get("/api/scenarios").json()["scenarios"]
        assert len(listing) == 1 and listing[0]["id"] == saved["id"]
        assert listing[0]["results"]["optimizer"]["headline_savings"]["basis"] == "gross_bill"
        assert listing[0]["results"]["optimizer"]["metadata"]["weather_source"] == "synthetic"
    with TestClient(create_app(database_url=url)) as second:
        loaded = second.get("/api/scenarios/" + saved["id"])
        assert loaded.status_code == 200 and loaded.json() == saved
        inputs = saved["inputs"]
        repeated = second.post("/api/compare", json=inputs)
        assert repeated.status_code == 200, repeated.text
        result = repeated.json()
        assert result["input_hash"] == saved["input_hash"]
        for strategy in STRATEGIES:
            before, after = saved["results"][strategy], result["results"][strategy]
            for field in (
                "gross_bill",
                "inventory_credit",
                "adjusted_cost",
                "comfort_percentage",
                "unmet_degree_hours",
                "peak_hour_grid_kwh",
                "battery_cycles",
            ):
                assert before[field] == after[field], (strategy, field)
            assert before["plan"]["kpis"] == after["plan"]["kpis"]
        state = cast(FastAPI, second.app).state.services
        assert isinstance(state, Services)

        def no_compute(*args: object, **kwargs: object) -> None:
            raise AssertionError("loading must not run a new simulation")

        monkeypatch.setattr(state.simulation, "compare", no_compute)
        assert second.get("/api/scenarios/" + saved["id"]).json() == saved


def test_saved_negative_credit_snapshot_and_csv_are_complete(client: TestClient) -> None:
    response = client.post(
        "/api/scenarios", json={"name": "School", "request": preset_request("school")}
    )
    assert response.status_code == 201, response.text
    saved = response.json()
    p = saved["results"]["optimizer"]
    assert p["adjusted_cost"] < 0 and abs(p["gross_bill"]) < 1e-9
    assert "not income" in p["negative_adjusted_cost_explanation"]
    exported = client.post("/api/export/csv", json={"saved_scenario_id": saved["id"]})
    assert exported.status_code == 200, exported.text
    assert exported.headers["content-type"].startswith("text/csv")
    assert "attachment" in exported.headers["content-disposition"]
    assert json.loads(exported.headers["x-heliomind-metadata"])["simulated"]
    rows = list(csv.DictReader(io.StringIO(exported.text)))
    summaries = [r for r in rows if r["record_type"] == "summary"]
    intervals = [r for r in rows if r["record_type"] == "interval"]
    assert len(summaries) == 4 and len(intervals) == 384
    assert json.loads(rows[0]["inputs_json"]) == saved["inputs"]
    for row in summaries:
        original = saved["results"][row["strategy"]]
        for field in (
            "gross_bill",
            "inventory_credit",
            "adjusted_cost",
            "unmet_degree_hours",
            "peak_hour_grid_kwh",
            "battery_cycles",
        ):
            assert float(row[field]) == original[field]
        assert json.loads(row["metadata"]) == original["metadata"]
    assert all(r["reason_code"] and r["explanation"] for r in intervals)
    assert all(r["gross_bill"] == r["adjusted_cost"] == "" for r in intervals)


def test_inline_csv_and_unknown_or_invalid_snapshot_ids(client: TestClient) -> None:
    response = client.post("/api/export/csv", json={"request": preset_request()})
    assert response.status_code == 200
    assert len(list(csv.DictReader(io.StringIO(response.text)))) == 389
    assert client.get("/api/scenarios/not-a-uuid").status_code == 422
    assert client.get("/api/scenarios/00000000-0000-0000-0000-000000000000").status_code == 404
    assert client.post("/api/export/csv", json={}).status_code == 422
    assert (
        client.post(
            "/api/scenarios", json={"name": "Spoof", "request": preset_request(), "results": {}}
        ).status_code
        == 422
    )
