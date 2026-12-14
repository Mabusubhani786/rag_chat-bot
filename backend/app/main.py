"""FastAPI application factory and safe error responses."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response

from app.api.realtime import realtime_router
from app.api.v1 import local_upload_router, router
from app.core.config import Settings
from app.core.errors import AppError
from app.core.runtime import open_runtime
from app.schemas import new_id

LOGGER = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the backend app with injected or environment-based settings."""
    config = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        with open_runtime(config) as runtime:
            app.state.runtime = runtime
            yield

    app = FastAPI(title="DocuMind API", version="1.0.0", lifespan=lifespan, max_body_size=32_768)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origins,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
        expose_headers=["X-Request-ID", "Retry-After"],
    )

    @app.middleware("http")
    async def request_id(request: Request, call_next: RequestResponseEndpoint) -> Response:
        request.state.request_id = new_id()
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        if request.url.path.startswith("/api/v1"):
            response.headers.setdefault("Cache-Control", "private, no-store")
        return response

    @app.exception_handler(AppError)
    async def service_error(request: Request, error: AppError) -> JSONResponse:
        headers = {"WWW-Authenticate": "Bearer"} if error.status == 401 else {}
        if error.retry_after is not None:
            headers["Retry-After"] = str(error.retry_after)
        return JSONResponse(
            status_code=error.status,
            headers=headers,
            content={
                "error": {"code": error.code, "message": error.message},
                "request_id": request.state.request_id,
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, error: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "error": {"code": "invalid_request", "message": "The request contains invalid fields."},
                "request_id": request.state.request_id,
            },
        )

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, error: Exception) -> JSONResponse:
        LOGGER.error("request_failed request_id=%s type=%s", request.state.request_id, type(error).__name__)
        return JSONResponse(
            status_code=500,
            content={
                "error": {"code": "internal_error", "message": "The request could not be completed."},
                "request_id": request.state.request_id,
            },
        )

    if config.firebase_profiles_enabled:
        from google.api_core.exceptions import GoogleAPIError

        async def firebase_error(request: Request, error: Exception) -> JSONResponse:
            LOGGER.error("firebase_failure request_id=%s type=%s", request.state.request_id, type(error).__name__)
            return await service_error(request, AppError(503, "unavailable", "Firebase is temporarily unavailable."))

        app.add_exception_handler(GoogleAPIError, firebase_error)

    if config.mode == "local":
        app.include_router(local_upload_router(config.max_upload_bytes))
        app.include_router(realtime_router(config.realtime_max_connections))
    app.include_router(router)
    return app


app = create_app()
