"""Scenario exploration routes using the shared simulation service."""

from fastapi import APIRouter, Request

from app.api.dependencies import ServicesDep, expose_metadata
from app.api.explore_schemas import (
    M11_ASSUMPTIONS_VERSION,
    AdvisorDefaults,
    AdvisorRequest,
    AdvisorResponse,
    Economics,
    ResilienceRequest,
    ResilienceResponse,
    WhatIfRequest,
    WhatIfResponse,
    upgrades,
)
from app.api.schemas import ResponseMetadata
from app.services.advisor import advisor
from app.services.resilience import resilience
from app.services.whatif import whatif

router = APIRouter(prefix="/api", tags=["scenario exploration"])


@router.get("/advisor/defaults", response_model=AdvisorDefaults)
def advisor_defaults(request: Request) -> AdvisorDefaults:
    meta = expose_metadata(
        request,
        ResponseMetadata(strategy="advisor_defaults", assumptions_version=M11_ASSUMPTIONS_VERSION),
    )
    return AdvisorDefaults(metadata=meta, economics=Economics(), options=upgrades())


@router.post("/whatif", response_model=WhatIfResponse)
def whatif_route(payload: WhatIfRequest, request: Request, services: ServicesDep) -> WhatIfResponse:
    result = whatif(payload, services.simulation)
    expose_metadata(request, result.metadata)
    return result


@router.post("/resilience", response_model=ResilienceResponse)
def resilience_route(
    payload: ResilienceRequest, request: Request, services: ServicesDep
) -> ResilienceResponse:
    result = resilience(payload, services.simulation)
    expose_metadata(request, result.metadata)
    return result


@router.post("/advisor", response_model=AdvisorResponse)
def advisor_route(
    payload: AdvisorRequest, request: Request, services: ServicesDep
) -> AdvisorResponse:
    result = advisor(payload, services.simulation)
    expose_metadata(request, result.metadata)
    return result
