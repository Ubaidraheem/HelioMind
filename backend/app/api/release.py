"""Offline demo and simulated multi-day planning estimates."""

from calendar import monthrange
from datetime import date, timedelta
from math import fsum
from typing import Literal

from fastapi import APIRouter, Request

from app.api.dependencies import ServicesDep, expose_metadata
from app.api.explore_schemas import M12_ASSUMPTIONS_VERSION
from app.api.schemas import ComparisonResponse, ResponseMetadata, SimulationRequest
from app.domain.base import DomainModel
from app.domain.weather import WeatherRequest
from app.services.simulation import input_hash, metadata

router = APIRouter(prefix="/api", tags=["release"])

DEMO = SimulationRequest.model_validate(
    {
        "preset": {"id": "household", "date": "2026-06-15", "seed": 42},
        "offline": True,
    }
)


@router.get("/demo", response_model=ComparisonResponse)
def demo(request: Request, services: ServicesDep) -> ComparisonResponse:
    result = services.simulation.compare(DEMO)
    expose_metadata(request, result.metadata)
    return result


class ProjectionDay(DomainModel):
    date: date
    source: str
    baseline_gross_bill: float
    rules_gross_bill: float
    rules_unmet_degree_hours: float
    feasible: bool


class ProjectionPeriod(DomainModel):
    estimated_days: int
    baseline_gross_bill: float
    rules_gross_bill: float
    gross_bill_savings: float | None


class ProjectionResponse(DomainModel):
    metadata: ResponseMetadata
    method: Literal["Seven simulated dates; monthly totals weight by weekday"] = (
        "Seven simulated dates; monthly totals weight by weekday"
    )
    currency: str
    days: tuple[ProjectionDay, ...]
    week: ProjectionPeriod
    month: ProjectionPeriod
    assumptions: tuple[str, ...]


def aggregate(days: tuple[ProjectionDay, ...], weights: tuple[int, ...]) -> ProjectionPeriod:
    baseline = fsum(day.baseline_gross_bill * n for day, n in zip(days, weights, strict=True))
    rules = fsum(day.rules_gross_bill * n for day, n in zip(days, weights, strict=True))
    valid = all(day.feasible for day, n in zip(days, weights, strict=True) if n)
    return ProjectionPeriod(
        estimated_days=sum(weights),
        baseline_gross_bill=baseline,
        rules_gross_bill=rules,
        gross_bill_savings=baseline - rules if valid else None,
    )


@router.post("/projections", response_model=ProjectionResponse)
def projections(
    payload: SimulationRequest, request: Request, services: ServicesDep
) -> ProjectionResponse:
    service = services.simulation
    inputs = service.resolve(payload)
    anchor = inputs.scenario.start_date
    days = []
    for index in range(7):
        day = anchor + timedelta(days=index)
        forecast = (
            inputs.weather
            if index == 0
            else service.weather.get_weather(
                WeatherRequest(
                    location=inputs.scenario.site.location,
                    start_date=day,
                    seed=inputs.scenario.random_seed,
                ),
                offline=payload.offline,
            )
        )
        scenario = inputs.scenario.with_updates(start_date=day)
        resolved = inputs.with_updates(scenario=scenario, weather=forecast)
        results, _ = service.selected_plans(resolved, "rules")
        baseline, rules = results["baseline"], results["rules"]
        days.append(
            ProjectionDay(
                date=day,
                source=rules.metadata.weather_source or "unavailable",
                baseline_gross_bill=baseline.gross_bill,
                rules_gross_bill=rules.gross_bill,
                rules_unmet_degree_hours=rules.unmet_degree_hours,
                feasible=rules.valid_for_comparison and baseline.valid_for_comparison,
            )
        )
    calendar_days = monthrange(anchor.year, anchor.month)[1]
    weekdays = [date(anchor.year, anchor.month, d + 1).weekday() for d in range(calendar_days)]
    weights = tuple(weekdays.count(day.date.weekday()) for day in days)
    meta = metadata(inputs, "projections", input_hash(inputs)).with_updates(
        assumptions_version=M12_ASSUMPTIONS_VERSION
    )
    expose_metadata(request, meta)
    return ProjectionResponse(
        metadata=meta,
        currency=inputs.scenario.site.tariff.currency,
        days=tuple(days),
        week=aggregate(tuple(days), (1,) * 7),
        month=aggregate(tuple(days), weights),
        assumptions=(
            "Seven separate day simulations use the scenario date and six following dates.",
            "The anchor calendar month weights each simulated weekday by its occurrence count.",
            "Each day resets SOC and room temperature and repeats the configured outage windows.",
            "Daily demand-charge allocations and tariff settings remain in each gross bill.",
            "Weather provenance is reported per date. These estimates assume perfect foresight.",
        ),
    )
