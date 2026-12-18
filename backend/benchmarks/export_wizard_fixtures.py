"""Regenerate offline UI contracts from canonical models and a real comparison."""

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.domain.catalog import get_catalog
from app.domain.models import Site
from app.domain.presets import get_preset, list_presets
from app.main import create_app


def export() -> None:
    site = get_preset("household").model_dump(mode="json")
    ac = next(i for i, group in enumerate(site["appliances"]) if group["ac"])
    shift = next(i for i, group in enumerate(site["appliances"]) if group["runs"])
    mutations: list[tuple[str, Any]] = [
        ("name", " "),
        ("id", "Invalid reference"),
        ("location.timezone", "Unknown/City"),
        ("location.latitude", 91),
        ("appliances.0.count", -1),
        ("appliances.0.count", 1.5),
        ("appliances.0.rated_watts", 0),
        ("appliances.0.zone_id", "missing-zone"),
        ("appliances.0.duty_profile.idle_fraction", 1.1),
        (f"appliances.{ac}.ac.cop", 0),
        (f"appliances.{ac}.rated_watts", 1),
        (f"appliances.{shift}.count", 0),
        (f"appliances.{shift}.runs.0.duration_minutes", 16),
        (f"appliances.{shift}.runs.0.energy_per_run_kwh", 9999),
        (f"appliances.{shift}.runs.0.power_profile_kw", [0]),
        ("zones.0.comfort.preferred_c", 90),
        ("zones.0.thermal.capacitance_kwh_per_c", 0),
        ("zones.0.occupancy.weekday", [{"start_minute": 0, "end_minute": 0}]),
        ("zones.0.occupancy.weekday", []),
        ("battery.initial_soc_percent", 101),
        ("battery.reserve_soc_percent", -1),
        ("battery.round_trip_efficiency", 0),
        ("battery.capacity_kwh", 0),
        ("solar.derate_fraction", 0),
        ("inverter_ac_limit_kw", 0),
        ("tariff.weekday.0.price_per_kwh", -1),
        ("tariff.weekday.0.window.start_minute", 15),
        ("tariff.currency", "pkr"),
        ("tariff.monthly_demand_charge_per_kw", -1),
    ]
    cases = []
    for path, value in mutations:
        draft = deepcopy(site)
        target: Any = draft
        parts = path.split(".")
        for part in parts[:-1]:
            target = target[int(part)] if isinstance(target, list) else target[part]
        key: str | int = int(parts[-1]) if isinstance(target, list) else parts[-1]
        target[key] = value
        try:
            Site.model_validate(draft)
            valid = True
        except ValidationError:
            valid = False
        cases.append({"path": path, "value": value, "valid": valid})
    with TestClient(create_app(database_url="sqlite://")) as client:
        result = client.post(
            "/api/compare",
            json={"preset": {"id": "household", "date": "2026-06-15"}, "offline": True},
        )
        result.raise_for_status()
        comparison = result.json()
        for item in comparison["results"].values():
            item["issues"] = item["plan"]["issues"]
            del item["plan"]
            item.pop("optimizer_diagnostics", None)
        comparison.pop("inputs")
        comparison.pop("cache")
    output = {
        "provenance": (
            "Canonical backend presets/catalog and real offline comparison; "
            "never imported by product code."
        ),
        "sites": [preset.model_dump(mode="json") for preset in list_presets()],
        "appliances": [entry.model_dump(mode="json") for entry in get_catalog()],
        "validation_cases": cases,
        "comparison": comparison,
    }
    destination = (
        Path(__file__).resolve().parents[2] / "frontend/src/test/fixtures/m9-contract.json"
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(destination)


if __name__ == "__main__":
    export()
