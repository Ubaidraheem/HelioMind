"""Run the environment engine entirely offline: python -m app.engine.environment."""

import argparse
import json
from datetime import date

from app.domain.models import SiteType
from app.domain.presets import get_preset
from app.domain.weather import WeatherRequest
from app.engine.environment.solar import generate_solar
from app.engine.environment.tariff import resolve_tariff
from app.engine.environment.weather import WeatherProvider


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", type=date.fromisoformat, required=True)
    parser.add_argument("--days", type=int, choices=(1, 2, 7), default=2)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--site", choices=tuple(kind.value for kind in SiteType), default="household"
    )
    arguments = parser.parse_args()
    site = get_preset(arguments.site)
    try:
        request = WeatherRequest(
            location=site.location,
            start_date=arguments.date,
            days=arguments.days,
            seed=arguments.seed,
        )
    except ValueError as error:
        parser.error(str(error))
    weather = WeatherProvider().get_weather(request, offline=True)
    solar = generate_solar(site.solar, weather)
    tariff = resolve_tariff(
        site.tariff, request.start_date, site.location.timezone, days=request.days
    )
    print(
        json.dumps(
            {
                "weather": weather.metadata.model_dump(mode="json"),
                "steps": len(weather.timestamps),
                "solar_shape": list(solar.shape),
                "tariff_shape": list(tariff.prices_per_kwh.shape),
                "temperature_min_c": min(weather.temperature_c),
                "temperature_max_c": max(weather.temperature_c),
                "solar_peak_kw": float(solar.max()),
                "simulated_solar_energy_kwh": float(solar.sum()) * 0.25,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
