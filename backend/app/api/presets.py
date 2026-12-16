"""Editable catalog presets; their defaults are estimates documented in the spec."""

from fastapi import APIRouter, Request

from app.api.dependencies import expose_metadata
from app.api.errors import APIError
from app.api.schemas import ResponseMetadata, SiteResponse, SitesResponse
from app.domain.presets import get_preset, list_presets

router = APIRouter(prefix="/api/presets", tags=["presets"])


@router.get("", response_model=SitesResponse)
def presets(request: Request) -> SitesResponse:
    return SitesResponse(
        metadata=expose_metadata(request, ResponseMetadata(strategy="presets")),
        sites=list_presets(),
    )


@router.get("/{preset_id}", response_model=SiteResponse)
def preset(preset_id: str, request: Request) -> SiteResponse:
    try:
        site = get_preset(preset_id)
    except ValueError as error:
        raise APIError(404, "preset_not_found", "Preset was not found.") from error
    return SiteResponse(
        metadata=expose_metadata(request, ResponseMetadata(strategy="preset")), site=site
    )
