"""Request and response contracts for the three planning tools."""

from datetime import datetime
from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from app.api.schemas import ResponseMetadata, SimulationRequest, Strategy, StrategySummary
from app.domain.base import DomainModel, Fraction, NonNegative, Positive
from app.domain.models import ComfortBand

M11_ASSUMPTIONS_VERSION = "M11-v1"
M12_ASSUMPTIONS_VERSION = "M12-v1"

SmartStrategy = Literal["rules", "optimizer"]
AssetSize = Annotated[float, Field(ge=0, le=10000, strict=True)]
IntervalIndex = Annotated[int, Field(ge=0, le=95, strict=True)]
Duration = Annotated[int, Field(ge=1, le=96, strict=True)]
SeasonTemperature = Annotated[float, Field(ge=-60, le=65, strict=True)]
PaybackStatus = Literal[
    "payback", "none_negative_savings", "none_zero_savings", "none_within_horizon", "infeasible"
]


class Overrides(DomainModel):
    battery_kwh: AssetSize | None = None
    solar_kw: AssetSize | None = None
    peak_price: NonNegative | None = None
    comfort: ComfortBand | None = None


class ExploreResponse(DomainModel):
    metadata: ResponseMetadata
    assumptions: tuple[str, ...]


class WhatIfRequest(DomainModel):
    request: SimulationRequest
    strategy: SmartStrategy = "rules"
    overrides: Overrides = Field(default_factory=Overrides)


class MetricDelta(DomainModel):
    gross_bill: float
    inventory_credit: float
    adjusted_cost: float
    comfort_percentage: float | None
    unmet_degree_hours: float
    peak_hour_grid_kwh: float
    battery_cycles: float | None


class WhatIfResponse(ExploreResponse):
    original: dict[str, StrategySummary]
    results: dict[str, StrategySummary]
    deltas: dict[str, MetricDelta]
    cache_hit: bool


class ResilienceRequest(DomainModel):
    request: SimulationRequest
    strategy: Strategy = "optimizer"
    start_interval: IntervalIndex
    duration_intervals: Duration


class OutagePoint(DomainModel):
    elapsed_hours: NonNegative
    timestamp: datetime
    battery_soc_percent: float | None
    indoor_temperature_c: dict[str, float]
    solar_kw: NonNegative
    critical_served_kw: NonNegative
    cooling_kw: NonNegative
    reason_codes: tuple[str, ...]


class Survival(DomainModel):
    survival_hours: NonNegative
    capped: bool
    failure_at: datetime | None
    reason_codes: tuple[str, ...]
    explanation: str
    timeline: tuple[OutagePoint, ...]


class ResilienceResponse(ExploreResponse):
    strategy: Strategy
    simulated_hours: NonNegative
    requested_hours: Positive
    critical_only: Survival
    critical_and_cooling: Survival


class Upgrade(DomainModel):
    solar_kw: AssetSize = 0
    battery_kwh: AssetSize = 0

    @model_validator(mode="after")
    def nonempty(self) -> Self:
        if self.solar_kw == self.battery_kwh == 0:
            raise ValueError("add solar, storage, or both")
        return self


class Economics(DomainModel):
    solar_price_per_kw: NonNegative = 85000
    battery_price_per_kwh: NonNegative = 55000
    discount_rate: Fraction = 0.08
    annual_degradation: Fraction = 0.01
    analysis_years: Annotated[int, Field(ge=1, le=50, strict=True)] = 20
    season_day_weights: tuple[Positive, Positive, Positive, Positive] = (90, 92, 92, 91)
    season_mean_c: tuple[
        SeasonTemperature, SeasonTemperature, SeasonTemperature, SeasonTemperature
    ] = (23, 30, 33, 28)


def upgrades() -> tuple[Upgrade, ...]:
    return (Upgrade(solar_kw=2), Upgrade(battery_kwh=5), Upgrade(solar_kw=2, battery_kwh=5))


class AdvisorRequest(DomainModel):
    request: SimulationRequest
    options: Annotated[tuple[Upgrade, ...], Field(min_length=1, max_length=4)] = Field(
        default_factory=upgrades
    )
    economics: Economics | None = None


class AdvisorDay(DomainModel):
    metadata: ResponseMetadata
    represented_days: Positive
    mean_temperature_c: float
    original_gross_bill: float
    upgraded_gross_bill: float
    original_comfort_percentage: float | None
    upgraded_comfort_percentage: float | None


class AdvisorOption(DomainModel):
    upgrade: Upgrade
    investment: NonNegative
    annual_savings: float | None
    simple_payback_years: float | None = None
    discounted_payback_years: float | None
    payback_status: PaybackStatus
    days: tuple[AdvisorDay, ...]


class AdvisorResponse(ExploreResponse):
    currency: str
    economics: Economics
    options: tuple[AdvisorOption, ...]
    elapsed_seconds: NonNegative
    total_options: int = 0
    cache_hit: bool = False


class AdvisorDefaults(DomainModel):
    metadata: ResponseMetadata
    economics: Economics
    options: tuple[Upgrade, ...]
