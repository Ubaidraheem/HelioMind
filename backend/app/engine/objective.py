"""One weighted objective and the approved acceptance tolerance for every strategy."""

from math import isfinite

from app.domain.optimizer import ObjectiveBreakdown
from app.domain.results import PlanResult
from app.domain.rules import ObjectiveWeights
from app.engine.modes import get_mode


def comparison_tolerance(reference: float) -> float:
    if not isfinite(reference):
        raise ValueError("comparison reference must be finite")
    return 1e-6 * max(1.0, abs(reference))


def no_worse(candidate: float, reference: float) -> bool:
    return (
        isfinite(candidate)
        and isfinite(reference)
        and candidate <= reference + comparison_tolerance(reference)
    )


def evaluate_objective(
    plan: PlanResult, weights: ObjectiveWeights | None = None
) -> ObjectiveBreakdown:
    if weights is None:
        weights = (
            plan.optimizer_metadata.weights
            if plan.optimizer_metadata is not None
            else plan.rule_metadata.parameters.weights
            if plan.rule_metadata is not None
            else get_mode(plan.scenario.mode).weights
        )
    k = plan.kpis
    discomfort = weights.discomfort_per_degree_hour * k.comfort.unmet_degree_hours
    peak = weights.peak_per_kw * k.max_grid_kw
    wear = weights.battery_wear_multiplier * k.battery_wear_cost
    return ObjectiveBreakdown(
        comparison_cost=k.comparison_cost,
        discomfort_penalty=discomfort,
        peak_penalty=peak,
        wear_penalty=wear,
        total=k.comparison_cost + discomfort + peak + wear,
    )
