"""Server-computed snapshots return original costs/provenance, never recalculated defaults."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Request

from app.api.dependencies import ServicesDep, SessionDep, expose_metadata
from app.api.schemas import (
    ResponseMetadata,
    SavedScenario,
    SaveScenarioRequest,
    ScenariosResponse,
)
from app.services import scenarios as store

router = APIRouter(prefix="/api/scenarios", tags=["saved scenarios"])


@router.post("", response_model=SavedScenario, status_code=201)
def save(
    payload: SaveScenarioRequest, request: Request, services: ServicesDep, session: SessionDep
) -> SavedScenario:
    result = store.save_scenario(session, payload, services.simulation)
    expose_metadata(request, result.metadata)
    return result


@router.get("", response_model=ScenariosResponse)
def list_saved(
    request: Request,
    session: SessionDep,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ScenariosResponse:
    return ScenariosResponse(
        metadata=expose_metadata(request, ResponseMetadata(strategy="saved_scenarios")),
        scenarios=store.list_scenarios(session, offset, limit),
    )


@router.get("/{scenario_id}", response_model=SavedScenario)
def get_saved(scenario_id: UUID, request: Request, session: SessionDep) -> SavedScenario:
    result = store.get_scenario(session, scenario_id)
    expose_metadata(request, result.metadata)
    return result
