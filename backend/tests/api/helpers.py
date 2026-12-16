"""Small real requests, not canned simulation outputs."""

from typing import Any


def preset_request(
    preset: str = "household", mode: str = "balanced", seed: int = 42
) -> dict[str, Any]:
    return {
        "preset": {
            "id": preset,
            "date": "2026-06-15",
            "mode": mode,
            "seed": seed,
            "solar_enabled": True,
            "battery_enabled": True,
        },
        "offline": True,
    }
