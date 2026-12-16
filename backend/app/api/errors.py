"""Consistent errors without returning internal exceptions or request secrets."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.api.schemas import ErrorDetail, ErrorInfo, ErrorResponse, ResponseMetadata


class APIError(Exception):
    def __init__(
        self, status: int, code: str, message: str, details: tuple[ErrorDetail, ...] = ()
    ) -> None:
        self.status, self.code, self.message, self.details = status, code, message, details
        super().__init__(message)


def invalid(field: str, message: str) -> APIError:
    return APIError(
        422,
        "validation_error",
        "Request validation failed.",
        (
            ErrorDetail(
                location=("body", *field.split(".")),
                field=field,
                message=message,
                type="value_error",
            ),
        ),
    )


def response(request: Request, status: int, info: ErrorInfo) -> JSONResponse:
    metadata = ResponseMetadata(strategy="error", context="error")
    request.state.response_metadata = metadata
    payload = ErrorResponse(metadata=metadata, error=info)
    return JSONResponse(
        status_code=status,
        content=payload.model_dump(mode="json"),
        headers={"X-HelioMind-Metadata": metadata.model_dump_json()},
    )


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(APIError)
    async def business_error(request: Request, error: APIError) -> JSONResponse:
        return response(
            request,
            error.status,
            ErrorInfo(
                code=error.code,
                message=error.message,
                details=error.details,
            ),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, error: RequestValidationError) -> JSONResponse:
        details = tuple(
            ErrorDetail(
                location=tuple(item["loc"]),
                field=".".join(str(p) for p in item["loc"] if p != "body") or "request",
                message=item["msg"],
                type=item["type"],
            )
            for item in error.errors()
        )
        return response(
            request,
            422,
            ErrorInfo(
                code="validation_error",
                message="Request validation failed.",
                details=details,
            ),
        )

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, error: HTTPException) -> JSONResponse:
        return response(
            request,
            error.status_code,
            ErrorInfo(
                code="http_error",
                message=str(error.detail),
            ),
        )

    @app.exception_handler(Exception)
    async def server_error(request: Request, error: Exception) -> JSONResponse:
        logging.getLogger(__name__).exception("Unhandled API error", exc_info=error)
        return response(
            request,
            500,
            ErrorInfo(
                code="internal_error",
                message="The request could not be completed.",
            ),
        )
