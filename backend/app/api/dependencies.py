"""Typed app services and one SQLModel session per request."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlmodel import Session

from app.api.schemas import ResponseMetadata
from app.services.container import Services


def services(request: Request) -> Services:
    state = request.app.state.services
    if not isinstance(state, Services):
        raise RuntimeError("application services are unavailable")
    return state


ServicesDep = Annotated[Services, Depends(services)]


def session(services: ServicesDep) -> Iterator[Session]:
    with Session(services.database.engine) as connection:
        yield connection


SessionDep = Annotated[Session, Depends(session)]


def expose_metadata(request: Request, metadata: ResponseMetadata) -> ResponseMetadata:
    request.state.response_metadata = metadata
    return metadata
