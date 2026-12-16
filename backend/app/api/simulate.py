"""Single-strategy endpoints expose the same accounting as four-way comparison."""

from fastapi import APIRouter, Request

from app.api.dependencies import ServicesDep, expose_metadata
from app.api.schemas import SimulationRequest, SingleSimulationResponse, Strategy

router = APIRouter(prefix="/api/simulate", tags=["simulation"])


def run(
    payload: SimulationRequest, request: Request, services: ServicesDep, strategy: Strategy
) -> SingleSimulationResponse:
    result = services.simulation.simulate(payload, strategy)
    expose_metadata(request, result.metadata)
    return result


@router.post("/baseline", response_model=SingleSimulationResponse)
def baseline(
    payload: SimulationRequest, request: Request, services: ServicesDep
) -> SingleSimulationResponse:
    return run(payload, request, services, "baseline")


@router.post("/comfort-reference", response_model=SingleSimulationResponse)
def comfort_reference(
    payload: SimulationRequest, request: Request, services: ServicesDep
) -> SingleSimulationResponse:
    return run(payload, request, services, "comfort_matched_reference")


@router.post("/rules", response_model=SingleSimulationResponse)
def rules(
    payload: SimulationRequest, request: Request, services: ServicesDep
) -> SingleSimulationResponse:
    return run(payload, request, services, "rules")


@router.post("/optimize", response_model=SingleSimulationResponse)
def optimize(
    payload: SimulationRequest, request: Request, services: ServicesDep
) -> SingleSimulationResponse:
    return run(payload, request, services, "optimizer")
