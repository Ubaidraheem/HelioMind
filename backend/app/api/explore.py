"""Scenario exploration routes using the shared simulation service."""

import json
import logging
from collections.abc import Iterator

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.api.dependencies import ServicesDep, expose_metadata
from app.api.errors import APIError
from app.api.explore_schemas import (
    M12_ASSUMPTIONS_VERSION,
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
from app.services.advisor import advisor, advisor_updates
from app.services.resilience import resilience
from app.services.whatif import whatif

router = APIRouter(prefix="/api", tags=["scenario exploration"])
logger = logging.getLogger(__name__)


@router.get("/advisor/defaults", response_model=AdvisorDefaults)
def advisor_defaults(request: Request) -> AdvisorDefaults:
    meta = expose_metadata(
        request,
        ResponseMetadata(strategy="advisor_defaults", assumptions_version=M12_ASSUMPTIONS_VERSION),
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


@router.post("/advisor/stream", response_class=StreamingResponse)
def stream_advisor(payload: AdvisorRequest, services: ServicesDep) -> StreamingResponse:
    def events() -> Iterator[str]:
        try:
            for result in advisor_updates(payload, services.simulation):
                yield result.model_dump_json() + "\n"
        except APIError as error:
            yield json.dumps({"stream_error": error.message}) + "\n"
        except Exception:
            logger.exception("Advisor stream failed")
            yield json.dumps({"stream_error": "The advisor could not complete this run."}) + "\n"

    return StreamingResponse(
        events(),
        media_type="application/x-ndjson",
        headers={
            "Cache-Control": "no-store",
            "X-Accel-Buffering": "no",
            "Content-Encoding": "identity",
        },
    )
