"""CSV is implemented; PDF is explicitly deferred by the user's M7 scope."""

from typing import NoReturn

from fastapi import APIRouter, Request
from fastapi.responses import Response

from app.api.dependencies import ServicesDep, SessionDep, expose_metadata
from app.api.errors import APIError
from app.api.schemas import ErrorResponse, ExportRequest
from app.services.exports import comparison_csv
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


@router.post("/pdf", status_code=501, response_model=ErrorResponse)
def pdf() -> NoReturn:
    # TODO M12: branded PDF rendering and per-page visual verification.
    raise APIError(501, "pdf_deferred", "TODO M12: PDF export is not implemented; use CSV.")
