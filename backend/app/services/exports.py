"""Data-complete CSV: resolved inputs, daily summaries, then every decision interval."""

import csv
import io
import json
from typing import Any

from app.api.schemas import ResolvedInputs, ResponseMetadata, Strategy, StrategyResponse


def _text(value: str) -> str:
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


def comparison_csv(
    inputs: ResolvedInputs, results: dict[Strategy, StrategyResponse], metadata: ResponseMetadata
) -> str:
    fields = (
        "record_type",
        "strategy",
        "metadata",
        "input_hash",
        "site_name",
        "currency",
        "gross_bill",
        "inventory_credit",
        "adjusted_cost",
        "comfort_percentage",
        "unmet_degree_hours",
        "peak_hour_grid_kwh",
        "battery_cycles",
        "headline_savings_gross_bill",
        "headline_savings_percent",
        "adjusted_cost_savings",
        "adjusted_cost_savings_percent",
        "negative_adjusted_cost_explanation",
        "valid_for_comparison",
        "fallback",
        "starts_at",
        "grid_import_kw",
        "solar_to_load_kw",
        "solar_to_battery_kw",
        "battery_discharge_kw",
        "grid_to_battery_kw",
        "export_kw",
        "curtailed_kw",
        "battery_energy_start_kwh",
        "battery_energy_end_kwh",
        "interval_energy_cost",
        "zone_temperatures_json",
        "reason_code",
        "explanation",
        "inputs_json",
    )
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerow(
        {
            "record_type": "inputs",
            "metadata": metadata.model_dump_json(),
            "input_hash": metadata.input_hash,
            "site_name": _text(inputs.scenario.site.name),
            "inputs_json": inputs.model_dump_json(),
        }
    )
    for strategy, result in results.items():
        base: dict[str, Any] = {
            "strategy": strategy,
            "metadata": result.metadata.model_dump_json(),
            "input_hash": result.metadata.input_hash,
            "site_name": _text(inputs.scenario.site.name),
            "currency": result.currency,
            "valid_for_comparison": result.valid_for_comparison,
            "fallback": result.fallback,
        }
        writer.writerow(
            {
                **base,
                "record_type": "summary",
                "gross_bill": result.gross_bill,
                "inventory_credit": result.inventory_credit,
                "adjusted_cost": result.adjusted_cost,
                "comfort_percentage": result.comfort_percentage,
                "unmet_degree_hours": result.unmet_degree_hours,
                "peak_hour_grid_kwh": result.peak_hour_grid_kwh,
                "battery_cycles": result.battery_cycles,
                "headline_savings_gross_bill": result.headline_savings.amount,
                "headline_savings_percent": result.headline_savings.percent,
                "adjusted_cost_savings": result.adjusted_cost_savings.amount,
                "adjusted_cost_savings_percent": result.adjusted_cost_savings.percent,
                "negative_adjusted_cost_explanation": result.negative_adjusted_cost_explanation,
            }
        )
        for interval in result.plan.intervals:
            writer.writerow(
                {
                    **base,
                    "record_type": "interval",
                    "starts_at": interval.starts_at.isoformat(),
                    "grid_import_kw": interval.grid_import_kw,
                    "solar_to_load_kw": interval.solar_to_load_kw,
                    "solar_to_battery_kw": interval.solar_to_battery_kw,
                    "battery_discharge_kw": interval.battery_discharge_kw,
                    "grid_to_battery_kw": interval.grid_to_battery_kw,
                    "export_kw": interval.solar_export_kw,
                    "curtailed_kw": interval.solar_curtailed_kw,
                    "battery_energy_start_kwh": interval.battery_energy_start_kwh,
                    "battery_energy_end_kwh": interval.battery_energy_end_kwh,
                    "interval_energy_cost": interval.energy_cost,
                    "zone_temperatures_json": json.dumps(
                        {z.zone_id: z.indoor_temperature_c for z in interval.zones}
                    ),
                    "reason_code": interval.reason_code,
                    "explanation": interval.explanation,
                }
            )
    return stream.getvalue()
