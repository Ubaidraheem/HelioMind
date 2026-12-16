"""Serializable, editable rule-policy controls and future objective weights."""

from typing import Annotated

from pydantic import Field, StrictBool

from app.domain.base import DomainModel, Fraction, Identifier, NonNegative
from app.domain.models import Mode
from app.domain.schedules import TimeWindow


class ObjectiveWeights(DomainModel):
    discomfort_per_degree_hour: NonNegative
    peak_per_kw: NonNegative
    battery_wear_multiplier: NonNegative = 1.0


class RuleParameters(DomainModel):
    mode: Mode
    precool_hours: Annotated[float, Field(ge=2, le=4, strict=True)]
    precool_delta_c: Annotated[float, Field(ge=0, le=2, strict=True)]
    peak_relaxation_c: NonNegative
    preferred_offset_c: Annotated[float, Field(ge=-2, le=0, strict=True)] = 0.0
    peak_soc_target: Fraction
    night_soc_target: Fraction
    weak_solar_ratio: NonNegative
    grid_reserve_fraction: Fraction
    fan_peak_duty: Annotated[float, Field(ge=0.25, le=1, strict=True)]
    allow_grid_arbitrage: StrictBool = True
    solar_aware_precooling: StrictBool = True
    solar_recharge_aware_reserve: StrictBool = True
    solar_cold_retention: Annotated[float, Field(gt=0, lt=1, strict=True)] = 0.5
    night_window: TimeWindow = Field(
        default_factory=lambda: TimeWindow(start_minute=1320, end_minute=360)
    )
    comfort_margin_c: Annotated[float, Field(gt=0, le=0.5, strict=True)] = 0.1
    weights: ObjectiveWeights


class RuleRunMetadata(DomainModel):
    parameters: RuleParameters
    comfort_guard_zone_ids: tuple[Identifier, ...] = ()
    baseline_comfort_percent: float | None
    baseline_unmet_degree_hours: NonNegative
    effective_allow_grid_arbitrage: StrictBool = False
    arbitrage_enabled_comparison_cost: float | None = None
    arbitrage_disabled_comparison_cost: float | None = None
    arbitrage_rejected: StrictBool = False
    effective_solar_aware_precooling: StrictBool = False
    solar_enabled_comparison_cost: float | None = None
    solar_disabled_comparison_cost: float | None = None
    solar_precooling_rejected: StrictBool = False
    effective_solar_recharge_aware_reserve: StrictBool = False
    solar_policy_enabled_comparison_cost: float | None = None
    solar_policy_disabled_comparison_cost: float | None = None
    solar_policy_rejected: StrictBool = False
