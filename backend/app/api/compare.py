"""Four roles, identical resolved inputs and explicit gross-bill headline savings."""

from fastapi import APIRouter, Request

from app.api.dependencies import ServicesDep, expose_metadata
from app.api.schemas import ComparisonResponse, SimulationRequest

router = APIRouter(prefix="/api/compare", tags=["comparison"])


@router.post(
    "",
    response_model=ComparisonResponse,
    summary="Compare Baseline, comfort reference, Rules and Optimizer",
)
def compare(
    payload: SimulationRequest, request: Request, services: ServicesDep
) -> ComparisonResponse:
    """Headline savings use gross bills; inventory-adjusted savings are separate.

    Optimizer failures return an explicitly labelled Rules fallback plan. Weather is
    synthetic/offline by default; provided weather is frozen with resolved inputs.
    """
    result = services.simulation.compare(payload)
    expose_metadata(request, result.metadata)
    return result
