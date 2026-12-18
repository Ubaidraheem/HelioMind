"""Release endpoints exercise the real simulation with network access blocked."""

import json
from calendar import monthrange
from datetime import date
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from tests.api.helpers import preset_request


def test_demo_snapshot_pdf_and_csv(client: TestClient) -> None:
    response = client.get("/api/demo")
    assert response.status_code == 200, response.text
    demo = response.json()
    assert demo["metadata"]["date"] == "2026-06-15"
    assert demo["metadata"]["seed"] == 42
    assert demo["metadata"]["weather_source"] == "synthetic"
    assert len(demo["results"]) == 4
    saved = client.post("/api/scenarios", json={"name": "Release", "request": preset_request()})
    assert saved.status_code == 201, saved.text
    payload = {"saved_scenario_id": saved.json()["id"]}
    loaded = client.get("/api/scenarios/" + payload["saved_scenario_id"]).json()
    for key, result in demo["results"].items():
        assert loaded["results"][key]["gross_bill"] == result["gross_bill"]

    pdf = client.post("/api/export/pdf", json=payload)
    assert pdf.status_code == 200, pdf.text
    assert pdf.headers["content-type"] == "application/pdf"
    pages = [page.extract_text() for page in PdfReader(BytesIO(pdf.content)).pages]
    assert len(pages) == 4
    assert "Gross bill" in pages[0] and "Inventory credit" in pages[0]
    for interval in demo["results"]["optimizer"]["plan"]["intervals"]:
        assert interval["starts_at"][11:16] in pages[1] + pages[2]
    assert "assumptions" in pages[3].lower()
    csv = client.post("/api/export/csv", json=payload)
    assert csv.status_code == 200 and "text/csv" in csv.headers["content-type"]


def test_projections_reconcile_simulated_days(client: TestClient) -> None:
    response = client.post("/api/projections", json=preset_request())
    assert response.status_code == 200, response.text
    result = response.json()
    days = result["days"]
    assert len(days) == 7 and days[-1]["date"] == "2026-06-21"
    assert result["metadata"]["perfect_foresight"]
    assert all(day["source"] == "synthetic" for day in days)
    assert result["week"]["gross_bill_savings"] == pytest.approx(
        sum(day["baseline_gross_bill"] - day["rules_gross_bill"] for day in days)
    )
    count = monthrange(2026, 6)[1]
    weights = [
        sum(
            date(2026, 6, n).weekday() == date.fromisoformat(day["date"]).weekday()
            for n in range(1, count + 1)
        )
        for day in days
    ]
    assert result["month"]["estimated_days"] == count
    assert result["month"]["rules_gross_bill"] == pytest.approx(
        sum(day["rules_gross_bill"] * weight for day, weight in zip(days, weights, strict=True))
    )


def test_advisor_stream_incremental_and_cached_with_simple_payback(client: TestClient) -> None:
    payload = {
        "request": preset_request(seed=167),
        "options": [
            {"solar_kw": 1.0},
            {"battery_kwh": 1.0},
        ],
    }
    first = client.post("/api/advisor/stream", json=payload)
    assert first.status_code == 200, first.text

    stream = [json.loads(line) for line in first.text.splitlines()]
    assert [len(batch["options"]) for batch in stream] == [1, 2], stream
    assert all(batch["total_options"] == 2 and not batch["cache_hit"] for batch in stream)
    cached = client.post("/api/advisor/stream", json=payload)
    [final] = [json.loads(line) for line in cached.text.splitlines()]
    assert final["cache_hit"] and final["options"] == stream[-1]["options"]
    for option in final["options"]:
        savings = option["annual_savings"]
        if savings is not None and savings > 0:
            assert option["simple_payback_years"] == pytest.approx(option["investment"] / savings)
        else:
            assert option["simple_payback_years"] is None
