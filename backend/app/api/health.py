"""Liveness endpoint for the API process."""

from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict

from app.api.dependencies import expose_metadata
from app.api.schemas import ResponseMetadata

router = APIRouter(prefix="/api", tags=["health"])


class HealthResponse(BaseModel):
    """A successful response means this API process can serve requests."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    status: Literal["ok"] = "ok"
    service: Literal["heliomind-api"] = "heliomind-api"
    metadata: ResponseMetadata


@router.get("/health", response_model=HealthResponse)
def get_health(request: Request) -> HealthResponse:
    return HealthResponse(metadata=expose_metadata(request, ResponseMetadata(strategy="health")))
