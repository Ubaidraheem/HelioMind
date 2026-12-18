"""Expose the existing editable appliance estimates without duplicating them in the UI."""

from fastapi import APIRouter, Request

from app.api.dependencies import expose_metadata
from app.api.schemas import CatalogResponse, ResponseMetadata
from app.domain.catalog import get_catalog

router = APIRouter(prefix="/api/catalog", tags=["catalog"])


@router.get("/appliances", response_model=CatalogResponse)
def appliances(request: Request) -> CatalogResponse:
    return CatalogResponse(
        metadata=expose_metadata(request, ResponseMetadata(strategy="appliance_catalog")),
        appliances=get_catalog(),
    )
