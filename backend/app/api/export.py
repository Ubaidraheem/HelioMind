"""Portable CSV and PDF reports for resolved or saved scenarios."""

from fastapi import APIRouter, Request
from fastapi.responses import Response

from app.api.dependencies import ServicesDep, SessionDep, expose_metadata
from app.api.schemas import ComparisonResponse, ExportRequest, SavedScenario
from app.services.exports import comparison_csv
from app.services.pdf_report import comparison_pdf
from app.services.scenarios import get_scenario

router = APIRouter(prefix="/api/export", tags=["exports"])


@router.post(
    "/csv",
    response_class=Response,
    responses={200: {"content": {"text/csv": {"schema": {"type": "string"}}}}},
)
def csv(
    payload: ExportRequest, request: Request, services: ServicesDep, session: SessionDep
) -> Response:
    if payload.saved_scenario_id is not None:
        saved = get_scenario(session, payload.saved_scenario_id)
        inputs, results, metadata = saved.inputs, saved.results, saved.metadata
    else:
        assert payload.request is not None
        comparison = services.simulation.compare(payload.request)
        inputs, results, metadata = comparison.inputs, comparison.results, comparison.metadata
    expose_metadata(request, metadata)
    filename = f"heliomind-{metadata.input_hash[:12] if metadata.input_hash else 'export'}.csv"
    return Response(
        content=comparison_csv(inputs, results, metadata),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post(
    "/pdf",
    response_class=Response,
    responses={
        200: {"content": {"application/pdf": {"schema": {"type": "string", "format": "binary"}}}}
    },
)
def pdf(
    payload: ExportRequest, request: Request, services: ServicesDep, session: SessionDep
) -> Response:
    if payload.saved_scenario_id is not None:
        data: SavedScenario | ComparisonResponse = get_scenario(session, payload.saved_scenario_id)
    else:
        assert payload.request is not None
        data = services.simulation.compare(payload.request)
    expose_metadata(request, data.metadata)
    return Response(
        content=comparison_pdf(data.inputs, data.results, data.metadata),
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="heliomind-plan.pdf"'},
    )
