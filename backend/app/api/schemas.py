"""Public M7 contracts: cash bills, stock valuation and provenance stay separate."""

from datetime import date as Date
from datetime import datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import Field, StrictBool, model_validator

from app.domain.base import DomainModel, Label, NonNegative
from app.domain.catalog import CatalogEntry
from app.domain.models import Mode, Scenario, Site
from app.domain.optimizer import OptimizerSettings
from app.domain.results import LoadSettings, MetricsSettings, PlanResult
from app.domain.rules import RuleParameters
from app.domain.weather import WeatherMetadata, WeatherRequest, WeatherSeries

ASSUMPTIONS_VERSION = "M7-v1"
Strategy = Literal["baseline", "comfort_matched_reference", "rules", "optimizer"]
STRATEGIES: tuple[Strategy, ...] = ("baseline", "comfort_matched_reference", "rules", "optimizer")
INVENTORY_EXPLANATION = (
    "Adjusted cost subtracts estimated inventory credit (stored energy, not income) from "
    "gross_bill. Actual export revenue, if any, remains in gross_bill."
)


class ResponseMetadata(DomainModel):
    simulated: Literal[True] = True
    perfect_foresight: Literal[True] = True
    assumptions_version: str = ASSUMPTIONS_VERSION
    weather_source: Literal["synthetic", "Open-Meteo"] | None = None
    date: Date | None = None
    seed: int | None = None
    strategy: str
    mode: Mode | None = None
    input_hash: str | None = None
    fallback: bool = False
    actual_strategy: str | None = None
    context: Literal["simulation", "configuration", "error"] = "configuration"
    weather_provenance: WeatherMetadata | None = None


class PresetSelection(DomainModel):
    id: Literal["household", "apartment", "school", "clinic", "small_office", "community_hall"]
    date: Date
    mode: Mode = Mode.BALANCED
    seed: Annotated[int, Field(ge=0, strict=True)] = 42
    solar_enabled: StrictBool = True
    battery_enabled: StrictBool = True


class SimulationRequest(DomainModel):
    preset: PresetSelection | None = None
    scenario: Scenario | None = None
    weather: WeatherSeries | None = None
    offline: StrictBool = True
    load_settings: LoadSettings = Field(default_factory=LoadSettings)
    metrics_settings: MetricsSettings = Field(default_factory=MetricsSettings)
    rule_parameters: RuleParameters | None = None
    optimizer_settings: OptimizerSettings = Field(default_factory=OptimizerSettings)

    @model_validator(mode="after")
    def one_input_form(self) -> Self:
        if (self.preset is None) == (self.scenario is None):
            raise ValueError("provide exactly one of preset or scenario")
        mode = (
            self.preset.mode
            if self.preset is not None
            else self.scenario.mode
            if self.scenario
            else None
        )
        if self.rule_parameters is not None and self.rule_parameters.mode != mode:
            raise ValueError("rule_parameters.mode must match the selected scenario mode")
        return self


class ResolvedInputs(DomainModel):
    scenario: Scenario
    weather: WeatherSeries
    load_settings: LoadSettings
    metrics_settings: MetricsSettings
    rule_parameters: RuleParameters
    optimizer_settings: OptimizerSettings


class Savings(DomainModel):
    label: str
    basis: Literal["gross_bill", "adjusted_cost"]
    reference_strategy: Strategy
    amount: float | None
    percent: float | None
    reason: str | None = None


class CostSummary(DomainModel):
    gross_bill: float
    inventory_credit: NonNegative
    adjusted_cost: float
    currency: str
    comfort_percentage: float | None
    unmet_degree_hours: NonNegative
    comfort_violation_percentage: float | None
    peak_hour_grid_kwh: NonNegative
    battery_cycles: NonNegative | None
    negative_adjusted_cost_explanation: str | None = None


class StrategySummary(CostSummary):
    metadata: ResponseMetadata
    fallback: bool
    fallback_reason: str | None = None
    valid_for_comparison: bool
    headline_savings: Savings
    adjusted_cost_savings: Savings
    comfort_reference_gross_bill_savings: Savings | None = None
    comfort_reference_adjusted_cost_savings: Savings | None = None
    comfort_matched_reference: bool | None = None


class StrategyResponse(StrategySummary):
    plan: PlanResult


class CacheInfo(DomainModel):
    hit: bool = False
    policy: Literal["input_hash_lru"] = "input_hash_lru"
    ttl_seconds: NonNegative


class ComparisonResponse(DomainModel):
    metadata: ResponseMetadata
    input_hash: str
    inputs: ResolvedInputs
    results: dict[Strategy, StrategyResponse]
    cache: CacheInfo


class SingleSimulationResponse(DomainModel):
    metadata: ResponseMetadata
    input_hash: str
    inputs: ResolvedInputs
    result: StrategyResponse


class WeatherAPIRequest(DomainModel):
    request: WeatherRequest
    offline: StrictBool = True


class WeatherResponse(DomainModel):
    metadata: ResponseMetadata
    weather: WeatherSeries


class SiteResponse(DomainModel):
    metadata: ResponseMetadata
    site: Site


class CatalogResponse(DomainModel):
    metadata: ResponseMetadata
    appliances: tuple[CatalogEntry, ...]


class SitesResponse(DomainModel):
    metadata: ResponseMetadata
    sites: tuple[Site, ...]


class ActionResponse(DomainModel):
    metadata: ResponseMetadata
    message: str


class SaveScenarioRequest(DomainModel):
    name: Label
    request: SimulationRequest


class SavedScenario(DomainModel):
    id: UUID
    name: Label
    created_at: datetime
    input_hash: str
    inputs: ResolvedInputs
    results: dict[Strategy, StrategyResponse]
    metadata: ResponseMetadata


class SavedScenarioSummary(DomainModel):
    id: UUID
    name: Label
    created_at: datetime
    metadata: ResponseMetadata
    results: dict[Strategy, StrategySummary]


class ScenariosResponse(DomainModel):
    metadata: ResponseMetadata
    scenarios: tuple[SavedScenarioSummary, ...]


class ExportRequest(DomainModel):
    request: SimulationRequest | None = None
    saved_scenario_id: UUID | None = None

    @model_validator(mode="after")
    def one_source(self) -> Self:
        if (self.request is None) == (self.saved_scenario_id is None):
            raise ValueError("provide exactly one of request or saved_scenario_id")
        return self


class ErrorDetail(DomainModel):
    location: tuple[str | int, ...]
    field: str
    message: str
    type: str


class ErrorInfo(DomainModel):
    code: str
    message: str
    details: tuple[ErrorDetail, ...] = ()


class ErrorResponse(DomainModel):
    metadata: ResponseMetadata
    error: ErrorInfo
