"""Optimizer controls and auditable predictions; solver arrays never enter domain output."""

from typing import Annotated, Literal

from pydantic import Field

from app.domain.base import DomainModel, NonNegative
from app.domain.rules import ObjectiveWeights


class OptimizerSettings(DomainModel):
    feasibility_tolerance: Annotated[float, Field(ge=1e-10, le=1e-7)] = 1e-9
    comfort_margin_c: Annotated[float, Field(gt=0, le=0.01)] = 1e-6
    time_limit_seconds: Annotated[float, Field(gt=0, le=120)] = 10.0


class ObjectiveBreakdown(DomainModel):
    comparison_cost: float
    discomfort_penalty: NonNegative
    peak_penalty: NonNegative
    wear_penalty: NonNegative
    total: float


class PredictedZone(DomainModel):
    zone_id: str
    temperature_c: float
    cooling_kw: NonNegative


class OptimizerPrediction(DomainModel):
    index: int
    grid_import_kw: NonNegative
    export_kw: NonNegative
    charge_kw: NonNegative
    discharge_kw: NonNegative
    stored_kwh: NonNegative
    zones: tuple[PredictedZone, ...]


class OptimizerMetadata(DomainModel):
    status: Literal["solved", "fallback"]
    message: str
    weights: ObjectiveWeights
    settings: OptimizerSettings
    solve_seconds: NonNegative
    elapsed_seconds: NonNegative
    reference_reused: bool = False
    solver_status: int | None = None
    predicted_cost: float | None = None
    predicted_objective: float | None = None
    cost_gap: float | None = None
    simulated_objective: ObjectiveBreakdown
    rules_objective: ObjectiveBreakdown
    objective_accepted: bool
    cost_saver_accepted: bool
    predictions: tuple[OptimizerPrediction, ...] = ()
