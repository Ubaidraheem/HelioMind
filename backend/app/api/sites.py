"""Validated site CRUD, independent from immutable saved-scenario snapshots."""

from typing import Annotated

from fastapi import APIRouter, Query, Request

from app.api.dependencies import SessionDep, expose_metadata
from app.api.schemas import ActionResponse, ResponseMetadata, SiteResponse, SitesResponse
from app.domain.base import Identifier
from app.domain.models import Site
from app.services import sites as store

router = APIRouter(prefix="/api/sites", tags=["sites"])


@router.get("", response_model=SitesResponse)
def list_sites(
    request: Request,
    session: SessionDep,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> SitesResponse:
    return SitesResponse(
        metadata=expose_metadata(request, ResponseMetadata(strategy="sites")),
        sites=store.list_sites(session, offset, limit),
    )


@router.post("", response_model=SiteResponse, status_code=201)
def create(site: Site, request: Request, session: SessionDep) -> SiteResponse:
    return SiteResponse(
        metadata=expose_metadata(request, ResponseMetadata(strategy="site")),
        site=store.create_site(session, site),
    )


@router.get("/{site_id}", response_model=SiteResponse)
def get(site_id: Identifier, request: Request, session: SessionDep) -> SiteResponse:
    return SiteResponse(
        metadata=expose_metadata(request, ResponseMetadata(strategy="site")),
        site=store.get_site(session, site_id),
    )


@router.put("/{site_id}", response_model=SiteResponse)
def update(site_id: Identifier, site: Site, request: Request, session: SessionDep) -> SiteResponse:
    return SiteResponse(
        metadata=expose_metadata(request, ResponseMetadata(strategy="site")),
        site=store.update_site(session, site_id, site),
    )


@router.delete("/{site_id}", response_model=ActionResponse)
def delete(site_id: Identifier, request: Request, session: SessionDep) -> ActionResponse:
    store.delete_site(session, site_id)
    return ActionResponse(
        metadata=expose_metadata(request, ResponseMetadata(strategy="site")),
        message="Site deleted.",
    )
