"""ASGI application entry point."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from starlette.middleware.base import RequestResponseEndpoint
from starlette.middleware.gzip import GZipMiddleware
from starlette.responses import Response

from app.api import (
    catalog,
    compare,
    explore,
    export,
    presets,
    release,
    scenarios,
    simulate,
    sites,
    weather,
)
from app.api.errors import install_error_handlers
from app.api.health import router as health_router
from app.api.schemas import ErrorResponse, ResponseMetadata
from app.engine.environment.weather import WeatherProvider
from app.services.container import Services
from app.services.database import Database
from app.services.simulation import SimulationService


def create_app(
    *,
    database_url: str | None = None,
    weather_provider: WeatherProvider | None = None,
    simulation_service: SimulationService | None = None,
) -> FastAPI:
    database = Database(database_url)
    provider = weather_provider or WeatherProvider()
    state = Services(
        database=database,
        weather=provider,
        simulation=simulation_service or SimulationService(provider),
    )

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        database.initialize()
        try:
            yield
        finally:
            database.close()

    application = FastAPI(
        title="HelioMind API",
        description="Simulated four-strategy energy planning. Headline savings use gross bills; "
        "Inventory-adjusted savings are separate. "
        "Forecasts equal actual weather (perfect foresight).",
        version="0.7.0",
        lifespan=lifespan,
        responses={status: {"model": ErrorResponse} for status in (400, 404, 409, 422, 500, 501)},
    )
    application.state.services = state
    application.add_middleware(GZipMiddleware, minimum_size=1024, compresslevel=6)
    install_error_handlers(application)

    @application.middleware("http")
    async def provenance_header(request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        meta = getattr(request.state, "response_metadata", ResponseMetadata(strategy="service"))
        if isinstance(meta, ResponseMetadata):
            response.headers["X-HelioMind-Metadata"] = meta.model_dump_json()
        return response

    application.include_router(health_router)
    for router in (
        catalog.router,
        presets.router,
        sites.router,
        weather.router,
        simulate.router,
        compare.router,
        explore.router,
        release.router,
        scenarios.router,
        export.router,
    ):
        application.include_router(router)
    return application


app = create_app()
